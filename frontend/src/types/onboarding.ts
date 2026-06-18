export type FieldError = {
  field: string;
  message: string;
  type?: string;
};

export type ApiResponse<T> = {
  success: boolean;
  message: string;
  data: T;
  errors: FieldError[] | unknown;
  correlationId: string | null;
};

export type OnboardingStatus =
  | "STARTED"
  | "PROFILE_SUBMITTED"
  | "IDENTITY_VERIFIED"
  | "CONSENT_CAPTURED"
  | "MFA_CONFIGURED"
  | "ACCESS_ASSIGNED"
  | "COMPLETED";

export type StartResponse = {
  onboarding_id: string;
  status: OnboardingStatus;
  session_token: string;
  expires_in: number;
};

export type StatusPayload = {
  onboarding_id: string;
  status: OnboardingStatus;
  completed_steps: string[];
  pending_steps: string[];
};

export type SummaryPayload = {
  onboarding_id: string;
  status: OnboardingStatus;
  customer_type: string;
  source_system: string;
  completed_steps: string[];
  pending_steps: string[];
  created_at: string | null;
  updated_at: string | null;
  completed_at: string | null;
  profile: {
    first_name: string;
    last_name: string;
    email: string;
    mobile_number: string;
    country_code: string;
  } | null;
  identity: {
    document_type: string;
    document_last4: string;
    verification_status: string;
  } | null;
  consent: {
    terms_accepted: boolean;
    privacy_policy_accepted: boolean;
    marketing_consent: boolean;
  } | null;
  mfa: { method: string; destination: string } | null;
  access: {
    application_code: string;
    roles: string[];
    scopes: string[];
  } | null;
};

export type ProfileForm = {
  first_name: string;
  last_name: string;
  email: string;
  mobile_number: string;
  country_code: string;
};

export type IdentityForm = {
  document_type: string;
  document_number: string;
};

export type ConsentForm = {
  terms_accepted: boolean;
  privacy_policy_accepted: boolean;
  marketing_consent: boolean;
};

export type MfaForm = {
  method: string;
  destination: string;
};

export type AccessForm = {
  application_code: string;
  roles: string;
  scopes: string;
};
