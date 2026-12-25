import path from 'path';
import { fileURLToPath } from 'url';

const rootDir = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(rootDir, '..');
const webModules = path.resolve(repoRoot, 'web', 'node_modules');

/**
 * P3-ANIMATION is an independent product built from the repository assets.
 * It is served at /animation by the existing FastAPI app; assets stay at /assets.
 */
export default {
  root: rootDir,
  base: '/animation/',
  publicDir: 'public',
  resolve: {
    alias: [
      { find: /^three\/addons\/(.*)$/, replacement: path.join(webModules, 'three/examples/jsm/$1') },
      { find: /^three$/, replacement: path.join(webModules, 'three/build/three.module.js') },
    ],
  },
  server: {
    host: '127.0.0.1',
    port: 5177,
    strictPort: true,
    fs: { allow: [rootDir, repoRoot] },
    proxy: {
      '/assets': { target: 'http://127.0.0.1:8765', changeOrigin: true },
      '/docs': { target: 'http://127.0.0.1:8765', changeOrigin: true },
    },
  },
  preview: { host: '127.0.0.1', port: 4177, strictPort: true },
  build: {
    outDir: 'dist',
    assetsDir: 'app',
    emptyOutDir: true,
    target: 'es2020',
    sourcemap: false,
    cssCodeSplit: false,
    chunkSizeWarningLimit: 1600,
    rollupOptions: {
      output: {
        manualChunks: { three: ['three'] },
      },
    },
  },
};
