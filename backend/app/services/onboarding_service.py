import uuid
from dataclasses import dataclass
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.crypto import encrypt, mask_document
from app.core.exceptions import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.core.security import issue_session_token
from app.db.base import utcnow
from app.models.onboarding import (
    OnboardingAccess,
    OnboardingConsent,
    OnboardingIdentity,
    OnboardingMFA,
    OnboardingProfile,
    OnboardingRequest,
)
from app.repositories.onboarding_repository import OnboardingRepository
from app.schemas.onboarding import (
    AccessAssignmentRequest,
    ConsentRequest,
    IdentityVerificationRequest,
    MFARequest,
    OnboardingStatus,
    StartOnboardingRequest,
    UserProfileRequest,
    can_transition,
    get_pending_steps,
    transition_message,
)

logger = get_logger("app.onboarding")


@dataclass
class ActionContext:
    correlation_id: Optional[str] = None
    client_ip: Optional[str] = None


def _mask_email(email: Optional[str]) -> Optional[str]:
    if not email or "@" not in email:
        return email
    local, _, domain = email.partition("@")
    visible = local[0] if local else "*"
    return f"{visible}{'*' * max(1, len(local) - 1)}@{domain}"


def _iso(value) -> Optional[str]:
    return value.isoformat() if value else None


