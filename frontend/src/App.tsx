import { FormEvent, useMemo, useState } from "react";
import Stepper from "./components/Stepper";
import StatusPanel from "./components/StatusPanel";
import { onboardingApi } from "./lib/api";
import type {
  AccessForm,
  ConsentForm,
  IdentityForm,
  MfaForm,
  ProfileForm,
  StartResponse,
  StatusPayload,
} from "./types/onboarding";

const steps = [
  {
    key: "STARTED",
    title: "Start Request",
    subtitle: "Create onboarding session",
  },
  {
    key: "PROFILE_SUBMITTED",
    title: "Customer Profile",
    subtitle: "Capture verified user details",
  },
  {
    key: "IDENTITY_VERIFIED",
    title: "Identity Verification",
    subtitle: "Validate identity document",
  },
  {
    key: "CONSENT_CAPTURED",
    title: "Consent Management",
    subtitle: "Record policy acceptance",
  },
  {
    key: "MFA_CONFIGURED",
    title: "MFA Setup",
    subtitle: "Configure secure authentication",
  },
  {
    key: "COMPLETED",
    title: "Access Provisioning",
    subtitle: "Assign application roles",
  },
];

export default function App() {
  const [activeStep, setActiveStep] = useState(0);
  const [onboardingId, setOnboardingId] = useState("");
  const [status, setStatus] = useState<StatusPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiMessage, setApiMessage] = useState("");
  const [apiError, setApiError] = useState("");

  const [profile, setProfile] = useState<ProfileForm>({
    first_name: "Eshant",
    last_name: "Mishra",
    email: "eshant.mishra@example.com",
    mobile_number: "9999999999",
    country_code: "IN",
  });

  const [identity, setIdentity] = useState<IdentityForm>({
    document_type: "PAN",
    document_number: "ABCDE1234F",
  });

  const [consent, setConsent] = useState<ConsentForm>({
    terms_accepted: true,
    privacy_policy_accepted: true,
    marketing_consent: false,
  });

  const [mfa, setMfa] = useState<MfaForm>({
    method: "EMAIL",
    destination: "eshant.mishra@example.com",
  });

  const [access, setAccess] = useState<AccessForm>({
    application_code: "CUSTOMER_PORTAL",
    roles: "CUSTOMER_USER",
    scopes: "profile:read, profile:update",
  });

  const completedSteps = useMemo(() => status?.completed_steps || [], [status]);

  const setSuccess = (message: string) => {
    setApiMessage(message);
    setApiError("");
  };

  const setError = (error: unknown) => {
    setApiMessage("");
    setApiError(error instanceof Error ? error.message : "Something went wrong");
  };

  const handleStart = async () => {
    setLoading(true);
    try {
      const response = await onboardingApi.start();
      const data: StartResponse = response.data;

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
      setError(error);
    } finally {
      setLoading(false);
    }
  };

  const runStep = async (
    event: FormEvent,
    action: () => Promise<{ data: StatusPayload; message: string }>,
    nextStep: number
  ) => {
    event.preventDefault();

    if (!onboardingId) {
      setApiError("Please start onboarding first.");
      return;
    }

    setLoading(true);
    try {
      const response = await action();
      setStatus(response.data);
      setActiveStep(nextStep);
      setSuccess(response.message);
    } catch (error) {
      setError(error);
    } finally {
      setLoading(false);
    }
  };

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

          <button disabled={loading || Boolean(onboardingId)} onClick={handleStart}>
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
                onSubmit={(event) =>
                  runStep(
                    event,
                    () => onboardingApi.submitProfile(onboardingId, profile),
                    2
                  )
                }
              >
                <p className="eyebrow">Step 1</p>
                <h2>Customer Profile</h2>
                <div className="form-grid">
                  <label>
                    First Name
                    <input
                      value={profile.first_name}
                      onChange={(event) =>
                        setProfile({ ...profile, first_name: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Last Name
                    <input
                      value={profile.last_name}
                      onChange={(event) =>
                        setProfile({ ...profile, last_name: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Email
                    <input
                      type="email"
                      value={profile.email}
                      onChange={(event) =>
                        setProfile({ ...profile, email: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Mobile Number
                    <input
                      value={profile.mobile_number}
                      onChange={(event) =>
                        setProfile({ ...profile, mobile_number: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Country Code
                    <input
                      value={profile.country_code}
                      onChange={(event) =>
                        setProfile({ ...profile, country_code: event.target.value })
                      }
                    />
                  </label>
                </div>
                <button disabled={loading}>Submit Profile</button>
              </form>
            )}

            {activeStep === 2 && (
              <form
                onSubmit={(event) =>
                  runStep(
                    event,
                    () => onboardingApi.verifyIdentity(onboardingId, identity),
                    3
                  )
                }
              >
                <p className="eyebrow">Step 2</p>
                <h2>Identity Verification</h2>
                <div className="form-grid">
                  <label>
                    Document Type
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
                  <label>
                    Document Number
                    <input
                      value={identity.document_number}
                      onChange={(event) =>
                        setIdentity({ ...identity, document_number: event.target.value })
                      }
                    />
                  </label>
                </div>
                <button disabled={loading}>Verify Identity</button>
              </form>
            )}

            {activeStep === 3 && (
              <form
                onSubmit={(event) =>
                  runStep(
                    event,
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
                    onChange={(event) =>
                      setConsent({ ...consent, terms_accepted: event.target.checked })
                    }
                  />
                  I accept the terms and conditions.
                </label>

                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={consent.privacy_policy_accepted}
                    onChange={(event) =>
                      setConsent({
                        ...consent,
                        privacy_policy_accepted: event.target.checked,
                      })
                    }
                  />
                  I accept the privacy policy.
                </label>

                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={consent.marketing_consent}
                    onChange={(event) =>
                      setConsent({
                        ...consent,
                        marketing_consent: event.target.checked,
                      })
                    }
                  />
                  I agree to receive optional service updates.
                </label>

                <button disabled={loading}>Capture Consent</button>
              </form>
            )}

            {activeStep === 4 && (
              <form
                onSubmit={(event) =>
                  runStep(event, () => onboardingApi.configureMfa(onboardingId, mfa), 5)
                }
              >
                <p className="eyebrow">Step 4</p>
                <h2>Multi-Factor Authentication</h2>
                <div className="form-grid">
                  <label>
                    MFA Method
                    <select
                      value={mfa.method}
                      onChange={(event) =>
                        setMfa({ ...mfa, method: event.target.value })
                      }
                    >
                      <option value="EMAIL">Email OTP</option>
                      <option value="SMS">SMS OTP</option>
                      <option value="AUTHENTICATOR_APP">Authenticator App</option>
                    </select>
                  </label>
                  <label>
                    Destination
                    <input
                      value={mfa.destination}
                      onChange={(event) =>
                        setMfa({ ...mfa, destination: event.target.value })
                      }
                    />
                  </label>
                </div>
                <button disabled={loading}>Configure MFA</button>
              </form>
            )}

            {activeStep === 5 && (
              <form
                onSubmit={(event) =>
                  runStep(event, () => onboardingApi.assignAccess(onboardingId, access), 5)
                }
              >
                <p className="eyebrow">Step 5</p>
                <h2>Application Access Provisioning</h2>
                <div className="form-grid">
                  <label>
                    Application Code
                    <input
                      value={access.application_code}
                      onChange={(event) =>
                        setAccess({ ...access, application_code: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Roles
                    <input
                      value={access.roles}
                      onChange={(event) =>
                        setAccess({ ...access, roles: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Scopes
                    <input
                      value={access.scopes}
                      onChange={(event) =>
                        setAccess({ ...access, scopes: event.target.value })
                      }
                    />
                  </label>
                </div>
                <button disabled={loading}>Assign Access & Complete</button>
              </form>
            )}
          </section>

          <StatusPanel status={status} apiMessage={apiMessage} apiError={apiError} />
        </div>
      </section>
    </main>
  );
}
