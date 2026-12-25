/**
 * P1.5 deterministic UI still + video capture (retractable locating pin mode).
 *
 *   node tools/capture_p15.cjs --stills
 *   node tools/capture_p15.cjs --video
 *
 * Drives the shipped UI only through window.__BHL__ / URL hooks. Hardware GPU
 * (ANGLE/D3D11) is used when available; no physics or scene content is modified.
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('../web/node_modules/playwright-core');

const ROOT = path.resolve(__dirname, '..');
const BASE = process.env.BHL_URL || 'http://127.0.0.1:8765';
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MEDIA = path.join(ROOT, 'docs', 'media');
const FRAMES = path.join(ROOT, 'captures', 'p15_video_frames');
const FPS = 15;
const args = new Set(process.argv.slice(2));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function launch() {
  return chromium.launch({
    executablePath: CHROME,
    headless: true,
    args: ['--disable-dev-shm-usage', '--hide-scrollbars', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'],
  });
}

async function openPage(browser, { t = 0, camera = 'overview', w = 1440, h = 900, evidence = false, wait = 700 }) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  const qs = new URLSearchParams({ mode: 'p15', camera, paused: '1', t: String(t) });
  if (evidence) qs.set('evidence', '1');
  await page.goto(`${BASE}/?${qs.toString()}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => document.body.dataset.ready === '1' && document.querySelector('#boot')?.hidden === true, null, { timeout: 120000 });
  await sleep(350);
  if (evidence) {
    await page.evaluate(() => window.__BHL__?.openModal('evidence'));
    await sleep(650);
  }
  await sleep(wait);
  return { page, errors };
}

async function stills(browser) {
  fs.mkdirSync(MEDIA, { recursive: true });
  const specs = [
    ['p15-grasp-pin-extended-1440.png', { t: 3.68, camera: 'hand' }],
    ['p15-pin-retracting-1440.png', { t: 4.18, camera: 'hand' }],
    ['p15-pin-released-1440.png', { t: 4.62, camera: 'hand' }],
    ['p15-free-lift-1440.png', { t: 5.62, camera: 'hand' }],
    ['p15-free-lift-detail-1440.png', { t: 5.62, camera: 'mesh' }],
    ['p15-overview-lift-1440.png', { t: 5.62, camera: 'overview' }],
    ['p15-transport-hold-1440.png', { t: 9.95, camera: 'transport' }],
    ['p15-transport-hold-detail-1440.png', { t: 9.95, camera: 'mesh' }],
    ['p15-overview-hold-1440.png', { t: 9.95, camera: 'overview' }],
    ['p15-evidence-1440.png', { t: 10.2, camera: 'transport', evidence: true }],
    ['p15-transport-hold-1280.png', { t: 9.95, camera: 'transport', w: 1280, h: 720 }],
  ];
  for (const [name, spec] of specs) {
    const { page, errors } = await openPage(browser, spec);
    const st = await page.evaluate(() => window.__BHL__?.state?.());
    if (errors.length) console.log('  page errors:', errors.slice(0, 3));
    console.log(`still ${name} mode=${st?.mode} t=${st?.t} cam=${st?.camera} modal=${st?.modal} source=${st?.source}`);
    await page.screenshot({ path: path.join(MEDIA, name), type: 'png' });
    await page.close();
  }
}

function bodyPlan(bt) {
  // bt = body video seconds (0..39)
  if (bt < 5) return { cam: 'overview', t: 0.4 + (bt / 5) * 3.2, evidence: false };
  if (bt < 9) return { cam: 'hand', t: 3.35 + ((bt - 5) / 4) * 1.25, evidence: false };
  if (bt < 13) return { cam: 'mesh', t: 4.4 + ((bt - 9) / 4) * 1.5, evidence: false };
  if (bt < 16.5) return { cam: 'hand', t: 5.4 + ((bt - 13) / 3.5) * 1.5, evidence: false };
  if (bt < 21) return { cam: 'overview', t: 6.6 + ((bt - 16.5) / 4.5) * 2.6, evidence: false };
  if (bt < 25) return { cam: 'transport', t: 9.1 + ((bt - 21) / 4) * 1.3, evidence: false };
  if (bt < 29) return { cam: 'hand', t: 9.4 + ((bt - 25) / 4) * 1.25, evidence: false };
  if (bt < 34) {
    const scroll = bt < 30.4 ? 0 : bt < 31.6 ? 700 : bt < 32.8 ? 1250 : 1750;
    return { cam: 'hand', t: 10.2, evidence: true, scroll };
  }
  return { cam: 'overview', t: 8.5 + ((bt - 34) / 5) * 2.4, evidence: false };
}

async function video(browser) {
  fs.mkdirSync(FRAMES, { recursive: true });
  for (const f of fs.readdirSync(FRAMES)) fs.unlinkSync(path.join(FRAMES, f));
  const BODY_S = 39.0;
  const n = Math.round(BODY_S * FPS);
  let cam = null, evidence = false;
  const opened = await openPage(browser, { t: 0.4, camera: 'overview', wait: 3500 });
  const page = opened.page;
  const errs = opened.errors;
  console.log('video page ready', await page.evaluate(() => window.__BHL__.state().source));
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const bt = i / FPS;
    const p = bodyPlan(bt);
    if (cam !== p.cam) {
      await page.evaluate((c) => window.__BHL__.setCamera(c), p.cam);
      await sleep(500);
      cam = p.cam;
    }
    if (p.evidence && !evidence) {
      await page.evaluate(() => window.__BHL__.openModal('evidence'));
      await sleep(900);
      evidence = true;
    }
    if (!p.evidence && evidence) {
      await page.evaluate(() => window.__BHL__.closeModal());
      await sleep(500);
      evidence = false;
    }
    await page.evaluate(({ t, scroll }) => {
      window.__BHL__.seek(t);
      const m = document.querySelector('.modal');
      if (m && typeof scroll === 'number') m.scrollTop = scroll;
    }, { t: p.t, scroll: p.scroll });
    await sleep(70);
    await page.screenshot({ path: path.join(FRAMES, `f_${String(i).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 88 });
    if (i % 30 === 0) {
      const st = await page.evaluate(() => window.__BHL__.state());
      console.log(`frame ${i}/${n} bt=${bt.toFixed(1)} mode=${st.mode} cam=${st.camera} t=${st.t} modal=${st.modal} elapsed=${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
  }
  if (evidence) await page.evaluate(() => window.__BHL__.closeModal());
  if (errs.length) console.log('page errors during video:', errs.slice(0, 5));
  await page.close();
  console.log('frames done:', n);
}

(async () => {
  const browser = await launch();
  try {
    if (!args.has('--video') || args.has('--stills')) await stills(browser);
    if (args.has('--video')) await video(browser);
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
