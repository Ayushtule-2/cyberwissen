"""Session-ownership tokens and admin authentication primitives.

Each onboarding workflow is issued a signed, time-limited session token at
``/start``. Every subsequent step must present that token, and it is bound to a
single ``onboarding_id`` — this prevents IDOR access to other workflows.
Operational endpoints are gated by a separate constant-time admin API key.
"""

import secrets

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import settings

_SESSION_SALT = "ciam-onboarding-session-v1"

_serializer = URLSafeTimedSerializer(settings.SECRET_KEY, salt=_SESSION_SALT)


class TokenError(Exception):
    """Raised when a session token is missing, malformed, expired, or mismatched."""


def issue_session_token(onboarding_id: str) -> str:
    """Create a signed token bound to a specific onboarding workflow."""
    return _serializer.dumps({"oid": onboarding_id})


def verify_session_token(token: str, expected_onboarding_id: str) -> None:
    """Validate signature, expiry, and ownership. Raises :class:`TokenError`."""
    if not token:
        raise TokenError("Missing session token")
    try:
        payload = _serializer.loads(token, max_age=settings.SESSION_TTL_SECONDS)
    except SignatureExpired as exc:
        raise TokenError("Session token has expired") from exc
    except BadSignature as exc:
        raise TokenError("Invalid session token") from exc

    if not isinstance(payload, dict) or payload.get("oid") != expected_onboarding_id:
        # Do not leak which part failed.
        raise TokenError("Session token does not match this onboarding request")


def verify_admin_key(provided_key: str) -> bool:
    """Constant-time comparison against the configured admin API key."""
    if not provided_key:
        return False
    return secrets.compare_digest(provided_key, settings.ADMIN_API_KEY)
