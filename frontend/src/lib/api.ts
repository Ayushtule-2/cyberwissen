import type {
  AccessForm,
  ApiResponse,
  ConsentForm,
  IdentityForm,
  MfaForm,
  ProfileForm,
  StartResponse,
  StatusPayload,
} from "../types/onboarding";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "x-correlation-id": crypto.randomUUID(),
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    throw new Error(errorBody?.detail || "API request failed");
  }

  return response.json();
}

export const onboardingApi = {
  start: () =>
    apiRequest<StartResponse>("/onboarding/start", {
      method: "POST",
      body: JSON.stringify({
        customer_type: "INDIVIDUAL",
        source_system: "WEB_PORTAL",
      }),
    }),

  submitProfile: (onboardingId: string, payload: ProfileForm) =>
    apiRequest<StatusPayload>(`/onboarding/${onboardingId}/profile`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  verifyIdentity: (onboardingId: string, payload: IdentityForm) =>
    apiRequest<StatusPayload>(`/onboarding/${onboardingId}/identity/verify`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  captureConsent: (onboardingId: string, payload: ConsentForm) =>
    apiRequest<StatusPayload>(`/onboarding/${onboardingId}/consent`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  configureMfa: (onboardingId: string, payload: MfaForm) =>
    apiRequest<StatusPayload>(`/onboarding/${onboardingId}/mfa`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  assignAccess: (onboardingId: string, payload: AccessForm) =>
    apiRequest<StatusPayload>(`/onboarding/${onboardingId}/access`, {
      method: "POST",
      body: JSON.stringify({
        application_code: payload.application_code,
        roles: payload.roles
          .split(",")
          .map((role) => role.trim())
          .filter(Boolean),
        scopes: payload.scopes
          .split(",")
          .map((scope) => scope.trim())
          .filter(Boolean),
      }),
    }),
};
