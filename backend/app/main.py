from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.middleware import CorrelationIdMiddleware
from app.utils.response import success_response


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="FastAPI backend for CyberWissen CIAM Onboarding Flow",
)

app.add_middleware(CorrelationIdMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return success_response(
        message="CyberWissen CIAM API is running",
        data={"status": "healthy"},
    )


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
