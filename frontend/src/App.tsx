import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import Stepper from "./components/Stepper";
import StatusPanel from "./components/StatusPanel";
import SummaryView from "./components/SummaryView";
import TextField from "./components/TextField";
import { ApiError, onboardingApi, setSessionToken } from "./lib/api";
import {
  Errors,
  validateAccess,
  validateConsent,
  validateIdentity,
  validateMfaDestination,
  validateProfile,
} from "./lib/validation";
import type {
  AccessForm,
  ConsentForm,
  IdentityForm,
  MfaForm,
  ProfileForm,
  StartResponse,
  StatusPayload,
  SummaryPayload,
} from "./types/onboarding";

// activeStep indices: 0 start · 1 profile · 2 identity · 3 consent · 4 mfa
//                     5 access · 6 review · 7 completed
const steps = [
  { key: "STARTED", title: "Start Request", subtitle: "Create onboarding session" },
  { key: "PROFILE_SUBMITTED", title: "Customer Profile", subtitle: "Capture verified user details" },
  { key: "IDENTITY_VERIFIED", title: "Identity Verification", subtitle: "Validate identity document" },
  { key: "CONSENT_CAPTURED", title: "Consent Management", subtitle: "Record policy acceptance" },
  { key: "MFA_CONFIGURED", title: "MFA Setup", subtitle: "Configure secure authentication" },
  { key: "ACCESS_ASSIGNED", title: "Access Provisioning", subtitle: "Assign application roles" },
  { key: "REVIEW", title: "Review & Confirm", subtitle: "Verify submitted details" },
  { key: "COMPLETED", title: "Completed", subtitle: "Onboarding finished" },
];

const EMPTY_PROFILE: ProfileForm = {
  first_name: "",
  last_name: "",
  email: "",
  mobile_number: "",
  country_code: "IN",
};
const EMPTY_IDENTITY: IdentityForm = { document_type: "PAN", document_number: "" };
const EMPTY_CONSENT: ConsentForm = {
  terms_accepted: false,
  privacy_policy_accepted: false,
  marketing_consent: false,
};
const EMPTY_MFA: MfaForm = { method: "EMAIL", destination: "" };
const EMPTY_ACCESS: AccessForm = {
  application_code: "CUSTOMER_PORTAL",
  roles: "CUSTOMER_USER",
  scopes: "profile:read, profile:update",
};

const DOC_PLACEHOLDER: Record<string, string> = {
  PAN: "ABCDE1234F",
  AADHAAR: "123412341234",
  PASSPORT: "A1234567",
};
const DOC_HINT: Record<string, string> = {
  PAN: "Format: ABCDE1234F",
  AADHAAR: "12 digits",
  PASSPORT: "6–12 letters/numbers",
};

