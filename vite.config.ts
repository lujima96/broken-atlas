import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { localProgressPlugin } from './scripts/local-progress.mjs'

export default defineConfig({
  plugins: [react(), localProgressPlugin({
    directory: process.env.ATLAS_PROGRESS_DIRECTORY ?? fileURLToPath(new URL('./.atlas-local', import.meta.url)),
  })],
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
