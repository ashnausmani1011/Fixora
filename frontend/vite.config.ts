import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    allowedHosts: ['tumor-hearing-endif-season.trycloudflare.com'],
    host: '0.0.0.0',
    port: 5173,
    strictPort: false,
    proxy: {
      '/socket.io': {
        target: process.env.FIXORA_API_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
        ws: true,
      },
      '/api': {
        target: process.env.FIXORA_API_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/leaflet')) return 'map-vendor'
        },
      },
    },
  },
})

