from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import (
    AccessLogMiddleware,
    BodySizeLimitMiddleware,
    CorrelationIdMiddleware,
    RateLimitMiddleware,
)
from app.db.session import SessionLocal, dispose_db, init_db
from app.utils.response import success_response

configure_logging(settings.LOG_LEVEL)
logger = get_logger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    logger.info("application_startup", extra={"env": settings.APP_ENV})
    yield
    await dispose_db()
    logger.info("application_shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Production-hardened FastAPI backend for the CyberWissen CIAM Onboarding Flow",
    lifespan=lifespan,
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)

register_exception_handlers(app)

# Middleware: first added is innermost. Final request flow (outer -> inner):
# CORS -> CorrelationId -> AccessLog -> RateLimit -> BodySizeLimit -> app
app.add_middleware(BodySizeLimitMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(AccessLogMiddleware)
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Correlation-Id", "X-Admin-Api-Key"],
    expose_headers=["X-Correlation-Id"],
    max_age=600,
)


@app.get("/health", tags=["Health"], summary="Liveness probe")
async def health_check():
    return success_response(message="CyberWissen CIAM API is running", data={"status": "healthy"})


@app.get("/health/ready", tags=["Health"], summary="Readiness probe")
async def readiness_check():
    db_ok = True
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:  # pragma: no cover - exercised only on DB outage
        logger.exception("readiness_db_check_failed")
        db_ok = False

    payload = success_response(
        message="Readiness check",
        data={"status": "ready" if db_ok else "degraded", "database": db_ok},
    )
    return JSONResponse(status_code=200 if db_ok else 503, content=payload)


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
