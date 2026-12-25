/**
 * Data access + schema-tolerant normalisation.
 *
 * Primary source: same-origin FastAPI (`/api/meta`, `/api/trajectory?mode=…`).
 * Fallback: bundled sample trajectories in ./mock.js. Any fetch failure,
 * timeout or malformed payload falls back per-resource so the UI always boots.
 */
import { MOCK_META, buildMockTrajectories } from './mock.js';
import { FALLBACK_PRESETS, GEAR_HOME, LAYOUT } from './layout.js';

const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const num = (v, d = 0) => {
  if (isNum(v)) return v;
  if (v !== null && v !== undefined && v !== '') {
    const n = Number(v);
    if (Number.isFinite(n)) return n;
  }
  return d;
};
const numOrNull = (v) => {
  if (v === null || v === undefined || v === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
};
const vec3 = (v, fallback) => {
  if (Array.isArray(v) && v.length >= 3 && v.slice(0, 3).every((x) => Number.isFinite(Number(x)))) {
    return [Number(v[0]), Number(v[1]), Number(v[2])];
  }
  return fallback.slice();
};
const quatWxyz = (v, fallback = [1, 0, 0, 0]) => {
  if (Array.isArray(v) && v.length >= 4 && v.slice(0, 4).every((x) => Number.isFinite(Number(x)))) {
    const q = [Number(v[0]), Number(v[1]), Number(v[2]), Number(v[3])];
    const n = Math.hypot(q[0], q[1], q[2], q[3]);
    if (n > 1e-8) return q.map((x) => x / n);
  }
  return fallback.slice();
};
const arr = (v) => (Array.isArray(v) ? v : []);

/* ─────────────────────────── normalisers ─────────────────────────── */

export function normalizeVerdict(v, fallback = 'partial') {
  if (typeof v !== 'string' || !v.trim()) return fallback;
  return v.trim().toLowerCase();
}

export function verdictTone(verdict) {
  if (verdict === 'pass') return 'pass';
  if (verdict === 'fail') return 'fail';
  return 'partial';
}

export function verdictLabel(verdict) {
  return String(verdict || 'partial').replace(/_/g, ' ').toUpperCase();
}

function normalizeStage(raw, i, duration) {
  const id = String(raw.id ?? raw.stage ?? `stage_${i + 1}`);
  return {
    id,
    index: num(raw.index, i + 1),
    label: String(raw.label ?? id.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())),
    start_s: num(raw.start_s, 0),
    end_s: num(raw.end_s, duration),
    status: normalizeVerdict(raw.status, 'pass'),
    detail: String(raw.detail ?? raw.description ?? ''),
  };
}

function deriveStages(frames, duration) {
  const out = [];
  for (const f of frames) {
    const id = String(f.stage || 'run');
    if (!out.length || out[out.length - 1].id !== id) {
      out.push({ id, index: out.length + 1, label: id.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()), start_s: f.t, end_s: duration, status: 'pass', detail: '' });
    }
  }
  for (let i = 0; i < out.length; i++) {
    out[i].start_s = i === 0 ? 0 : out[i].start_s;
    out[i].end_s = i + 1 < out.length ? out[i + 1].start_s : duration;
  }
  if (!out.length) out.push({ id: 'run', index: 1, label: 'Recorded run', start_s: 0, end_s: duration, status: 'pass', detail: '' });
  return out;
}

