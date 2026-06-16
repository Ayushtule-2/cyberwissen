from app.schemas.onboarding import OnboardingStatus
from typing import Dict


ONBOARDING_STORE: Dict[str, dict] = {}


ONBOARDING_STEPS = [
    "STARTED",
    "PROFILE_SUBMITTED",
    "IDENTITY_VERIFIED",
    "CONSENT_CAPTURED",
    "MFA_CONFIGURED",
    "ACCESS_ASSIGNED",
    "COMPLETED",
]


def get_pending_steps(current_status: OnboardingStatus) -> list:
    current_index = ONBOARDING_STEPS.index(current_status.value)
    return ONBOARDING_STEPS[current_index + 1 :]
