from fastapi import APIRouter

from app.api.v1.endpoints import onboarding


api_router = APIRouter()
api_router.include_router(onboarding.router, prefix="/onboarding", tags=["CIAM Onboarding"])
