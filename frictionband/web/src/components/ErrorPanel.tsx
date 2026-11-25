import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorPanelProps {
  readonly title: string;
  readonly message: string;
  readonly hints?: readonly string[];
}

/** A readable, on-page failure. The site never shows a blank page instead. */
export function ErrorPanel({ title, message, hints = [] }: ErrorPanelProps) {
  return (
    <section className="error-panel" role="alert" aria-labelledby="error-title">
      <p className="eyebrow">Something is wrong</p>
      <h1 id="error-title">{title}</h1>
      <pre className="error-message">{message}</pre>
      {hints.length > 0 && (
        <ul>
          {hints.map((hint) => (
            <li key={hint}>{hint}</li>
          ))}
        </ul>
      )}
    </section>
  );
}

interface BoundaryState {
  readonly message: string | null;
}

/** Catches render-time errors anywhere below it and shows them with ErrorPanel. */
export class ErrorBoundary extends Component<{ readonly children: ReactNode }, BoundaryState> {
  override state: BoundaryState = { message: null };

  static getDerivedStateFromError(error: unknown): BoundaryState {
    return { message: error instanceof Error ? error.message : String(error) };
  }

  override componentDidCatch(error: Error, info: ErrorInfo): void {
    // Deliberately console.error (not log): a render failure should be visible in the console as well as on the page.
    console.error("FrictionBand render error", error, info.componentStack);
  }

  override render(): ReactNode {
    if (this.state.message === null) return this.props.children;
    return (
      <ErrorPanel
        title="This page could not be drawn"
        message={this.state.message}
        hints={["Reload the page. If it happens again, the message above says what failed."]}
      />
    );
  }
}
