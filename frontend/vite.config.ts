import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Pre-bundle the chart library at startup. Otherwise the dev server discovers it
  // on the first visit to Insights, re-bundles, and that first load fails.
  optimizeDeps: { include: ['recharts'] },
})
