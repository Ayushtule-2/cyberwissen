from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_onboarding_session
from app.schemas.onboarding import (
    AccessAssignmentRequest,
    ConsentRequest,
    IdentityVerificationRequest,
    MFARequest,
    StartOnboardingRequest,
    UserProfileRequest,
)
from app.services.onboarding_service import ActionContext, onboarding_service
from app.utils.response import success_response

router = APIRouter()


def _context(request: Request) -> ActionContext:
    client = request.client.host if request.client else None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        client = forwarded.split(",")[0].strip()
    return ActionContext(
        correlation_id=getattr(request.state, "correlation_id", None),
        client_ip=client,
    )


@router.post("/start", status_code=201, summary="Start a new onboarding workflow")
async def start_onboarding(
    payload: StartOnboardingRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    data = await onboarding_service.start(db, payload, _context(request))
    return success_response(
        message="Onboarding started successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/profile", summary="Submit customer profile")
async def submit_profile(
    onboarding_id: str,
    payload: UserProfileRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.submit_profile(db, onboarding_id, payload, _context(request))
    return success_response(
        message="Profile submitted successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/identity/verify", summary="Verify identity document")
async def verify_identity(
    onboarding_id: str,
    payload: IdentityVerificationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.verify_identity(db, onboarding_id, payload, _context(request))
    return success_response(
        message="Identity verified successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/consent", summary="Capture consent")
async def capture_consent(
    onboarding_id: str,
    payload: ConsentRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.capture_consent(db, onboarding_id, payload, _context(request))
    return success_response(
        message="Consent captured successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/mfa", summary="Configure MFA method")
async def configure_mfa(
    onboarding_id: str,
    payload: MFARequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.configure_mfa(db, onboarding_id, payload, _context(request))
    return success_response(
        message="MFA configured successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/access", summary="Assign application access")
async def assign_access(
    onboarding_id: str,
    payload: AccessAssignmentRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.assign_access(db, onboarding_id, payload, _context(request))
    return success_response(
        message="Application access assigned successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.post("/{onboarding_id}/complete", summary="Complete the onboarding workflow")
async def complete_onboarding(
    onboarding_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.complete(db, onboarding_id, _context(request))
    return success_response(
        message="Onboarding completed successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.get("/{onboarding_id}/status", summary="Get onboarding status")
async def get_status(
    onboarding_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.get_status(db, onboarding_id)
    return success_response(
        message="Onboarding status fetched successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.get("/{onboarding_id}/summary", summary="Get full onboarding summary")
async def get_summary(
    onboarding_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(require_onboarding_session),
):
    data = await onboarding_service.get_summary(db, onboarding_id)
    return success_response(
        message="Onboarding summary fetched successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )
