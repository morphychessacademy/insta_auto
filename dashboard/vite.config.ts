import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Relative base ensures assets resolve identically under GitHub Pages subpaths
// (https://<user>.github.io/<repo>/) and local previews.
export default defineConfig({
  plugins: [react()],
  base: './',
})
