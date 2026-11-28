import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          curriculum: ['./src/content/chapters.json', './src/content/ashen-reach.json'],
        },
      },
    },
  },
})
