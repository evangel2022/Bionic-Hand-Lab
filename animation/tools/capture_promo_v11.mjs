/** v1.1.0 promo film capture: 1920×1080, 30 fps, cinema mode, deterministic seek. */
import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
const OUT = 'reports/v1_1_0/video_frames';
fs.mkdirSync(OUT, { recursive: true });
const FPS = 30, DURATION = 72.0, N = Math.round(FPS * DURATION);
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--force-device-scale-factor=1'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errs = [];
page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
page.on('pageerror', e => errs.push(e.message));
await page.goto('http://127.0.0.1:8765/animation/?promo=1&paused=1&t=0&lang=en', { waitUntil: 'load' });
await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
await page.waitForTimeout(900);
const client = await page.context().newCDPSession(page);
const t0 = Date.now();
for (let i = 0; i < N; i++) {
  const t = i / FPS;
  await page.evaluate((tt) => window.__ANIM__.seek(tt), t);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(r)));
  const shot = await client.send('Page.captureScreenshot', { format: 'jpeg', quality: 94, fromSurface: true });
  fs.writeFileSync(path.join(OUT, `body_${String(i).padStart(5, '0')}.jpg`), Buffer.from(shot.data, 'base64'));
  if (i % 180 === 0) console.log(`frame ${i}/${N} t=${t.toFixed(2)}s elapsed ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
const meta = { version: '1.1.0', mode: 'promo/cinema', fps: FPS, duration: DURATION, frames: N, width: 1920, height: 1080, elapsed_s: Math.round((Date.now() - t0) / 1000), errors: errs };
fs.writeFileSync('reports/v1_1_0/video/body_capture.json', JSON.stringify(meta, null, 1));
console.log('done', N, 'frames in', Math.round((Date.now() - t0) / 1000), 's; errors', errs.length);
await browser.close();
