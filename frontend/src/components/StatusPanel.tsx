import type { StatusPayload } from "../types/onboarding";

type Props = {
  status: StatusPayload | null;
  apiMessage: string;
  apiError: string;
};

export default function StatusPanel({ status, apiMessage, apiError }: Props) {
  return (
    <section className="status-card">
      <div className="status-header">
        <div>
          <p className="eyebrow">Workflow Status</p>
          <h2>{status?.status || "Not Started"}</h2>
        </div>
        <span className={`status-pill ${status?.status === "COMPLETED" ? "success" : ""}`}>
          {status?.status === "COMPLETED" ? "Completed" : "In Progress"}
        </span>
      </div>

      <div className="status-grid">
        <div>
          <span>Onboarding ID</span>
          <strong>{status?.onboarding_id || "Generated after start"}</strong>
        </div>
        <div>
          <span>Completed Steps</span>
          <strong>{status?.completed_steps.length || 0}</strong>
        </div>
        <div>
          <span>Pending Steps</span>
          <strong>{status?.pending_steps.length || 0}</strong>
        </div>
      </div>

      {apiMessage && <div className="alert success-alert">{apiMessage}</div>}
      {apiError && <div className="alert error-alert">{apiError}</div>}

      {status && (
        <div className="mini-list">
          <h3>Completed</h3>
          <div className="tag-row">
            {status.completed_steps.map((step) => (
              <span className="tag completed-tag" key={step}>
                {step}
              </span>
            ))}
          </div>

          <h3>Pending</h3>
          <div className="tag-row">
            {status.pending_steps.length === 0 ? (
              <span className="tag completed-tag">No pending steps</span>
            ) : (
              status.pending_steps.map((step) => (
                <span className="tag" key={step}>
                  {step}
                </span>
              ))
            )}
          </div>
        </div>
      )}
    </section>
  );
}
