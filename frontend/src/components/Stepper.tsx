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
          const isCompleted = completedSteps.includes(step.key);

          return (
            <div
              className={`step-item ${isActive ? "active" : ""} ${
                isCompleted ? "completed" : ""
              }`}
              key={step.key}
            >
              <div className="step-index">{isCompleted ? "✓" : index + 1}</div>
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
