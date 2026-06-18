import re
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


# --------------------------------------------------------------------------- #
# Enums / domain vocabulary
# --------------------------------------------------------------------------- #
class OnboardingStatus(str, Enum):
    STARTED = "STARTED"
    PROFILE_SUBMITTED = "PROFILE_SUBMITTED"
    IDENTITY_VERIFIED = "IDENTITY_VERIFIED"
    CONSENT_CAPTURED = "CONSENT_CAPTURED"
    MFA_CONFIGURED = "MFA_CONFIGURED"
    ACCESS_ASSIGNED = "ACCESS_ASSIGNED"
    COMPLETED = "COMPLETED"


class CustomerType(str, Enum):
    INDIVIDUAL = "INDIVIDUAL"
    ENTERPRISE = "ENTERPRISE"


class SourceSystem(str, Enum):
    WEB_PORTAL = "WEB_PORTAL"
    MOBILE_APP = "MOBILE_APP"
    PARTNER_API = "PARTNER_API"


class DocumentType(str, Enum):
    PAN = "PAN"
    AADHAAR = "AADHAAR"
    PASSPORT = "PASSPORT"


class MFAMethod(str, Enum):
    SMS = "SMS"
    EMAIL = "EMAIL"
    AUTHENTICATOR_APP = "AUTHENTICATOR_APP"


# Ordered onboarding workflow. The state machine below enforces this order.
ONBOARDING_STEPS: List[str] = [s.value for s in OnboardingStatus]

# Status reached after successfully completing each action.
STEP_FOR_STATUS = {
    OnboardingStatus.STARTED: None,
    OnboardingStatus.PROFILE_SUBMITTED: OnboardingStatus.STARTED,
    OnboardingStatus.IDENTITY_VERIFIED: OnboardingStatus.PROFILE_SUBMITTED,
    OnboardingStatus.CONSENT_CAPTURED: OnboardingStatus.IDENTITY_VERIFIED,
    OnboardingStatus.MFA_CONFIGURED: OnboardingStatus.CONSENT_CAPTURED,
    OnboardingStatus.ACCESS_ASSIGNED: OnboardingStatus.MFA_CONFIGURED,
    OnboardingStatus.COMPLETED: OnboardingStatus.ACCESS_ASSIGNED,
}


def get_pending_steps(current_status: OnboardingStatus) -> List[str]:
    current_index = ONBOARDING_STEPS.index(current_status.value)
    return ONBOARDING_STEPS[current_index + 1:]


def can_transition(current: OnboardingStatus, target: OnboardingStatus) -> bool:
    """Allow a transition only from the immediately preceding status."""
    return STEP_FOR_STATUS.get(target) == current


# Human-friendly guidance returned (HTTP 409) when a step is attempted early.
TRANSITION_MESSAGES = {
    OnboardingStatus.PROFILE_SUBMITTED: "Please start onboarding before submitting the profile.",
    OnboardingStatus.IDENTITY_VERIFIED: "Please complete profile submission before identity verification.",
    OnboardingStatus.CONSENT_CAPTURED: "Please complete identity verification before capturing consent.",
    OnboardingStatus.MFA_CONFIGURED: "Please capture consent before configuring MFA.",
    OnboardingStatus.ACCESS_ASSIGNED: "Please configure MFA before assigning application access.",
    OnboardingStatus.COMPLETED: "Please assign application access before completing onboarding.",
}


def transition_message(target: OnboardingStatus) -> str:
    return TRANSITION_MESSAGES.get(target, "Onboarding steps must be completed in order.")


# --------------------------------------------------------------------------- #
# Shared validators
# --------------------------------------------------------------------------- #
_MOBILE_RE = re.compile(r"^\d{8,15}$")  # digits only, 8-15
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
_DOC_PATTERNS = {
    DocumentType.PAN: re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$"),
    DocumentType.AADHAAR: re.compile(r"^[0-9]{12}$"),
    DocumentType.PASSPORT: re.compile(r"^[A-Z0-9]{6,12}$"),
}


