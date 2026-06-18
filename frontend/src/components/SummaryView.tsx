import type { ReactNode } from "react";
import type { SummaryPayload } from "../types/onboarding";

type Props = { summary: SummaryPayload };

function Row({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="summary-row">
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>
    </div>
  );
}

export default function SummaryView({ summary }: Props) {
  const { profile, identity, consent, mfa, access } = summary;

  return (
    <div className="summary-view">
      <div className="summary-section">
        <h3>Customer Profile</h3>
        {profile ? (
          <>
            <Row label="Name" value={`${profile.first_name} ${profile.last_name}`} />
            <Row label="Email" value={profile.email} />
            <Row label="Mobile" value={profile.mobile_number} />
            <Row label="Country" value={profile.country_code} />
          </>
        ) : (
          <p className="summary-empty">Not provided</p>
        )}
      </div>

      <div className="summary-section">
        <h3>Identity Verification</h3>
        {identity ? (
          <>
            <Row label="Document Type" value={identity.document_type} />
            <Row label="Document (last 4)" value={`••••${identity.document_last4}`} />
            <Row label="Status" value={identity.verification_status} />
          </>
        ) : (
          <p className="summary-empty">Not provided</p>
        )}
      </div>

      <div className="summary-section">
        <h3>Consent</h3>
        {consent ? (
          <>
            <Row label="Terms" value={consent.terms_accepted ? "Accepted" : "Not accepted"} />
            <Row
              label="Privacy Policy"
              value={consent.privacy_policy_accepted ? "Accepted" : "Not accepted"}
            />
            <Row
              label="Marketing"
              value={consent.marketing_consent ? "Opted in" : "Opted out"}
            />
          </>
        ) : (
          <p className="summary-empty">Not provided</p>
        )}
      </div>

      <div className="summary-section">
        <h3>Multi-Factor Authentication</h3>
        {mfa ? (
          <>
            <Row label="Method" value={mfa.method} />
            <Row label="Destination" value={mfa.destination} />
          </>
        ) : (
          <p className="summary-empty">Not provided</p>
        )}
      </div>

      <div className="summary-section">
        <h3>Application Access</h3>
        {access ? (
          <>
            <Row label="Application" value={access.application_code} />
            <Row label="Roles" value={access.roles.join(", ")} />
            <Row label="Scopes" value={access.scopes.join(", ")} />
          </>
        ) : (
          <p className="summary-empty">Not provided</p>
        )}
      </div>
    </div>
  );
}
