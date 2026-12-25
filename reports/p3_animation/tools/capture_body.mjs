/** Capture the full 72 s preset animation at 15 fps (1440×900 JPEG frames) using deterministic seek. */
import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
const OUT = 'reports/p3_animation/video_frames';
fs.mkdirSync(OUT, { recursive: true });
const FPS = 15, DURATION = 72.0, N = Math.round(FPS * DURATION);
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--force-device-scale-factor=1'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errs = [];
page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
page.on('pageerror', e => errs.push(e.message));
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0&lang=en', { waitUntil: 'load' });
await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
await page.waitForTimeout(700);
const client = await page.context().newCDPSession(page);
const t0 = Date.now();
for (let i = 0; i < N; i++) {
  const t = i / FPS;
  await page.evaluate((tt) => window.__ANIM__.seek(tt), t);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(r)));
  const shot = await client.send('Page.captureScreenshot', { format: 'jpeg', quality: 93, fromSurface: true });
  fs.writeFileSync(path.join(OUT, `body_${String(i).padStart(5, '0')}.jpg`), Buffer.from(shot.data, 'base64'));
  if (i % 120 === 0) console.log(`frame ${i}/${N} t=${t.toFixed(2)}s elapsed ${((Date.now()-t0)/1000).toFixed(1)}s`);
}
fs.writeFileSync('reports/p3_animation/video_capture.json', JSON.stringify({ fps: FPS, duration: DURATION, frames: N, width: 1440, height: 900, elapsed_s: Math.round((Date.now()-t0)/1000), errors: errs }, null, 1));
console.log('done', N, 'frames in', Math.round((Date.now()-t0)/1000), 's; errors', errs.length);
await browser.close();
