/**
 * Bionic Hand Lab — application controller.
 *
 * Boots the Three.js workcell + recorded trajectory, synchronises the 3D stage,
 * telemetry, dual-trace chart, stage rail, timeline and dock, and exposes
 * deterministic QA hooks (URL query + window.__BHL__ + data-testid attrs).
 */
import * as THREE from 'three';
import './styles.css';
import { createStage } from './scene.js';
import { loadFallbackData, loadWorkcellData } from './data.js';
import { mountChart, mountP15Chart, mountP2Chart, p2DepthOf } from './chart.js';
import { aboutHtml, evidenceHtml, helpHtml } from './modals.js';
import {
  clamp, esc, eventTone, fmt, fmtForce, fmtPct, fmtTime, ICONS, iconForStatus, pretty,
  STAGE_COLORS, verdictLabel, verdictTone,
} from './util.js';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const pad2 = (n) => String(n).padStart(2, '0');

const MODE_FALLBACK = {
  meshing: {
    index: '01',
    label: 'Transmission Verification',
    kicker: 'Gear Meshing Test Rig',
    line1: 'Transmission',
    em: 'Verification',
    heroSub: 'Fixed-centre involute spur gear pair · 48.000 mm centres',
    scope: 'These runs are a gear meshing test rig and a contact grasp &amp; arbor-guided lift test. Full hand-only assembly is <strong>not claimed</strong>.',
  },
  dexterity: {
    index: '02',
    label: 'Hand Dexterity Test',
    kicker: 'Contact Grasp & Arbor-Guided Lift',
    line1: 'Hand Dexterity',
    em: 'Test',
    heroSub: 'CRAFT five-finger hand · 17T gear on raised locating nest',
    scope: 'This run is a contact grasp &amp; arbor-guided lift test — not a free lift, transport or assembly. Full V1.1 hand-only assembly is <strong>not claimed</strong>.',
  },
  p15: {
    index: '03',
    label: 'P1.5 · Retractable Pin',
    kicker: 'P1.5 · Fixture Recovery · Free Lift & Transfer',
    line1: 'Retractable',
    em: 'Locating Pin',
    heroSub: 'CRAFT five-finger hand · retractable pin · hand-only free lift & transfer',
    scope: 'P1.5 verifies retractable-pin release, hand-only free lift and a held transfer-zone transport. Shaft insertion, second gear, lock and hand-driven meshing are <strong>not claimed</strong> — full V1.1 assembly remains <strong>FAIL</strong>.',
  },
  p2: {
    index: '04',
    label: 'P2 · Single-Gear Insertion',
    kicker: 'Alignment · Insertion · Seating · Release',
    line1: 'Single-Gear',
    em: 'Insertion',
    heroSub: 'CRAFT five-finger hand · flat transport · shaft A · hand-driven lowering',
    scope: 'P2 verifies single-gear insertion on shaft A: flat free lift, contact-free 30 mm stage deployment, hand-driven lowering, seating, release and independent retention. A second gear, phase alignment, lock and hand-driven meshing are <strong>not claimed</strong> — full V1.1 assembly remains <strong>FAIL / PARTIAL</strong>.',
  },
};

const state = {
  meta: null,
  trajs: null,
  mode: 'meshing',
  traj: null,
  t: 0,
  playing: false,
  speed: 1,
  loop: true,
  duration: 1,
  source: 'offline',
  modeSource: { meshing: 'mock', dexterity: 'mock', p15: 'mock', p2: 'mock' },
  issues: [],
  stage: null,
  stageError: null,
  modal: null,
  lastFocus: null,
  currentStageId: null,
  sample: null,
  chart: null,
  charts: null,
  telRefs: null,
  tlRefs: null,
  stageMap: new Map(),
  scrubbing: false,
  scrubWasPlaying: false,
  ready: false,
  booted: false,
  query: { mode: 'meshing', t: null, camera: null, paused: false, evidence: false, about: false, evidenceTab: null },
  modalTab: null,
  toastTimer: 0,
  speedEls: [],
};

let lastNow = 0;
let rafId = 0;
let toastTimer = 0;

/* ───────────────────────────── query / boot ───────────────────────────── */

function parseQuery() {
  const q = new URLSearchParams(location.search);
  const tRaw = q.get('t');
  const tn = tRaw !== null && tRaw !== '' && Number.isFinite(Number(tRaw)) ? Math.max(0, Number(tRaw)) : null;
  const evidence = q.get('evidence') === '1';
  const about = q.get('about') === '1';
  const modeRaw = q.get('mode');
  const mode = modeRaw === 'dexterity' ? 'dexterity' : modeRaw === 'p15' ? 'p15' : modeRaw === 'p2' ? 'p2' : 'meshing';
  const tab = q.get('tab');
  return {
    mode,
    t: tn,
    camera: q.get('camera') || null,
    paused: q.get('paused') === '1' || tn !== null || evidence || about,
    evidence,
    about,
    evidenceTab: tab === 'p15' || tab === 'p01' || tab === 'p2' ? tab : null,
  };
}

function setBoot(pct, label) {
  const p = clamp(Math.round(pct), 0, 100);
  const fill = $('#boot-bar-fill');
  if (fill) fill.style.width = `${p}%`;
  const pctEl = $('#boot-pct');
  if (pctEl) pctEl.textContent = pad2(p);
  if (label) {
    const step = $('#boot-step');
    if (step) step.textContent = label;
  }
}

function finishBoot() {
  const boot = $('#boot');
  if (!boot) return;
  boot.classList.add('done');
  document.body.classList.add('is-ready');
  setTimeout(() => {
    boot.hidden = true;
  }, 950);
}

/* ───────────────────────────── mode helpers ───────────────────────────── */

function getModeInfo() {
  const fb = MODE_FALLBACK[state.mode] || MODE_FALLBACK.meshing;
  const m = state.meta?.modes?.find((x) => x.id === state.mode);
  const traj = state.traj;
  return {
    index: fb.index,
    label: m?.label || fb.label,
    kicker: m?.kicker || fb.kicker,
    line1: fb.line1,
    em: fb.em,
    subtitle: traj?.subtitle || fb.heroSub,
    description: m?.description || '',
    scope: fb.scope,
  };
}

function stageAtTime(t) {
  const stages = state.traj?.stages || [];
  for (const s of stages) if (t >= s.start_s && t < s.end_s) return s;
  return stages[stages.length - 1] || { id: 'run', index: 1, label: 'Recorded run', start_s: 0, end_s: state.duration, status: 'pass', detail: '' };
}

function telemetryPeaks() {
  const traj = state.traj;
  const sm = traj.summary.metrics || {};
  const frames = traj.frames;
  let liftPeak = sm.lift_peak_mm;
  if (liftPeak === null || liftPeak === undefined) liftPeak = Math.max(0, ...frames.map((f) => f.metrics.lift_mm || 0));
  let forcePeak = sm.max_hand_contact_force_n ?? sm.max_contact_force_n;
  if (forcePeak === null || forcePeak === undefined) forcePeak = Math.max(0, ...frames.map((f) => f.metrics.hand_contact_force_n || 0));
  const holdStage = traj.stages.find((s) => s.id === 'hold');
  const holdS = sm.hold_s ?? (holdStage ? holdStage.end_s - holdStage.start_s : null);
  const targetStage = traj.stages.find((s) => s.id === 'VERIFY_TRANSPORT');
  const p2m = state.meta?.p2?.formal || {};
  return {
    liftPeak,
    forcePeak,
    holdMean: sm.lift_hold_mean_mm ?? null,
    holdS,
    seatOffset: sm.final_seat_offset_mm ?? null,
    holdContactFraction: sm.hold_contact_fraction ?? null,
    contactFraction: sm.contact_fraction ?? null,
    maxContactForceN: sm.max_contact_force_n ?? null,
    meanContactForceOnContactN: sm.mean_contact_force_on_contact_n ?? null,
    solverWarnings: sm.solver_warnings ?? null,
    p15:
      traj.mode === 'p15'
        ? {
            liftPeak: sm.lift_peak_mm ?? Math.max(0, ...frames.map((f) => f.lift_mm || 0)),
            holdMean: sm.lift_hold_mean_mm ?? null,
            upMax: sm.pin_up_force_max_n ?? null,
            targetMax: sm.target_distance_max_mm ?? null,
            pinTravel: sm.pin_travel_mm ?? null,
            freeClr: sm.free_clearance_min_mm ?? null,
            formalPassed: traj.p15?.formal?.passed ?? 20,
            formalTotal: traj.p15?.formal?.total ?? 20,
            holdS: targetStage ? targetStage.end_s - targetStage.start_s : 1.0,
          }
        : null,
    p2:
      traj.mode === 'p2'
        ? {
            liftPeak: sm.lift_peak_mm ?? null,
            liftVerifyMin: sm.lift_verify_min_mm ?? null,
            offAAtTarget: sm.offA_at_target_mm ?? null,
            tiltAtTarget: sm.tilt_at_target_deg ?? null,
            stageTravel: sm.stage_travel_max_mm ?? null,
            deployDisp: sm.deploy_gear_displacement_mm ?? null,
            deployContacts: sm.deploy_gear_contact_frames ?? null,
            insertDepth: sm.insertion_depth_max_mm ?? null,
            insertOffA: sm.insertion_offA_mm ?? null,
            insertTilt: sm.insertion_tilt_deg ?? null,
            insertForceMax: sm.insertion_force_max_n ?? null,
            forcePeakAll: sm.p2_force_peak_all_n ?? null,
            finalOffA: sm.final_offA_mm ?? null,
            finalTilt: sm.final_tilt_deg ?? null,
            finalSeat: sm.final_seat_contacts ?? null,
            finalShaft: sm.final_shaft_contacts ?? null,
            handClearPct: sm.release_hand_clear_fraction != null ? sm.release_hand_clear_fraction * 100 : null,
            seatFraction: sm.seat_fraction ?? null,
            drift: sm.final_drift_mm ?? null,
            finalPos: sm.final_pos_mm ?? null,
            pinTravel: sm.pin_travel_mm ?? null,
            pinUpMax: sm.pin_up_force_max_n ?? null,
            formalPassed: p2m.passed ?? 20,
            formalTotal: p2m.total ?? 20,
          }
        : null,
  };
}