function normalizePresets(rawPresets, mode) {
  const fallback = FALLBACK_PRESETS[mode] || FALLBACK_PRESETS.meshing;
  const fallbackById = new Map(fallback.map((p) => [p.id, p]));
  const out = [];
  const seen = new Set();
  for (const p of arr(rawPresets)) {
    if (!p || typeof p !== 'object') continue;
    const id = String(p.id ?? '').trim();
    if (!id || seen.has(id)) continue;
    const fb = fallbackById.get(id);
    const position = vec3(p.position, fb ? fb.position : fallback[0].position);
    const target = vec3(p.target, fb ? fb.target : fallback[0].target);
    const fovRaw = num(p.fov, fb ? fb.fov : 32);
    out.push({
      id,
      label: String(p.label ?? (fb ? fb.label : id.replace(/_/g, ' '))),
      position,
      target,
      fov: Math.min(75, Math.max(12, fovRaw)),
    });
    seen.add(id);
  }
  // Ensure a complete set of well-known presets is always available.
  for (const fb of fallback) {
    if (!seen.has(fb.id)) {
      out.push({ ...fb, position: fb.position.slice(), target: fb.target.slice() });
      seen.add(fb.id);
    }
  }
  if (!out.some((p) => p.id === 'overview')) {
    const fb = fallback.find((p) => p.id === 'overview') || fallback[0];
    out.unshift({ ...fb, position: fb.position.slice(), target: fb.target.slice() });
  }
  // Overview first, then the rest in declared order.
  out.sort((a, b) => (a.id === 'overview' ? -1 : 0) - (b.id === 'overview' ? -1 : 0));
  return out;
}

function normalizeChecks(rawChecks) {
  return arr(rawChecks)
    .filter((c) => c && typeof c === 'object')
    .map((c, i) => {
      const status = normalizeVerdict(c.status ?? c.pass ?? c.result, 'pass');
      return {
        id: String(c.id ?? `check_${i + 1}`),
        label: String(c.label ?? c.name ?? c.id ?? `Check ${i + 1}`),
        status: status === 'true' ? 'pass' : status === 'false' ? 'fail' : status,
        value: c.value === undefined || c.value === null ? '' : String(c.value),
      };
    });
}

const METRIC_KEYS = [
  'drive_angle_deg', 'driven_angle_deg', 'measured_ratio', 'ratio_theoretical', 'ratio_error_pct',
  'contact_force_n', 'ncon_gear', 'penetration_mm', 'drive_speed_rad_s', 'driven_speed_rad_s',
  'lift_mm', 'hand_contact_force_n', 'hand_ncon', 'slip_mm', 'grip_established',
];

function normalizeMetricFrame(f, fallbackStage) {
  const m = f.metrics && typeof f.metrics === 'object' ? f.metrics : {};
  const pickNum = (key, d = 0) => num(m[key] ?? f[key], d);
  const pickNull = (key) => numOrNull(m[key] ?? f[key] ?? null);
  const gripRaw = m.grip_established ?? f.grip_established;
  return {
    drive_angle_deg: pickNum('drive_angle_deg'),
    driven_angle_deg: pickNum('driven_angle_deg'),
    measured_ratio: pickNull('measured_ratio') ?? pickNull('ratio_slope') ?? pickNull('ratio_measured'),
    ratio_theoretical: num(pickNull('ratio_theoretical'), LAYOUT.ratioTheoretical),
    ratio_error_pct: pickNull('ratio_error_pct'),
    contact_force_n: pickNum('contact_force_n'),
    ncon_gear: pickNum('ncon_gear'),
    penetration_mm: pickNum('penetration_mm'),
    drive_speed_rad_s: pickNum('drive_speed_rad_s'),
    driven_speed_rad_s: pickNum('driven_speed_rad_s'),
    lift_mm: pickNum('lift_mm'),
    hand_contact_force_n: pickNum('hand_contact_force_n'),
    hand_ncon: pickNum('hand_ncon'),
    slip_mm: pickNum('slip_mm'),
    grip_established: Boolean(gripRaw),
  };
}

/** Normalise the P1.5 retractable locating-pin record (frame.pin). */
function normalizePin(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const qpos = num(raw.qpos_mm, 0);
  const topFallback = 28 + qpos;
  const top = num(raw.top_z_mm, topFallback);
  const travel = num(raw.travel_mm, Math.max(0, -qpos));
  return {
    qpos_mm: qpos,
    qvel_mm_s: num(raw.qvel_mm_s, 0),
    ctrl_mm: num(raw.ctrl_mm, qpos),
    body_z_mm: num(raw.body_z_mm, top - 5),
    top_z_mm: top,
    travel_mm: travel,
    retracted: raw.retracted === undefined ? qpos <= -11.9 : Boolean(raw.retracted),
    extension_mm: num(raw.extension_mm, Math.max(0, top - 16)),
    contacts: num(raw.contacts ?? raw.contacts_n, 0),
    force_n: num(raw.force_n, 0),
    up_force_n: num(raw.up_force_n, 0),
  };
}

export function normalizeTrajectory(rawInput, mode) {
  const raw = rawInput && typeof rawInput === 'object' ? rawInput : {};
  const fps = Math.max(1, num(raw.fps, 60));
  let rawFrames = arr(raw.frames).filter((f) => f && isNum(Number(f.t)));
  rawFrames = rawFrames.map((f) => ({ ...f, t: Number(f.t) })).sort((a, b) => a.t - b.t);

  let duration = num(raw.duration_s, rawFrames.length ? rawFrames[rawFrames.length - 1].t : mode === 'meshing' ? 11 : 8);
  if (!(duration > 0)) duration = rawFrames.length ? rawFrames[rawFrames.length - 1].t : 8;

  // stages
  let stages = arr(raw.stages).filter((s) => s && typeof s === 'object').map((s, i) => normalizeStage(s, i, duration));
  if (!stages.length) stages = deriveStages(rawFrames, duration);
  stages.sort((a, b) => a.start_s - b.start_s);
  stages.forEach((s, i) => {
    s.index = isNum(s.index) ? s.index : i + 1;
    s.start_s = Math.max(0, Math.min(duration, s.start_s));
    s.end_s = Math.max(s.start_s, Math.min(duration, s.end_s));
  });
  stages[0].start_s = 0;
  stages[stages.length - 1].end_s = duration;
  for (let i = 1; i < stages.length; i++) {
    if (stages[i].start_s < stages[i - 1].end_s) stages[i].start_s = stages[i - 1].end_s;
  }
  const stageById = new Map(stages.map((s) => [s.id, s]));
  const stageAt = (t) => {
    for (const s of stages) if (t >= s.start_s && t < s.end_s) return s;
    return stages[stages.length - 1];
  };

  const fallbackStage = stages[0]?.id || 'run';
  const frames = rawFrames.map((f) => {
    const stageId =
      f.stage && stageById.has(String(f.stage))
        ? String(f.stage)
        : f.state && stageById.has(String(f.state))
          ? String(f.state)
          : stageAt(f.t).id;
    const g = f.gears && typeof f.gears === 'object' ? f.gears : {};
    const gearOut = {};
    for (const name of ['rig_drive', 'rig_driven', 'handling']) {
      const src = g[name] && typeof g[name] === 'object' ? g[name] : null;
      const home = GEAR_HOME[name];
      gearOut[name] = {
        p: src ? vec3(src.p ?? src.position, home.p) : home.p.slice(),
        q: src ? quatWxyz(src.q ?? src.quaternion, home.q) : home.q.slice(),
      };
    }
    let qpos = arr(f.hand_qpos).map((v) => num(v, 0));
    if (qpos.length < 20) qpos = qpos.concat(new Array(20 - qpos.length).fill(0));
    if (qpos.length > 20) qpos = qpos.slice(0, 20);
    const metrics = normalizeMetricFrame(f, fallbackStage);
    return {
      t: f.t,
      stage: stageId || fallbackStage,
      state: String(f.state ?? metrics.state ?? ''),
      phase: String(f.phase ?? ''),
      hand_qpos: qpos,
      gears: gearOut,
      // P1.5 (and generic) contact / lift / pin fields — absent in P0/P1 frames → safe defaults
      pin: normalizePin(f.pin),
      hand_ncon: num(f.hand_ncon ?? metrics.hand_ncon, 0),
      hand_contact_force_n: num(f.hand_contact_force_n ?? metrics.hand_contact_force_n, 0),
      pin_ncon: num(f.pin_ncon ?? f.pin?.contacts, 0),
      pin_force_n: num(f.pin_force_n ?? f.pin?.force_n, 0),
      pin_up_force_n: num(f.pin_up_force_n ?? f.pin?.up_force_n, 0),
      nest_ncon: num(f.nest_ncon, 0),
      table_ncon: num(f.table_ncon, 0),
      lift_mm: num(f.lift_mm ?? metrics.lift_mm, 0),
      hub_bottom_mm: num(f.hub_bottom_mm, 18 + num(f.lift_mm ?? metrics.lift_mm, 0)),
      pin_top_mm: num(f.pin_top_mm ?? f.pin?.top_z_mm, 28),
      pin_clearance_mm: num(f.pin_clearance_mm, 0),
      horizontal_offset_mm: num(f.horizontal_offset_mm, 0),
      target_distance_mm: num(f.target_distance_mm, 0),
      target_region: Boolean(f.target_region),
      grip_established: Boolean(f.grip_established ?? metrics.grip_established),
      free_of_fixture: Boolean(f.free_of_fixture),
      gear_speed_m_s: num(f.gear_speed_m_s, 0),
      // P2 single-gear insertion fields (absent in other modes → safe defaults)
      p2Stage: f.stage && typeof f.stage === 'object'
        ? { qpos_mm: num(f.stage.qpos_mm, 0), deployed: Boolean(f.stage.deployed), force_n: num(f.stage.force_n, 0) }
        : { qpos_mm: 0, deployed: false, force_n: 0 },
      p2_ncon: num(f.p2_ncon, 0),
      p2_contact_force_n: num(f.p2_contact_force_n, 0),
      p2_names: arr(f.p2_names).map(String),
      on_seat_contacts: num(f.on_seat_contacts, 0),
      on_shaft_contacts: num(f.on_shaft_contacts, 0),
      offA_mm: num(f.offA_mm, 0),
      axis_tilt_deg: num(f.axis_tilt_deg, 0),
      yaw_deg: num(f.yaw_deg, 0),
      insertion_depth_mm: num(f.insertion_depth_mm, 0),
      seated: Boolean(f.seated),
      hand_clear: Boolean(f.hand_clear),
      metrics,
    };
  });

  // If no frames at all, synthesize a single held frame from the gear homes so
  // the stage still renders something rather than throwing.
  if (!frames.length) {
    frames.push({
      t: 0,
      stage: fallbackStage,
      hand_qpos: new Array(20).fill(0),
      gears: { rig_drive: { p: GEAR_HOME.rig_drive.p.slice(), q: GEAR_HOME.rig_drive.q.slice() }, rig_driven: { p: GEAR_HOME.rig_driven.p.slice(), q: GEAR_HOME.rig_driven.q.slice() }, handling: { p: GEAR_HOME.handling.p.slice(), q: GEAR_HOME.handling.q.slice() } },
      metrics: normalizeMetricFrame({}, fallbackStage),
    });
  }

  const events = arr(raw.events)
    .filter((e) => e && isNum(Number(e.t)))
    .map((e, i) => ({ t: Number(e.t), type: String(e.type ?? 'event'), label: String(e.label ?? e.type ?? `Event ${i + 1}`) }))
    .sort((a, b) => a.t - b.t);

  const rawSummary = raw.summary && typeof raw.summary === 'object' ? raw.summary : {};
  const verdictDefault = mode === 'dexterity' ? 'partial' : 'pass';
  const checks = normalizeChecks(rawSummary.checks);
  const summary = {
    verdict: normalizeVerdict(rawSummary.verdict, verdictDefault),
    headline: String(rawSummary.headline ?? (mode === 'dexterity' ? 'Contact grasp & arbor-guided lift — not a full assembly' : 'Transmission verified on a fixed-centre test rig')),
    metrics: rawSummary.metrics && typeof rawSummary.metrics === 'object' ? { ...rawSummary.metrics } : {},
    checks,
    stats: rawSummary.stats && typeof rawSummary.stats === 'object' ? { ...rawSummary.stats } : {},
    raw: rawSummary,
  };

  const physicsIn = raw.physics && typeof raw.physics === 'object' ? raw.physics : {};
  const physics = {
    engine: String(physicsIn.engine ?? 'MuJoCo'),
    version: String(physicsIn.version ?? '3.8.1'),
    dt: num(physicsIn.dt, 0.001),
    dt_ms: num(physicsIn.dt_ms, num(physicsIn.dt, 0.001) * 1000),
    integrator: String(physicsIn.integrator ?? 'implicitfast'),
    solver: String(physicsIn.solver ?? 'Newton'),
    iterations: num(physicsIn.iterations, 80),
    cone: String(physicsIn.cone ?? 'pyramidal'),
    sample_hz: num(physicsIn.sample_hz, fps),
    gravity_m_s2: num(physicsIn.gravity_m_s2, 9.81),
  };

  const titleDefault =
    mode === 'meshing'
      ? 'Transmission Verification · 17T → 31T'
      : mode === 'p15'
        ? 'P1.5 · Retractable Locating Pin'
        : mode === 'p2'
          ? 'P2 · Single-Gear Insertion'
          : 'Hand Dexterity Test · 17T handling gear';

  return {
    schema: String(raw.schema ?? 'bhl.trajectory.v1'),
    runId: String(raw.run_id ?? raw.runId ?? `run-${mode}`),
    mode,
    title: String(raw.title ?? titleDefault),
    subtitle: String(raw.subtitle ?? ''),
    createdAt: raw.created_at ?? raw.createdAt ?? null,
    software: raw.software && typeof raw.software === 'object' ? raw.software : {},
    acceptance: raw.acceptance && typeof raw.acceptance === 'object' ? raw.acceptance : {},
    duration_s: duration,
    fps,
    frameCount: frames.length,
    physics,
    stages,
    events,
    cameraPresets: normalizePresets(raw.camera_presets ?? raw.cameraPresets, mode),
    frames,
    summary,
    p15: raw.p15 && typeof raw.p15 === 'object' ? raw.p15 : null,
    p2: raw.p2 && typeof raw.p2 === 'object' ? raw.p2 : null,
    raw,
  };
}

