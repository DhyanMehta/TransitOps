import { Component, ErrorInfo, ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
    errorInfo: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error, errorInfo: null };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("Uncaught error:", error, errorInfo);
    this.setState({ errorInfo });
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-zinc-950 p-6 text-zinc-200">
          <div className="w-full max-w-3xl rounded-lg border border-red-900 bg-zinc-900 p-8 shadow-2xl">
            <h1 className="mb-4 text-2xl font-bold text-red-500">Something went wrong.</h1>
            <div className="mb-4 rounded bg-zinc-950 p-4 font-mono text-sm text-red-400 overflow-auto">
              {this.state.error && this.state.error.toString()}
            </div>
            {this.state.errorInfo && (
              <details className="whitespace-pre-wrap font-mono text-xs text-zinc-400">
                <summary className="mb-2 cursor-pointer font-semibold text-zinc-300">Component Stack Trace</summary>
                {this.state.errorInfo.componentStack}
              </details>
            )}
            <button
              className="mt-6 rounded bg-zinc-800 px-4 py-2 font-semibold text-zinc-200 hover:bg-zinc-700"
              onClick={() => window.location.reload()}
            >
              Reload Page
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