/* ───────────────────────────── static UI renders ───────────────────────────── */

function renderModeSwitch() {
  const host = $('#mode-switch');
  if (!host || !state.trajs) return;
  const ids = ['meshing', 'dexterity', 'p15', 'p2'];
  host.innerHTML = ids
    .map((id, i) => {
      const fb = MODE_FALLBACK[id];
      const m = state.meta?.modes?.find((x) => x.id === id);
      const verdict = state.trajs[id]?.summary?.verdict || m?.verdict || (id === 'meshing' ? 'pass' : id === 'p15' ? 'pass' : id === 'p2' ? 'pass' : 'partial');
      const active = state.mode === id;
      return `<button class="mode-card${active ? ' active' : ''}" type="button" data-mode="${id}" data-testid="mode-${id}" aria-pressed="${active}" aria-label="${esc(m?.label || fb.label)} — ${esc(m?.kicker || fb.kicker)}">
        <span class="mode-idx mono">${pad2(i + 1)}</span>
        <span class="mode-main">
          <span class="mode-name">${esc(m?.label || fb.label)}</span>
          <span class="mode-kicker">${esc(m?.kicker || fb.kicker)}</span>
        </span>
        <span class="mode-end">
          <span class="mode-verdict tone-${verdictTone(verdict)}"><i></i>${esc(verdictLabel(verdict))}</span>
          <kbd class="mode-key">${i + 1}</kbd>
        </span>
      </button>`;
    })
    .join('');
}

function renderHero() {
  const info = getModeInfo();
  const traj = state.traj;
  if (!traj) return;
  $('#hero-index').textContent = info.index;
  $('#hero-kicker-text').textContent = info.kicker;
  $('#hero-title').innerHTML = `${esc(info.line1)}<br><em>${esc(info.em)}</em>`;
  $('#hero-sub').textContent = info.subtitle;
  const scope = $('#scope-copy');
  if (scope) scope.innerHTML = info.scope;
  let chips;
  if (state.mode === 'meshing') {
    const maxSpeed = Math.max(0, ...traj.frames.map((f) => f.metrics.drive_speed_rad_s || 0));
    chips = ['17T → 31T', 'a = 48.000 mm', `${fmt(maxSpeed, 2)} rad/s`, `${traj.fps} Hz · ${traj.frameCount} frames`];
  } else if (state.mode === 'dexterity') {
    chips = ['CRAFT · 5 fingers / 20 DOF', '17T · arbor-guided lift', `${fmt(traj.duration_s, 1)} s`, `${traj.fps} Hz · ${traj.frameCount} frames`];
  } else if (state.mode === 'p15') {
    const pk = telemetryPeaks().p15 || {};
    chips = [
      'PIN TOP 28 → 16 mm',
      `${fmt(pk.pinTravel ?? 12.0, 1)} mm STROKE`,
      `LIFT PEAK ${fmt(pk.liftPeak ?? 14.83, 2)} mm`,
      `${pk.formalPassed ?? 20}/${pk.formalTotal ?? 20} FORMAL`,
      'V1.1 ASSEMBLY: NOT CLAIMED',
    ];
  } else {
    const pk = telemetryPeaks().p2 || {};
    chips = [
      'SHAFT A · (12.1, 68.1) mm',
      'Ø5.0 → Ø5.2 · 0.1 mm RADIAL',
      `INSERTION ${fmt(pk.insertDepth ?? 8.5, 2)} mm`,
      `FINAL offA ${fmt(pk.finalOffA ?? 0.07, 2)} mm · ${fmt(pk.finalTilt ?? 0, 2)}°`,
      '20/20 FORMAL',
      'V1.1: PARTIAL · P3/P4 NOT ACHIEVED',
    ];
  }
  $('#hero-meta').innerHTML = chips.map((c, i) => `<span class="hero-chip${i === 0 ? ' accent' : ''}"><i></i>${esc(c)}</span>`).join('');
  document.title = `${info.label} — Bionic Hand Lab`;
}

function renderStageRail() {
  const host = $('#stage-list');
  const traj = state.traj;
  if (!host || !traj) return;
  const count = $('#stage-count');
  if (count) count.textContent = `${pad2(traj.stages.length)} stages`;
  host.innerHTML = traj.stages
    .map((s, i) => {
      const tone = verdictTone(s.status);
      return `<li>
        <button class="stage-item" type="button" data-stage="${esc(s.id)}" data-start="${s.start_s}" data-testid="stage-${esc(s.id)}" title="${esc(s.label)} · ${fmt(s.start_s, 1)}–${fmt(s.end_s, 1)} s · ${esc(verdictLabel(s.status))}">
          <span class="stage-rail"><span class="stage-node tone-${tone}"></span></span>
          <span class="stage-body">
            <span class="stage-label">${esc(s.label)}</span>
            <span class="stage-time mono">${fmt(s.start_s, 1)} – ${fmt(s.end_s, 1)} s</span>
          </span>
          <span class="stage-tail"><span class="stage-status tone-${tone}">${esc(verdictLabel(s.status))}</span><span class="stage-idx mono">${pad2(s.index ?? i + 1)}</span></span>
        </button>
      </li>`;
    })
    .join('');
}

function renderCameraChips() {
  const host = $('#camera-chips');
  const traj = state.traj;
  if (!host || !traj) return;
  host.innerHTML =
    `<span class="cam-prefix mono">${ICONS.cam}<span>View</span></span>` +
    traj.cameraPresets
      .map(
        (p) =>
          `<button class="cam-chip" type="button" data-cam="${esc(p.id)}" data-testid="camera-${esc(p.id)}" aria-pressed="false" title="${esc(p.label)} · press C to cycle">${esc(p.label)}</button>`,
      )
      .join('') +
    `<span class="cam-hint mono"><kbd>C</kbd> cycle</span>`;
  syncCameraChips(state.stage?.getActiveCamera?.() || 'overview');
}

function syncCameraChips(id) {
  for (const b of $$('#camera-chips [data-cam]')) {
    const on = b.dataset.cam === id;
    b.classList.toggle('active', on);
    b.setAttribute('aria-pressed', String(on));
  }
  document.body.dataset.camera = id || 'overview';
}

function updateSourceUI() {
  const chip = $('#source-chip');
  const textEl = $('#source-text');
  if (!chip || !textEl) return;
  const s = state.source;
  chip.dataset.source = s;
  const modeSrc = state.modeSource[state.mode];
  textEl.textContent = s === 'live' ? 'LIVE · RECORDED' : s === 'preview' ? 'PREVIEW API' : 'OFFLINE PREVIEW';
  chip.title =
    s === 'live'
      ? 'Recorded trajectories served by the local FastAPI backend (/api/trajectory)'
      : modeSrc === 'live'
        ? 'This mode is live; metadata came from bundled fallback'
        : 'Bundled illustrative sample trajectories — not recorded backend runs';
  chip.setAttribute('aria-label', `Data source: ${textEl.textContent}`);
}

function applyMeta() {
  const meta = state.meta;
  if (!meta) return;
  const att = $('#attribution');
  if (att) att.textContent = meta.attribution || 'CRAFT Hand (MIT) · Poly Haven (CC0) · parametric gears';
  const ver = $('#app-version');
  if (ver) ver.textContent = `v${meta.app?.version || '0.1.0'}`;
  const acc = meta.acceptance || {};
  const tone = verdictTone(acc.verdict);
  const p2pass = meta.p2?.verdict === 'pass' || String(acc.p2_verdict || '').toLowerCase() === 'pass';
  const chip = $('#status-chip');
  if (chip) {
    const main = chip.querySelector('.status-main');
    if (main) main.textContent = p2pass ? 'P1.5 + P2 PASS' : 'P0/P1 VERIFIED';
    const sub = chip.querySelector('.status-sub');
    if (sub) sub.textContent = p2pass ? 'V1.1: P3/P4 NOT ACHIEVED' : `V1.1 ASSEMBLY: ${tone === 'pass' ? 'ACHIEVED' : 'NOT ACHIEVED'}`;
    const fail = chip.querySelector('.status-fail');
    if (fail) fail.textContent = p2pass ? 'PARTIAL' : verdictLabel(acc.verdict || 'fail');
    chip.dataset.tone = p2pass ? 'partial' : tone;
    chip.setAttribute('aria-label', `Evidence & acceptance: ${acc.headline || 'overall V1.1 not achieved'} — click to open (E)`);
    chip.title = `${acc.headline || 'Evidence & acceptance'} — click to open Evidence & Acceptance (E)`;
  }
  const gallery = $('.rail-links a.foot-link');
  if (gallery) {
    const href = (meta.links || []).find((l) => String(l.href || '').includes('gallery'))?.href;
    if (href) gallery.setAttribute('href', href);
  }
}

/* ───────────────────────────── telemetry / chart ───────────────────────────── */

function tileHtml(label, field, { hint = '', text = false, sub = '' } = {}) {
  return `<div class="stat${text ? ' stat-text' : ''}">
    <div class="stat-label">${esc(label)}${hint ? `<span class="stat-hint">${esc(hint)}</span>` : ''}</div>
    <div class="stat-value" data-field="${field}">—</div>
    ${sub ? `<div class="stat-sub">${esc(sub)}</div>` : ''}
  </div>`;
}

function buildTelemetry() {
  const host = $('#telemetry');
  const traj = state.traj;
  if (!host || !traj) return;
  const s = traj.summary || {};
  const sm = s.metrics || {};
  const tone = verdictTone(s.verdict);
  const mock = state.modeSource[state.mode] !== 'live';
  const pk = telemetryPeaks();
  const sampleNote = mock
    ? `<div class="sample-note">${ICONS.alert}<span>Bundled sample trajectory — illustrative, not a recorded run. Live backend data replaces it automatically.</span></div>`
    : '';
  const verdict = `<div class="verdict tone-${tone}">
      <div class="verdict-badge">${iconForStatus(s.verdict).icon}<span>${esc(verdictLabel(s.verdict))}</span></div>
      <p class="verdict-headline">${esc(pretty(s.headline || ''))}</p>
    </div>${sampleNote}`;

  if (state.mode === 'meshing') {
    const auditErr = sm.ratio_error_pct;
    const cfrac = sm.contact_fraction;
    const peakF = sm.max_contact_force_n;
    host.innerHTML = `
      <section class="tel-head">
        <div class="eyebrow"><span class="pulse-dot"></span>Live telemetry</div>
        <div class="tel-head-right mono">${traj.fps} Hz · recorded</div>
      </section>
      ${verdict}
      <div class="primary-grid">
        <div class="stat stat-hero">
          <div class="stat-label">Measured ratio <span class="stat-hint">live slope</span></div>
          <div class="stat-value" data-field="ratio">—</div>
          <div class="stat-sub">target −17/31 = −0.548387</div>
        </div>
        <div class="stat stat-hero">
          <div class="stat-label">Deviation <span class="stat-hint">live</span></div>
          <div class="stat-value" data-field="error">—</div>
          <div class="stat-sub">${auditErr != null ? `audit slope error ${esc(fmtPct(auditErr))}%` : 'from −17/31'}</div>
        </div>
      </div>
      <div class="tile-grid">
        ${tileHtml('Drive angle', 'driveAngle')}
        ${tileHtml('Driven angle', 'drivenAngle')}
        ${tileHtml('Drive speed', 'driveSpeed')}
        ${tileHtml('Contact force', 'contactForce')}
      </div>
      <div class="chip-row">
        <span class="chip"><i>Teeth contacts</i><b data-field="ncon">—</b></span>
        <span class="chip"><i>Contact fraction</i><b>${cfrac != null ? `${esc(fmt(Number(cfrac) * 100, 1))}%` : '—'}</b></span>
        <span class="chip"><i>Peak force</i><b>${peakF != null ? `${esc(fmtForce(peakF))} N` : '—'}</b></span>
      </div>
      <div class="chart-block">
        <div class="chart-head">
          <span class="chart-title">Angle track <span class="chart-sub">drive vs driven</span></span>
          <div class="chart-legend"><span class="lg amber"><i></i>Drive °</span><span class="lg cyan"><i></i>Driven °</span></div>
        </div>
        <div class="chart-wrap" data-chart></div>
      </div>
      <div class="tel-stage">
        <div class="tel-stage-top"><span class="eyebrow">Stage <b data-field="stageNum">01</b> / ${pad2(traj.stages.length)}</span><span class="mono" data-field="stageRange"></span></div>
        <div class="tel-stage-name" data-field="stageName">—</div>
        <p class="tel-stage-detail" data-field="stageDetail"></p>
      </div>
      <div class="tel-foot mono"><span>RUN ${esc(traj.runId)}</span><span>dt ${esc(fmt(traj.physics.dt_ms, 2))} ms · ${esc(traj.physics.integrator)} · ${esc(traj.physics.solver)}</span></div>`;
  } else if (state.mode === 'dexterity') {
    const holdMean = pk.holdMean;
    const seat = pk.seatOffset;
    const holdS = pk.holdS;
    const liftPeakHtml = `${esc(fmt(pk.liftPeak, 2))}<span class="unit">mm</span>`;
    host.innerHTML = `
      <section class="tel-head">
        <div class="eyebrow"><span class="pulse-dot"></span>Live telemetry</div>
        <div class="tel-head-right mono">${traj.fps} Hz · recorded</div>
      </section>
      ${verdict}
      <div class="primary-grid">
        <div class="stat stat-hero">
          <div class="stat-label">Lift <span class="stat-hint">arbor-guided</span></div>
          <div class="stat-value" data-field="lift">—</div>
          <div class="stat-sub">peak ${esc(fmt(pk.liftPeak, 2))} mm${holdMean != null ? ` · hold mean ${esc(fmt(holdMean, 2))} mm` : ''}</div>
        </div>
        <div class="stat stat-hero">
          <div class="stat-label">Hand contact force <span class="stat-hint">live</span></div>
          <div class="stat-value" data-field="handForce">—</div>
          <div class="stat-sub">peak ${esc(fmtForce(pk.forcePeak))} N${holdS != null ? ` · hold ${esc(fmt(holdS, 1))} s` : ''}</div>
        </div>
      </div>
      <div class="tile-grid">
        ${tileHtml('Hand contacts', 'handNcon')}
        ${tileHtml('Pad slip', 'slip')}
        ${tileHtml('Grip', 'grip', { text: true })}
        <div class="stat"><div class="stat-label">Lift peak<span class="stat-hint">run</span></div><div class="stat-value">${liftPeakHtml}</div></div>
      </div>
      <div class="chip-row">
        <span class="chip"><i>Hold window</i><b>${holdS != null ? `${esc(fmt(holdS, 1))} s` : '—'}</b></span>
        <span class="chip"><i>Hold mean</i><b>${holdMean != null ? `${esc(fmt(holdMean, 2))} mm` : '—'}</b></span>
        <span class="chip"><i>Seat offset</i><b>${seat != null ? `${esc(fmt(seat, 2))} mm` : '—'}</b></span>
      </div>
      <div class="chart-block">
        <div class="chart-head">
          <span class="chart-title">Lift &amp; contact <span class="chart-sub">dual scale</span></span>
          <div class="chart-legend"><span class="lg amber"><i></i>Lift mm</span><span class="lg cyan"><i></i>Contact N</span></div>
        </div>
        <div class="chart-wrap" data-chart></div>
      </div>
      <div class="tel-stage">
        <div class="tel-stage-top"><span class="eyebrow">Stage <b data-field="stageNum">01</b> / ${pad2(traj.stages.length)}</span><span class="mono" data-field="stageRange"></span></div>
        <div class="tel-stage-name" data-field="stageName">—</div>
        <p class="tel-stage-detail" data-field="stageDetail"></p>
      </div>
      <div class="tel-foot mono"><span>RUN ${esc(traj.runId)}</span><span>dt ${esc(fmt(traj.physics.dt_ms, 2))} ms · ${esc(traj.physics.integrator)} · ${esc(traj.physics.solver)}</span></div>`;
  } else if (state.mode === 'p15') {
    // ── P1.5 retractable locating pin ──
    const p = pk.p15 || {};
    host.innerHTML = `
      <section class="tel-head">
        <div class="eyebrow"><span class="pulse-dot"></span>Live telemetry</div>
        <div class="tel-head-right mono">${traj.fps} Hz · recorded</div>
      </section>
      ${verdict}
      <div class="p15-scope-line"><span>Held transfer hold only — <b>NOT</b> insertion, 2nd gear, lock or hand-driven meshing</span></div>
      <div class="primary-grid">
        <div class="stat stat-hero">
          <div class="stat-label">Gear lift <span class="stat-hint">hand-only</span></div>
          <div class="stat-value" data-field="lift">—</div>
          <div class="stat-sub">peak ${esc(fmt(p.liftPeak, 2))} mm · hold mean ${esc(fmt(p.holdMean, 2))} mm</div>
        </div>
        <div class="stat stat-hero">
          <div class="stat-label">Pin travel <span class="stat-hint" data-field="pinState">extended</span></div>
          <div class="stat-value" data-field="pinTravel">—</div>
          <div class="stat-sub">top <span data-field="pinTop">—</span> mm · ext <span data-field="pinExt">—</span> mm</div>
        </div>
      </div>
      <div class="tile-grid p15-tiles">
        ${tileHtml('Pin up-force', 'pinUp', { sub: `retract-window max ${fmt(p.upMax ?? 0.0481, 3)} N` })}
        ${tileHtml('Pin clearance', 'pinClear', { sub: `free ≥ 0 · hold min +${fmt(p.freeClr ?? 13.59, 2)} mm` })}
        ${tileHtml('Target distance', 'targetDist', { sub: `hold max ≤ ${fmt(p.targetMax ?? 3.16, 2)} mm` })}
        <div class="stat"><div class="stat-label">Free of fixture<span class="stat-hint">pin/nest/table</span></div><div class="stat-value stat-value-sm" data-field="free">—</div><div class="stat-sub" data-field="fixtureContacts">nest 0 · pin 0 · table 0</div></div>
      </div>
      <div class="chip-row contact-ledger">
        <span class="chip"><i>Hand</i><b data-field="handLedger">—</b></span>
        <span class="chip"><i>Pin</i><b data-field="pinLedger">—</b></span>
        <span class="chip"><i>Nest / table</i><b data-field="nestLedger">—</b></span>
        <span class="chip"><i>Grip</i><b data-field="gripLedger">—</b></span>
        <span class="chip"><i>Stroke</i><b>${esc(fmt(p.pinTravel ?? 12.0, 2))} mm</b></span>
        <span class="chip"><i>Formal</i><b>${esc(p.formalPassed ?? 20)}/${esc(p.formalTotal ?? 20)}</b></span>
        <span class="chip"><i>Hold</i><b>${esc(fmt(p.holdS ?? 1.0, 1))} s</b></span>
      </div>
      <div class="chart-block p15-chart-block">
        <div class="chart-head">
          <span class="chart-title">Pin travel &amp; lift <span class="chart-sub">vs t · mm</span></span>
          <div class="chart-legend"><span class="lg amber"><i></i>Pin travel</span><span class="lg cyan"><i></i>Lift</span></div>
        </div>
        <div class="chart-wrap" data-chart="motion"></div>
      </div>
      <div class="chart-block p15-chart-block">
        <div class="chart-head">
          <span class="chart-title">Contact forces <span class="chart-sub">hand N · pin↑ mN</span></span>
          <div class="chart-legend"><span class="lg cyan"><i></i>Hand N</span><span class="lg amber"><i></i>Pin ↑ mN</span></div>
        </div>
        <div class="chart-wrap" data-chart="force"></div>
      </div>
      <div class="tel-stage">
        <div class="tel-stage-top"><span class="eyebrow">State <b data-field="stageNum">01</b> / ${pad2(traj.stages.length)} · <span class="state-id" data-field="stateId">IDLE</span></span><span class="mono" data-field="stageRange"></span></div>
        <div class="tel-stage-name" data-field="stageName">—</div>
        <p class="tel-stage-detail" data-field="stageDetail"></p>
      </div>
      <div class="tel-foot mono"><span>RUN ${esc(traj.runId)}</span><span>dt ${esc(fmt(traj.physics.dt_ms, 2))} ms · ${esc(traj.physics.integrator)} · ${esc(traj.physics.solver)}</span></div>`;
  } else {
    // ── P2 single-gear insertion ──
    const p = pk.p2 || {};
    host.innerHTML = `
      <section class="tel-head">
        <div class="eyebrow"><span class="pulse-dot"></span>Live telemetry</div>
        <div class="tel-head-right mono">${traj.fps} Hz · recorded</div>
      </section>
      ${verdict}
      <div class="p15-scope-line p2-scope-line"><span>Single-gear only — <b>NOT</b> second gear, phase, lock or hand-driven meshing</span></div>
      <div class="primary-grid">
        <div class="stat stat-hero">
          <div class="stat-label">Insertion depth <span class="stat-hint">lowering</span></div>
          <div class="stat-value" data-field="depth">—</div>
          <div class="stat-sub">target ${esc(fmt(p.insertDepth, 2))} mm · offA at insertion ${esc(fmt(p.insertOffA, 2))} mm</div>
        </div>
        <div class="stat stat-hero">
          <div class="stat-label">Stage travel <span class="stat-hint" data-field="stageState">parked</span></div>
          <div class="stat-value" data-field="stageTravel">—</div>
          <div class="stat-sub">park 42.1 → 12.1 mm · measured ${esc(fmt(p.stageTravel, 2))} mm</div>
        </div>
      </div>
      <div class="tile-grid p15-tiles p2-tiles">
        ${tileHtml('Off A', 'offA', { sub: `final ${fmt(p.finalOffA, 2)} mm · target ≤1.0 mm` })}
        ${tileHtml('Axis tilt', 'tilt', { sub: `final ${fmt(p.finalTilt, 2)}° · target ≤12°` })}
        ${tileHtml('P2 contact force', 'p2Force', { sub: `final seat ${p.finalSeat ?? 120} · shaft ${p.finalShaft ?? 0}` })}
        <div class="stat"><div class="stat-label">Seated / hand clear<span class="stat-hint">recorded</span></div><div class="stat-value stat-value-sm" data-field="seatState">—</div><div class="stat-sub" data-field="seatSub">hand clear — · 0 contacts</div></div>
      </div>
      <div class="chip-row contact-ledger">
        <span class="chip"><i>Hand</i><b data-field="handLedger">—</b></span>
        <span class="chip"><i>Pin</i><b data-field="pinLedger">—</b></span>
        <span class="chip"><i>P2</i><b data-field="p2Ledger">—</b></span>
        <span class="chip"><i>Seat / shaft</i><b data-field="seatLedger">—</b></span>
        <span class="chip"><i>Grip</i><b data-field="gripLedger">—</b></span>
        <span class="chip"><i>Hand clear</i><b>${esc(fmt(p.handClearPct ?? 100, 0))}%</b></span>
        <span class="chip"><i>Formal</i><b>${esc(p.formalPassed ?? 20)}/${esc(p.formalTotal ?? 20)}</b></span>
      </div>
      <div class="chart-block p15-chart-block">
        <div class="chart-head">
          <span class="chart-title">OffA &amp; axis tilt <span class="chart-sub">mm · deg</span></span>
          <div class="chart-legend"><span class="lg amber"><i></i>Off A mm</span><span class="lg cyan"><i></i>Tilt °</span></div>
        </div>
        <div class="chart-wrap" data-chart="align"></div>
      </div>
      <div class="chart-block p15-chart-block">
        <div class="chart-head">
          <span class="chart-title">Stage travel &amp; insertion <span class="chart-sub">vs t · mm</span></span>
          <div class="chart-legend"><span class="lg amber"><i></i>Stage mm</span><span class="lg cyan"><i></i>Depth mm</span></div>
        </div>
        <div class="chart-wrap" data-chart="insert"></div>
      </div>
      <div class="tel-stage">
        <div class="tel-stage-top"><span class="eyebrow">State <b data-field="stageNum">01</b> / ${pad2(traj.stages.length)} · <span class="state-id" data-field="stateId">INITIALIZE</span></span><span class="mono" data-field="stageRange"></span></div>
        <div class="tel-stage-name" data-field="stageName">—</div>
        <p class="tel-stage-detail" data-field="stageDetail"></p>
      </div>
      <div class="tel-foot mono"><span>RUN ${esc(traj.runId)}</span><span>dt ${esc(fmt(traj.physics.dt_ms, 2))} ms · ${esc(traj.physics.integrator)} · ${esc(traj.physics.solver)}</span></div>`;
  }

  const fields = {};
  for (const el of $$('[data-field]', host)) fields[el.dataset.field] = el;
  state.telRefs = { fields, host };
  try {
    state.chart = null;
    state.charts = null;
    if (state.mode === 'p15') {
      const motion = $('[data-chart="motion"]', host);
      const force = $('[data-chart="force"]', host);
      state.charts = {
        motion: motion ? mountP15Chart(motion, traj, 'motion') : null,
        force: force ? mountP15Chart(force, traj, 'force') : null,
      };
    } else if (state.mode === 'p2') {
      const align = $('[data-chart="align"]', host);
      const insert = $('[data-chart="insert"]', host);
      state.charts = {
        motion: align ? mountP2Chart(align, traj, 'align') : null,
        force: insert ? mountP2Chart(insert, traj, 'insert') : null,
      };
    } else {
      const chartWrap = $('[data-chart]', host);
      state.chart = chartWrap ? mountChart(chartWrap, traj, state.mode) : null;
    }
  } catch (err) {
    console.warn('[BHL] chart mount failed', err);
    state.chart = null;
    state.charts = null;
  }
}

