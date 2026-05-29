import React from 'react';

type Props = {
  children: React.ReactNode;
  fallback?: React.ReactNode;
};

type State = {
  hasError: boolean;
  message: string;
};

export class ErrorBoundary extends React.Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error?.message || 'Unknown render error' };
  }

  componentDidCatch(error: Error) {
    // Keep console details for debugging without crashing full UI.
    // eslint-disable-next-line no-console
    console.error('Render error captured by ErrorBoundary:', error);
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback ?? (
          <div className="m-4 rounded-xl border border-rose-400/30 bg-rose-500/10 p-4 text-rose-200">
            <p className="text-sm font-semibold">UI render error recovered</p>
            <p className="mt-1 text-xs">{this.state.message}</p>
            <button
              onClick={() => window.location.reload()}
              className="mt-3 rounded-md border border-rose-300/40 bg-rose-500/20 px-3 py-1.5 text-xs"
            >
              Reload Workspace
            </button>
          </div>
        )
      );
    }
    return this.props.children;
  }
}
