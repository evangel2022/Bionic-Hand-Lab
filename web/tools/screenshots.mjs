/**
 * QA screenshot harness (Playwright Core + system Chrome).
 *
 *   node tools/screenshots.mjs                 # against live backend http://127.0.0.1:8765
 *   node tools/screenshots.mjs --base http://127.0.0.1:8788 --only meshing-overview
 *
 * Writes PNGs to web/screenshots/ and prints console/page errors + __BHL__.state().
 */
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(__dirname, '..');
const OUT = path.join(WEB, 'screenshots');
fs.mkdirSync(OUT, { recursive: true });

const args = process.argv.slice(2);
const getArg = (name, dflt) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] ? args[i + 1] : dflt;
};
const BASE = getArg('base', 'http://127.0.0.1:8765');
const ONLY = getArg('only', '');
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const SHOTS = [
  // ── P2 single-gear insertion — required capture set (live backend) ──
  { name: 'p2-00-grasp-pin-extended-1440x900', w: 1440, h: 900, query: 'mode=p2&t=3.7&camera=hand&paused=1', wait: 1300 },
  { name: 'p2-01-flat-free-lift-1440x900', w: 1440, h: 900, query: 'mode=p2&t=6.2&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-01b-flat-free-lift-hand-1440x900', w: 1440, h: 900, query: 'mode=p2&t=6.2&camera=hand&paused=1', wait: 1300 },
  { name: 'p2-02-above-shaft-predeploy-1440x900', w: 1440, h: 900, query: 'mode=p2&t=7.9&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-02b-above-shaft-transport-1440x900', w: 1440, h: 900, query: 'mode=p2&t=7.9&camera=transport&paused=1', wait: 1300 },
  { name: 'p2-03-stage-deploying-1440x900', w: 1440, h: 900, query: 'mode=p2&t=8.3&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-03b-stage-deployed-1440x900', w: 1440, h: 900, query: 'mode=p2&t=8.7&camera=transport&paused=1', wait: 1300 },
  { name: 'p2-03c-stage-deployed-overview-1440x900', w: 1440, h: 900, query: 'mode=p2&t=8.7&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-04-lowering-insertion-1440x900', w: 1440, h: 900, query: 'mode=p2&t=9.8&camera=mesh&paused=1', wait: 1300 },
  { name: 'p2-04b-lowering-overview-1440x900', w: 1440, h: 900, query: 'mode=p2&t=9.8&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-05-seated-released-1440x900', w: 1440, h: 900, query: 'mode=p2&t=13.2&camera=mesh&paused=1', wait: 1300 },
  { name: 'p2-05b-seated-released-transport-1440x900', w: 1440, h: 900, query: 'mode=p2&t=13.2&camera=transport&paused=1', wait: 1300 },
  { name: 'p2-05c-seated-released-overview-1440x900', w: 1440, h: 900, query: 'mode=p2&t=13.2&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-06-evidence-1440x900', w: 1440, h: 900, query: 'mode=p2&t=13.2&paused=1&evidence=1&tab=p2', wait: 900, modal: 'evidence-modal' },
  { name: 'p2-06b-evidence-p15tab-1440x900', w: 1440, h: 900, query: 'mode=p2&t=13.2&paused=1&evidence=1&tab=p15', wait: 900, modal: 'evidence-modal' },
  { name: 'p2-06c-evidence-p01tab-1440x900', w: 1440, h: 900, query: 'mode=p2&t=13.2&paused=1&evidence=1&tab=p01', wait: 900, modal: 'evidence-modal' },
  { name: 'p2-07-overview-1280x720', w: 1280, h: 720, query: 'mode=p2&t=8.7&camera=overview&paused=1', wait: 1300 },
  { name: 'p2-08-insertion-1280x720', w: 1280, h: 720, query: 'mode=p2&t=9.8&camera=mesh&paused=1', wait: 1300 },
  { name: 'p2-09-evidence-1280x720', w: 1280, h: 720, query: 'mode=p2&t=13.2&paused=1&evidence=1&tab=p2', wait: 900, modal: 'evidence-modal' },
  { name: 'p2-10-about-1440x900', w: 1440, h: 900, query: 'mode=p2&t=8.7&paused=1&about=1', wait: 900, modal: 'about-modal' },
  { name: 'verify-p15-overview-1440x900', w: 1440, h: 900, query: 'mode=p15&t=4.45&camera=overview&paused=1', wait: 1300 },
  { name: 'verify-p15-mesh-1440x900', w: 1440, h: 900, query: 'mode=p15&t=4.1&camera=mesh&paused=1', wait: 1300 },
  { name: 'verify-p15-evidence-1440x900', w: 1440, h: 900, query: 'mode=p15&t=10.2&paused=1&evidence=1&tab=p15', wait: 900, modal: 'evidence-modal' },
  { name: 'verify-p15-overview-1280x720', w: 1280, h: 720, query: 'mode=p15&t=4.45&camera=overview&paused=1', wait: 1300 },
  // ── P1.5 retractable locating pin — required capture set (live backend) ──
  { name: 'p15-00-overview-grasp-1440x900', w: 1440, h: 900, query: 'mode=p15&t=3.7&camera=overview&paused=1', wait: 1300 },
  { name: 'p15-01-grasp-pin-extended-1440x900', w: 1440, h: 900, query: 'mode=p15&t=3.7&camera=hand&paused=1', wait: 1300 },
  { name: 'p15-02-pin-mid-retract-1440x900', w: 1440, h: 900, query: 'mode=p15&t=4.1&camera=mesh&paused=1', wait: 1300 },
  { name: 'p15-03-pin-retracted-held-1440x900', w: 1440, h: 900, query: 'mode=p15&t=4.45&camera=mesh&paused=1', wait: 1300 },
  { name: 'p15-04-free-lift-peak-1440x900', w: 1440, h: 900, query: 'mode=p15&t=5.62&camera=overview&paused=1', wait: 1300 },
  { name: 'p15-04b-free-lift-peak-hand-1440x900', w: 1440, h: 900, query: 'mode=p15&t=5.62&camera=hand&paused=1', wait: 1300 },
  { name: 'p15-05-target-hold-1440x900', w: 1440, h: 900, query: 'mode=p15&t=10.2&camera=transport&paused=1', wait: 1300 },
  { name: 'p15-05b-target-hold-overview-1440x900', w: 1440, h: 900, query: 'mode=p15&t=10.2&camera=overview&paused=1', wait: 1300 },
  { name: 'p15-06-evidence-1440x900', w: 1440, h: 900, query: 'mode=p15&t=10.2&paused=1&evidence=1&tab=p15', wait: 900, modal: 'evidence-modal' },
  { name: 'p15-06b-evidence-p01tab-1440x900', w: 1440, h: 900, query: 'mode=p15&t=10.2&paused=1&evidence=1&tab=p01', wait: 900, modal: 'evidence-modal' },
  { name: 'p15-07-overview-1280x720', w: 1280, h: 720, query: 'mode=p15&t=4.45&camera=overview&paused=1', wait: 1300 },
  { name: 'p15-08-hand-1280x720', w: 1280, h: 720, query: 'mode=p15&t=10.2&camera=hand&paused=1', wait: 1300 },
  { name: 'p15-09-evidence-1280x720', w: 1280, h: 720, query: 'mode=p15&t=10.2&paused=1&evidence=1&tab=p15', wait: 900, modal: 'evidence-modal' },
  { name: 'p15-10-about-1440x900', w: 1440, h: 900, query: 'mode=p15&t=3.7&paused=1&about=1', wait: 900, modal: 'about-modal' },
  // ── regression captures for the two preserved modes (new filenames; old PNGs kept) ──
  { name: 'verify-meshing-overview-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&camera=overview&paused=1', wait: 1300 },
  { name: 'verify-dexterity-overview-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.4&camera=overview&paused=1', wait: 1300 },
  { name: 'verify-dexterity-hand-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.4&camera=hand&paused=1', wait: 1300 },
  { name: 'verify-meshing-1280x720', w: 1280, h: 720, query: 'mode=meshing&t=6.7&camera=overview&paused=1', wait: 1300 },
  { name: 'verify-dexterity-1280x720', w: 1280, h: 720, query: 'mode=dexterity&t=3.4&camera=overview&paused=1', wait: 1300 },
  { name: 'dexterity-hand-hold-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.4&camera=hand&paused=1', wait: 1400 },
  { name: 'dexterity-front-hold-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.4&camera=mesh&paused=1', wait: 1400 },
  { name: 'dexterity-overview-hold-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.4&camera=overview&paused=1', wait: 1400 },
  { name: 'meshing-overview-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&camera=overview&paused=1', wait: 1400 },
  { name: 'meshing-mesh-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&camera=mesh&paused=1', wait: 1200 },
  { name: 'dexterity-overview-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.5&camera=overview&paused=1', wait: 1400 },
  { name: 'dexterity-grasp-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=2.36&camera=hand&paused=1', wait: 1200 },
  { name: 'evidence-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=3.5&paused=1&evidence=1', wait: 900, modal: 'evidence-modal' },
  { name: 'about-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&paused=1&about=1', wait: 900, modal: 'about-modal' },
  { name: 'help-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&paused=1', wait: 900, hover: '#btn-help', click: '#btn-help', modal: 'help-modal' },
  { name: 'meshing-overview-1280x720', w: 1280, h: 720, query: 'mode=meshing&t=6.7&camera=overview&paused=1', wait: 1400 },
  { name: 'dexterity-overview-1280x720', w: 1280, h: 720, query: 'mode=dexterity&t=3.5&camera=overview&paused=1', wait: 1400 },
  { name: 'evidence-1280x720', w: 1280, h: 720, query: 'mode=meshing&t=6.7&paused=1&evidence=1', wait: 900, modal: 'evidence-modal' },
  { name: 'meshing-overview-1920x1080', w: 1920, h: 1080, query: 'mode=meshing&t=6.7&camera=overview&paused=1', wait: 1400 },
  { name: 'meshing-rig-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&camera=rig&paused=1', wait: 1200 },
  { name: 'dexterity-front-1440x900', w: 1440, h: 900, query: 'mode=dexterity&t=2.36&camera=mesh&paused=1', wait: 1200 },
  { name: 'meshing-hand-1440x900', w: 1440, h: 900, query: 'mode=meshing&t=6.7&camera=hand&paused=1', wait: 1200 },
];