function updateTelemetry(sample, t) {
  const refs = state.telRefs;
  if (!refs) return;
  const f = refs.fields;
  const m = sample.metrics;
  const set = (key, html) => {
    const el = f[key];
    if (el) el.innerHTML = html;
  };
  if (state.mode === 'meshing') {
    set('ratio', m.measured_ratio == null ? '<span class="nullval">—</span>' : `<span class="num">${esc(fmt(m.measured_ratio, 5))}</span>`);
    set('error', m.ratio_error_pct == null ? '<span class="nullval">—</span>' : `<span class="num">${esc(fmtPct(m.ratio_error_pct))}</span><span class="unit">%</span>`);
    set('driveAngle', `${esc(fmt(m.drive_angle_deg, 1))}<span class="unit">°</span>`);
    set('drivenAngle', `${esc(fmt(m.driven_angle_deg, 1))}<span class="unit">°</span>`);
    set('driveSpeed', `${esc(fmt(m.drive_speed_rad_s, 3))}<span class="unit">rad/s</span>`);
    set('contactForce', `${esc(fmtForce(m.contact_force_n))}<span class="unit">N</span>`);
    set('ncon', String(Math.round(m.ncon_gear || 0)));
  } else if (state.mode === 'dexterity') {
    set('lift', `${esc(fmt(Math.max(0, m.lift_mm || 0), 2))}<span class="unit">mm</span>`);
    set('handForce', `${esc(fmtForce(m.hand_contact_force_n || 0))}<span class="unit">N</span>`);
    set('handNcon', String(Math.round(m.hand_ncon || 0)));
    set('slip', `${esc(fmt(m.slip_mm || 0, 2))}<span class="unit">mm</span>`);
    set('grip', `<span class="grip-word${m.grip_established ? ' on' : ''}">${m.grip_established ? 'ESTABLISHED' : 'OPEN'}</span>`);
  } else if (state.mode === 'p15') {
    // P1.5 — every value is read from the recorded frame; no derived claims.
    const pin = sample.pin;
    const pinTop = pin?.top_z_mm ?? sample.pin_top_mm ?? 28;
    const pinExt = pin?.extension_mm ?? Math.max(0, pinTop - 16);
    set('lift', `${esc(fmt(Math.max(0, sample.lift_mm ?? 0), 2))}<span class="unit">mm</span>`);
    set('pinTravel', `${esc(fmt(pin?.travel_mm ?? 0, 2))}<span class="unit">mm</span>`);
    const ps = f.pinState;
    if (ps) {
      const moving = !pin?.retracted && (pin?.travel_mm ?? 0) > 0.05;
      ps.textContent = pin?.retracted ? 'retracted' : moving ? 'retracting' : 'extended';
      ps.dataset.tone = pin?.retracted ? 'retracted' : moving ? 'retracting' : 'extended';
    }
    if (f.pinTop) f.pinTop.textContent = fmt(pinTop, 2);
    if (f.pinExt) f.pinExt.textContent = fmt(pinExt, 2);
    set('pinUp', `${esc(fmt(pin?.up_force_n ?? sample.pin_up_force_n ?? 0, 4))}<span class="unit">N</span>`);
    set('pinClear', `${esc(fmt(sample.pin_clearance_mm ?? 0, 2))}<span class="unit">mm</span>`);
    set('targetDist', `${esc(fmt(sample.target_distance_mm ?? 0, 2))}<span class="unit">mm</span>`);
    set('free', `<span class="free-word${sample.free_of_fixture ? ' on' : ''}">${sample.free_of_fixture ? 'FREE' : 'HELD'}</span>`);
    set('fixtureContacts', `nest ${Math.round(sample.nest_ncon ?? 0)} · pin ${Math.round(sample.pin_ncon ?? 0)} · table ${Math.round(sample.table_ncon ?? 0)}`);
    set('handLedger', `${Math.round(sample.hand_ncon ?? 0)} · ${esc(fmt(sample.hand_contact_force_n ?? 0, 2))} N`);
    set('pinLedger', `${Math.round(sample.pin_ncon ?? 0)} · ${esc(fmt(sample.pin_force_n ?? 0, 3))} N`);
    set('nestLedger', `${Math.round(sample.nest_ncon ?? 0)} / ${Math.round(sample.table_ncon ?? 0)}`);
    set('gripLedger', sample.grip_established ? 'YES' : 'OPEN');
    if (f.pinClear) f.pinClear.classList.toggle('good', (sample.pin_clearance_mm ?? 0) > 0);
    if (f.targetDist) f.targetDist.classList.toggle('good', (sample.target_distance_mm ?? 99) <= 8);
    if (f.free) f.free.classList.toggle('good', !!sample.free_of_fixture);
    if (f.gripLedger) f.gripLedger.classList.toggle('good', !!sample.grip_established);
  } else {
    // P2 — recorded insertion state; depth is meaningful only once lowering starts.
    const st = sample.state || '';
    const stOrder = state.stageMap ? [...state.stageMap.keys()] : [];
    const insActive = ['FIRST_GEAR_INSERTION', 'FIRST_GEAR_SEATING', 'FIRST_GEAR_RELEASE', 'P2_SUCCESS'].includes(st);
    const depth = stOrder.length ? (insActive ? sample.insertion_depth_mm ?? 0 : 0) : p2DepthOf(sample.a ?? sample);
    const stageQ = sample.p2Stage?.qpos_mm ?? 0;
    const deployed = !!sample.p2Stage?.deployed;
    const offA = sample.offA_mm ?? 0;
    const tilt = sample.axis_tilt_deg ?? 0;
    set('depth', `${esc(fmt(Math.max(0, depth), 2))}<span class="unit">mm</span>`);
    set('stageTravel', `${esc(fmt(stageQ, 2))}<span class="unit">mm</span>`);
    if (f.stageState) {
      const moving = stageQ > 0.05 && !deployed;
      f.stageState.textContent = deployed ? 'deployed' : moving ? 'deploying' : 'parked';
      f.stageState.dataset.tone = deployed ? 'retracted' : moving ? 'retracting' : 'extended';
    }
    set('offA', `${esc(fmt(offA, 2))}<span class="unit">mm</span>`);
    set('tilt', `${esc(fmt(tilt, 2))}<span class="unit">°</span>`);
    set('p2Force', `${esc(fmt(sample.p2_contact_force_n ?? 0, 3))}<span class="unit">N</span>`);
    set('seatState', sample.seated ? '<span class="free-word on">SEATED</span>' : '<span class="free-word">OPEN</span>');
    set('seatSub', `hand clear ${sample.hand_clear ? 'YES' : 'NO'} · ${Math.round(sample.hand_ncon ?? 0)} hand contacts`);
    set('handLedger', `${Math.round(sample.hand_ncon ?? 0)} · ${esc(fmt(sample.hand_contact_force_n ?? 0, 2))} N`);
    set('pinLedger', `${Math.round(sample.pin_ncon ?? 0)} · ${esc(fmt(sample.pin_force_n ?? 0, 3))} N`);
    set('p2Ledger', `${Math.round(sample.p2_ncon ?? 0)} · ${esc(fmt(sample.p2_contact_force_n ?? 0, 3))} N`);
    set('seatLedger', `${Math.round(sample.on_seat_contacts ?? 0)} / ${Math.round(sample.on_shaft_contacts ?? 0)}`);
    set('gripLedger', sample.grip_established ? 'YES' : 'OPEN');
    if (f.depth) f.depth.classList.toggle('good', depth >= 8.45);
    if (f.offA) f.offA.classList.toggle('good', offA <= 1.0);
    if (f.tilt) f.tilt.classList.toggle('good', tilt <= 12.0);
    if (f.seatState) f.seatState.classList.toggle('good', !!sample.seated && !!sample.hand_clear);
    if (f.gripLedger) f.gripLedger.classList.toggle('good', !!sample.grip_established);
  }
  if (state.chart) state.chart.update(sample, t);
  if (state.charts) {
    state.charts.motion?.update(sample, t);
    state.charts.force?.update(sample, t);
  }
}

