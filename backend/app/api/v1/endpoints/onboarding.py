from fastapi import APIRouter, Request

from app.schemas.onboarding import (
    AccessAssignmentRequest,
    ConsentRequest,
    IdentityVerificationRequest,
    MFARequest,
    StartOnboardingRequest,
    UserProfileRequest,
)
from app.services.onboarding_service import onboarding_service
from app.utils.response import success_response


router = APIRouter()


@router.post("/start")
async def start_onboarding(payload: StartOnboardingRequest, request: Request):
    data = await onboarding_service.start(payload)
    return success_response(
        message="Onboarding started successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/profile")
async def submit_profile(onboarding_id: str, payload: UserProfileRequest, request: Request):
    data = await onboarding_service.submit_profile(onboarding_id, payload)
    return success_response(
        message="Profile submitted successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/identity/verify")
async def verify_identity(onboarding_id: str, payload: IdentityVerificationRequest, request: Request):
    data = await onboarding_service.verify_identity(onboarding_id, payload)
    return success_response(
        message="Identity verified successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/consent")
async def capture_consent(onboarding_id: str, payload: ConsentRequest, request: Request):
    data = await onboarding_service.capture_consent(onboarding_id, payload)
    return success_response(
        message="Consent captured successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/mfa")
async def configure_mfa(onboarding_id: str, payload: MFARequest, request: Request):
    data = await onboarding_service.configure_mfa(onboarding_id, payload)
    return success_response(
        message="MFA configured successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/access")
async def assign_access(onboarding_id: str, payload: AccessAssignmentRequest, request: Request):
    data = await onboarding_service.assign_access(onboarding_id, payload)
    return success_response(
        message="Application access assigned successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.get("/{onboarding_id}/status")
async def get_status(onboarding_id: str, request: Request):
    data = await onboarding_service.get_status(onboarding_id)
    return success_response(
        message="Onboarding status fetched successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )
