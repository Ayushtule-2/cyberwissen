from tests.conftest import ADMIN_KEY, start_onboarding

VALID_PROFILE = {
    "first_name": "Asha",
    "last_name": "Rao",
    "email": "asha.rao@example.com",
    "mobile_number": "919999999999",
    "country_code": "IN",
}


async def _through_access(client, onboarding_id, headers):
    """Drive the workflow through ACCESS_ASSIGNED (not yet completed)."""
    await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=VALID_PROFILE, headers=headers)
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/identity/verify",
        json={"document_type": "PAN", "document_number": "ABCDE1234F"},
        headers=headers,
    )
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/consent",
        json={"terms_accepted": True, "privacy_policy_accepted": True, "marketing_consent": False},
        headers=headers,
    )
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/mfa",
        json={"method": "EMAIL", "destination": "asha.rao@example.com"},
        headers=headers,
    )
    return await client.post(
        f"/api/v1/onboarding/{onboarding_id}/access",
        json={"application_code": "CUSTOMER_PORTAL", "roles": ["CUSTOMER_USER"], "scopes": ["profile:read"]},
        headers=headers,
    )


async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["data"]["status"] == "healthy"


async def test_readiness(client):
    resp = await client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.json()["data"]["database"] is True


async def test_full_happy_path(client):
    onboarding_id, headers = await start_onboarding(client)

    access_resp = await _through_access(client, onboarding_id, headers)
    assert access_resp.status_code == 200, access_resp.text
    access_data = access_resp.json()["data"]
    assert access_data["status"] == "ACCESS_ASSIGNED"
    assert access_data["pending_steps"] == ["COMPLETED"]

    complete_resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/complete", headers=headers
    )
    assert complete_resp.status_code == 200, complete_resp.text
    data = complete_resp.json()["data"]
    assert data["status"] == "COMPLETED"
    assert data["pending_steps"] == []
    assert "COMPLETED" in data["completed_steps"]


async def test_complete_requires_access_assigned(client):
    onboarding_id, headers = await start_onboarding(client)
    # Completing immediately (still STARTED) must be blocked.
    resp = await client.post(f"/api/v1/onboarding/{onboarding_id}/complete", headers=headers)
    assert resp.status_code == 409
    assert "access" in resp.json()["message"].lower()


async def test_summary_returns_all_sections(client):
    onboarding_id, headers = await start_onboarding(client)
    await _through_access(client, onboarding_id, headers)
    await client.post(f"/api/v1/onboarding/{onboarding_id}/complete", headers=headers)

    resp = await client.get(f"/api/v1/onboarding/{onboarding_id}/summary", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]

    assert data["status"] == "COMPLETED"
    assert data["completed_at"]
    assert data["profile"]["email"] == "asha.rao@example.com"
    assert data["identity"]["document_last4"] == "234F"
    assert data["identity"]["verification_status"] == "VERIFIED"
    assert data["consent"]["terms_accepted"] is True
    assert data["mfa"]["method"] == "EMAIL"
    assert data["access"]["roles"] == ["CUSTOMER_USER"]
    # The raw document number must never appear in the summary.
    assert "ABCDE1234F" not in resp.text


async def test_status_reflects_progress(client):
    onboarding_id, headers = await start_onboarding(client)
    await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=VALID_PROFILE, headers=headers)

    resp = await client.get(f"/api/v1/onboarding/{onboarding_id}/status", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["status"] == "PROFILE_SUBMITTED"
    assert "IDENTITY_VERIFIED" in data["pending_steps"]


async def test_response_envelope(client):
    onboarding_id, headers = await start_onboarding(client)
    resp = await client.get(f"/api/v1/onboarding/{onboarding_id}/status", headers=headers)
    body = resp.json()
    assert set(body.keys()) == {"success", "message", "data", "errors", "correlationId"}
    assert body["success"] is True
    assert body["correlationId"]


async def test_admin_list_and_audit(client):
    onboarding_id, headers = await start_onboarding(client)
    await _through_access(client, onboarding_id, headers)
    await client.post(f"/api/v1/onboarding/{onboarding_id}/complete", headers=headers)

    admin_headers = {"X-Admin-Api-Key": ADMIN_KEY}
    listing = await client.get("/api/v1/admin/onboarding", headers=admin_headers)
    assert listing.status_code == 200
    summaries = listing.json()["data"]
    target = next(s for s in summaries if s["onboarding_id"] == onboarding_id)
    # PII must be masked in summaries, never returned in clear.
    assert target["email_masked"] and target["email_masked"] != "asha.rao@example.com"

    audit = await client.get(f"/api/v1/admin/onboarding/{onboarding_id}/audit", headers=admin_headers)
    assert audit.status_code == 200
    actions = [e["action"] for e in audit.json()["data"]]
    assert "ONBOARDING_STARTED" in actions
    assert "ACCESS_ASSIGNED" in actions
    assert "ONBOARDING_COMPLETED" in actions