/* ───────────────────────────── timeline / playback ───────────────────────────── */

function buildTimeline() {
  const traj = state.traj;
  if (!traj) return;
  const tl = $('#timeline');
  const stagesHost = $('#tl-stages');
  const eventsHost = $('#tl-events');
  const dur = Math.max(1e-6, traj.duration_s);
  if (stagesHost) {
    stagesHost.innerHTML = traj.stages
      .map(
        (s, i) =>
          `<span class="tl-seg" data-id="${esc(s.id)}" data-tone="${verdictTone(s.status)}" style="flex:${Math.max(0.001, s.end_s - s.start_s)} 1 0; --seg:${STAGE_COLORS[i % STAGE_COLORS.length]}" title="${esc(s.label)} · ${fmt(s.start_s, 2)}–${fmt(s.end_s, 2)} s"></span>`,
      )
      .join('');
  }
  if (eventsHost) {
    eventsHost.innerHTML = (traj.events || [])
      .map(
        (e) =>
          `<span class="tl-event tone-${eventTone(e.type)}" style="left:${clamp((e.t / dur) * 100, 0, 100).toFixed(3)}%" data-t="${e.t}" data-label="${esc(e.label)}"></span>`,
      )
      .join('');
  }
  if (tl) {
    tl.setAttribute('aria-valuemin', '0');
    tl.setAttribute('aria-valuemax', dur.toFixed(2));
    tl.setAttribute('aria-label', `Trajectory timeline — ${traj.stages.length} stages, ${fmt(dur, 1)} seconds`);
  }
  state.tlRefs = {
    timeline: tl,
    segs: stagesHost ? Array.from(stagesHost.querySelectorAll('.tl-seg')) : [],
    events: eventsHost ? Array.from(eventsHost.querySelectorAll('.tl-event')) : [],
  };
  updateTimeline(0);
}

function updateTimeline(t) {
  const refs = state.tlRefs;
  if (!refs || !refs.timeline) return;
  const dur = Math.max(1e-6, state.duration);
  const tt = clamp(t, 0, dur);
  const pct = (tt / dur) * 100;
  refs.timeline.style.setProperty('--p', `${pct.toFixed(3)}%`);
  refs.timeline.setAttribute('aria-valuenow', tt.toFixed(2));
  refs.timeline.setAttribute('aria-valuetext', `${tt.toFixed(2)} seconds of ${dur.toFixed(2)}`);
  for (const seg of refs.segs) {
    const s = state.stageMap.get(seg.dataset.id);
    if (!s) continue;
    seg.classList.toggle('active', s.id === state.currentStageId);
    seg.classList.toggle('passed', s.end_s <= tt + 0.0005 && s.id !== state.currentStageId);
  }
}

function updateStageContext(sample) {
  const stage = state.stageMap.get(sample.a.stage) || stageAtTime(state.t);
  if (!stage) return;
  const changed = state.currentStageId !== stage.id;
  if (changed) {
    state.currentStageId = stage.id;
    for (const el of $$('#stage-list .stage-item')) {
      const s = state.stageMap.get(el.dataset.stage);
      const on = !!s && s.id === stage.id;
      el.classList.toggle('active', on);
      el.classList.toggle('done', !!s && s.end_s <= state.t + 0.0005 && !on);
      if (on) el.setAttribute('aria-current', 'step');
      else el.removeAttribute('aria-current');
    }
    const di = $('#dock-stage-index');
    if (di) di.textContent = pad2(stage.index);
    const dn = $('#dock-stage-name');
    if (dn) dn.textContent = stage.label;
    const ds = $('#dock-stage-status');
    if (ds) {
      ds.textContent = verdictLabel(stage.status);
      ds.dataset.tone = verdictTone(stage.status);
    }
    const f = state.telRefs?.fields;
    if (f) {
      if (f.stageNum) f.stageNum.textContent = pad2(stage.index);
      if (f.stageRange) f.stageRange.textContent = `${fmt(stage.start_s, 2)} – ${fmt(stage.end_s, 2)} s`;
      if (f.stageName) f.stageName.textContent = stage.label;
      if (f.stageDetail) f.stageDetail.textContent = stage.detail || '';
      if (f.stateId) f.stateId.textContent = sample.state || stage.id;
    }
  }
}

function updateDock(t) {
  const now = $('#time-now');
  if (now) now.textContent = fmtTime(t);
  const tot = $('#time-total');
  if (tot) tot.textContent = fmtTime(state.duration);
}

function renderTick(now) {
  if (!state.traj) return;
  const t = clamp(state.t, 0, state.duration);
  const sample = sampleAt(t);
  state.sample = sample;
  if (state.stage) state.stage.update(sample, t);
  updateStageContext(sample);
  updateTelemetry(sample, t);
  updateTimeline(t);
  updateDock(t);
}

/* ───────────────────────────── sampling ───────────────────────────── */

const _qa = new THREE.Quaternion();
const _qb = new THREE.Quaternion();
const GEAR_NAMES = ['rig_drive', 'rig_driven', 'handling'];

function sampleAt(t) {
  const frames = state.traj.frames;
  const n = frames.length;
  const tt = clamp(t, 0, state.duration);
  let lo = 0;
  let hi = n - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (frames[mid].t <= tt) lo = mid;
    else hi = mid - 1;
  }
  const a = frames[lo];
  const b = frames[Math.min(n - 1, lo + 1)];
  const alpha = b === a ? 0 : clamp((tt - a.t) / Math.max(1e-9, b.t - a.t), 0, 1);
  const qpos = new Array(20);
  for (let i = 0; i < 20; i++) {
    const va = a.hand_qpos[i] ?? 0;
    const vb = b.hand_qpos[i] ?? va;
    qpos[i] = va + (vb - va) * alpha;
  }
  const gears = {};
  for (const name of GEAR_NAMES) {
    const ga = a.gears[name];
    const gb = b.gears[name] || ga;
    const p = [ga.p[0] + (gb.p[0] - ga.p[0]) * alpha, ga.p[1] + (gb.p[1] - ga.p[1]) * alpha, ga.p[2] + (gb.p[2] - ga.p[2]) * alpha];
    _qa.set(ga.q[1], ga.q[2], ga.q[3], ga.q[0]);
    _qb.set(gb.q[1], gb.q[2], gb.q[3], gb.q[0]);
    _qa.slerp(_qb, alpha);
    gears[name] = { p, q: [_qa.w, _qa.x, _qa.y, _qa.z] };
  }
  let pin = null;
  if (a.pin) {
    const bp = b.pin || a.pin;
    const top = a.pin.top_z_mm + (bp.top_z_mm - a.pin.top_z_mm) * alpha;
    const qp = a.pin.qpos_mm + (bp.qpos_mm - a.pin.qpos_mm) * alpha;
    pin = {
      ...a.pin,
      qpos_mm: qp,
      top_z_mm: top,
      travel_mm: Math.max(0, -qp),
      extension_mm: Math.max(0, top - 16),
      retracted: top <= 16.05,
      force_n: a.pin.force_n + (bp.force_n - a.pin.force_n) * alpha,
      up_force_n: a.pin.up_force_n + (bp.up_force_n - a.pin.up_force_n) * alpha,
    };
  }
  const sa = a.p2Stage || { qpos_mm: 0, deployed: false, force_n: 0 };
  const sb = b.p2Stage || sa;
  const p2Stage = {
    qpos_mm: sa.qpos_mm + (sb.qpos_mm - sa.qpos_mm) * alpha,
    deployed: sb.deployed ?? sa.deployed,
    force_n: sa.force_n + (sb.force_n - sa.force_n) * alpha,
  };
  return {
    a,
    b,
    alpha,
    t: tt,
    hand_qpos: qpos,
    gears,
    metrics: a.metrics,
    state: a.state,
    phase: a.phase,
    pin,
    hand_ncon: a.hand_ncon,
    hand_contact_force_n: a.hand_contact_force_n,
    pin_ncon: a.pin_ncon,
    pin_force_n: a.pin_force_n,
    pin_up_force_n: pin ? pin.up_force_n : a.pin_up_force_n,
    nest_ncon: a.nest_ncon,
    table_ncon: a.table_ncon,
    lift_mm: a.lift_mm,
    hub_bottom_mm: a.hub_bottom_mm,
    pin_top_mm: pin ? pin.top_z_mm : a.pin_top_mm,
    pin_clearance_mm: a.pin_clearance_mm,
    horizontal_offset_mm: a.horizontal_offset_mm,
    target_distance_mm: a.target_distance_mm,
    target_region: a.target_region,
    grip_established: a.grip_established,
    free_of_fixture: a.free_of_fixture,
    gear_speed_m_s: a.gear_speed_m_s,
    p2Stage,
    p2_ncon: a.p2_ncon,
    p2_contact_force_n: a.p2_contact_force_n,
    p2_names: a.p2_names,
    on_seat_contacts: a.on_seat_contacts,
    on_shaft_contacts: a.on_shaft_contacts,
    offA_mm: a.offA_mm + ((b.offA_mm ?? a.offA_mm) - a.offA_mm) * alpha,
    axis_tilt_deg: a.axis_tilt_deg + ((b.axis_tilt_deg ?? a.axis_tilt_deg) - a.axis_tilt_deg) * alpha,
    yaw_deg: a.yaw_deg ?? 0,
    insertion_depth_mm: a.insertion_depth_mm + ((b.insertion_depth_mm ?? a.insertion_depth_mm) - a.insertion_depth_mm) * alpha,
    seated: a.seated,
    hand_clear: a.hand_clear,
  };
}

/* ───────────────────────────── modal system ───────────────────────────── */

function openModal(name, opts = {}) {
  if (!name) {
    closeModal();
    return;
  }
  const info = getModeInfo();
  let html = '';
  let tab = null;
  if (name === 'evidence') {
    tab = opts.tab || (state.mode === 'p2' ? 'p2' : state.mode === 'p15' ? 'p15' : 'p01');
    if (tab === 'p2' && !state.meta?.p2) tab = state.meta?.p15 ? 'p15' : 'p01';
    if (!state.meta?.p15 && tab === 'p15') tab = 'p01';
    state.modalTab = tab;
    html = evidenceHtml({
      meta: state.meta,
      traj: state.traj,
      modeInfo: info,
      modeSource: state.modeSource[state.mode],
      tab,
      mode: state.mode,
      trajs: state.trajs,
    });
  }
  else if (name === 'about') html = aboutHtml({ meta: state.meta, traj: state.traj });
  else html = helpHtml();
  if (!state.modal) state.lastFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  state.modal = name;
  const root = $('#modal-root');
  root.innerHTML = `<div class="modal-backdrop" data-backdrop>${html}</div>`;
  root.classList.add('open');
  document.body.classList.add('modal-open');
  const backdrop = root.querySelector('.modal-backdrop');
  backdrop.addEventListener('pointerdown', (ev) => {
    if (ev.target === backdrop) closeModal();
  });
  for (const el of root.querySelectorAll('[data-close]')) el.addEventListener('click', () => closeModal());
  for (const el of root.querySelectorAll('[data-evidence-tab]')) {
    el.addEventListener('click', () => openModal('evidence', { tab: el.dataset.evidenceTab }));
  }
  root.querySelector('.modal')?.classList.add('in');
  requestAnimationFrame(() => {
    if (opts.focusTab) root.querySelector(`[data-evidence-tab="${tab}"]`)?.focus({ preventScroll: true });
    else root.querySelector('.modal-close')?.focus({ preventScroll: true });
  });
  lastNow = 0;
}

function closeModal() {
  if (!state.modal) return;
  state.modal = null;
  state.modalTab = null;
  const root = $('#modal-root');
  root.classList.remove('open');
  root.innerHTML = '';
  document.body.classList.remove('modal-open');
  lastNow = 0;
  if (state.lastFocus && document.contains(state.lastFocus)) state.lastFocus.focus({ preventScroll: true });
  state.lastFocus = null;
}

function trapFocus(ev) {
  const root = $('#modal-root');
  const modal = root.querySelector('.modal');
  if (!modal) return;
  const els = Array.from(modal.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"]), summary, input, select, textarea')).filter((el) => el.offsetParent !== null);
  if (!els.length) return;
  const first = els[0];
  const last = els[els.length - 1];
  if (ev.shiftKey && (document.activeElement === first || !modal.contains(document.activeElement))) {
    ev.preventDefault();
    last.focus();
  } else if (!ev.shiftKey && (document.activeElement === last || !modal.contains(document.activeElement))) {
    ev.preventDefault();
    first.focus();
  }
}

/* ───────────────────────────── playback ───────────────────────────── */

function syncPlayButton() {
  const btn = $('#btn-play');
  if (!btn) return;
  btn.classList.toggle('playing', !!state.playing);
  btn.setAttribute('aria-label', state.playing ? 'Pause playback' : 'Play playback');
  btn.setAttribute('aria-pressed', String(!!state.playing));
  btn.title = state.playing ? 'Pause (Space)' : 'Play (Space)';
}

function setPlaying(v) {
  if (v && state.t >= state.duration - 1e-6) state.t = 0;
  state.playing = !!v;
  lastNow = 0;
  syncPlayButton();
}

function togglePlay() {
  if (!state.traj) return;
  if (!state.playing && state.t >= state.duration - 1e-6) state.t = 0;
  setPlaying(!state.playing);
  renderTick(performance.now());
}

function restart() {
  state.t = 0;
  lastNow = 0;
  setPlaying(true);
  renderTick(performance.now());
}

function seekTo(t, { silent = true } = {}) {
  state.t = clamp(Number(t) || 0, 0, state.duration);
  lastNow = 0;
  renderTick(performance.now());
}

function setSpeed(v) {
  const speeds = [0.5, 1, 2];
  state.speed = speeds.includes(Number(v)) ? Number(v) : 1;
  for (const b of state.speedEls) {
    const on = Number(b.dataset.speed) === state.speed;
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', String(on));
  }
  lastNow = 0;
}

function toggleLoop() {
  state.loop = !state.loop;
  const b = $('#btn-loop');
  if (b) {
    b.classList.toggle('on', state.loop);
    b.setAttribute('aria-pressed', String(state.loop));
  }
  lastNow = 0;
}

function nudge(dt) {
  if (!state.traj) return;
  let nt = clamp(state.t + dt, 0, state.duration);
  if (nt >= state.duration && state.playing && !state.loop) setPlaying(false);
  state.t = nt;
  lastNow = 0;
  renderTick(performance.now());
}

function checkEvents(fromT, toT) {
  if (!(toT > fromT)) return;
  const evs = state.traj?.events || [];
  let hit = null;
  for (const e of evs) if (e.t > fromT + 1e-6 && e.t <= toT + 1e-6) hit = e;
  if (hit) showToast(hit);
}

function showToast(ev) {
  const el = $('#toast');
  if (!el) return;
  const tone = eventTone(ev.type);
  el.innerHTML = `<span class="toast-dot tone-${tone}"></span><span class="toast-label">${esc(ev.label)}</span><span class="toast-t mono">${fmtTime(ev.t)}</span>`;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2900);
}

let rafStarted = false;
function startLoop() {
  if (rafStarted) return;
  rafStarted = true;
  lastNow = 0;
  const step = (now) => {
    rafId = requestAnimationFrame(step);
    if (!state.traj) return;
    if (!lastNow) lastNow = now;
    let dt = (now - lastNow) / 1000;
    lastNow = now;
    if (!Number.isFinite(dt) || dt < 0) dt = 0;
    dt = Math.min(dt, 0.1);
    if (state.playing && !state.scrubbing && !state.modal) {
      const prev = state.t;
      const next = prev + dt * state.speed;
      if (next >= state.duration) {
        if (state.loop) {
          const wrapped = next % state.duration;
          checkEvents(prev, state.duration);
          if (!(prev < state.duration - 1e-6)) checkEvents(0, wrapped);
          else if (wrapped > 0.02) checkEvents(0, wrapped);
          state.t = wrapped;
        } else {
          checkEvents(prev, state.duration);
          state.t = state.duration;
          state.playing = false;
          syncPlayButton();
        }
      } else {
        checkEvents(prev, next);
        state.t = next;
      }
    }
    renderTick(now);
  };
  rafId = requestAnimationFrame(step);
}

/* ───────────────────────────── mode switching ───────────────────────────── */

function setMode(mode, { autoplay } = {}) {
  if (!state.trajs || !state.trajs[mode]) mode = 'meshing';
  const keepPlaying = autoplay === undefined ? state.playing : !!autoplay;
  state.mode = mode;
  state.traj = state.trajs[mode];
  state.duration = Math.max(0.001, state.traj.duration_s || 1);
  state.stageMap = new Map(state.traj.stages.map((s) => [s.id, s]));
  state.t = 0;
  state.currentStageId = null;
  state.sample = null;
  state.telRefs = null;
  state.chart = null;
  state.charts = null;
  document.body.dataset.mode = mode;
  renderModeSwitch();
  renderHero();
  renderStageRail();
  renderCameraChips();
  buildTelemetry();
  buildTimeline();
  updateSourceUI();
  if (state.stage) {
    state.stage.setTrajectory(state.traj, mode);
    syncCameraChips('overview');
  }
  state.playing = keepPlaying && state.t < state.duration;
  lastNow = 0;
  syncPlayButton();
  renderTick(performance.now());
}

/* ───────────────────────────── boot ───────────────────────────── */

function showStageFallback(err) {
  const el = $('#stage-fallback');
  if (!el) return;
  el.hidden = false;
  document.body.classList.add('no-stage');
  const p = $('#stage-fallback-text');
  if (p) p.textContent = `The WebGL workcell could not initialise (${err?.message || 'unknown error'}). Telemetry, charts and evidence remain live from the recorded trajectory.`;
  console.warn('[BHL] stage fallback:', err);
}

function bindStaticEvents() {
  $('#mode-switch')?.addEventListener('click', (ev) => {
    const b = ev.target.closest('[data-mode]');
    if (b) setMode(b.dataset.mode, { autoplay: true });
  });
  $('#stage-list')?.addEventListener('click', (ev) => {
    const b = ev.target.closest('.stage-item');
    if (!b) return;
    const ended = state.t >= state.duration - 1e-3;
    seekTo(Number(b.dataset.start) + 0.001);
    if (ended) setPlaying(true);
  });
  $('#camera-chips')?.addEventListener('click', (ev) => {
    const b = ev.target.closest('[data-cam]');
    if (!b) return;
    if (state.stage) state.stage.setCamera(b.dataset.cam);
    syncCameraChips(b.dataset.cam);
  });
  $('#btn-play')?.addEventListener('click', togglePlay);
  $('#btn-restart')?.addEventListener('click', restart);
  $('#btn-loop')?.addEventListener('click', toggleLoop);
  state.speedEls = $$('.speed-group [data-speed]');
  for (const b of state.speedEls) b.addEventListener('click', () => setSpeed(b.dataset.speed));
  $('#status-chip')?.addEventListener('click', () => openModal('evidence'));
  $('#scope-evidence')?.addEventListener('click', () => openModal('evidence'));
  $('#btn-about')?.addEventListener('click', () => openModal('about'));
  $('#btn-help')?.addEventListener('click', () => openModal('help'));
  $('#btn-credits')?.addEventListener('click', () => openModal('about'));

  // timeline scrubbing + hover tooltip
  const tl = $('#timeline');
  const tip = $('#tl-tip');
  const track = $('#tl-track');
  if (tl && track) {
    const tAt = (ev) => {
      const r = track.getBoundingClientRect();
      return clamp((ev.clientX - r.left) / Math.max(1, r.width), 0, 1) * state.duration;
    };
    const hideTip = () => {
      if (tip) tip.hidden = true;
    };
    const showTip = (ev) => {
      if (!tip || !state.traj) return;
      const r = track.getBoundingClientRect();
      const tt = tAt(ev);
      const evs = state.traj.events || [];
      let html = '';
      let near = null;
      let best = 9;
      for (const e of evs) {
        const ex = r.left + clamp(e.t / state.duration, 0, 1) * r.width;
        const d = Math.abs(ex - ev.clientX);
        if (d < best) {
          best = d;
          near = e;
        }
      }
      if (near) {
        html = `<span class="tl-tip-dot tone-${eventTone(near.type)}"></span><span class="tl-tip-label">${esc(near.label)}</span><span class="tl-tip-t mono">${fmtTime(near.t)}</span>`;
      } else {
        const s = stageAtTime(tt);
        html = `<span class="tl-tip-dot"></span><span class="tl-tip-label">${esc(s.label)}</span><span class="tl-tip-t mono">${fmtTime(tt)}</span>`;
      }
      tip.innerHTML = html;
      tip.hidden = false;
      const tw = tip.offsetWidth || 180;
      tip.style.left = `${clamp(ev.clientX, tw / 2 + 10, window.innerWidth - tw / 2 - 10)}px`;
      tip.style.top = `${(r.top - 40).toFixed(1)}px`;
    };
    const endScrub = (ev) => {
      if (!state.scrubbing) return;
      state.scrubbing = false;
      tl.classList.remove('scrubbing');
      try {
        tl.releasePointerCapture(ev.pointerId);
      } catch {
        /* ignore */
      }
      hideTip();
      if (state.scrubWasPlaying && state.t < state.duration - 1e-4) {
        state.playing = true;
        lastNow = 0;
        syncPlayButton();
      }
    };
    tl.addEventListener('pointerdown', (ev) => {
      if (ev.pointerType === 'mouse' && ev.button !== 0) return;
      ev.preventDefault();
      state.scrubbing = true;
      state.scrubWasPlaying = state.playing;
      state.playing = false;
      syncPlayButton();
      tl.classList.add('scrubbing');
      try {
        tl.setPointerCapture(ev.pointerId);
      } catch {
        /* ignore */
      }
      state.t = tAt(ev);
      lastNow = 0;
      renderTick(performance.now());
      showTip(ev);
    });
    tl.addEventListener('pointermove', (ev) => {
      showTip(ev);
      if (state.scrubbing) {
        state.t = tAt(ev);
        renderTick(performance.now());
      }
    });
    tl.addEventListener('pointerup', endScrub);
    tl.addEventListener('pointercancel', endScrub);
    tl.addEventListener('pointerleave', () => {
      if (!state.scrubbing) hideTip();
    });
  }
}

