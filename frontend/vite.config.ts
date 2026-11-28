import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],

  // ── Production build optimizations ──────────────────────────────────────
  build: {
    // Warn if any single chunk exceeds 1 MB
    chunkSizeWarningLimit: 1000,
  },

  // ── Dev server proxy (avoids CORS issues during local dev) ───────────────
  server: {
    proxy: {
      '/api': {
        target: process.env.VITE_API_URL || 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
