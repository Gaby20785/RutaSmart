import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // ws: true permite que el WebSocket de seguimiento pase por el proxy de desarrollo.
    proxy: { '/api': { target: process.env.VITE_API_PROXY || 'http://localhost:8000', ws: true } },
  },
  test: { environment: 'node' },
})
