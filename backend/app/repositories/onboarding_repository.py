from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.onboarding import AuditLog, OnboardingRequest


class OnboardingRepository:
    """Data-access layer for onboarding workflows and their audit trail.

    One-to-one child rows (profile/identity/consent/mfa/access) are eagerly
    loaded via ``lazy="selectin"`` relationships, so callers can read them after
    commit without triggering lazy I/O under async SQLAlchemy.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, record: OnboardingRequest) -> OnboardingRequest:
        self.session.add(record)
        await self.session.flush()
        return record

    async def get(self, onboarding_id: str) -> Optional[OnboardingRequest]:
        return await self.session.get(OnboardingRequest, onboarding_id)

    async def list(self, limit: int = 50, offset: int = 0) -> List[OnboardingRequest]:
        stmt = (
            select(OnboardingRequest)
            .order_by(OnboardingRequest.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def flush(self) -> None:
        await self.session.flush()

    async def add_audit(
        self,
        onboarding_id: str,
        action: str,
        correlation_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        detail: Optional[dict] = None,
    ) -> None:
        self.session.add(
            AuditLog(
                onboarding_id=onboarding_id,
                action=action,
                correlation_id=correlation_id,
                client_ip=client_ip,
                detail=detail,
            )
        )
        await self.session.flush()

    async def list_audit(self, onboarding_id: str) -> List[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(AuditLog.onboarding_id == onboarding_id)
            .order_by(AuditLog.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
