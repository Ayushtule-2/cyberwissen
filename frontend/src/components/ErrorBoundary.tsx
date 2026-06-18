import { Component, ErrorInfo, ReactNode } from "react";

type Props = { children: ReactNode };
type State = { hasError: boolean };

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // In production this would forward to an error-tracking service.
    console.error("Unhandled UI error:", error, info.componentStack);
  }

  handleReload = () => {
    this.setState({ hasError: false });
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <main className="app-shell">
          <section className="content-area">
            <div className="hero-card">
              <div>
                <p className="eyebrow">Something went wrong</p>
                <h1>Unexpected error</h1>
                <p>
                  The interface hit an unexpected problem. Your data is safe — please
                  reload to continue.
                </p>
                <button onClick={this.handleReload}>Reload</button>
              </div>
            </div>
          </section>
        </main>
      );
    }
    return this.props.children;
  }
}
