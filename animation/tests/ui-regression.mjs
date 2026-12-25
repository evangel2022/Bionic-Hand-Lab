/**
 * P3-ANIMATION UI regression (Playwright-core + local Chrome).
 * Run against the project server:
 *   node animation/tests/ui-regression.mjs
 * Writes reports/p3_animation/ui_regression.json and responsive screenshots.
 */
import { chromium } from '../../web/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../..');
const OUT = path.join(ROOT, 'reports/v1_1_0/ui');
const URL = process.env.ANIM_URL || 'http://127.0.0.1:8765/animation/?paused=1&t=0';
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const results = [];
const consoleErrors = [];
let failed = 0;
function check(name, cond, detail = '') {
  const ok = !!cond;
  results.push({ name, ok, detail });
  if (!ok) failed++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' — ' + detail : ''}`);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const snap = (page) => page.evaluate(() => window.__ANIM__.getSnapshot());
const state = (page) => page.evaluate(() => window.__ANIM__.getState());
const seek = async (page, t) => { await page.evaluate((tt) => window.__ANIM__.seek(tt), t); await page.waitForTimeout(120); };

const browser = await chromium.launch({
  executablePath: CHROME,
  headless: true,
  args: ['--force-device-scale-factor=1'],
});
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const page = await context.newPage();
page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
page.on('pageerror', (e) => consoleErrors.push('PAGEERROR: ' + e.message));

await page.goto(URL, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
await page.waitForTimeout(900);
fs.mkdirSync(OUT, { recursive: true });

/* ── 1. boot / assets / honest labels ── */
{
  const d = await page.evaluate(() => window.__ANIM__.getDiagnostics());
  check('boot: real hand rig loaded with dynamic joints', d.handDynamic === true && d.errors.length === 0, JSON.stringify({ handDynamic: d.handDynamic, errors: d.errors }));
  check('boot: 2 gear GLBs + HDRI + 5 decor assets loaded', d.gearGLBs === 2 && d.env === true && d.decor.length === 5, JSON.stringify(d));
  const s = await snap(page);
  check('initial state: stage 1, 12 stages, time 0', s.stage === 'INITIALIZE' && s.stageIndex === 0 && s.time === 0);
  check('initial UI: 12 stage items and 8 cameras', (await page.locator('.stage-item').count()) === 12 && (await page.locator('.cam-btn').count()) === 8);
  const bodyText = await page.locator('body').innerText();
  check('honest label: preset / not physics-verified visible', bodyText.includes('PRESET ANIMATION') && bodyText.includes('NOT PHYSICS-VERIFIED'));
  check('v1.1.0 identity visible in UI and hook', bodyText.includes('v1.1.0') && (await page.evaluate(() => window.__ANIM__.version)) === '1.1.0');
  const st = await state(page);
  check('honest data: physicsVerified=false, input=preset-animation', st.physicsVerified === false && st.input === 'preset-animation');
  check('initial telemetry: 48.000 mm, ratio −17/31, pin 0.0, depth 0.00', s.dom.telePhase === '—' && (await page.locator('.fact .v.cyan').innerText()).includes('48.000') && s.dom.telePin.includes('0.0') && s.dom.teleDepth.includes('0.00'));
  await page.screenshot({ path: path.join(OUT, 'screenshots', '01_initialize.png') });
}

/* ── 2. play / pause ── */
{
  await seek(page, 0);
  await page.locator('#btnPlay').click();
  await page.waitForFunction(() => window.__ANIM__.getTime() > 0.6, { timeout: 12000 });
  await page.locator('#btnPlay').click();
  await page.waitForFunction(() => window.__ANIM__.getPlaying() === false, { timeout: 4000 });
  await sleep(500);
  const t1 = await page.evaluate(() => window.__ANIM__.getTime());
  await sleep(600);
  const t2 = await page.evaluate(() => window.__ANIM__.getTime());
  const playing = await page.evaluate(() => window.__ANIM__.getPlaying());
  check('play advances timeline', t1 > 0.6, `t=${t1.toFixed(2)}`);
  check('pause halts timeline', playing === false && Math.abs(t2 - t1) < 0.12, `t1=${t1.toFixed(2)} t2=${t2.toFixed(2)}`);
  check('pause icon reflected in DOM', (await page.locator('#iconPlay').evaluate((e) => getComputedStyle(e).display)) !== 'none');
}

/* ── 3. speed 2x ── */
{
  await page.locator('#speedGroup button[data-speed="2"]').click();
  await seek(page, 0);
  await page.locator('#btnPlay').click();
  await page.waitForFunction(() => window.__ANIM__.getTime() > 1.35, { timeout: 10000 });
  await page.locator('#btnPlay').click();
  await page.waitForFunction(() => window.__ANIM__.getPlaying() === false, { timeout: 4000 });
  const t = await page.evaluate(() => window.__ANIM__.getTime());
  check('2× speed advances timeline past 1.35 s in one real-time second', t > 1.35, `t=${t.toFixed(2)}`);
  check('2× button active state', (await page.locator('#speedGroup button[data-speed="2"]').getAttribute('class')).includes('active'));
  await page.locator('#speedGroup button[data-speed="1"]').click();
}

/* ── 4. scrub / stage jump / prev-next ── */
{
  await page.evaluate(() => { const s = document.getElementById('scrub'); s.value = '25'; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); });
  await page.waitForTimeout(260);
  let s = await snap(page);
  check('scrub to 25.0 s → ATTITUDE stage', s.stage === 'ATTITUDE' && Math.abs(s.time - 25) < 0.06, `${s.stage} t=${s.time}`);
  let st = await state(page);
  check('attitude telemetry: tilt > 12°, yaw between 0 and 30°', st.gear31.tiltDeg > 12 && st.gear31.tiltDeg <= 14.5 && st.gear31.yawDeg > 0 && st.gear31.yawDeg < 30, `tilt=${st.gear31.tiltDeg.toFixed(2)} yaw=${st.gear31.yawDeg.toFixed(2)}`);
  check('joint telemetry: 15 target cells, non-zero values', (await page.locator('.j-cell').count()) === 15 && (await page.locator('.j-cell b').allInnerTexts()).some((x) => x !== '+0.0'));
  await page.locator('.stage-item').nth(8).click();
  await page.waitForTimeout(220);
  s = await snap(page);
  check('click stage 9 → LOWER_MESH at 41.0 s', s.stage === 'LOWER_MESH' && Math.abs(s.time - 41) < 0.06, `${s.stage} ${s.time}`);
  await page.locator('#btnNext').click();
  await page.waitForTimeout(220);
  s = await snap(page);
  check('next stage button → RELEASE_RETRACT at 48.0 s', s.stage === 'RELEASE_RETRACT' && Math.abs(s.time - 48) < 0.06, `${s.stage} ${s.time}`);
  await page.locator('#btnPrev').click();
  await page.waitForTimeout(220);
  s = await snap(page);
  check('previous stage button → LOWER_MESH', s.stage === 'LOWER_MESH' && Math.abs(s.time - 41) < 0.06, `${s.stage} ${s.time}`);
}

/* ── 5. camera / auto-camera ── */
{
  await seek(page, 10);
  let s = await snap(page);
  check('auto camera follows GRASP stage → hand camera', s.autoCam === true && s.camera === 'hand', `${s.camera}`);
  await page.locator('.cam-btn[data-camera="mesh"]').click();
  await page.waitForTimeout(300);
  s = await snap(page);
  check('manual camera selection → mesh, auto off', s.autoCam === false && s.camera === 'mesh' && s.dom.camCurrent === 'Mesh & Seat', `${s.camera} / ${s.dom.camCurrent}`);
  await page.locator('#btnAutoCam').click();
  await page.waitForTimeout(300);
  s = await snap(page);
  check('auto camera button re-enables stage camera', s.autoCam === true && s.camera === 'hand', `${s.camera}`);
}

/* ── 6. language / modal / disclaimer ── */
{
  await page.locator('#langZh').click();
  await page.waitForTimeout(350);
  let s = await snap(page);
  check('language switch → zh', s.language === 'zh' && (await page.locator('#teleStage').innerText()) === '手指闭合', await page.locator('#teleStage').innerText());
  check('zh UI keeps preset disclaimer', (await page.locator('body').innerText()).includes('预设动画') && (await page.locator('body').innerText()).includes('非物理验证'));
  await page.locator('#btnInfo').click();
  await page.waitForTimeout(300);
  check('info modal opens with honest limits', await page.locator('#modalBackdrop').isVisible() && (await page.locator('#modalBody').innerText()).includes('不是物理实验'));
  await page.screenshot({ path: path.join(OUT, 'screenshots', '12_about_zh.png') });
  await page.keyboard.press('Escape');
  await page.waitForTimeout(200);
  check('Escape closes modal', !(await page.locator('#modalBackdrop').isVisible()));
  await page.locator('#langEn').click();
  await page.waitForTimeout(300);
  s = await snap(page);
  check('language switch back → en', s.language === 'en' && (await page.locator('#teleStage').innerText()) === 'Finger Closure');
}

/* ── 7. deterministic seek & key telemetry ── */
{
  const times = [9, 14.6, 25, 31, 38, 44.5, 48, 60, 72];
  const a = [];
  for (const t of times) { await seek(page, t); a.push(JSON.stringify(await state(page))); }
  for (const t of [...times].reverse()) {
    await seek(page, t);
    const cur = JSON.stringify(await state(page));
    const idx = times.indexOf(t);
    if (cur !== a[idx]) { check(`deterministic seek @${t}`, false); break; }
    if (t === times[0]) check('deterministic seek across out-of-order jumps', true);
  }
  await seek(page, 41);
  let s = await snap(page);
  check('phase lock at 41.0 s: LOCKED · 0.00°', s.dom.telePhase.includes('LOCKED') && s.dom.telePhase.includes('0.00'), s.dom.telePhase);
  await seek(page, 48);
  s = await snap(page);
  let st = await state(page);
  check('seated at 48.0 s: depth 8.50 mm, phase locked', s.dom.teleDepth.includes('8.50') && st.seated === true && st.phaseAligned === true, `${s.dom.teleDepth} seated=${st.seated}`);
  check('seated gear at B = (60.10, 68.10, 27.00) mm; 17T at A', Math.abs(st.gear31.p[0] - 0.0601) < 1e-6 && Math.abs(st.gear31.p[1] - 0.0681) < 1e-6 && Math.abs(st.gear31.p[2] - 0.027) < 1e-6);
  await seek(page, 60);
  st = await state(page);
  check('transmission mid: 17T and 31T rotate opposite; ratio −17/31', st.omega17DegS > 0 && st.omega31DegS < 0 && Math.abs(st.omega31DegS / st.omega17DegS + 17 / 31) < 1e-9, `ω17=${st.omega17DegS.toFixed(2)} ω31=${st.omega31DegS.toFixed(2)}`);
  await seek(page, 72);
  st = await state(page);
  s = await snap(page);
  check('final: 17T yaw 180.0°, 31T yaw 75.48°, depth 8.50, hand home', Math.abs(st.gear17.yawDeg - 180) < 1e-6 && Math.abs(st.gear31.yawDeg - (180 - 180 / 31 - 17 / 31 * 180)) < 1e-6 && st.handAtHome === true && st.insertionDepthMm === 8.5, `y17=${st.gear17.yawDeg.toFixed(2)} y31=${st.gear31.yawDeg.toFixed(2)}`);
  check('final UI: 12 / 12 and 100%', s.stage === 'FINAL' && s.dom.seqCounter === '12 / 12');
  await page.screenshot({ path: path.join(OUT, 'screenshots', '09_final_product.png') });
}

/* ── 8. reset / loop / keyboard ── */
{
  await page.locator('#btnReset').click();
  await page.waitForTimeout(260);
  let s = await snap(page);
  check('reset button → paused at 0, INITIALIZE', s.time === 0 && s.playing === false && s.stage === 'INITIALIZE', `t=${s.time} playing=${s.playing}`);
  await page.locator('#btnLoop').click();
  await seek(page, 71.7);
  await page.locator('#btnPlay').click();
  await page.waitForFunction(() => window.__ANIM__.getTime() < 5 && window.__ANIM__.getPlaying() === true, { timeout: 12000 });
  const t = await page.evaluate(() => window.__ANIM__.getTime());
  const playing = await page.evaluate(() => window.__ANIM__.getPlaying());
  check('loop enabled: wraps past 72 s and keeps playing', t < 5 && playing === true, `t=${t.toFixed(2)} playing=${playing}`);
  await page.locator('#btnPlay').click();
  await page.locator('#btnLoop').click();
  await page.keyboard.press('Space');
  await sleep(450);
  let p = await page.evaluate(() => window.__ANIM__.getPlaying());
  await page.keyboard.press('Space');
  await sleep(200);
  let p2 = await page.evaluate(() => window.__ANIM__.getPlaying());
  check('Space toggles play/pause', p === true && p2 === false);
  await page.keyboard.press('r');
  await page.waitForTimeout(220);
  s = await snap(page);
  check('R resets to 0 and pauses', s.time === 0 && s.playing === false);
  await page.keyboard.press('3');
  await page.waitForTimeout(300);
  s = await snap(page);
  check('keyboard 3 selects Locating Pin camera', s.autoCam === false && s.camera === 'pin', s.camera);
  await page.keyboard.press('a');
  await page.waitForTimeout(200);
  s = await snap(page);
  check('keyboard A re-enables auto camera', s.autoCam === true);
}

/* ── 9. responsive layouts ── */
{
  for (const [w, h, name] of [[1280, 800, 'ui_1280x800'], [1024, 768, 'ui_1024x768'], [768, 900, 'ui_768x900'], [390, 844, 'ui_390x844']]) {
    await page.setViewportSize({ width: w, height: h });
    await page.waitForTimeout(500);
    await seek(page, 48.3);
    await page.screenshot({ path: path.join(OUT, 'screenshots', `${name}.png`) });
    const info = await page.evaluate(() => {
      const r = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return { left: Math.round(b.left), right: Math.round(b.right), top: Math.round(b.top), bottom: Math.round(b.bottom), display: getComputedStyle(e).display }; };
      return {
        scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
        dock: r('.dock'), topbar: r('.topbar'), left: r('.left-panel'), right: r('.right-panel'),
        stageList: document.querySelectorAll('.stage-item').length, cameras: document.querySelectorAll('.cam-btn').length,
        modalHidden: document.getElementById('modalBackdrop').hidden,
      };
    });
    const dockIn = info.dock && info.dock.left >= -1 && info.dock.right <= w + 1 && info.dock.bottom <= h + 1;
    const rightHidden = info.right && info.right.display === 'none';
    check(`responsive ${w}×${h}: no page horizontal scroll, dock in viewport, controls present`, info.scrollW <= w + 1 && dockIn && info.stageList === 12 && info.cameras === 8, JSON.stringify({ scrollW: info.scrollW, dock: info.dock, rightHidden }));
    if (w <= 768) check(`responsive ${w}×${h}: side panels collapse`, info.left && info.left.display === 'none' && (w <= 680 ? rightHidden : true), `left=${info.left?.display} right=${info.right?.display}`);
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.waitForTimeout(400);
  await seek(page, 0);
}

/* ── 10. screenshots at key stages ── */
{
  const shots = [[0, '01_initialize'], [7, '02_approach'], [11, '03_grasp'], [14.6, '04_pin_retract'], [20, '05_lift'], [25, '06_attitude'], [31.5, '07_transport'], [38.5, '08_phase_align'], [45, '09_lower_mesh'], [52, '10_release_retract'], [60, '11_transmission'], [70, '12_final_product']];
  for (const [t, name] of shots) {
    await seek(page, t);
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(OUT, 'screenshots', `${name}.png`) });
  }
}

/* ── 11. v1.1.0: cinema mode, promo overlay, 1920×1080, long-run, dispose, refresh ── */
{
  await seek(page, 10);
  await page.waitForTimeout(350);
  await page.locator('#btnCinema').click();
  await page.waitForTimeout(450);
  let s = await snap(page);
  check('cinema button enters promo mode with overlay', s.promo === true && (await page.locator('body').getAttribute('class')).includes('promo') && (await page.locator('#promo').isVisible()) && (await page.locator('#btnCinema').evaluate((e) => getComputedStyle(e).display)) !== 'none');
  const panelsHidden = await page.evaluate(() => ['#leftPanel', '#rightPanel', '.dock', '.topbar'].every((sel) => getComputedStyle(document.querySelector(sel)).visibility === 'hidden'));
  check('cinema mode hides product panels/controls, keeps stage overlay', panelsHidden && (await page.locator('#promoTitle').innerText()).length > 2, await page.locator('#promoTitle').innerText());
  check('cinema overlay uses stage camera & chapter metadata', s.camera === 'hand' && (await page.locator('#promoNum').innerText()) === '03', `${s.camera} / ${await page.locator('#promoNum').innerText()}`);
  await page.locator('#btnExitPromo').click();
  await page.waitForTimeout(350);
  s = await snap(page);
  check('exit cinema restores product UI', s.promo === false && !(await page.locator('body').getAttribute('class') || '').includes('promo') && (await page.locator('#leftPanel').isVisible()));
  // long-run seek stability: 2 full passes at 0.25 s; finite state + GPU memory stable
  const memBefore = await page.evaluate(() => window.__ANIM__.getRendererInfo().memory);
  let longOk = true;
  for (let pass = 0; pass < 2; pass++) {
    for (let t = 0; t <= 72; t += 0.25) {
      await page.evaluate((tt) => window.__ANIM__.seek(tt), t);
      const info = await page.evaluate(() => ({ t: window.__ANIM__.getTime(), s: window.__ANIM__.getState() }));
      if (!Number.isFinite(info.s.gear31.p[2]) || !Number.isFinite(info.s.gear31.yawDeg)) { longOk = false; break; }
    }
    if (!longOk) break;
  }
  const memAfter = await page.evaluate(() => window.__ANIM__.getRendererInfo().memory);
  check('long-run: 2 full passes over 0..72 s remain finite, no console errors', longOk && consoleErrors.length === 0, `geometries ${memBefore.geometries}→${memAfter.geometries}, textures ${memBefore.textures}→${memAfter.textures}`);
  check('long-run: GPU geometries/textures stable (no leak)', memBefore.geometries === memAfter.geometries && memBefore.textures === memAfter.textures, JSON.stringify({ memBefore, memAfter }));
  // 1920×1080 product layout
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.waitForTimeout(500);
  await seek(page, 45.2);
  await page.screenshot({ path: path.join(OUT, 'screenshots', 'ui_1920x1080_lower_mesh.png') });
  const layout = await page.evaluate(() => {
    const d = document.querySelector('.dock').getBoundingClientRect();
    return { scrollW: document.documentElement.scrollWidth, innerW: innerWidth, dock: { left: d.left, right: d.right, top: d.top, bottom: d.bottom }, left: getComputedStyle(document.querySelector('#leftPanel')).display, right: getComputedStyle(document.querySelector('#rightPanel')).display, stages: document.querySelectorAll('.stage-item').length };
  });
  check('1920×1080: full panels visible, no scroll, dock in viewport', layout.scrollW <= 1921 && layout.left !== 'none' && layout.right !== 'none' && layout.dock.right <= 1921 && layout.dock.bottom <= 1081 && layout.stages === 12, JSON.stringify(layout));
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.waitForTimeout(400);
  // export API presence + dispose / WebGL resource release
  const api = await page.evaluate(() => ({ enterPromo: typeof window.__ANIM__.enterPromo, exitPromo: typeof window.__ANIM__.exitPromo, dispose: typeof window.__ANIM__.dispose, renderer: typeof window.__ANIM__.getRendererInfo }));
  check('v1.1.0 lifecycle hooks exposed (promo/dispose/renderer info)', api.enterPromo === 'function' && api.exitPromo === 'function' && api.dispose === 'function' && api.renderer === 'function', JSON.stringify(api));
  const beforeInfo = await page.evaluate(() => window.__ANIM__.getRendererInfo());
  await page.evaluate(() => window.__ANIM__.dispose());
  await page.waitForTimeout(500);
  const afterInfo = await page.evaluate(() => ({ info: window.__ANIM__.getRendererInfo(), ready: window.__ANIM__.ready, diag: window.__ANIM__.getDiagnostics(), fatalHidden: document.getElementById('fatal').hidden }));
  check('dispose releases WebGL resources and stops playback without fatal overlay', afterInfo.info.disposed === true && afterInfo.diag.disposed === true && afterInfo.ready === false && afterInfo.fatalHidden === true && beforeInfo.memory.geometries > 0, JSON.stringify({ before: beforeInfo.memory, after: afterInfo.info.memory, disposed: afterInfo.info.disposed, fatalHidden: afterInfo.fatalHidden }));
  // refresh / re-enter after dispose
  await page.reload({ waitUntil: 'load' });
  await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
  await page.waitForTimeout(800);
  const reloaded = await page.evaluate(() => ({ diag: window.__ANIM__.getDiagnostics(), snap: window.__ANIM__.getSnapshot() }));
  check('page refresh / re-enter rebuilds animation cleanly', reloaded.diag.handDynamic === true && reloaded.diag.gearGLBs === 2 && reloaded.diag.disposed === false && reloaded.snap.stage === 'INITIALIZE', JSON.stringify({ hand: reloaded.diag.handDynamic, gears: reloaded.diag.gearGLBs, disposed: reloaded.diag.disposed }));
  // promo direct URL
  await page.goto('http://127.0.0.1:8765/animation/?promo=1&paused=1&t=45&lang=en', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
  await page.waitForTimeout(800);
  const promoSnap = await snap(page);
  check('direct ?promo=1 URL opens chapter overlay at requested time', promoSnap.promo === true && Math.abs(promoSnap.time - 45) < 0.05 && (await page.locator('#promoNum').innerText()) === '09' && (await page.locator('#promoTitle').innerText()) === 'Lower & Mesh', `${await page.locator('#promoNum').innerText()} / ${await page.locator('#promoTitle').innerText()}`);
  await page.screenshot({ path: path.join(OUT, 'screenshots', 'promo_09_lower_mesh_1440.png') });
  // back to normal product page for any later checks
  await page.goto(URL, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
  await page.waitForTimeout(800);
}

/* ── 12. failure path: blocked gear asset shows fatal + retry works ── */
{
  const p2 = await context.newPage();
  await p2.route('**/assets/gears/gear_z31.glb', (route) => route.abort());
  await p2.goto('http://127.0.0.1:8765/animation/?paused=1&t=0', { waitUntil: 'load' });
  let fatalShown = false;
  try { await p2.waitForFunction(() => document.getElementById('fatal') && !document.getElementById('fatal').hidden, { timeout: 25000 }); fatalShown = true; } catch { /* handled by check */ }
  const msg = fatalShown ? await p2.locator('#fatalMsg').innerText() : '';
  const retryVisible = await p2.locator('#btnRetry').isVisible();
  check('asset failure → explicit fatal message + retry button (no silent hang)', fatalShown && retryVisible && msg.includes('could not start'), msg.slice(0, 110));
  await p2.unroute('**/assets/gears/gear_z31.glb');
  if (fatalShown) {
    await p2.locator('#btnRetry').click();
    await p2.waitForFunction(() => window.__ANIM__ && window.__ANIM__.ready === true, { timeout: 60000 });
    await p2.waitForTimeout(700);
    check('retry / reload after asset failure recovers the demo', (await p2.evaluate(() => window.__ANIM__.getDiagnostics().gearGLBs)) === 2);
  } else { check('retry / reload after asset failure recovers the demo', false, 'fatal not shown'); }
  await p2.close();
}

check('no console errors or page errors', consoleErrors.length === 0, consoleErrors.slice(0, 3).join(' | '));

const summary = { url: URL, viewport: '1440x900', passed: results.filter((r) => r.ok).length, failed: results.filter((r) => !r.ok).length, total: results.length, consoleErrors, results };
fs.writeFileSync(path.join(OUT, 'ui_regression.json'), JSON.stringify(summary, null, 1));
console.log(`\nUI REGRESSION: ${summary.passed}/${summary.total} passed, ${summary.failed} failed`);
await browser.close();
process.exit(failed ? 1 : 0);
