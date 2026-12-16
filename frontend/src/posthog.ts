import posthog from 'posthog-js'

const token = import.meta.env.VITE_PUBLIC_POSTHOG_PROJECT_TOKEN as string | undefined
const host = import.meta.env.VITE_PUBLIC_POSTHOG_HOST as string | undefined

// A missing configuration must never break the app: init only when the token is set.
if (token) {
  posthog.init(token, {
    api_host: host || undefined,
    defaults: '2026-08-30',
    // Autocapture uncaught errors and unhandled promise rejections as $exception events.
    capture_exceptions: true,
    // Privacy lockdown: every screen of this app shows someone's finances.
    // Only the explicit posthog.capture(...) calls send data, never page content.
    autocapture: false, // would send the text of tapped elements (amounts, merchants)
    disable_session_recording: true, // would record the screen, balances included
    capture_heatmaps: false,
    capture_dead_clicks: false,
    rageclick: false,
    disable_surveys: true,
    persistence: 'memory', // no cookies or localStorage; each visit is anonymous
    person_profiles: 'never',
    // Service identity for logs sent via posthog.logger (console output is not captured).
    logs: {
      serviceName: 'statement-analyzer-frontend',
      environment: import.meta.env.MODE,
    },
  })
} else if (import.meta.env.DEV) {
  // Fail loudly in development, without stopping the app from rendering.
  console.error(
    'VITE_PUBLIC_POSTHOG_PROJECT_TOKEN variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once VITE_PUBLIC_POSTHOG_PROJECT_TOKEN is configured',
  )
}

export default posthog
