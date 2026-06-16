import uuid
from fastapi import HTTPException, status

from app.models.onboarding_store import ONBOARDING_STORE, get_pending_steps
from app.schemas.onboarding import (
    AccessAssignmentRequest,
    ConsentRequest,
    IdentityVerificationRequest,
    MFARequest,
    OnboardingStatus,
    StartOnboardingRequest,
    UserProfileRequest,
)


class OnboardingService:
    async def start(self, payload: StartOnboardingRequest) -> dict:
        onboarding_id = str(uuid.uuid4())

        ONBOARDING_STORE[onboarding_id] = {
            "onboarding_id": onboarding_id,
            "customer_type": payload.customer_type,
            "source_system": payload.source_system,
            "status": OnboardingStatus.STARTED,
            "completed_steps": ["STARTED"],
        }

        return {
            "onboarding_id": onboarding_id,
            "status": OnboardingStatus.STARTED,
        }

    async def submit_profile(self, onboarding_id: str, payload: UserProfileRequest) -> dict:
        record = self._get_record(onboarding_id)
        record["profile"] = payload.model_dump()
        self._update_status(record, OnboardingStatus.PROFILE_SUBMITTED)
        return self._status_payload(record)

    async def verify_identity(self, onboarding_id: str, payload: IdentityVerificationRequest) -> dict:
        record = self._get_record(onboarding_id)
        record["identity"] = {
            "document_type": payload.document_type,
            "verification_status": "VERIFIED",
        }
        self._update_status(record, OnboardingStatus.IDENTITY_VERIFIED)
        return self._status_payload(record)

    async def capture_consent(self, onboarding_id: str, payload: ConsentRequest) -> dict:
        if not payload.terms_accepted or not payload.privacy_policy_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Terms and privacy policy consent are mandatory",
            )

        record = self._get_record(onboarding_id)
        record["consent"] = payload.model_dump()
        self._update_status(record, OnboardingStatus.CONSENT_CAPTURED)
        return self._status_payload(record)

    async def configure_mfa(self, onboarding_id: str, payload: MFARequest) -> dict:
        record = self._get_record(onboarding_id)
        record["mfa"] = payload.model_dump()
        self._update_status(record, OnboardingStatus.MFA_CONFIGURED)
        return self._status_payload(record)

    async def assign_access(self, onboarding_id: str, payload: AccessAssignmentRequest) -> dict:
        record = self._get_record(onboarding_id)
        record["access"] = payload.model_dump()
        self._update_status(record, OnboardingStatus.ACCESS_ASSIGNED)
        self._update_status(record, OnboardingStatus.COMPLETED)
        return self._status_payload(record)

    async def get_status(self, onboarding_id: str) -> dict:
        record = self._get_record(onboarding_id)
        return self._status_payload(record)

    def _get_record(self, onboarding_id: str) -> dict:
        record = ONBOARDING_STORE.get(onboarding_id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Onboarding request not found",
            )
        return record

    def _update_status(self, record: dict, new_status: OnboardingStatus) -> None:
        record["status"] = new_status
        if new_status.value not in record["completed_steps"]:
            record["completed_steps"].append(new_status.value)

    def _status_payload(self, record: dict) -> dict:
        return {
            "onboarding_id": record["onboarding_id"],
            "status": record["status"],
            "completed_steps": record["completed_steps"],
            "pending_steps": get_pending_steps(record["status"]),
        }


onboarding_service = OnboardingService()
