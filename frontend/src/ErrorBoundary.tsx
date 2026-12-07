import { Component, type ReactNode } from 'react'

// React's version of try/catch for rendering. Without it, an error thrown while
// drawing any screen unmounts the whole app and the user sees a blank white page.
// (Error boundaries still have to be class components in React 19.)
type Props = { children: ReactNode; onReset?: () => void }
type State = { failed: boolean }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { failed: false }

  static getDerivedStateFromError(): State {
    return { failed: true }
  }

  componentDidCatch(error: unknown) {
    // Log the error type only. Never log props: they contain statement data.
    console.error('Screen failed to render:', error instanceof Error ? error.name : typeof error)
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="card empty-card" role="alert">
        <h2>Something went wrong on this screen</h2>
        <p>Your analyzed statement is still here. Try again, or open another tab.</p>
        <button
          className="primary-button"
          onClick={() => {
            this.setState({ failed: false })
            this.props.onReset?.()
          }}
        >
          Try again
        </button>
      </div>
    )
  }
}
