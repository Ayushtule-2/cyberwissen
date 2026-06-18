import type {
  AccessForm,
  ApiResponse,
  ConsentForm,
  FieldError,
  IdentityForm,
  MfaForm,
  ProfileForm,
  StartResponse,
  StatusPayload,
  SummaryPayload,
} from "../types/onboarding";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
const REQUEST_TIMEOUT_MS = 15000;

// Session-ownership token issued by POST /start. Kept in memory only (never in
// localStorage) so it is not exposed to XSS-readable persistent storage.
let sessionToken: string | null = null;

export function setSessionToken(token: string | null): void {
  sessionToken = token;
}

export class ApiError extends Error {
  status: number;
  fieldErrors: FieldError[];
  correlationId: string | null;

  constructor(
    message: string,
    status: number,
    fieldErrors: FieldError[] = [],
    correlationId: string | null = null
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
    this.correlationId = correlationId;
  }
}

function parseFieldErrors(errors: unknown): FieldError[] {
  if (Array.isArray(errors)) {
    return errors.filter(
      (e): e is FieldError =>
        typeof e === "object" && e !== null && "message" in e
    );
  }
  return [];
}

async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "x-correlation-id": crypto.randomUUID(),
    ...(options.headers as Record<string, string>),
  };
  if (sessionToken) {
    headers["Authorization"] = `Bearer ${sessionToken}`;
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      signal: controller.signal,
    });
  } catch (err) {
    clearTimeout(timeout);
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError("The request timed out. Please try again.", 0);
    }
    throw new ApiError("Unable to reach the server. Please try again.", 0);
  }
  clearTimeout(timeout);

  // The backend returns a consistent envelope for both success and error.
  const body = (await response.json().catch(() => null)) as
    | ApiResponse<T>
    | null;

  if (!response.ok || !body || body.success === false) {
    const message = body?.message || `Request failed (${response.status})`;
    throw new ApiError(
      message,
      response.status,
      parseFieldErrors(body?.errors),
      body?.correlationId ?? null
    );
  }

  return body;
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
        roles: splitList(payload.roles),
        scopes: splitList(payload.scopes),
      }),
    }),

  complete: (onboardingId: string) =>
    apiRequest<StatusPayload>(`/onboarding/${onboardingId}/complete`, {
      method: "POST",
    }),

  getSummary: (onboardingId: string) =>
    apiRequest<SummaryPayload>(`/onboarding/${onboardingId}/summary`, {
      method: "GET",
    }),
};

export function splitList(value: string): string[] {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}
