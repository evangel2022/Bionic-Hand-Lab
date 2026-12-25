/** v1.1.0 high-res screenshots: 1920×1080 product UI + cinema mode. */
import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
const OUT = 'reports/v1_1_0/screenshots'; fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--force-device-scale-factor=1'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errs = []; page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); page.on('pageerror', e => errs.push(e.message));
const shots = [];
// product UI
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0&lang=en', { waitUntil: 'load' });
await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
await page.waitForTimeout(1100);
const uiShots = [[0,'ui_01_initialize'],[8.0,'ui_02_approach'],[11.2,'ui_03_grasp'],[15.2,'ui_04_pin_retract'],[21.0,'ui_05_lift'],[26.5,'ui_06_attitude'],[32.5,'ui_07_transport'],[39.5,'ui_08_phase_align'],[46.0,'ui_09_lower_mesh'],[52.5,'ui_10_release'],[60.5,'ui_11_transmission'],[70.5,'ui_12_final_product']];
for (const [t, name] of uiShots) { await page.evaluate(tt => window.__ANIM__.seek(tt), t); await page.waitForTimeout(500); const f = path.join(OUT, `${name}.png`); await page.screenshot({ path: f }); shots.push({ name, time: t, mode: 'product-ui', file: f }); }
// About modal EN and ZH
await page.evaluate(() => window.__ANIM__.seek(24)); await page.waitForTimeout(300);
await page.locator('#btnInfo').click(); await page.waitForTimeout(500); await page.screenshot({ path: path.join(OUT, 'ui_13_about_en.png') }); shots.push({ name: 'ui_13_about_en', time: 24, mode: 'about-en', file: path.join(OUT, 'ui_13_about_en.png') });
await page.locator('#btnCloseModal').click(); await page.waitForTimeout(250);
// cinema mode
await page.goto('http://127.0.0.1:8765/animation/?promo=1&paused=1&t=0&lang=en', { waitUntil: 'load' });
await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
await page.waitForTimeout(1000);
for (const [t, name] of [[11.2,'promo_03_grasp'],[26.5,'promo_06_attitude'],[39.5,'promo_08_phase'],[46.0,'promo_09_lower_mesh'],[60.5,'promo_11_transmission'],[70.5,'promo_12_final']]) {
  await page.evaluate(tt => window.__ANIM__.seek(tt), t); await page.waitForTimeout(550); const f = path.join(OUT, `${name}.png`); await page.screenshot({ path: f }); shots.push({ name, time: t, mode: 'cinema', file: f });
}
fs.writeFileSync('reports/v1_1_0/screenshot_manifest.json', JSON.stringify({ width: 1920, height: 1080, version: '1.1.0', shots, errors: errs }, null, 1));
console.log('shots', shots.length, 'errors', errs.length);
await browser.close();
