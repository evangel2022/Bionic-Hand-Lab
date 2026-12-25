/** Consumer clean-install verification against the server started by quickstart in temp package. */
import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
const out = { started: new Date().toISOString(), url: 'http://127.0.0.1:8765/animation/', checks: [] };
const check = (name, ok, detail='') => { out.checks.push({ name, ok: !!ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' — ' + detail : ''}`); };
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--force-device-scale-factor=1'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errs = []; page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); page.on('pageerror', e => errs.push(e.message));
await page.goto('http://127.0.0.1:8765/animation/?paused=1&t=0&lang=en', { waitUntil: 'load' });
await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
await page.waitForTimeout(900);
let d = await page.evaluate(() => window.__ANIM__.getDiagnostics());
check('consumer boot: real hand + 2 gears + HDRI + 5 decor', d.handDynamic && d.gearGLBs === 2 && d.env && d.decor.length === 5, JSON.stringify({ hand: d.handDynamic, gears: d.gearGLBs, env: d.env, decor: d.decor.length, errors: d.errors }));
check('consumer version 1.1.0 + preset labels', (await page.evaluate(() => window.__ANIM__.version)) === '1.1.0' && (await page.locator('body').innerText()).includes('PRESET ANIMATION') && (await page.locator('body').innerText()).includes('NOT PHYSICS-VERIFIED'));
// full real-time playback from 0 to end
const t0 = Date.now();
await page.locator('#btnPlay').click();
let ended = false;
try { await page.waitForFunction(() => window.__ANIM__.getTime() >= 71.9, null, { timeout: 115000 }); ended = true; } catch {}
await page.waitForTimeout(700);
const play = await page.evaluate(() => window.__ANIM__.getSnapshot());
const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
check('full real-time animation playback reaches final state (12/12)', ended && play.stage === 'FINAL' && play.dom.seqCounter === '12 / 12' && play.playing === false, `elapsed=${elapsed}s time=${play.time.toFixed(2)} stage=${play.stage} playing=${play.playing}`);
await page.screenshot({ path: 'reports/v1_1_0/clean_install_playback_final.png' });
// key telemetry, zh, video, legacy
await page.evaluate(() => window.__ANIM__.seek(48)); await page.waitForTimeout(400);
const s48 = await page.evaluate(() => window.__ANIM__.getSnapshot());
check('seated state 8.50 mm & phase locked', s48.dom.teleDepth.includes('8.50') && s48.dom.telePhase.includes('LOCKED'), `${s48.dom.teleDepth} / ${s48.dom.telePhase}`);
await page.locator('#langZh').click(); await page.waitForTimeout(450);
check('Chinese UI works', (await page.evaluate(() => window.__ANIM__.getLanguage())) === 'zh' && (await page.locator('#teleStage').innerText()) === '手指释放', await page.locator('#teleStage').innerText());
await page.screenshot({ path: 'reports/v1_1_0/clean_install_zh.png' });
const meta = await (await fetch('http://127.0.0.1:8765/api/meta')).json();
check('legacy /api/meta still four modes, verdict FAIL', ['meshing','dexterity','p15','p2'].every(id => meta.modes.some(m => m.id === id)) && meta.acceptance.verdict === 'FAIL', meta.modes.map(m => m.id).join(','));
const legacy = await page.goto('http://127.0.0.1:8765/', { waitUntil: 'load' }); await page.waitForTimeout(900);
check('legacy four-mode viewer loads', legacy.status() === 200 && (await page.title()).includes('Bionic Hand Lab') && (await page.locator('body').innerText()).includes('P2'));
const vid = await fetch('http://127.0.0.1:8765/docs/media/p3-animation-v1.1.0.mp4', { method: 'HEAD' });
check('v1.1.0 promo film served from release package', vid.status === 200 && Number(vid.headers.get('content-length')) === 45030190, `status=${vid.status} length=${vid.headers.get('content-length')}`);
const gear = await fetch('http://127.0.0.1:8765/assets/gears/gear_z31.glb', { method: 'HEAD' });
check('real 31T gear asset served', gear.status === 200 && Number(gear.headers.get('content-length')) > 100000, `status=${gear.status}`);
check('no browser console / page errors', errs.length === 0, errs.slice(0, 3).join(' | '));
out.elapsed_playback_s = Number(elapsed); out.passed = out.checks.filter(c => c.ok).length; out.total = out.checks.length; out.failed = out.total - out.passed; out.errors = errs;
fs.writeFileSync('reports/v1_1_0/clean_install_playback.json', JSON.stringify(out, null, 1));
console.log(`CLEAN INSTALL UI: ${out.passed}/${out.total} passed`);
await browser.close();
process.exit(out.failed ? 1 : 0);