const DEFAULT_ACCEPTANCE = MOCK_META.acceptance;
const DEFAULT_LINKS = MOCK_META.links;

function normalizeLinks(rawLinks) {
  const out = [];
  const seen = new Set();
  for (const l of [...arr(rawLinks), ...DEFAULT_LINKS]) {
    if (!l || typeof l !== 'object') continue;
    const href = String(l.href ?? l.url ?? '').trim();
    if (!href || seen.has(href)) continue;
    out.push({ label: String(l.label ?? href), href });
    seen.add(href);
  }
  // Guarantee the three links the acceptance modal is required to expose.
  for (const href of ['/docs/ACCEPTANCE_REPORT.md', '/docs/P0_PHYSICS_REPORT.md', '/assets/gallery/index.html']) {
    if (!out.some((l) => l.href === href)) {
      out.push({ label: href.includes('gallery') ? 'Asset Gallery' : href.includes('ACCEPTANCE') ? 'Acceptance Report' : 'Physics Report', href });
    }
  }
  return out;
}

function normalizeExperiment(e, i) {
  if (!e || typeof e !== 'object') return null;
  const rows = arr(e.rows ?? e.table)
    .filter((r) => r && typeof r === 'object')
    .map((r) => ({ ...r }));
  return {
    name: String(e.name ?? `Experiment ${i + 1}`),
    description: String(e.description ?? e.note ?? e.summary ?? ''),
    note: String(e.note ?? ''),
    rows,
  };
}

