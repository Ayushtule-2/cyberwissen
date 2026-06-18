"""Reusable FastAPI dependencies: DB session and authentication guards."""

from fastapi import Header, Request

from app.core.exceptions import AuthError, ForbiddenError
from app.core.security import TokenError, verify_admin_key, verify_session_token
from app.db.session import get_db

__all__ = ["get_db", "require_onboarding_session", "require_admin"]


def _bearer_token(authorization: str) -> str:
    if not authorization:
        raise AuthError("Missing Authorization header")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthError("Authorization header must be a Bearer token")
    return token.strip()


async def require_onboarding_session(
    onboarding_id: str,
    authorization: str = Header(default=""),
) -> str:
    """Ensure the caller holds a valid session token bound to this onboarding_id."""
    token = _bearer_token(authorization)
    try:
        verify_session_token(token, onboarding_id)
    except TokenError as exc:
        raise ForbiddenError(str(exc)) from exc
    return onboarding_id


async def require_admin(
    request: Request,
    x_admin_api_key: str = Header(default=""),
) -> None:
    """Gate operational/admin endpoints behind the admin API key."""
    if not verify_admin_key(x_admin_api_key):
        raise AuthError("Valid admin API key required")
