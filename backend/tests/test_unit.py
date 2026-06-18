import pytest


def test_crypto_roundtrip_and_mask():
    from app.core.crypto import decrypt, encrypt, mask_document

    secret = "ABCDE1234F"
    token = encrypt(secret)
    assert token != secret
    assert decrypt(token) == secret
    assert mask_document(secret) == "******234F"


def test_session_token_ownership():
    from app.core.security import TokenError, issue_session_token, verify_session_token

    token = issue_session_token("abc-123")
    # Correct owner passes.
    verify_session_token(token, "abc-123")
    # Wrong owner fails.
    with pytest.raises(TokenError):
        verify_session_token(token, "different-id")
    # Garbage token fails.
    with pytest.raises(TokenError):
        verify_session_token("garbage", "abc-123")


def test_admin_key_constant_time_check():
    from app.core.config import settings
    from app.core.security import verify_admin_key

    assert verify_admin_key(settings.ADMIN_API_KEY) is True
    assert verify_admin_key("nope") is False
    assert verify_admin_key("") is False


def test_rate_limiter_blocks_after_limit():
    from app.core.rate_limit import FixedWindowRateLimiter

    limiter = FixedWindowRateLimiter(requests=3, window_seconds=60)
    assert limiter.check("ip")[0] is True
    assert limiter.check("ip")[0] is True
    assert limiter.check("ip")[0] is True
    allowed, retry_after = limiter.check("ip")
    assert allowed is False
    assert retry_after >= 1
    # A different client is unaffected.
    assert limiter.check("other")[0] is True


def test_state_machine_transitions():
    from app.schemas.onboarding import OnboardingStatus, can_transition

    assert can_transition(OnboardingStatus.STARTED, OnboardingStatus.PROFILE_SUBMITTED)
    assert not can_transition(OnboardingStatus.STARTED, OnboardingStatus.MFA_CONFIGURED)
    assert can_transition(OnboardingStatus.ACCESS_ASSIGNED, OnboardingStatus.COMPLETED)