class StrictModel(BaseModel):
    """Reject unknown fields and strip surrounding whitespace from strings."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# --------------------------------------------------------------------------- #
# Request schemas
# --------------------------------------------------------------------------- #
class StartOnboardingRequest(StrictModel):
    customer_type: CustomerType = Field(..., examples=["INDIVIDUAL"])
    source_system: SourceSystem = Field(..., examples=["WEB_PORTAL"])


class UserProfileRequest(StrictModel):
    first_name: str = Field(..., min_length=1, max_length=128)
    last_name: str = Field(..., min_length=1, max_length=128)
    email: EmailStr
    mobile_number: str = Field(..., min_length=8, max_length=16)
    country_code: str = Field(..., examples=["IN"])

    @field_validator("first_name", "last_name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        if any(ch in value for ch in "<>{}[]$;`"):
            raise ValueError("contains invalid characters")
        return value

    @field_validator("mobile_number")
    @classmethod
    def _validate_mobile(cls, value: str) -> str:
        if not _MOBILE_RE.match(value):
            raise ValueError("must contain only digits (8 to 15 digits)")
        return value

    @field_validator("country_code")
    @classmethod
    def _validate_country(cls, value: str) -> str:
        upper = value.upper()
        if not _COUNTRY_RE.match(upper):
            raise ValueError("must be a 2-letter ISO country code")
        return upper


class IdentityVerificationRequest(StrictModel):
    document_type: DocumentType
    document_number: str = Field(..., min_length=4, max_length=64)

    @field_validator("document_number")
    @classmethod
    def _normalize_doc(cls, value: str) -> str:
        return value.upper().replace(" ", "")

    @model_validator(mode="after")
    def _validate_against_type(self) -> "IdentityVerificationRequest":
        pattern = _DOC_PATTERNS.get(self.document_type)
        if pattern and not pattern.match(self.document_number):
            raise ValueError(f"document_number is not a valid {self.document_type.value}")
        return self


class ConsentRequest(StrictModel):
    terms_accepted: bool
    privacy_policy_accepted: bool
    marketing_consent: bool = False


class MFARequest(StrictModel):
    method: MFAMethod
    destination: str = Field(..., min_length=3, max_length=320)

    @field_validator("destination")
    @classmethod
    def _require_destination(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("destination is required")
        return value

    @model_validator(mode="after")
    def _validate_destination_for_method(self) -> "MFARequest":
        if self.method == MFAMethod.EMAIL and not _EMAIL_RE.match(self.destination):
            raise ValueError("Email MFA requires a valid email destination")
        if self.method == MFAMethod.SMS and not _MOBILE_RE.match(self.destination):
            raise ValueError("SMS MFA requires a valid mobile number destination (8 to 15 digits)")
        return self


class AccessAssignmentRequest(StrictModel):
    application_code: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Z0-9_]+$")
    roles: List[str] = Field(..., min_length=1, max_length=50)
    scopes: List[str] = Field(..., min_length=1, max_length=100)

    @field_validator("roles", "scopes")
    @classmethod
    def _clean_and_dedupe(cls, values: List[str]) -> List[str]:
        cleaned: List[str] = []
        seen: set[str] = set()
        for item in values:
            item = item.strip()
            if not item:
                continue
            if len(item) > 64 or any(ch in item for ch in "<>{}[]$;`"):
                raise ValueError("invalid role/scope value")
            if item not in seen:  # drop duplicates, preserve order
                seen.add(item)
                cleaned.append(item)
        if not cleaned:
            raise ValueError("at least one non-empty value is required")
        return cleaned


# --------------------------------------------------------------------------- #
# Response schemas
# --------------------------------------------------------------------------- #
class StartResponse(BaseModel):
    onboarding_id: str
    status: OnboardingStatus
    session_token: str
    expires_in: int


class StatusPayload(BaseModel):
    onboarding_id: str
    status: OnboardingStatus
    completed_steps: List[str]
    pending_steps: List[str]


class OnboardingSummary(BaseModel):
    onboarding_id: str
    status: OnboardingStatus
    customer_type: str
    source_system: str
    email_masked: Optional[str] = None
    document_last4: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
