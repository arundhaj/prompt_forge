import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The backend has no CORS, so the dev and preview servers forward /api to it
// and strip the prefix (/api/options -> http://127.0.0.1:8000/options).
const apiProxy = {
  '/api': {
    target: 'http://127.0.0.1:8000',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
  },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: { proxy: apiProxy },
  preview: { proxy: apiProxy },
})
