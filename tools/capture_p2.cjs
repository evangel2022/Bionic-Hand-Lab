/**
 * P2 deterministic UI still + video capture (single-gear insertion mode).
 *
 *   node tools/capture_p2.cjs --stills
 *   node tools/capture_p2.cjs --video
 *
 * Drives the shipped UI only through URL hooks / window.__BHL__.
 * Hardware GPU (ANGLE/D3D11) is used; no scene or physics data is modified.
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('../web/node_modules/playwright-core');

const ROOT = path.resolve(__dirname, '..');
const BASE = process.env.BHL_URL || 'http://127.0.0.1:8765';
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MEDIA = path.join(ROOT, 'docs', 'media');
const FRAMES = path.join(ROOT, 'captures', 'p2_video_frames');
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

async function selectP2Tab(page) {
  const res = await page.evaluate(() => {
    const all = [...document.querySelectorAll('button, [role="tab"], a')];
    const t = all.find((e) => /P2/i.test(e.textContent || '') && /single|插入|insert/i.test(e.textContent || ''))
      || all.find((e) => /P2/i.test(e.textContent || ''));
    if (t) { t.click(); return t.textContent.trim().slice(0, 80); }
    return null;
  });
  return res;
}

async function openPage(browser, { t = 0, camera = 'overview', w = 1440, h = 900, evidence = false, scroll = 0, wait = 650 }) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  const qs = new URLSearchParams({ mode: 'p2', camera, paused: '1', t: String(t) });
  if (evidence) qs.set('evidence', '1');
  await page.goto(`${BASE}/?${qs.toString()}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => document.body.dataset.ready === '1' && document.querySelector('#boot')?.hidden === true, null, { timeout: 120000 });
  await sleep(350);
  if (evidence) {
    await page.evaluate(() => window.__BHL__?.openModal('evidence'));
    await sleep(650);
    const tab = await selectP2Tab(page);
    console.log('  evidence tab:', tab);
    if (scroll) {
      await page.evaluate((y) => {
        const m = document.querySelector('.modal');
        if (m) m.scrollTop = y;
      }, scroll);
      await sleep(300);
    }
  }
  await sleep(wait);
  return { page, errors };
}

async function stills(browser) {
  fs.mkdirSync(MEDIA, { recursive: true });
  const specs = [
    ['p2-grasp-pin-extended-1440.png', { t: 3.72, camera: 'hand' }],
    ['p2-flat-lift-1440.png', { t: 6.15, camera: 'hand' }],
    ['p2-above-shaft-1440.png', { t: 7.9, camera: 'transport' }],
    ['p2-stage-deployed-1440.png', { t: 8.62, camera: 'transport' }],
    ['p2-insertion-1440.png', { t: 9.74, camera: 'mesh' }],
    ['p2-release-1440.png', { t: 12.3, camera: 'hand' }],
    ['p2-final-1440.png', { t: 13.3, camera: 'mesh' }],
    ['p2-final-overview-1440.png', { t: 13.3, camera: 'overview' }],
    ['p2-evidence-1440.png', { t: 13.3, camera: 'mesh', evidence: true }],
    ['p2-evidence-front-1440.png', { t: 10.0, camera: 'mesh', evidence: true, scroll: 700 }],
    ['p2-evidence-formal-1440.png', { t: 10.0, camera: 'mesh', evidence: true, scroll: 1500 }],
    ['p2-evidence-faults-1440.png', { t: 10.0, camera: 'mesh', evidence: true, scroll: 2400 }],
    ['p2-insertion-1280.png', { t: 9.74, camera: 'mesh', w: 1280, h: 720 }],
  ];
  for (const [name, spec] of specs) {
    const { page, errors } = await openPage(browser, spec);
    const st = await page.evaluate(() => window.__BHL__?.state?.());
    if (errors.length) console.log('  page errors:', errors.slice(0, 3));
    const modal = await page.evaluate(() => {
      const m = document.querySelector('.modal');
      return m ? { scrollHeight: m.scrollHeight, clientHeight: m.clientHeight, scrollTop: m.scrollTop } : null;
    });
    console.log(`still ${name} mode=${st?.mode} t=${st?.t} cam=${st?.camera} modal=${st?.modal} source=${st?.source}`, modal ? `modal ${modal.scrollTop}/${modal.scrollHeight}` : '');
    await page.screenshot({ path: path.join(MEDIA, name), type: 'png' });
    await page.close();
  }
}

function bodyPlan(bt) {
  // body seconds 0..39
  if (bt < 4) return { cam: 'overview', t: 0.5 + (bt / 4) * 2.8 };
  if (bt < 8) return { cam: 'hand', t: 3.3 + ((bt - 4) / 4) * 1.45 };
  if (bt < 12) return { cam: 'hand', t: 4.85 + ((bt - 8) / 4) * 1.5 };
  if (bt < 16) return { cam: 'transport', t: 6.45 + ((bt - 12) / 4) * 1.45 };
  if (bt < 20) return { cam: 'transport', t: 7.95 + ((bt - 16) / 4) * 0.8 };
  if (bt < 25) return { cam: 'mesh', t: 8.9 + ((bt - 20) / 5) * 1.5 };
  if (bt < 29) return { cam: 'hand', t: 10.55 + ((bt - 25) / 4) * 2.1 };
  if (bt < 34.5) return { cam: 'mesh', t: 13.2, evidence: true };
  return { cam: 'overview', t: 12.9 + ((bt - 34.5) / 4.5) * 0.8 };
}

async function video(browser) {
  fs.mkdirSync(FRAMES, { recursive: true });
  for (const f of fs.readdirSync(FRAMES)) fs.unlinkSync(path.join(FRAMES, f));
  const BODY_S = 39.0;
  const n = Math.round(BODY_S * FPS);
  let cam = null, evidence = false, evScroll = -1;
  const opened = await openPage(browser, { t: 0.5, camera: 'overview', wait: 3200 });
  const page = opened.page;
  const errs = opened.errors;
  console.log('video page ready', await page.evaluate(() => window.__BHL__.state().source));
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const bt = i / FPS;
    const p = bodyPlan(bt);
    if (cam !== p.cam) {
      await page.evaluate((c) => window.__BHL__.setCamera(c), p.cam);
      await sleep(450);
      cam = p.cam;
    }
    if (p.evidence && !evidence) {
      await page.evaluate(() => window.__BHL__.openModal('evidence'));
      await sleep(800);
      await selectP2Tab(page);
      await sleep(350);
      evidence = true;
    }
    if (!p.evidence && evidence) {
      await page.evaluate(() => window.__BHL__.closeModal());
      await sleep(450);
      evidence = false;
      evScroll = -1;
    }
    let scroll = undefined;
    if (p.evidence) {
      const frac = Math.max(0, Math.min(1, (bt - 29) / 5.5));
      scroll = frac < 0.34 ? 0 : frac < 0.67 ? 0.34 : 0.67;
    }
    await page.evaluate(({ t, scrollFrac }) => {
      window.__BHL__.seek(t);
      const m = document.querySelector('.modal');
      if (m && typeof scrollFrac === 'number') m.scrollTop = scrollFrac * Math.max(0, m.scrollHeight - m.clientHeight);
    }, { t: p.t, scrollFrac: scroll });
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
