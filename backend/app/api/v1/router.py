from fastapi import APIRouter

from app.api.v1.endpoints import admin, onboarding

api_router = APIRouter()
api_router.include_router(onboarding.router, prefix="/onboarding", tags=["CIAM Onboarding"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
