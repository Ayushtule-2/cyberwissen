from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.services.onboarding_service import onboarding_service
from app.utils.response import success_response

router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/onboarding", summary="List onboarding workflows (admin)")
async def list_onboarding(
    request: Request,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    data = await onboarding_service.list_summaries(db, limit=limit, offset=offset)
    return success_response(
        message="Onboarding workflows fetched successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )


@router.get("/onboarding/{onboarding_id}/audit", summary="Get audit trail (admin)")
async def get_audit_trail(
    onboarding_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    data = await onboarding_service.get_audit_trail(db, onboarding_id)
    return success_response(
        message="Audit trail fetched successfully",
        data=data,
        correlation_id=request.state.correlation_id,
    )
