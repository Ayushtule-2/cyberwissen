type Step = {
  key: string;
  title: string;
  subtitle: string;
};

type Props = {
  steps: Step[];
  activeStep: number;
  completedSteps: string[];
};

export default function Stepper({ steps, activeStep, completedSteps }: Props) {
  const isDone = (key: string) =>
    completedSteps.includes(key) ||
    (key === "REVIEW" && completedSteps.includes("COMPLETED"));

  return (
    <aside className="stepper-card">
      <div className="brand-block">
        <div className="brand-icon">CW</div>
        <div>
          <h2>CyberWissen</h2>
          <p>CIAM Onboarding</p>
        </div>
      </div>

      <div className="step-list">
        {steps.map((step, index) => {
          const isActive = index === activeStep;
          const completed = isDone(step.key);
          // A step is locked until it is reached; steps are never clickable, so
          // the backend status remains the source of truth for progression.
          const locked = !completed && !isActive && index > activeStep;

          const className = [
            "step-item",
            isActive ? "active" : "",
            completed ? "completed" : "",
            locked ? "locked" : "",
          ]
            .filter(Boolean)
            .join(" ");

          return (
            <div className={className} key={step.key} aria-disabled={locked}>
              <div className="step-index">
                {completed ? "✓" : locked ? "🔒" : index + 1}
              </div>
              <div>
                <h3>{step.title}</h3>
                <p>{step.subtitle}</p>
              </div>
            </div>
          );
        })}
      </div>
    </aside>
  );
}
