/** 1440×900 close-up composition probe for the dexterity grasp (hero styling on, labels off). */
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(path.resolve(__dirname, '..'), 'screenshots', 'probe');
fs.mkdirSync(OUT, { recursive: true });
const C = [
  { id: 'E1', position: [0.21, 0.36, 0.23], target: [0.012, 0.087, 0.035], fov: 27 },
  { id: 'E2', position: [0.012, 0.36, 0.18], target: [0.012, 0.087, 0.035], fov: 26 },
  { id: 'E3', position: [0.07, 0.34, 0.19], target: [0.012, 0.087, 0.035], fov: 26 },
  { id: 'E4', position: [0.17, 0.30, 0.19], target: [0.012, 0.087, 0.035], fov: 27 },
];
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--disable-dev-shm-usage', '--hide-scrollbars', '--force-device-scale-factor=1'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
await page.goto('http://127.0.0.1:8765/?mode=dexterity&t=2.8&paused=1&camera=overview', { waitUntil: 'domcontentloaded', timeout: 60000 });
await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 });
await page.waitForFunction(() => !!document.getElementById('boot')?.hidden || getComputedStyle(document.getElementById('boot')).visibility === 'hidden', { timeout: 15000 }).catch(() => {});
await page.waitForTimeout(1200);
await page.evaluate(() => { document.getElementById('labels').style.display = 'none'; document.body.dataset.camera = 'hand'; });
for (const c of C) {
  await page.evaluate((pose) => window.__BHL__.setCameraPose(pose, true), c);
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT, `grasp-${c.id}.png`) });
  console.log('shot', c.id);
}
await browser.close();
