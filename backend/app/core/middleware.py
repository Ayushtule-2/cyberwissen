import re
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.logging import correlation_id_ctx, get_logger
from app.core.rate_limit import FixedWindowRateLimiter
from app.utils.response import error_response

logger = get_logger("app.request")

_UUID_RE = re.compile(r"^[0-9a-fA-F-]{8,64}$")
# Paths that serve Swagger UI / OpenAPI and need a relaxed CSP.
_DOC_PATHS = ("/docs", "/redoc", "/openapi.json")


def _client_key(request: Request) -> str:
    # Honour a single proxy hop if present; otherwise use the peer address.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Assign/propagate a correlation ID and attach security headers."""

    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get("x-correlation-id", "")
        # Only trust well-formed client IDs; otherwise generate our own.
        correlation_id = incoming if _UUID_RE.match(incoming) else str(uuid.uuid4())

        request.state.correlation_id = correlation_id
        token = correlation_id_ctx.set(correlation_id)
        try:
            response = await call_next(request)
        finally:
            correlation_id_ctx.reset(token)

        response.headers["x-correlation-id"] = correlation_id
        self._apply_security_headers(request, response)
        return response

    @staticmethod
    def _apply_security_headers(request: Request, response: Response) -> None:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"

        if not request.url.path.startswith(_DOC_PATHS):
            # Strict CSP for API responses; docs need their own relaxed policy.
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )

        if settings.is_production:
            response.headers["Strict-Transport-Security"] = (
                "max-age=63072000; includeSubDomains; preload"
            )


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized request bodies before they are parsed."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > settings.MAX_REQUEST_BODY_BYTES:
                    return self._too_large(request)
            except ValueError:
                return self._too_large(request)
        return await call_next(request)

    @staticmethod
    def _too_large(request: Request) -> JSONResponse:
        return JSONResponse(
            status_code=413,
            content=error_response(
                message="Request body too large",
                correlation_id=getattr(request.state, "correlation_id", None),
            ),
        )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-client fixed-window rate limiting with a stricter rule for /start."""

    def __init__(self, app):
        super().__init__(app)
        self._global = FixedWindowRateLimiter(
            settings.RATE_LIMIT_REQUESTS, settings.RATE_LIMIT_WINDOW_SECONDS
        )
        self._start = FixedWindowRateLimiter(
            settings.RATE_LIMIT_START_REQUESTS, settings.RATE_LIMIT_WINDOW_SECONDS
        )

    async def dispatch(self, request: Request, call_next):
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        key = _client_key(request)
        path = request.url.path

        if request.method == "POST" and path.endswith("/onboarding/start"):
            allowed, retry_after = self._start.check(f"start:{key}")
            if not allowed:
                return self._rejected(request, retry_after)

        allowed, retry_after = self._global.check(f"global:{key}")
        if not allowed:
            return self._rejected(request, retry_after)

        return await call_next(request)

    @staticmethod
    def _rejected(request: Request, retry_after: int) -> JSONResponse:
        response = JSONResponse(
            status_code=429,
            content=error_response(
                message="Rate limit exceeded. Please retry later.",
                correlation_id=getattr(request.state, "correlation_id", None),
            ),
        )
        response.headers["Retry-After"] = str(retry_after)
        return response


class AccessLogMiddleware(BaseHTTPMiddleware):
    """Emit one structured access log line per request with latency."""

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.exception(
                "request_failed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "durationMs": duration_ms,
                    "clientIp": _client_key(request),
                },
            )
            raise

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "request_completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "durationMs": duration_ms,
                "clientIp": _client_key(request),
            },
        )
        return response