export default function App() {
  const [activeStep, setActiveStep] = useState(0);
  const [onboardingId, setOnboardingId] = useState("");
  const [status, setStatus] = useState<StatusPayload | null>(null);
  const [summary, setSummary] = useState<SummaryPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiMessage, setApiMessage] = useState("");
  const [apiError, setApiError] = useState("");
  const [showErrors, setShowErrors] = useState(false);
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const [serverErrors, setServerErrors] = useState<Errors>({});

  const [profile, setProfile] = useState<ProfileForm>(EMPTY_PROFILE);
  const [identity, setIdentity] = useState<IdentityForm>(EMPTY_IDENTITY);
  const [consent, setConsent] = useState<ConsentForm>(EMPTY_CONSENT);
  const [mfa, setMfa] = useState<MfaForm>(EMPTY_MFA);
  const [access, setAccess] = useState<AccessForm>(EMPTY_ACCESS);

  const completedSteps = useMemo(() => status?.completed_steps || [], [status]);

  // Live per-step validity drives both the submit button and error display.
  const profileErrors = validateProfile(profile);
  const identityErrors = validateIdentity(identity);
  const consentErrors = validateConsent(consent);
  const mfaErrors = validateMfaDestination(mfa.method, mfa.destination);
  const accessErrors = validateAccess(access);

  const stepErrors: Record<number, Errors> = {
    1: profileErrors,
    2: identityErrors,
    3: consentErrors,
    4: mfaErrors,
    5: accessErrors,
  };
  const activeErrors = stepErrors[activeStep] || {};

  // A field's error shows once it has been touched (blurred) or after a submit.
  const errMsg = (name: string): string =>
    touched[name] || showErrors ? serverErrors[name] || activeErrors[name] || "" : "";

  const markTouched = (name: string) => setTouched((prev) => ({ ...prev, [name]: true }));

  const setSuccess = (message: string) => {
    setApiMessage(message);
    setApiError("");
  };

  const resetFieldState = () => {
    setServerErrors({});
    setShowErrors(false);
    setTouched({});
  };

  const handleApiError = (error: unknown) => {
    setApiMessage("");
    if (error instanceof ApiError) {
      if (error.fieldErrors.length) {
        const mapped: Errors = {};
        for (const fe of error.fieldErrors) {
          if (fe.field) mapped[fe.field] = fe.message;
        }
        setServerErrors(mapped);
        setShowErrors(true);
      }
      setApiError(error.message);
      return;
    }
    setApiError(error instanceof Error ? error.message : "Something went wrong");
  };

  const goToStep = (next: number) => {
    resetFieldState();
    setActiveStep(next);
  };

  const handleStart = async () => {
    setLoading(true);
    resetFieldState();
    try {
      const response = await onboardingApi.start();
      const data: StartResponse = response.data;

      setSessionToken(data.session_token);
      setOnboardingId(data.onboarding_id);
      setStatus({
        onboarding_id: data.onboarding_id,
        status: data.status,
        completed_steps: ["STARTED"],
        pending_steps: [
          "PROFILE_SUBMITTED",
          "IDENTITY_VERIFIED",
          "CONSENT_CAPTURED",
          "MFA_CONFIGURED",
          "ACCESS_ASSIGNED",
          "COMPLETED",
        ],
      });
      setActiveStep(1);
      setSuccess(response.message);
    } catch (error) {
      handleApiError(error);
    } finally {
      setLoading(false);
    }
  };

  const runStep = async (
    event: FormEvent,
    errors: Errors,
    action: () => Promise<{ data: StatusPayload; message: string }>,
    nextStep: number
  ) => {
    event.preventDefault();

    if (!onboardingId) {
      setApiError("Please start onboarding first.");
      return;
    }

    // Reveal every field's error on submit, even untouched/empty ones.
    if (Object.keys(errors).length > 0) {
      setServerErrors({});
      setShowErrors(true);
      setApiMessage("");
      setApiError("Please fix the highlighted fields before continuing.");
      return;
    }

    setLoading(true);
    try {
      const response = await action();
      setStatus(response.data);
      setSuccess(response.message);
      goToStep(nextStep);
    } catch (error) {
      handleApiError(error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSummary = useCallback(async () => {
    try {
      const response = await onboardingApi.getSummary(onboardingId);
      setSummary(response.data);
    } catch (error) {
      handleApiError(error);
    }
  }, [onboardingId]);

  // Load the summary when entering the Review or Completed screens.
  useEffect(() => {
    if ((activeStep === 6 || activeStep === 7) && onboardingId) {
      fetchSummary();
    }
  }, [activeStep, onboardingId, fetchSummary]);

  const handleComplete = async () => {
    setLoading(true);
    try {
      const response = await onboardingApi.complete(onboardingId);
      setStatus(response.data);
      setSuccess(response.message);
      await fetchSummary();
      goToStep(7);
    } catch (error) {
      handleApiError(error);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setSessionToken(null);
    setOnboardingId("");
    setStatus(null);
    setSummary(null);
    setProfile(EMPTY_PROFILE);
    setIdentity(EMPTY_IDENTITY);
    setConsent(EMPTY_CONSENT);
    setMfa(EMPTY_MFA);
    setAccess(EMPTY_ACCESS);
    setApiMessage("");
    setApiError("");
    resetFieldState();
    setActiveStep(0);
  };

  if (activeStep === 7) {
    return (
      <main className="app-shell">
        <Stepper steps={steps} activeStep={activeStep} completedSteps={completedSteps} />
        <section className="content-area">
          <div className="completion-card">
            <div className="completion-badge">✓</div>
            <p className="eyebrow">CIAM Onboarding</p>
            <h1>Onboarding Successful</h1>
            <p className="completion-sub">
              The customer has been fully onboarded and provisioned for application access.
            </p>

            <div className="completion-meta">
              <div>
                <span>Onboarding ID</span>
                <strong>{onboardingId}</strong>
              </div>
              <div>
                <span>Final Status</span>
                <strong>{status?.status || "COMPLETED"}</strong>
              </div>
              <div>
                <span>Completed At</span>
                <strong>
                  {summary?.completed_at
                    ? new Date(summary.completed_at).toLocaleString()
                    : "—"}
                </strong>
              </div>
            </div>

            {summary && <SummaryView summary={summary} />}

            <button className="btn-primary" onClick={handleReset}>
              Start New Onboarding
            </button>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <Stepper steps={steps} activeStep={activeStep} completedSteps={completedSteps} />

      <section className="content-area">
        <div className="hero-card">
          <div>
            <p className="eyebrow">Customer Identity and Access Management</p>
            <h1>CIAM Onboarding Flow</h1>
            <p>
              A professional React interface integrated with FastAPI endpoints for
              profile capture, identity validation, consent, MFA, and access provisioning.
            </p>
          </div>

          <button
            className="btn-primary"
            disabled={loading || Boolean(onboardingId)}
            onClick={handleStart}
          >
            {onboardingId ? "Onboarding Started" : "Start Onboarding"}
          </button>
        </div>

        <div className="main-grid">
          <section className="form-card">
            {activeStep === 0 && (
              <div className="empty-state">
                <h2>Start the onboarding request</h2>
                <p>
                  Click Start Onboarding to create a workflow session and enable
                  the CIAM onboarding steps.
                </p>
              </div>
            )}

            {activeStep === 1 && (
              <form
                noValidate
                onSubmit={(event) =>
                  runStep(
                    event,
                    profileErrors,
                    () => onboardingApi.submitProfile(onboardingId, profile),
                    2
                  )
                }
              >
                <p className="eyebrow">Step 1</p>
                <h2>Customer Profile</h2>
                <div className="form-grid">
                  <TextField
                    label="First Name"
                    required
                    placeholder="e.g. Asha"
                    autoComplete="given-name"
                    value={profile.first_name}
                    onChange={(v) => setProfile({ ...profile, first_name: v })}
                    onBlur={() => markTouched("first_name")}
                    error={errMsg("first_name")}
                  />
                  <TextField
                    label="Last Name"
                    required
                    placeholder="e.g. Rao"
                    autoComplete="family-name"
                    value={profile.last_name}
                    onChange={(v) => setProfile({ ...profile, last_name: v })}
                    onBlur={() => markTouched("last_name")}
                    error={errMsg("last_name")}
                  />
                  <TextField
                    label="Email"
                    required
                    type="email"
                    inputMode="email"
                    placeholder="name@example.com"
                    autoComplete="email"
                    value={profile.email}
                    onChange={(v) => setProfile({ ...profile, email: v })}
                    onBlur={() => markTouched("email")}
                    error={errMsg("email")}
                  />
                  <TextField
                    label="Mobile Number"
                    required
                    inputMode="numeric"
                    placeholder="919999999999"
                    autoComplete="tel"
                    hint="Digits only, 8–15"
                    value={profile.mobile_number}
                    onChange={(v) => setProfile({ ...profile, mobile_number: v })}
                    onBlur={() => markTouched("mobile_number")}
                    error={errMsg("mobile_number")}
                  />
                  <TextField
                    label="Country Code"
                    required
                    maxLength={2}
                    placeholder="IN"
                    value={profile.country_code}
                    onChange={(v) =>
                      setProfile({ ...profile, country_code: v.toUpperCase() })
                    }
                    onBlur={() => markTouched("country_code")}
                    error={errMsg("country_code")}
                  />
                </div>
                <button className="btn-primary" disabled={loading}>
                  Submit Profile
                </button>
              </form>
            )}

            {activeStep === 2 && (
              <form
                noValidate
                onSubmit={(event) =>
                  runStep(
                    event,
                    identityErrors,
                    () => onboardingApi.verifyIdentity(onboardingId, identity),
                    3
                  )
                }
              >
                <p className="eyebrow">Step 2</p>
                <h2>Identity Verification</h2>
                <div className="form-grid">
                  <label className="field">
                    <span className="field-label">Document Type</span>
                    <select
                      value={identity.document_type}
                      onChange={(event) =>
                        setIdentity({ ...identity, document_type: event.target.value })
                      }
                    >
                      <option value="PAN">PAN</option>
                      <option value="AADHAAR">Aadhaar</option>
                      <option value="PASSPORT">Passport</option>
                    </select>
                  </label>
                  <TextField
                    label="Document Number"
                    required
                    placeholder={DOC_PLACEHOLDER[identity.document_type]}
                    hint={DOC_HINT[identity.document_type]}
                    value={identity.document_number}
                    onChange={(v) =>
                      setIdentity({ ...identity, document_number: v.toUpperCase() })
                    }
                    onBlur={() => markTouched("document_number")}
                    error={errMsg("document_number")}
                  />
                </div>
                <button className="btn-primary" disabled={loading}>
                  Verify Identity
                </button>
              </form>
            )}

            {activeStep === 3 && (
              <form
                noValidate
                onSubmit={(event) =>
                  runStep(
                    event,
                    consentErrors,
                    () => onboardingApi.captureConsent(onboardingId, consent),
                    4
                  )
                }
              >
                <p className="eyebrow">Step 3</p>
                <h2>Consent Management</h2>

                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={consent.terms_accepted}
                    onChange={(event) => {
                      markTouched("terms");
                      setConsent({ ...consent, terms_accepted: event.target.checked });
                    }}
                  />
                  I accept the terms and conditions.
                </label>

                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={consent.privacy_policy_accepted}
                    onChange={(event) => {
                      markTouched("privacy");
                      setConsent({
                        ...consent,
                        privacy_policy_accepted: event.target.checked,
                      });
                    }}
                  />
                  I accept the privacy policy.
                </label>

                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={consent.marketing_consent}
                    onChange={(event) =>
                      setConsent({ ...consent, marketing_consent: event.target.checked })
                    }
                  />
                  I agree to receive optional service updates.
                </label>

                {(errMsg("terms") || errMsg("privacy")) && (
                  <span className="field-error" role="alert">
                    {errMsg("terms") || errMsg("privacy")}
                  </span>
                )}

                <button className="btn-primary" disabled={loading}>
                  Capture Consent
                </button>
              </form>
            )}

            {activeStep === 4 && (
              <form
                noValidate
                onSubmit={(event) =>
                  runStep(event, mfaErrors, () => onboardingApi.configureMfa(onboardingId, mfa), 5)
                }
              >
                <p className="eyebrow">Step 4</p>
                <h2>Multi-Factor Authentication</h2>
                <div className="form-grid">
                  <label className="field">
                    <span className="field-label">MFA Method</span>
                    <select
                      value={mfa.method}
                      onChange={(event) => setMfa({ ...mfa, method: event.target.value })}
                    >
                      <option value="EMAIL">Email OTP</option>
                      <option value="SMS">SMS OTP</option>
                      <option value="AUTHENTICATOR_APP">Authenticator App</option>
                    </select>
                  </label>
                  <TextField
                    label="Destination"
                    required
                    placeholder={
                      mfa.method === "SMS" ? "919999999999" : "name@example.com"
                    }
                    value={mfa.destination}
                    onChange={(v) => setMfa({ ...mfa, destination: v })}
                    onBlur={() => markTouched("destination")}
                    error={errMsg("destination")}
                  />
                </div>
                <button className="btn-primary" disabled={loading}>
                  Configure MFA
                </button>
              </form>
            )}

            {activeStep === 5 && (
              <form
                noValidate
                onSubmit={(event) =>
                  runStep(
                    event,
                    accessErrors,
                    () => onboardingApi.assignAccess(onboardingId, access),
                    6
                  )
                }
              >
                <p className="eyebrow">Step 5</p>
                <h2>Application Access Provisioning</h2>
                <div className="form-grid">
                  <TextField
                    label="Application Code"
                    required
                    placeholder="CUSTOMER_PORTAL"
                    value={access.application_code}
                    onChange={(v) =>
                      setAccess({ ...access, application_code: v.toUpperCase() })
                    }
                    onBlur={() => markTouched("application_code")}
                    error={errMsg("application_code")}
                  />
                  <TextField
                    label="Roles"
                    required
                    placeholder="CUSTOMER_USER, ADMIN"
                    hint="Comma-separated"
                    value={access.roles}
                    onChange={(v) => setAccess({ ...access, roles: v })}
                    onBlur={() => markTouched("roles")}
                    error={errMsg("roles")}
                  />
                  <TextField
                    label="Scopes"
                    required
                    placeholder="profile:read, profile:update"
                    hint="Comma-separated"
                    value={access.scopes}
                    onChange={(v) => setAccess({ ...access, scopes: v })}
                    onBlur={() => markTouched("scopes")}
                    error={errMsg("scopes")}
                  />
                </div>
                <button className="btn-primary" disabled={loading}>
                  Assign Access
                </button>
              </form>
            )}

            {activeStep === 6 && (
              <div className="review-card">
                <p className="eyebrow">Step 6</p>
                <h2>Review &amp; Confirm</h2>
                <p className="review-intro">
                  Please review all submitted details before completing onboarding.
                </p>

                {summary ? (
                  <SummaryView summary={summary} />
                ) : (
                  <p className="summary-empty">Loading summary…</p>
                )}

                <button
                  className="btn-primary"
                  disabled={loading || !summary}
                  onClick={handleComplete}
                >
                  Complete Onboarding
                </button>
              </div>
            )}
          </section>

          <StatusPanel status={status} apiMessage={apiMessage} apiError={apiError} />
        </div>
      </section>
    </main>
  );
}
