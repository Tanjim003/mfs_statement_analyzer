import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Pre-bundle the chart library at startup. Otherwise the dev server discovers it
  // on the first visit to Insights, re-bundles, and that first load fails.
  optimizeDeps: { include: ['recharts'] },
  server: {
    // Listen on the Wi-Fi network too, so a phone can open the "Network" URL.
    host: true,
    port: 5173,
    // In development the app calls /api on its own origin and Vite forwards it
    // to the backend. Works from a phone on the same Wi-Fi (localhost there
    // would mean the phone), needs no CORS, and the backend stays on 127.0.0.1.
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
