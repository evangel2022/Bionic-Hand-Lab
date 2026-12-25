import { defineConfig } from 'vite';

/**
 * Bionic Hand Lab — Vite config.
 *
 * IMPORTANT: the FastAPI backend mounts the repository `assets/` directory at
 * `/assets` and serves `web/dist` at `/`. Vite's default `assetsDir: 'assets'`
 * would emit `/assets/index-*.js` and collide with that mount, so bundle output
 * goes to `/app/...` instead. Runtime data/asset URLs stay `/assets/...`.
 */
const BACKEND = process.env.BHL_API_URL || 'http://127.0.0.1:8765';

export default defineConfig({
  root: '.',
  base: '/',
  publicDir: 'public',
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': { target: BACKEND, changeOrigin: true },
      '/assets': { target: BACKEND, changeOrigin: true },
      '/docs': { target: BACKEND, changeOrigin: true },
    },
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    strictPort: true,
  },
  build: {
    outDir: 'dist',
    assetsDir: 'app',
    emptyOutDir: true,
    target: 'es2020',
    sourcemap: false,
    cssCodeSplit: false,
    chunkSizeWarningLimit: 1400,
    rollupOptions: {
      output: {
        manualChunks: {
          three: ['three'],
        },
      },
    },
  },
});
