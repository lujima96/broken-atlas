import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          chapters: ['./src/content/chapters.json'],
          quests: ['./src/content/ashen-reach.json'],
        },
      },
    },
  },
})
