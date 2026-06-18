
from tests.conftest import start_onboarding

VALID_PROFILE = {
    "first_name": "Asha",
    "last_name": "Rao",
    "email": "asha.rao@example.com",
    "mobile_number": "919999999999",
    "country_code": "IN",
}


async def test_step_requires_session_token(client):
    onboarding_id, _ = await start_onboarding(client)
    # No Authorization header.
    resp = await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=VALID_PROFILE)
    assert resp.status_code == 401
    assert resp.json()["success"] is False


async def test_token_bound_to_owner_blocks_idor(client):
    # Two independent workflows; token from A must not work on B.
    id_a, headers_a = await start_onboarding(client)
    id_b, _ = await start_onboarding(client)

    resp = await client.post(
        f"/api/v1/onboarding/{id_b}/profile", json=VALID_PROFILE, headers=headers_a
    )
    assert resp.status_code == 403


async def test_invalid_token_rejected(client):
    onboarding_id, _ = await start_onboarding(client)
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/profile",
        json=VALID_PROFILE,
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert resp.status_code == 403


async def test_state_machine_blocks_out_of_order(client):
    onboarding_id, headers = await start_onboarding(client)
    # Skip profile and jump straight to identity verification.
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/identity/verify",
        json={"document_type": "PAN", "document_number": "ABCDE1234F"},
        headers=headers,
    )
    assert resp.status_code == 409
    # Friendly, step-specific guidance is returned.
    assert resp.json()["message"] == (
        "Please complete profile submission before identity verification."
    )


async def test_consent_must_be_accepted(client):
    onboarding_id, headers = await start_onboarding(client)
    await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=VALID_PROFILE, headers=headers)
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/identity/verify",
        json={"document_type": "PAN", "document_number": "ABCDE1234F"},
        headers=headers,
    )
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/consent",
        json={"terms_accepted": False, "privacy_policy_accepted": True},
        headers=headers,
    )
    assert resp.status_code == 409


async def _advance_to_mfa(client, onboarding_id, headers):
    await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=VALID_PROFILE, headers=headers)
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/identity/verify",
        json={"document_type": "PAN", "document_number": "ABCDE1234F"},
        headers=headers,
    )
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/consent",
        json={"terms_accepted": True, "privacy_policy_accepted": True},
        headers=headers,
    )


async def test_mfa_email_requires_valid_email(client):
    onboarding_id, headers = await start_onboarding(client)
    await _advance_to_mfa(client, onboarding_id, headers)
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/mfa",
        json={"method": "EMAIL", "destination": "9999999999"},
        headers=headers,
    )
    assert resp.status_code == 422


async def test_mfa_sms_requires_valid_mobile(client):
    onboarding_id, headers = await start_onboarding(client)
    await _advance_to_mfa(client, onboarding_id, headers)
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/mfa",
        json={"method": "SMS", "destination": "not-a-number"},
        headers=headers,
    )
    assert resp.status_code == 422


async def test_access_requires_role_and_scope(client):
    onboarding_id, headers = await start_onboarding(client)
    await _advance_to_mfa(client, onboarding_id, headers)
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/mfa",
        json={"method": "EMAIL", "destination": "asha.rao@example.com"},
        headers=headers,
    )
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/access",
        json={"application_code": "CUSTOMER_PORTAL", "roles": [], "scopes": ["profile:read"]},
        headers=headers,
    )
    assert resp.status_code == 422


async def test_access_dedupes_roles_and_scopes(client):
    onboarding_id, headers = await start_onboarding(client)
    await _advance_to_mfa(client, onboarding_id, headers)
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/mfa",
        json={"method": "EMAIL", "destination": "asha.rao@example.com"},
        headers=headers,
    )
    await client.post(
        f"/api/v1/onboarding/{onboarding_id}/access",
        json={
            "application_code": "CUSTOMER_PORTAL",
            "roles": ["CUSTOMER_USER", "CUSTOMER_USER"],
            "scopes": ["profile:read", "profile:read", "profile:update"],
        },
        headers=headers,
    )
    summary = await client.get(f"/api/v1/onboarding/{onboarding_id}/summary", headers=headers)
    access = summary.json()["data"]["access"]
    assert access["roles"] == ["CUSTOMER_USER"]
    assert access["scopes"] == ["profile:read", "profile:update"]


async def test_validation_rejects_bad_profile(client):
    onboarding_id, headers = await start_onboarding(client)
    bad = {**VALID_PROFILE, "email": "not-an-email", "mobile_number": "123"}
    resp = await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=bad, headers=headers)
    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
    assert body["errors"]


async def test_extra_fields_forbidden(client):
    onboarding_id, headers = await start_onboarding(client)
    bad = {**VALID_PROFILE, "is_admin": True}
    resp = await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=bad, headers=headers)
    assert resp.status_code == 422


async def test_invalid_document_format_rejected(client):
    onboarding_id, headers = await start_onboarding(client)
    await client.post(f"/api/v1/onboarding/{onboarding_id}/profile", json=VALID_PROFILE, headers=headers)
    resp = await client.post(
        f"/api/v1/onboarding/{onboarding_id}/identity/verify",
        json={"document_type": "PAN", "document_number": "12345"},
        headers=headers,
    )
    assert resp.status_code == 422


async def test_admin_requires_key(client):
    resp = await client.get("/api/v1/admin/onboarding")
    assert resp.status_code == 401


async def test_admin_wrong_key_rejected(client):
    resp = await client.get(
        "/api/v1/admin/onboarding", headers={"X-Admin-Api-Key": "wrong-key"}
    )
    assert resp.status_code == 401


async def test_security_headers_present(client):
    resp = await client.get("/health")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in resp.headers
    assert resp.headers.get("X-Correlation-Id")


async def test_unknown_onboarding_returns_404(client):
    # Forge a token-less request to a random id -> auth fails first (401).
    resp = await client.get("/api/v1/onboarding/00000000-0000-0000-0000-000000000000/status")
    assert resp.status_code == 401
