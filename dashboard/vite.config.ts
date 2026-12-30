import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const proxy = {
  '/api': { target: 'http://127.0.0.1:8000' },
}

export default defineConfig(({ mode }) => ({
  base: mode === 'portfolio' ? './' : '/',
  plugins: [react(), tailwindcss()],
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy: mode === 'portfolio' ? {} : proxy },
  preview: { host: '127.0.0.1', port: 5173, strictPort: true, proxy: mode === 'portfolio' ? {} : proxy },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (/\/node_modules\/(react|react-dom|react-router|react-router-dom|scheduler)\//.test(id)) return 'react'
          if (/\/node_modules\/(recharts|d3-[^/]+|victory-vendor)\//.test(id)) return 'charts'
        },
      },
    },
  },
}))
