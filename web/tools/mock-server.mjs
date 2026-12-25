/**
 * Local preview server for web/dist — 100% offline, no backend required.
 *
 *   npm run mock          → http://127.0.0.1:8788
 *
 * Serves:
 *   /              web/dist (built app; bundle lives under /app/...)
 *   /assets/*      repository ../assets (GLBs, HDRI, Poly Haven GLTF, gallery)
 *   /docs/*        repository ../docs
 *   /api/meta      bundled MOCK_META (with x-bhl-mock: 1 so the UI shows PREVIEW API)
 *   /api/trajectory?mode=meshing|dexterity   bundled sample trajectories
 *
 * The production backend serves the same dist at http://127.0.0.1:8765 with the
 * real recorded data. This server exists only for design review / offline QA.
 */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildMockTrajectories, MOCK_META } from '../src/mock.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(__dirname, '..');
const ROOT = path.resolve(WEB, '..');
const DIST = path.join(WEB, 'dist');
const PORT = Number(process.env.PORT || 8788);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.hdr': 'application/octet-stream',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.ico': 'image/x-icon',
  '.wasm': 'application/wasm',
};

function sendFile(res, file, extraHeaders = {}) {
  fs.stat(file, (err, st) => {
    if (err || !st.isFile()) {
      res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
      res.end('Not found: ' + path.basename(file));
      return;
    }
    const ext = path.extname(file).toLowerCase();
    res.writeHead(200, {
      'content-type': MIME[ext] || 'application/octet-stream',
      'content-length': st.size,
      'cache-control': ext === '.html' ? 'no-store' : 'public, max-age=300',
      ...extraHeaders,
    });
    fs.createReadStream(file).pipe(res);
  });
}

function safeJoin(base, rel) {
  const p = path.normalize(path.join(base, rel));
  if (!p.startsWith(base)) return null;
  return p;
}

const mockTraj = buildMockTrajectories();

const server = http.createServer((req, res) => {
  let url;
  try {
    url = new URL(req.url, `http://127.0.0.1:${PORT}`);
  } catch {
    res.writeHead(400).end('bad request');
    return;
  }
  const p = decodeURIComponent(url.pathname);

  if (p === '/api/health') {
    res.writeHead(200, { 'content-type': 'application/json', 'x-bhl-mock': '1' });
    res.end(JSON.stringify({ ok: true, mode: 'preview-mock', mujoco: '3.8.1' }));
    return;
  }
  if (p === '/api/meta') {
    res.writeHead(200, { 'content-type': 'application/json; charset=utf-8', 'x-bhl-mock': '1', 'cache-control': 'no-store' });
    res.end(JSON.stringify(MOCK_META));
    return;
  }
  if (p === '/api/trajectory') {
    const m = url.searchParams.get('mode');
    const mode = m === 'dexterity' ? 'dexterity' : m === 'p15' ? 'p15' : m === 'p2' ? 'p2' : 'meshing';
    res.writeHead(200, { 'content-type': 'application/json; charset=utf-8', 'x-bhl-mock': '1', 'cache-control': 'no-store' });
    res.end(JSON.stringify(mockTraj[mode]));
    return;
  }
  if (p.startsWith('/api/')) {
    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ detail: 'not found in offline preview server' }));
    return;
  }

  if (p.startsWith('/assets/')) {
    const f = safeJoin(path.join(ROOT, 'assets'), p.slice('/assets/'.length));
    if (!f) return res.writeHead(403).end('forbidden');
    sendFile(res, f);
    return;
  }
  if (p.startsWith('/docs/')) {
    const f = safeJoin(path.join(ROOT, 'docs'), p.slice('/docs/'.length));
    if (!f) return res.writeHead(403).end('forbidden');
    sendFile(res, f);
    return;
  }

  // static dist (SPA fallback to index.html for extension-less paths)
  const rel = p === '/' ? 'index.html' : p.replace(/^\/+/, '');
  const f = safeJoin(DIST, rel);
  if (!f) return res.writeHead(403).end('forbidden');
  if (fs.existsSync(f) && fs.statSync(f).isFile()) {
    sendFile(res, f);
  } else if (!path.extname(p)) {
    sendFile(res, path.join(DIST, 'index.html'));
  } else {
    res.writeHead(404, { 'content-type': 'text/plain' });
    res.end('Not found');
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`[mock] offline preview server → http://127.0.0.1:${PORT}  (dist: ${DIST})`);
});
