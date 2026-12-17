import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Forward API calls to the FastAPI backend (uv run uvicorn api.main:app --reload)
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
