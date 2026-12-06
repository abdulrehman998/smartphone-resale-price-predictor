import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ command }) => ({
  plugins: [react()],
  // GitHub Pages serves the site from /<repo-name>/; local dev stays at /.
  base: command === 'build' ? '/smartphone-resale-price-predictor/' : '/',
}))
