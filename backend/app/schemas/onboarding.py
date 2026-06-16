from enum import Enum
from typing import List
from pydantic import BaseModel, EmailStr, Field


class OnboardingStatus(str, Enum):
    STARTED = "STARTED"
    PROFILE_SUBMITTED = "PROFILE_SUBMITTED"
    IDENTITY_VERIFIED = "IDENTITY_VERIFIED"
    CONSENT_CAPTURED = "CONSENT_CAPTURED"
    MFA_CONFIGURED = "MFA_CONFIGURED"
    ACCESS_ASSIGNED = "ACCESS_ASSIGNED"
    COMPLETED = "COMPLETED"


class StartOnboardingRequest(BaseModel):
    customer_type: str = Field(..., examples=["INDIVIDUAL", "ENTERPRISE"])
    source_system: str = Field(..., examples=["WEB_PORTAL"])


class UserProfileRequest(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: EmailStr
    mobile_number: str = Field(..., min_length=8)
    country_code: str = Field(..., examples=["IN"])


class IdentityVerificationRequest(BaseModel):
    document_type: str = Field(..., examples=["PASSPORT", "AADHAAR", "PAN"])
    document_number: str = Field(..., min_length=4)


class ConsentRequest(BaseModel):
    terms_accepted: bool
    privacy_policy_accepted: bool
    marketing_consent: bool = False


class MFARequest(BaseModel):
    method: str = Field(..., examples=["SMS", "EMAIL", "AUTHENTICATOR_APP"])
    destination: str = Field(..., examples=["user@example.com"])


class AccessAssignmentRequest(BaseModel):
    application_code: str = Field(..., examples=["CUSTOMER_PORTAL"])
    roles: List[str] = Field(default_factory=list)
    scopes: List[str] = Field(default_factory=list)
