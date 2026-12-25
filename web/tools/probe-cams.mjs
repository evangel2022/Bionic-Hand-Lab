/**
 * Camera probe: renders candidate camera poses for composition tuning.
 *   node tools/probe-cams.mjs --mode dexterity --t 2.9
 */
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(path.resolve(__dirname, '..'), 'screenshots', 'probe');
fs.mkdirSync(OUT, { recursive: true });
const args = process.argv.slice(2);
const arg = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 && args[i + 1] ? args[i + 1] : d; };
const MODE = arg('mode', 'dexterity');
const T = arg('t', '2.9');
const BASE = arg('base', 'http://127.0.0.1:8765');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const CANDIDATES = MODE === 'dexterity'
  ? [
      { id: 'A', position: [0.22, -0.26, 0.30], target: [0.01, 0.088, 0.045], fov: 28 },
      { id: 'B', position: [0.30, 0.02, 0.17], target: [0.012, 0.088, 0.04], fov: 26 },
      { id: 'C', position: [0.18, 0.36, 0.22], target: [0.012, 0.09, 0.045], fov: 28 },
      { id: 'D', position: [-0.17, 0.36, 0.2], target: [0.012, 0.09, 0.045], fov: 28 },
      { id: 'E', position: [0.05, -0.3, 0.075], target: [0.012, 0.085, 0.032], fov: 26 },
      { id: 'F', position: [0.26, -0.36, 0.4], target: [-0.02, 0.09, 0.045], fov: 32 },
      { id: 'G', position: [0.34, -0.28, 0.36], target: [0.0, 0.09, 0.045], fov: 32 },
      { id: 'H', position: [0.17, -0.19, 0.17], target: [0.012, 0.088, 0.042], fov: 27 },
      { id: 'I', position: [0.38, -0.14, 0.22], target: [0.005, 0.09, 0.045], fov: 28 },
      { id: 'J', position: [-0.24, -0.44, 0.36], target: [-0.02, 0.09, 0.045], fov: 32 },
    ]
  : [
      { id: 'H1', position: [0.20, -0.24, 0.28], target: [0.012, 0.085, 0.045], fov: 28 },
      { id: 'H2', position: [0.085, 0.185, 0.11], target: [0.012, 0.087, 0.035], fov: 27 },
      { id: 'H3', position: [0.012, 0.20, 0.095], target: [0.012, 0.087, 0.035], fov: 26 },
      { id: 'H4', position: [0.30, 0.02, 0.17], target: [0.012, 0.088, 0.04], fov: 26 },
      { id: 'H5', position: [0.19, 0.20, 0.16], target: [0.012, 0.088, 0.04], fov: 28 },
      { id: 'H6', position: [-0.18, -0.30, 0.30], target: [0.012, 0.085, 0.045], fov: 28 },
    ];

const browser = await chromium.launch({
  executablePath: CHROME, headless: true,
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--disable-dev-shm-usage', '--hide-scrollbars', '--force-device-scale-factor=1'],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('PAGEERROR', e.message));
await page.goto(`${BASE}/?mode=${MODE}&t=${T}&paused=1&camera=overview`, { waitUntil: 'domcontentloaded', timeout: 60000 });
await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 });
await page.waitForTimeout(1600);
for (const c of CANDIDATES) {
  await page.evaluate((pose) => window.__BHL__.setCameraPose(pose, true), c);
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT, `${MODE}-${c.id}.png`) });
  console.log('shot', c.id, c.position.join(','), '→', c.target.join(','));
}
await browser.close();
