/**
 * Bionic Hand Lab — deterministic UI still + video capture.
 *
 * Uses the locally installed playwright-core with system Google Chrome (headless,
 * SwiftShader WebGL) against the running FastAPI server (default :8765).
 *
 *   node tools/capture_media.cjs --stills
 *   node tools/capture_media.cjs --video
 *
 * Stills land in docs/media/. Video frames are written to captures/video_frames and
 * encoded by tools/encode_video.py (imageio-ffmpeg). No physics is modified; only
 * the UI is driven through window.__BHL__ / URL query hooks.
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('../web/node_modules/playwright-core');

const ROOT = path.resolve(__dirname, '..');
const BASE = process.env.BHL_URL || 'http://127.0.0.1:8765';
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MEDIA = path.join(ROOT, 'docs', 'media');
const FRAMES = path.join(ROOT, 'captures', 'video_frames');
const FPS = 15;
const args = new Set(process.argv.slice(2));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function launch() {
  return chromium.launch({
    executablePath: CHROME,
    headless: true,
    // Use the machine's hardware GPU through ANGLE/D3D11 when available. Forcing
    // SwiftShader is only a fallback for GPU-less CI and is ~35x slower per frame.
    args: ['--disable-dev-shm-usage', '--hide-scrollbars', '--ignore-gpu-blocklist', '--enable-gpu-rasterization'],
  });
}

async function openPage(browser, { mode = 'meshing', t = 0, camera = 'overview', w = 1440, h = 900, evidence = false, paused = true, wait = 3600 }) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  const qs = new URLSearchParams({ mode, camera, paused: paused ? '1' : '0', t: String(t) });
  if (evidence) qs.set('evidence', '1');
  await page.goto(`${BASE}/?${qs.toString()}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => document.body.dataset.ready === '1' && document.querySelector('#boot')?.hidden === true, null, { timeout: 120000 });
  await sleep(350);
  await sleep(wait);
  return { page, errors };
}

async function stills(browser) {
  fs.mkdirSync(MEDIA, { recursive: true });
  const specs = [
    ['ui-meshing-1440.png', { mode: 'meshing', t: 8.6, camera: 'mesh', w: 1440, h: 900 }],
    ['ui-meshing-overview-1440.png', { mode: 'meshing', t: 6.8, camera: 'overview', w: 1440, h: 900 }],
    ['ui-dexterity-1440.png', { mode: 'dexterity', t: 3.4, camera: 'hand', w: 1440, h: 900 }],
    ['ui-dexterity-front-1440.png', { mode: 'dexterity', t: 3.4, camera: 'mesh', w: 1440, h: 900 }],
    ['ui-dexterity-overview-1440.png', { mode: 'dexterity', t: 3.4, camera: 'overview', w: 1440, h: 900 }],
    ['ui-evidence-1440.png', { mode: 'dexterity', t: 3.4, camera: 'hand', w: 1440, h: 900, evidence: true }],
    ['ui-meshing-1280.png', { mode: 'meshing', t: 8.6, camera: 'mesh', w: 1280, h: 720 }],
    ['ui-dexterity-1280.png', { mode: 'dexterity', t: 3.4, camera: 'hand', w: 1280, h: 720 }],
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
  // bt is body video time in seconds (0..38)
  if (bt < 4.5) return { mode: 'meshing', cam: 'overview', t: 0.3 + (bt / 4.5) * 4.7, evidence: false };
  if (bt < 9.5) return { mode: 'meshing', cam: 'mesh', t: 5.0 + ((bt - 4.5) / 5.0) * 4.0, evidence: false };
  if (bt < 12.5) return { mode: 'meshing', cam: 'overview', t: 9.0 + ((bt - 9.5) / 3.0) * 1.8, evidence: false };
  if (bt < 14.5) return { mode: 'dexterity', cam: 'overview', t: ((bt - 12.5) / 2.0) * 1.5, evidence: false };
  if (bt < 18.5) return { mode: 'dexterity', cam: 'hand', t: 0.8 + ((bt - 14.5) / 4.0) * 2.2, evidence: false };
  if (bt < 23.5) return { mode: 'dexterity', cam: 'mesh', t: 2.0 + ((bt - 18.5) / 5.0) * 2.4, evidence: false };
  if (bt < 27.0) return { mode: 'dexterity', cam: 'hand', t: 4.4 + ((bt - 23.5) / 3.5) * 2.4, evidence: false };
  if (bt < 29.0) return { mode: 'dexterity', cam: 'overview', t: 6.8 + ((bt - 27.0) / 2.0) * 1.2, evidence: false };
  if (bt < 34.5) return { mode: 'dexterity', cam: 'hand', t: 3.4, evidence: true, scroll: bt >= 31.4 ? 430 : 0 };
  return { mode: 'meshing', cam: 'overview', t: 9.4 + ((bt - 34.5) / 3.5) * 1.4, evidence: false };
}

async function video(browser) {
  fs.mkdirSync(FRAMES, { recursive: true });
  for (const f of fs.readdirSync(FRAMES)) fs.unlinkSync(path.join(FRAMES, f));
  const BODY_S = 38.0;
  const n = Math.round(BODY_S * FPS);
  let mode = null, cam = null, evidence = false;
  let page;
  // Start in meshing overview, paused.
  let opened = await openPage(browser, { mode: 'meshing', t: 0.3, camera: 'overview', wait: 4500 });
  page = opened.page;
  const errs = opened.errors;
  console.log('video page ready', await page.evaluate(() => window.__BHL__.state().source));
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const bt = i / FPS;
    const p = bodyPlan(bt);
    if (mode !== p.mode) {
      await page.evaluate((m) => window.__BHL__.setMode(m), p.mode);
      await sleep(1700);
      await page.evaluate((c) => window.__BHL__.setCamera(c), p.cam);
      await sleep(450);
      mode = p.mode; cam = p.cam;
      if (p.evidence) {
        await page.evaluate(() => window.__BHL__.openModal('evidence'));
        await sleep(900);
        evidence = true;
      }
    } else if (cam !== p.cam) {
      await page.evaluate((c) => window.__BHL__.setCamera(c), p.cam);
      await sleep(500);
      cam = p.cam;
    }
    if (p.evidence && !evidence) {
      await page.evaluate(() => window.__BHL__.openModal('evidence'));
      await sleep(800);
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