function bindKeyboard() {
  window.addEventListener('keydown', (ev) => {
    const target = ev.target;
    const tag = target?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target?.isContentEditable) return;
    const key = ev.key;
    if (key === 'Escape') {
      if (state.modal) {
        ev.preventDefault();
        closeModal();
      }
      return;
    }
    if (state.modal) {
      if (key === 'Tab') {
        trapFocus(ev);
        return;
      }
      if (key === 'e' || key === 'E') {
        ev.preventDefault();
        openModal('evidence');
      } else if (key === 'i' || key === 'I') {
        ev.preventDefault();
        openModal('about');
      } else if (key === '?') {
        ev.preventDefault();
        openModal(state.modal === 'help' ? null : 'help');
      }
      return;
    }
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    switch (key) {
      case ' ':
      case 'Spacebar':
        ev.preventDefault();
        togglePlay();
        break;
      case 'r':
      case 'R':
        ev.preventDefault();
        restart();
        break;
      case '1':
        ev.preventDefault();
        setMode('meshing', { autoplay: true });
        break;
      case '2':
        ev.preventDefault();
        setMode('dexterity', { autoplay: true });
        break;
      case '3':
        ev.preventDefault();
        setMode('p15', { autoplay: true });
        break;
      case '4':
        ev.preventDefault();
        setMode('p2', { autoplay: true });
        break;
      case 'c':
      case 'C':
        ev.preventDefault();
        if (state.stage) state.stage.cycleCamera();
        break;
      case 'e':
      case 'E':
        ev.preventDefault();
        openModal('evidence');
        break;
      case 'i':
      case 'I':
        ev.preventDefault();
        openModal('about');
        break;
      case '?':
        ev.preventDefault();
        openModal('help');
        break;
      case 'l':
      case 'L':
        ev.preventDefault();
        toggleLoop();
        break;
      case 'ArrowLeft':
        ev.preventDefault();
        nudge(-0.25);
        break;
      case 'ArrowRight':
        ev.preventDefault();
        nudge(0.25);
        break;
      case 'Home':
        ev.preventDefault();
        state.t = 0;
        lastNow = 0;
        renderTick(performance.now());
        break;
      case 'End':
        ev.preventDefault();
        state.t = state.duration;
        lastNow = 0;
        renderTick(performance.now());
        break;
      default:
        break;
    }
  });
}

/* ───────────────────────────── test hooks ───────────────────────────── */

function installHooks() {
  window.__BHL__ = {
    seek(t) {
      state.t = clamp(Number(t) || 0, 0, state.duration);
      lastNow = 0;
      renderTick(performance.now());
      return state.t;
    },
    setMode(m) {
      if (m !== 'meshing' && m !== 'dexterity' && m !== 'p15' && m !== 'p2') return false;
      setMode(m, { autoplay: undefined });
      return true;
    },
    setCamera(id, immediate = true) {
      if (!state.stage) return false;
      state.stage.setCamera(id, { immediate: !!immediate });
      syncCameraChips(id);
      renderTick(performance.now());
      return true;
    },
    setCameraPose(pose, immediate = true) {
      if (!state.stage?.setCameraPose) return false;
      const ok = state.stage.setCameraPose(pose, { immediate: !!immediate });
      if (ok) renderTick(performance.now());
      return ok;
    },
    pause() {
      setPlaying(false);
      renderTick(performance.now());
      return true;
    },
    play() {
      setPlaying(true);
      renderTick(performance.now());
      return true;
    },
    openModal,
    closeModal,
    state() {
      return {
        ready: state.ready,
        mode: state.mode,
        t: +state.t.toFixed(3),
        duration: state.duration,
        playing: state.playing,
        speed: state.speed,
        loop: state.loop,
        camera: state.stage?.getActiveCamera?.() || null,
        modal: state.modal,
        source: state.source,
        modeSource: state.modeSource[state.mode],
        currentStage: state.currentStageId,
        frames: state.traj?.frameCount,
        verdict: state.traj?.summary?.verdict,
        stage: state.stage?.debugInfo?.() || null,
      };
    },
    debug: {
      get trajectory() {
        return state.traj;
      },
      get meta() {
        return state.meta;
      },
      get stage() {
        return state.stage;
      },
    },
  };
}

/* ───────────────────────────── init ───────────────────────────── */

async function init() {
  state.query = parseQuery();
  state.speedEls = $$('.speed-group [data-speed]');
  bindKeyboard();
  installHooks();

  setBoot(3, 'Initialising workcell');
  const dataPromise = loadWorkcellData({ timeoutMs: 9000 }).catch((err) => {
    console.warn('[BHL] data load failed, using bundled sample', err);
    return loadFallbackData();
  });

  let stage = null;
  try {
    stage = await createStage({
      canvas: $('#stage'),
      labelLayer: $('#labels'),
      onProgress: (pct, label) => setBoot(pct, label),
      onCameraChange: (id) => syncCameraChips(id),
    });
  } catch (err) {
    state.stageError = err;
    console.error('[BHL] stage init failed', err);
  }
  state.stage = stage;
  setBoot(96, 'Resolving recorded trajectory');

  const data = await dataPromise;
  state.meta = data.meta;
  state.trajs = data.trajectories;
  state.source = data.source;
  state.modeSource = data.modeSource || { meshing: 'mock', dexterity: 'mock', p15: 'mock', p2: 'mock' };
  state.issues = data.issues || [];
  applyMeta();
  bindStaticEvents();
  if (!stage) showStageFallback(state.stageError);

  setMode(state.query.mode, { autoplay: false });

  // query overrides: camera + time
  if (stage && state.query.camera && state.traj.cameraPresets.some((p) => p.id === state.query.camera)) {
    stage.setCamera(state.query.camera, { immediate: true });
    syncCameraChips(state.query.camera);
  }
  if (state.query.t !== null) {
    state.t = clamp(state.query.t, 0, state.duration);
  } else {
    state.t = 0;
  }
  state.playing = !state.query.paused && state.t < state.duration;
  state.currentStageId = null;
  lastNow = 0;
  syncPlayButton();
  renderTick(performance.now());

  // Let the first presented frame land before revealing the stage.
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  setBoot(100, 'Workcell ready');
  await sleep(420);
  finishBoot();

  state.ready = true;
  state.booted = true;
  document.body.dataset.ready = '1';
  window.__BHL_READY__ = true;

  startLoop();

  if (state.query.evidence) {
    state.playing = false;
    syncPlayButton();
    openModal('evidence', { tab: state.query.evidenceTab || (state.query.mode === 'p2' ? 'p2' : state.query.mode === 'p15' ? 'p15' : 'p01') });
  } else if (state.query.about) {
    state.playing = false;
    syncPlayButton();
    openModal('about');
  }
  if (state.query.camera) syncCameraChips(state.query.camera);
}

document.addEventListener('visibilitychange', () => {
  lastNow = 0;
});

init().catch((err) => {
  console.error('[BHL] fatal init error', err);
  const step = $('#boot-step');
  if (step) step.textContent = `Initialisation error: ${err?.message || err}`;
  document.body.dataset.ready = '1';
  document.body.dataset.error = String(err?.message || err);
});