export function normalizeMeta(rawInput) {
  const raw = rawInput && typeof rawInput === 'object' ? rawInput : {};
  const fallback = MOCK_META;
  const acc = raw.acceptance && typeof raw.acceptance === 'object' ? raw.acceptance : {};
  const rawP15 = raw.p15 && typeof raw.p15 === 'object' ? raw.p15 : null;
  const rawP2 = raw.p2 && typeof raw.p2 === 'object' ? raw.p2 : null;
  const acceptance = {
    verdict: normalizeVerdict(acc.verdict, 'fail'),
    scope: String(acc.scope ?? DEFAULT_ACCEPTANCE.scope),
    headline: String(acc.headline ?? DEFAULT_ACCEPTANCE.headline),
    summary: String(acc.summary ?? DEFAULT_ACCEPTANCE.summary),
    passed: Array.isArray(acc.passed) ? acc.passed.map(String) : DEFAULT_ACCEPTANCE.passed.slice(),
    not_achieved: Array.isArray(acc.not_achieved) ? acc.not_achieved.map(String) : DEFAULT_ACCEPTANCE.not_achieved.slice(),
    verdict_definition: String(acc.verdict_definition ?? ''),
    report_path: String(acc.report_path ?? '/docs/ACCEPTANCE_REPORT.md'),
    physics_report_path: String(acc.physics_report_path ?? '/docs/P0_PHYSICS_REPORT.md'),
    p15_verdict: acc.p15_verdict ? normalizeVerdict(acc.p15_verdict) : rawP15?.verdict ? normalizeVerdict(rawP15.verdict) : null,
    p15_scope: String(acc.p15_scope ?? rawP15?.scope ?? ''),
    p15_report_path: String(acc.p15_report_path ?? rawP15?.report_path ?? '/docs/P1_5_REPORT.md'),
    p2_verdict: acc.p2_verdict ? normalizeVerdict(acc.p2_verdict) : rawP2?.verdict ? normalizeVerdict(rawP2.verdict) : null,
    p2_scope: String(acc.p2_scope ?? rawP2?.scope ?? ''),
    p2_report_path: String(acc.p2_report_path ?? rawP2?.report_path ?? '/docs/P2_REPORT.md'),
    evidence: acc.evidence && typeof acc.evidence === 'object' ? acc.evidence : null,
    note: String(acc.note ?? ''),
  };
  const modesRaw = arr(raw.modes).filter((m) => m && m.id);
  const modes = modesRaw.length
    ? modesRaw.map((m) => ({
        id: String(m.id),
        label: String(m.label ?? m.id),
        kicker: String(m.kicker ?? ''),
        description: String(m.description ?? ''),
        verdict: m.verdict ? normalizeVerdict(m.verdict) : null,
      }))
    : fallback.modes.map((m) => ({ ...m }));
  const experiments = arr(raw.experiments).map(normalizeExperiment).filter(Boolean);
  const p15 = rawP15
    ? {
        ...rawP15,
        available: rawP15.available !== false,
        verdict: normalizeVerdict(rawP15.verdict, 'pass'),
        scope: String(rawP15.scope ?? ''),
        headline: String(rawP15.headline ?? ''),
        run_id: String(rawP15.run_id ?? ''),
        duration_s: num(rawP15.duration_s, 11),
        metrics: rawP15.metrics && typeof rawP15.metrics === 'object' ? { ...rawP15.metrics } : {},
        checks: normalizeChecks(rawP15.checks),
        states: arr(rawP15.states).map(String),
        transitions: arr(rawP15.transitions).filter((x) => x && typeof x === 'object'),
        fixture: rawP15.fixture && typeof rawP15.fixture === 'object' ? rawP15.fixture : null,
        target_region: rawP15.target_region && typeof rawP15.target_region === 'object' ? rawP15.target_region : null,
        formal: rawP15.formal && typeof rawP15.formal === 'object' ? rawP15.formal : null,
        failures: rawP15.failures && typeof rawP15.failures === 'object' ? rawP15.failures : null,
        geometry: rawP15.geometry && typeof rawP15.geometry === 'object' ? rawP15.geometry : null,
        video_path: String(rawP15.video_path ?? ''),
        poster_path: String(rawP15.poster_path ?? ''),
        report_path: String(rawP15.report_path ?? '/docs/P1_5_REPORT.md'),
      }
    : null;
  const p15Links = [];
  if (p15) {
    if (p15.video_path) p15Links.push({ label: 'P1.5 Demo Video', href: p15.video_path });
    if (p15.report_path) p15Links.push({ label: 'P1.5 Report', href: p15.report_path });
    if (p15.poster_path) p15Links.push({ label: 'P1.5 Poster', href: p15.poster_path });
  }
  const p2 = rawP2
    ? {
        ...rawP2,
        available: rawP2.available !== false,
        verdict: normalizeVerdict(rawP2.verdict, 'pass'),
        scope: String(rawP2.scope ?? ''),
        headline: String(rawP2.headline ?? ''),
        run_id: String(rawP2.run_id ?? ''),
        duration_s: num(rawP2.duration_s, 14),
        metrics: rawP2.metrics && typeof rawP2.metrics === 'object' ? { ...rawP2.metrics } : {},
        checks: normalizeChecks(rawP2.checks),
        states: arr(rawP2.states).map(String),
        transitions: arr(rawP2.transitions).filter((x) => x && typeof x === 'object'),
        fixture: rawP2.fixture && typeof rawP2.fixture === 'object' ? rawP2.fixture : null,
        stage: rawP2.stage && typeof rawP2.stage === 'object' ? rawP2.stage : null,
        formal: rawP2.formal && typeof rawP2.formal === 'object' ? rawP2.formal : null,
        failures: rawP2.failures && typeof rawP2.failures === 'object' ? rawP2.failures : null,
        geometry: rawP2.geometry && typeof rawP2.geometry === 'object' ? rawP2.geometry : null,
        video_path: String(rawP2.video_path ?? ''),
        poster_path: String(rawP2.poster_path ?? ''),
        report_path: String(rawP2.report_path ?? '/docs/P2_REPORT.md'),
      }
    : null;
  const p2Links = [];
  if (p2) {
    if (p2.video_path) p2Links.push({ label: 'P2 Demo Video', href: p2.video_path });
    if (p2.report_path) p2Links.push({ label: 'P2 Report', href: p2.report_path });
    if (p2.poster_path) p2Links.push({ label: 'P2 Poster', href: p2.poster_path });
  }
  return {
    app: {
      name: String(raw.app?.name ?? fallback.app.name),
      tagline: String(raw.app?.tagline ?? fallback.app.tagline),
      version: String(raw.app?.version ?? fallback.app.version),
      engine: String(raw.app?.engine ?? fallback.app.engine),
      project: String(raw.app?.project ?? ''),
    },
    modes,
    acceptance,
    p15,
    p2,
    experiments,
    links: normalizeLinks([...p2Links, ...p15Links, ...arr(raw.links)]),
    attribution: String(raw.attribution ?? fallback.attribution),
    disclaimer: String(raw.disclaimer ?? ''),
    raw,
  };
}