const browser = await chromium.launch({
  executablePath: CHROME,
  headless: true,
  args: [
    '--enable-webgl',
    '--ignore-gpu-blocklist',
    '--disable-dev-shm-usage',
    '--force-device-scale-factor=1',
    '--hide-scrollbars',
    '--disable-background-timer-throttling',
  ],
});

const errors = [];
let failed = 0;

for (const shot of SHOTS) {
  if (ONLY && !shot.name.includes(ONLY)) continue;
  const page = await browser.newPage({ viewport: { width: shot.w, height: shot.h }, deviceScaleFactor: 1 });
  const shotErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error' || msg.type() === 'warning') shotErrors.push(`[console.${msg.type()}] ${msg.text()}`);
  });
  page.on('pageerror', (err) => shotErrors.push(`[pageerror] ${err.message}`));
  page.on('requestfailed', (req) => shotErrors.push(`[requestfailed] ${req.url()} — ${req.failure()?.errorText}`));
  const url = `${BASE}/?${shot.query}`;
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 });
    await page.waitForFunction(() => {
      const b = document.getElementById('boot');
      return !b || b.hidden || getComputedStyle(b).visibility === 'hidden';
    }, { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(shot.wait || 800);
    if (shot.click) {
      await page.click(shot.click);
      await page.waitForSelector(`[data-testid="${shot.modal}"]`, { timeout: 10000 });
      await page.waitForTimeout(600);
    }
    if (shot.hover) await page.hover(shot.hover).catch(() => {});
    const file = path.join(OUT, `${shot.name}.png`);
    await page.screenshot({ path: file });
    const info = await page.evaluate(() => {
      const s = window.__BHL__?.state?.();
      return s
        ? {
            ready: s.ready, mode: s.mode, t: s.t, playing: s.playing, camera: s.camera, modal: s.modal,
            source: s.source, modeSource: s.modeSource, currentStage: s.currentStage,
            frames: s.frames, verdict: s.verdict,
            stage: s.stage ? { hand: s.stage.hand, handDynamic: s.stage.handDynamic, gearGLBs: s.stage.gearGLBs, env: s.stage.env, decor: s.stage.decor, decorFailed: s.stage.decorFailed, errors: s.stage.errors, render: s.stage.render, labels: s.stage.labels, cameraPos: s.stage.cameraPos } : null,
          }
        : null;
    });
    if (shot.name.includes('overview-1440x900') && shot.name.startsWith('dexterity')) {
      // also write state next to the dexterity shot for debugging
      fs.writeFileSync(path.join(OUT, 'state-dexterity.json'), JSON.stringify(info, null, 2));
    }
    console.log(`\n=== ${shot.name} ===`);
    console.log(JSON.stringify(info));
    // full-page dimension check
    const dims = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight }));
    if (dims.sw > dims.cw + 1) console.log(`  ! horizontal overflow: scrollWidth ${dims.sw} > clientWidth ${dims.cw}`);
    if (shotErrors.length) console.log('  errors:', shotErrors.join(' | ').slice(0, 1200));
    if (shotErrors.some((e) => e.startsWith('[pageerror]') || e.startsWith('[requestfailed]') || e.includes('console.error'))) failed++;
    errors.push(...shotErrors.map((e) => `${shot.name}: ${e}`));
  } catch (err) {
    failed++;
    console.log(`\n=== ${shot.name} FAILED ===\n${err.message}`);
    errors.push(`${shot.name}: ${err.message}`);
    try {
      await page.screenshot({ path: path.join(OUT, `FAILED-${shot.name}.png`) });
    } catch {}
  }
  await page.close();
}

await browser.close();
console.log(`\nDone. ${failed} shot(s) with hard errors. Screenshots → ${OUT}`);
if (errors.length) {
  fs.writeFileSync(path.join(OUT, 'console-log.txt'), errors.join('\n'));
  console.log(`Console log written (${errors.length} entries).`);
}
