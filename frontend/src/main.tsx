import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import posthog from './posthog.ts'
import App from './App.tsx'

// React 19 reports render errors through these root callbacks instead of window.onerror,
// so forward them to PostHog from this one place.
createRoot(document.getElementById('root')!, {
  onUncaughtError: (error, errorInfo) => {
    posthog.captureException(error, { componentStack: errorInfo.componentStack })
    console.error(error)
  },
}).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
