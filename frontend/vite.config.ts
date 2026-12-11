import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In dev, /api goes to the FastAPI backend (BE-07) so cookies stay same-origin.
const backend = process.env.VITE_BACKEND_URL ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: backend, changeOrigin: true, ws: true } },
  },
})