/* ─────────────────────────── fetching ─────────────────────────── */

async function fetchJSON(url, timeoutMs = 7000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url, { signal: ctrl.signal, cache: 'no-store', headers: { Accept: 'application/json' } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return { ok: true, data, mock: res.headers.get('x-bhl-mock') === '1', error: null };
  } catch (err) {
    return { ok: false, data: null, mock: false, error: err && err.name === 'AbortError' ? 'timeout' : String(err?.message || err) };
  } finally {
    clearTimeout(timer);
  }
}

function unwrapTrajectory(data) {
  if (!data || typeof data !== 'object') return null;
  if (Array.isArray(data.frames)) return data;
  if (data.trajectory && Array.isArray(data.trajectory.frames)) return data.trajectory;
  if (data.data && Array.isArray(data.data.frames)) return data.data;
  return null;
}

/**
 * Load meta + both trajectories in parallel. Any failed resource falls back to
 * the bundled sample; each mode carries its own provenance so the UI can flag
 * exactly which pane is showing illustrative preview data.
 */
export async function loadWorkcellData({ timeoutMs = 7000 } = {}) {
  const issues = [];
  const [metaRes, meshRes, dexRes, p15Res, p2Res] = await Promise.all([
    fetchJSON('/api/meta', Math.min(4500, timeoutMs)),
    fetchJSON('/api/trajectory?mode=meshing', timeoutMs),
    fetchJSON('/api/trajectory?mode=dexterity', timeoutMs),
    fetchJSON('/api/trajectory?mode=p15', timeoutMs),
    fetchJSON('/api/trajectory?mode=p2', timeoutMs),
  ]);

  let mockMeta = null;
  try {
    mockMeta = buildMockTrajectories();
  } catch (err) {
    issues.push(`mock: ${err?.message || err}`);
    mockMeta = { meshing: normalizeTrajectory({}, 'meshing'), dexterity: normalizeTrajectory({}, 'dexterity'), p15: normalizeTrajectory({}, 'p15'), p2: normalizeTrajectory({}, 'p2') };
  }

  let meta = normalizeMeta(MOCK_META);
  let metaSource = 'mock';
  if (metaRes.ok && metaRes.data && typeof metaRes.data === 'object') {
    meta = normalizeMeta(metaRes.data);
    metaSource = metaRes.mock ? 'preview' : 'live';
  } else {
    issues.push(`meta: ${metaRes.error || 'unavailable'}`);
  }

  const out = {};
  let meshSource = 'mock';
  let dexSource = 'mock';
  let p15Source = 'mock';
  let p2Source = 'mock';
  for (const [mode, res] of [['meshing', meshRes], ['dexterity', dexRes], ['p15', p15Res], ['p2', p2Res]]) {
    const raw = res.ok ? unwrapTrajectory(res.data) : null;
    if (raw) {
      out[mode] = normalizeTrajectory(raw, mode);
      const src = res.mock ? 'preview' : 'live';
      if (mode === 'meshing') meshSource = src;
      else if (mode === 'dexterity') dexSource = src;
      else if (mode === 'p15') p15Source = src;
      else p2Source = src;
    } else {
      out[mode] = normalizeTrajectory(unwrapTrajectory(mockMeta[mode]) || {}, mode);
      issues.push(`${mode}: ${res.error || 'malformed payload'} — using bundled sample`);
    }
  }

  let source = 'live';
  if (meshSource === 'mock' || dexSource === 'mock' || p15Source === 'mock' || p2Source === 'mock' || metaSource === 'mock' || metaSource === 'preview') source = 'offline';
  else if (meshSource === 'preview' || dexSource === 'preview' || p15Source === 'preview' || p2Source === 'preview') source = 'preview';
  if (meshSource === 'preview' || dexSource === 'preview' || p15Source === 'preview' || p2Source === 'preview' || metaSource === 'preview') {
    if (source !== 'offline') source = 'preview';
  }

  return {
    meta,
    trajectories: out,
    source,
    metaSource,
    modeSource: { meshing: meshSource, dexterity: dexSource, p15: p15Source, p2: p2Source },
    issues,
  };
}

/** Local-only fallback builder (used before any network or if everything fails). */
export function loadFallbackData() {
  const traj = buildMockTrajectories();
  return {
    meta: normalizeMeta(MOCK_META),
    trajectories: {
      meshing: normalizeTrajectory(traj.meshing, 'meshing'),
      dexterity: normalizeTrajectory(traj.dexterity, 'dexterity'),
      p15: normalizeTrajectory(traj.p15, 'p15'),
      p2: normalizeTrajectory(traj.p2, 'p2'),
    },
    source: 'offline',
    metaSource: 'mock',
    modeSource: { meshing: 'mock', dexterity: 'mock', p15: 'mock', p2: 'mock' },
    issues: ['offline preview'],
  };
}
