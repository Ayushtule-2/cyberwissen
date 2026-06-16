export type ApiResponse<T> = {
  success: boolean;
  message: string;
  data: T;
  errors: unknown;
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
};

export type StatusPayload = {
  onboarding_id: string;
  status: OnboardingStatus;
  completed_steps: string[];
  pending_steps: string[];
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