class OnboardingService:
    """Business logic for the CIAM onboarding workflow.

    All PII writes are encrypted/masked, every state change is audited, and the
    ordered state machine is enforced so steps cannot be skipped or replayed.
    """

    async def start(
        self, db: AsyncSession, payload: StartOnboardingRequest, ctx: ActionContext
    ) -> dict:
        repo = OnboardingRepository(db)
        onboarding_id = str(uuid.uuid4())

        record = OnboardingRequest(
            id=onboarding_id,
            customer_type=payload.customer_type.value,
            source_system=payload.source_system.value,
            status=OnboardingStatus.STARTED.value,
            completed_steps=[OnboardingStatus.STARTED.value],
        )
        await repo.add(record)
        await repo.add_audit(
            onboarding_id, "ONBOARDING_STARTED", ctx.correlation_id, ctx.client_ip
        )
        logger.info("onboarding_started", extra={"onboardingId": onboarding_id})

        return {
            "onboarding_id": onboarding_id,
            "status": OnboardingStatus.STARTED,
            "session_token": issue_session_token(onboarding_id),
            "expires_in": settings.SESSION_TTL_SECONDS,
        }

    async def submit_profile(
        self, db: AsyncSession, onboarding_id: str, payload: UserProfileRequest, ctx: ActionContext
    ) -> dict:
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        self._require_transition(record, OnboardingStatus.PROFILE_SUBMITTED)

        record.profile = OnboardingProfile(
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=payload.email,
            mobile_number=payload.mobile_number,
            country_code=payload.country_code,
        )
        self._advance(record, OnboardingStatus.PROFILE_SUBMITTED)

        await repo.add_audit(onboarding_id, "PROFILE_SUBMITTED", ctx.correlation_id, ctx.client_ip)
        return self._status_payload(record)

    async def verify_identity(
        self,
        db: AsyncSession,
        onboarding_id: str,
        payload: IdentityVerificationRequest,
        ctx: ActionContext,
    ) -> dict:
        # Document-type-specific format is validated by the request schema (422).
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        self._require_transition(record, OnboardingStatus.IDENTITY_VERIFIED)

        # NOTE: a real deployment delegates to an external IDV provider here.
        # The document number is encrypted at rest; only the last 4 are retained
        # in clear for support/audit display.
        record.identity = OnboardingIdentity(
            document_type=payload.document_type.value,
            document_number_encrypted=encrypt(payload.document_number),
            document_last4=mask_document(payload.document_number)[-4:],
            verification_status="VERIFIED",
        )
        self._advance(record, OnboardingStatus.IDENTITY_VERIFIED)

        await repo.add_audit(
            onboarding_id,
            "IDENTITY_VERIFIED",
            ctx.correlation_id,
            ctx.client_ip,
            detail={"document_type": payload.document_type.value},
        )
        return self._status_payload(record)

    async def capture_consent(
        self, db: AsyncSession, onboarding_id: str, payload: ConsentRequest, ctx: ActionContext
    ) -> dict:
        if not payload.terms_accepted or not payload.privacy_policy_accepted:
            raise ConflictError("Terms and privacy policy consent are mandatory")

        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        self._require_transition(record, OnboardingStatus.CONSENT_CAPTURED)

        record.consent = OnboardingConsent(
            terms_accepted=payload.terms_accepted,
            privacy_policy_accepted=payload.privacy_policy_accepted,
            marketing_consent=payload.marketing_consent,
        )
        self._advance(record, OnboardingStatus.CONSENT_CAPTURED)

        await repo.add_audit(
            onboarding_id,
            "CONSENT_CAPTURED",
            ctx.correlation_id,
            ctx.client_ip,
            detail={
                "terms_accepted": payload.terms_accepted,
                "privacy_policy_accepted": payload.privacy_policy_accepted,
                "marketing_consent": payload.marketing_consent,
            },
        )
        return self._status_payload(record)

    async def configure_mfa(
        self, db: AsyncSession, onboarding_id: str, payload: MFARequest, ctx: ActionContext
    ) -> dict:
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        self._require_transition(record, OnboardingStatus.MFA_CONFIGURED)

        record.mfa = OnboardingMFA(method=payload.method.value, destination=payload.destination)
        self._advance(record, OnboardingStatus.MFA_CONFIGURED)

        await repo.add_audit(
            onboarding_id,
            "MFA_CONFIGURED",
            ctx.correlation_id,
            ctx.client_ip,
            detail={"method": payload.method.value},
        )
        return self._status_payload(record)

    async def assign_access(
        self,
        db: AsyncSession,
        onboarding_id: str,
        payload: AccessAssignmentRequest,
        ctx: ActionContext,
    ) -> dict:
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        self._require_transition(record, OnboardingStatus.ACCESS_ASSIGNED)

        record.access = OnboardingAccess(
            application_code=payload.application_code,
            roles=payload.roles,
            scopes=payload.scopes,
        )
        # Access assignment stops at ACCESS_ASSIGNED; the workflow is finalized
        # explicitly via POST /complete.
        self._advance(record, OnboardingStatus.ACCESS_ASSIGNED)

        await repo.add_audit(
            onboarding_id,
            "ACCESS_ASSIGNED",
            ctx.correlation_id,
            ctx.client_ip,
            detail={
                "application_code": payload.application_code,
                "roles": payload.roles,
                "scopes": payload.scopes,
            },
        )
        return self._status_payload(record)

    async def complete(self, db: AsyncSession, onboarding_id: str, ctx: ActionContext) -> dict:
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        self._require_transition(record, OnboardingStatus.COMPLETED)

        record.completed_at = utcnow()
        self._advance(record, OnboardingStatus.COMPLETED)

        await repo.add_audit(
            onboarding_id, "ONBOARDING_COMPLETED", ctx.correlation_id, ctx.client_ip
        )
        logger.info("onboarding_completed", extra={"onboardingId": onboarding_id})
        return self._status_payload(record)

    async def get_status(self, db: AsyncSession, onboarding_id: str) -> dict:
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        return self._status_payload(record)

    async def get_summary(self, db: AsyncSession, onboarding_id: str) -> dict:
        repo = OnboardingRepository(db)
        record = await self._require_record(repo, onboarding_id)
        return self._full_summary(record)

    # --- Admin operations -------------------------------------------------- #
    async def list_summaries(
        self, db: AsyncSession, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        repo = OnboardingRepository(db)
        records = await repo.list(limit=limit, offset=offset)
        return [self._admin_summary(r) for r in records]

    async def get_audit_trail(self, db: AsyncSession, onboarding_id: str) -> List[dict]:
        repo = OnboardingRepository(db)
        await self._require_record(repo, onboarding_id)
        entries = await repo.list_audit(onboarding_id)
        return [
            {
                "action": e.action,
                "correlation_id": e.correlation_id,
                "detail": e.detail,
                "created_at": _iso(e.created_at),
            }
            for e in entries
        ]

    # --- Internal helpers -------------------------------------------------- #
    async def _require_record(
        self, repo: OnboardingRepository, onboarding_id: str
    ) -> OnboardingRequest:
        record = await repo.get(onboarding_id)
        if record is None:
            raise NotFoundError("Onboarding request not found")
        return record

    def _require_transition(self, record: OnboardingRequest, target: OnboardingStatus) -> None:
        current = OnboardingStatus(record.status)
        if not can_transition(current, target):
            raise ConflictError(transition_message(target))

    def _advance(self, record: OnboardingRequest, new_status: OnboardingStatus) -> None:
        record.status = new_status.value
        steps = list(record.completed_steps or [])
        if new_status.value not in steps:
            steps.append(new_status.value)
        record.completed_steps = steps

    def _status_payload(self, record: OnboardingRequest) -> dict:
        status_enum = OnboardingStatus(record.status)
        return {
            "onboarding_id": record.id,
            "status": status_enum,
            "completed_steps": list(record.completed_steps or []),
            "pending_steps": get_pending_steps(status_enum),
        }

    def _full_summary(self, record: OnboardingRequest) -> dict:
        status_enum = OnboardingStatus(record.status)
        return {
            "onboarding_id": record.id,
            "status": status_enum,
            "customer_type": record.customer_type,
            "source_system": record.source_system,
            "completed_steps": list(record.completed_steps or []),
            "pending_steps": get_pending_steps(status_enum),
            "created_at": _iso(record.created_at),
            "updated_at": _iso(record.updated_at),
            "completed_at": _iso(record.completed_at),
            "profile": self._profile_dict(record.profile),
            "identity": self._identity_dict(record.identity),
            "consent": self._consent_dict(record.consent),
            "mfa": self._mfa_dict(record.mfa),
            "access": self._access_dict(record.access),
        }

    @staticmethod
    def _profile_dict(p: Optional[OnboardingProfile]) -> Optional[dict]:
        if not p:
            return None
        return {
            "first_name": p.first_name,
            "last_name": p.last_name,
            "email": p.email,
            "mobile_number": p.mobile_number,
            "country_code": p.country_code,
        }

    @staticmethod
    def _identity_dict(i: Optional[OnboardingIdentity]) -> Optional[dict]:
        if not i:
            return None
        # Never return the decrypted document number.
        return {
            "document_type": i.document_type,
            "document_last4": i.document_last4,
            "verification_status": i.verification_status,
        }

    @staticmethod
    def _consent_dict(c: Optional[OnboardingConsent]) -> Optional[dict]:
        if not c:
            return None
        return {
            "terms_accepted": c.terms_accepted,
            "privacy_policy_accepted": c.privacy_policy_accepted,
            "marketing_consent": c.marketing_consent,
        }

    @staticmethod
    def _mfa_dict(m: Optional[OnboardingMFA]) -> Optional[dict]:
        if not m:
            return None
        return {"method": m.method, "destination": m.destination}

    @staticmethod
    def _access_dict(a: Optional[OnboardingAccess]) -> Optional[dict]:
        if not a:
            return None
        return {
            "application_code": a.application_code,
            "roles": list(a.roles or []),
            "scopes": list(a.scopes or []),
        }

    def _admin_summary(self, record: OnboardingRequest) -> dict:
        email = record.profile.email if record.profile else None
        last4 = record.identity.document_last4 if record.identity else None
        return {
            "onboarding_id": record.id,
            "status": OnboardingStatus(record.status),
            "customer_type": record.customer_type,
            "source_system": record.source_system,
            "email_masked": _mask_email(email),
            "document_last4": last4,
            "created_at": _iso(record.created_at),
            "updated_at": _iso(record.updated_at),
        }


onboarding_service = OnboardingService()
