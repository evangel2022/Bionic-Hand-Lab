/**
 * Bundled sample trajectories + fallback /api/meta.
 *
 * These are illustrative, procedurally generated previews that conform to
 * docs/DATA_CONTRACT.md so the interface can be reviewed before the FastAPI
 * backend is reachable. They are NOT recorded MuJoCo states and the UI labels
 * them as an offline preview. The real backend responses always take precedence.
 *
 * Truth alignment (lead, 2026-12-25):
 *   meshing   → PASS, ratio slope ≈ −0.548386 vs −17/31 = −0.548387, dt = 1 ms
 *   dexterity → PARTIAL: contact grasp established + ~6 mm arbor-guided lift,
 *               held ~1.4 s, then lowered/released; NOT a free lift or assembly
 */
import { LAYOUT, FALLBACK_PRESETS } from './layout.js';

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;
const RATIO_THEORY = -17 / 31;
const MEASURED_RATIO = -0.548386;
const RATIO_ERROR = ((MEASURED_RATIO - RATIO_THEORY) / Math.abs(RATIO_THEORY)) * 100;

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (x) => {
  const u = clamp01(x);
  return u * u * (3 - 2 * u);
};
const sstep = (a, b, x) => smooth((x - a) / (b - a));
const lerp = (a, b, u) => a + (b - a) * u;
const blend = (a, b, u) => a.map((v, i) => lerp(v, b[i], u));
const r4 = (x) => Math.round(x * 1e4) / 1e4;
const r3 = (x) => Math.round(x * 1e3) / 1e3;
const r2 = (x) => Math.round(x * 1e2) / 1e2;

/* ────────────────────────── stage/event helpers ────────────────────────── */

const stageAt = (stages, t) => {
  for (const s of stages) if (t >= s.start_s && t < s.end_s) return s;
  return stages[stages.length - 1];
};

/* ────────────────────────── pose helpers ────────────────────────── */

// qpos order (20): index_1..4, middle_1..4, ring_1..4, pinky_1..4, thumb_mcp, thumb_2..4
function gesture20(a, b, th, t2, t3, spread = 0) {
  return [spread, a, b, b, 0, a, b, b, 0, a, b, b, -spread, a, b, b, th, t2, t3, t3];
}
const toRad = (arr) => arr.map((v) => v * DEG);

// Parked "open" pose from assets/hand/hand_poses.json.
const PARKED_DEG = [8, 0, 0, 0, 0, 0, 0, 0, -8, 0, 0, 0, -16, 0, 0, 0, 0, 0, 0, 0];

// Dexterity gesture keyframes mirror simulation/scene.py (HAND_INIT → LIFT).
const D_INIT = gesture20(20, 15, -80, 25, 12);
const D_PRE = gesture20(28, 35, -90, 35, 20);
const D_UNDER = gesture20(32, 50, -100, 60, 40);
const D_LIFT = gesture20(12, 65, -110, 60, 45);
const D_SQUEEZE = gesture20(11.5, 66.5, -111, 61.2, 46.2);
const D_PRE2 = blend(D_PRE, D_UNDER, 0.62);
const D_PRE_LOW = blend(D_PRE, D_UNDER, 0.34);

const rad = {
  parked: toRad(PARKED_DEG),
  init: toRad(D_INIT),
  pre: toRad(D_PRE),
  under: toRad(D_UNDER),
  lift: toRad(D_LIFT),
  squeeze: toRad(D_SQUEEZE),
  pre2: toRad(D_PRE2),
  preLow: toRad(D_PRE_LOW),
};

/* ────────────────────────── MESHING (11 s, 60 Hz) ────────────────────────── */

function driveTheta(t) {
  if (t <= 0) return 0;
  if (t < 1.25) return 0.32 * t * t; // 0.64 rad/s² ramp → 0.80 rad/s
  if (t < 9.4) return 0.5 + 0.8 * (t - 1.25);
  if (t < 10.9) {
    const u = t - 9.4;
    return 7.02 + 0.8 * u - (0.8 / 3) * u * u; // 0.533 rad/s² ramp-down
  }
  return 7.62;
}

function driveOmega(t) {
  if (t < 1.25) return 0.64 * t;
  if (t < 9.4) return 0.8;
  if (t < 10.9) return 0.8 - (0.8 / 1.5) * (t - 9.4);
  return 0;
}

const yawQuat = (yaw) => [Math.cos(yaw / 2), 0, 0, Math.sin(yaw / 2)];

function buildMeshing() {
  const fps = 60;
  const duration = 11.0;
  const n = Math.round(duration * fps) + 1;
  const stages = [
    {
      id: 'spin_up', index: 1, label: 'Spin-up', start_s: 0.0, end_s: 2.5, status: 'pass',
      detail: 'Servo ramps the 17T drive at 0.64 rad/s² to 0.80 rad/s. The 31T wheel is free on its bearing ahead of tooth contact.',
    },
    {
      id: 'engage', index: 2, label: 'Tooth Engagement', start_s: 2.5, end_s: 4.5, status: 'pass',
      detail: 'Backlash is taken up and the first tooth pair loads; contact force settles into a periodic meshing band by 2.9 s.',
    },
    {
      id: 'steady', index: 3, label: 'Steady Transmission', start_s: 4.5, end_s: 8.5, status: 'pass',
      detail: 'Constant-speed transmission through repeated tooth cycles. The 31T bronze wheel tracks the −17/31 kinematic ratio in the opposite direction.',
    },
    {
      id: 'audit', index: 4, label: 'Ratio Audit', start_s: 8.5, end_s: 11.0, status: 'pass',
      detail: 'Drive decelerates to rest from 9.4 s; the ratio slope is audited over the steady window against −17/31 = −0.548387.',
    },
  ];
  const events = [
    { t: 2.08, type: 'engagement', label: 'First tooth contact' },
    { t: 4.5, type: 'window', label: 'Steady window opens' },
    { t: 8.5, type: 'audit', label: 'Ratio audit begins' },
    { t: 10.6, type: 'check', label: 'Ratio slope confirmed · 0.0002% error' },
  ];
  const frames = [];
  for (let i = 0; i < n; i++) {
    const t = Math.min(duration, i / fps);
    const theta = driveTheta(t);
    const omega = driveOmega(t);
    const thetaDeg = theta / DEG;
    const env = sstep(2.08, 2.9, t) * (1 - sstep(9.5, 10.7, t));
    const force = env * (2.95 + 0.36 * Math.sin(TAU * 2.1645 * t + 0.6) + 0.13 * Math.sin(TAU * 4.329 * t + 1.1) + 0.05 * Math.sin(TAU * 0.31 * t));
    const ncon = env < 0.02 ? 0 : env < 0.35 ? 1 : 2;
    const steady = t >= 3.0;
    const drivenYaw = LAYOUT.gearYaw2 - (17 / 31) * theta;
    frames.push({
      t: r4(t),
      stage: stageAt(stages, t).id,
      hand_qpos: rad.parked.slice(),
      gears: {
        rig_drive: { p: [-0.18, 0.085, 0.03], q: yawQuat(theta).map(r4) },
        rig_driven: { p: [-0.132, 0.085, 0.03], q: yawQuat(drivenYaw).map(r4) },
        handling: { p: [0.012, 0.078, 0.025], q: [1, 0, 0, 0] },
      },
      metrics: {
        drive_angle_deg: r3(thetaDeg),
        driven_angle_deg: r3(MEASURED_RATIO * thetaDeg),
        measured_ratio: steady ? MEASURED_RATIO : null,
        ratio_theoretical: r4(RATIO_THEORY),
        ratio_error_pct: steady ? r4(RATIO_ERROR) : null,
        contact_force_n: r2(Math.max(0, force)),
        ncon_gear: ncon,
        drive_speed_rad_s: r3(omega),
        driven_speed_rad_s: r3(MEASURED_RATIO * omega),
        lift_mm: 0,
        hand_contact_force_n: 0,
        hand_ncon: 0,
        slip_mm: 0,
        grip_established: false,
      },
    });
  }
  return {
    schema: 'bhl.trajectory.v1',
    run_id: 'preview-meshing-001',
    mode: 'meshing',
    title: 'Transmission Verification · 17T → 31T',
    subtitle: 'Fixed-centre involute spur gear pair · 48.000 mm centres',
    created_at: '2026-12-25T13:30:00+08:00',
    duration_s: duration,
    fps,
    physics: {
      engine: 'MuJoCo', version: '3.8.1', dt: 0.001, integrator: 'implicitfast',
      solver: 'Newton', iterations: 80, cone: 'pyramidal', sample_hz: 60,
    },
    stages,
    events,
    camera_presets: FALLBACK_PRESETS.meshing,
    frames,
    summary: {
      verdict: 'pass',
      headline: 'Ratio slope −0.548386 vs −17/31 (−0.548387) theoretical — 0.0002% error',
      metrics: {
        ratio_measured: MEASURED_RATIO,
        ratio_slope: MEASURED_RATIO,
        ratio_theoretical: r4(RATIO_THEORY),
        ratio_error_pct: r4(RATIO_ERROR),
        max_contact_force_n: 3.5,
        mean_abs_penetration_mm: 0.0,
        dt_ms: 1.0,
        contact_fraction: 0.93,
        lift_mm: 0.0,
      },
      checks: [
        { id: 'ratio', label: 'Transmission ratio slope within ±0.5% of −17/31', status: 'pass', value: '0.0002% error' },
        { id: 'direction', label: 'Driven wheel rotates opposite to the drive', status: 'pass', value: 'negative slope' },
        { id: 'contact', label: 'Tooth contact maintained through the steady window', status: 'pass', value: '2 contacts · 3.5 N peak' },
        { id: 'integrity', label: 'No tooth skip or stall over the 11 s run', status: 'pass', value: '17T: 1.26 revs' },
        { id: 'penetration', label: 'Mean contact penetration below 0.05 mm', status: 'pass', value: '0.00 mm' },
      ],
    },
  };
}

/* ────────────────────────── DEXTERITY (8 s, 60 Hz) ────────────────────────── */

function dexPose(t) {
  if (t < 1.2) return blend(rad.init, rad.pre, smooth(t / 1.2));
  if (t < 2.2) return blend(rad.pre, rad.pre2, smooth((t - 1.2) / 1.0));
  if (t < 3.2) return blend(rad.pre2, rad.under, smooth((t - 2.2) / 1.0));
  if (t < 4.6) return blend(rad.under, rad.lift, smooth((t - 3.2) / 1.4));
  if (t < 6.0) return blend(rad.lift, rad.squeeze, smooth((t - 4.6) / 0.5));
  if (t < 7.1) return blend(rad.squeeze, rad.preLow, smooth((t - 6.0) / 1.1));
  return blend(rad.preLow, rad.init, smooth((t - 7.1) / 0.9));
}

function dexLift(t) {
  if (t < 3.55) return 0;
  if (t < 4.55) return 6.0 * smooth((t - 3.55) / 1.0);
  if (t < 5.95) return 6.0 + 0.05 * Math.sin(TAU * 1.1 * (t - 4.55));
  if (t < 6.85) return 6.0 * (1 - smooth((t - 5.95) / 0.9));
  return 0;
}

function buildDexterity() {
  const fps = 60;
  const duration = 8.0;
  const n = Math.round(duration * fps) + 1;
  const stages = [
    {
      id: 'approach', index: 1, label: 'Approach', start_s: 0.0, end_s: 1.2, status: 'pass',
      detail: 'The CRAFT hand advances from its parked pose toward the 17T handling gear seated on the locating nest.',
    },
    {
      id: 'pre_grasp', index: 2, label: 'Pre-grasp', start_s: 1.2, end_s: 2.2, status: 'pass',
      detail: 'Thumb, index and middle fingers open into a tripod pre-grasp above the rim; ring and pinky stay splayed clear.',
    },
    {
      id: 'contact', index: 3, label: 'Contact', start_s: 2.2, end_s: 3.2, status: 'pass',
      detail: 'Three fingertips close onto the 17T rim. Contact force rises and the grasp is established at ≈2.6 s.',
    },
    {
      id: 'lift', index: 4, label: 'Arbor-guided Lift', start_s: 3.2, end_s: 4.6, status: 'pass',
      detail: 'Fingers curl to raise the gear ≈6 mm along the locating pin. The pin keeps the gear captured — this is not a free lift.',
    },
    {
      id: 'hold', index: 5, label: 'Hold', start_s: 4.6, end_s: 6.0, status: 'pass',
      detail: 'The grasp holds the raised gear for ≈1.4 s with three to four pad contacts and sub-millimetre slip.',
    },
    {
      id: 'release', index: 6, label: 'Release', start_s: 6.0, end_s: 7.1, status: 'pass',
      detail: 'Fingers open while the gear settles back onto the anodised nest; the locating pin is released at ≈6.9 s.',
    },
    {
      id: 'retreat', index: 7, label: 'Retreat', start_s: 7.1, end_s: 8.0, status: 'pass',
      detail: 'The hand opens and returns to its approach pose above the empty nest.',
    },
  ];
  const events = [
    { t: 2.38, type: 'contact', label: 'First pad contact · thumb on 17T rim' },
    { t: 2.62, type: 'grasp', label: 'Three-pad grasp established' },
    { t: 3.55, type: 'lift', label: 'Arbor-guided lift begins' },
    { t: 4.55, type: 'peak', label: 'Lift peak +6.0 mm · hold begins' },
    { t: 5.95, type: 'hold', label: 'Hold complete · 1.4 s' },
    { t: 6.10, type: 'release', label: 'Lowering gear to the nest' },
    { t: 6.90, type: 'seat', label: 'Gear reseated on locating pin' },
  ];
  const frames = [];
  for (let i = 0; i < n; i++) {
    const t = Math.min(duration, i / fps);
    const lift = Math.max(0, dexLift(t));
    const env = sstep(2.34, 2.95, t) * (1 - sstep(6.05, 6.8, t));
    const force = env * (2.72 + 0.55 * sstep(3.3, 4.45, t) + 0.16 * Math.sin(TAU * 3.1 * t + 0.4) + 0.07 * Math.sin(TAU * 7.3 * t));
    const ncon = t < 2.34 ? 0 : t < 2.48 ? 1 : t < 2.62 ? 2 : t < 3.95 ? 3 : t < 5.95 ? 4 : t < 6.25 ? 3 : t < 6.55 ? 2 : t < 6.8 ? 1 : 0;
    let slip;
    if (t < 3.55) slip = 0;
    else if (t < 4.55) slip = 0.42 * smooth((t - 3.55) / 1.0);
    else if (t < 5.95) slip = 0.42 + 0.1 * smooth((t - 4.55) / 1.4) + 0.02 * Math.sin(TAU * 1.7 * t);
    else if (t < 6.9) slip = 0.55 + 0.42 * smooth((t - 5.95) / 0.9);
    else slip = 0.97;
    const yaw = 0.035 * smooth((t - 3.55) / 1.0) * (1 - smooth((t - 5.95) / 0.95));
    frames.push({
      t: r4(t),
      stage: stageAt(stages, t).id,
      hand_qpos: dexPose(t).map((v) => Math.round(v * 1e5) / 1e5),
      gears: {
        rig_drive: { p: [-0.18, 0.085, 0.03], q: [1, 0, 0, 0] },
        rig_driven: { p: [-0.132, 0.085, 0.03], q: yawQuat(LAYOUT.gearYaw2).map(r4) },
        handling: { p: [0.012, 0.078, r4(0.025 + lift / 1000)], q: yawQuat(yaw).map(r5) },
      },
      metrics: {
        drive_angle_deg: 0,
        driven_angle_deg: 0,
        measured_ratio: null,
        ratio_theoretical: r4(RATIO_THEORY),
        ratio_error_pct: null,
        contact_force_n: 0,
        ncon_gear: 0,
        drive_speed_rad_s: 0,
        driven_speed_rad_s: 0,
        lift_mm: r2(lift),
        hand_contact_force_n: r2(Math.max(0, force)),
        hand_ncon: ncon,
        slip_mm: r2(Math.max(0, slip)),
        grip_established: t >= 2.62 && t < 6.3,
      },
    });
  }
  return {
    schema: 'bhl.trajectory.v1',
    run_id: 'preview-dexterity-001',
    mode: 'dexterity',
    title: 'Hand Dexterity Test · 17T handling gear',
    subtitle: 'CRAFT five-finger hand · contact grasp & arbor-guided lift',
    created_at: '2026-12-25T13:42:00+08:00',
    duration_s: duration,
    fps,
    physics: {
      engine: 'MuJoCo', version: '3.8.1', dt: 0.001, integrator: 'implicitfast',
      solver: 'Newton', iterations: 80, cone: 'pyramidal', sample_hz: 60,
    },
    stages,
    events,
    camera_presets: FALLBACK_PRESETS.dexterity,
    frames,
    summary: {
      verdict: 'partial',
      headline: 'Contact grasp established — gear lifted ≈6.0 mm along the locating arbor and held 1.4 s. Not a free lift or assembly.',
      metrics: {
        lift_mm: 6.0,
        lift_peak_mm: 6.0,
        hold_s: 1.4,
        max_hand_contact_n: 3.6,
        max_contact_force_n: 3.6,
        contact_fraction: 0.58,
        slip_mm: 0.97,
        dt_ms: 1.0,
      },
      checks: [
        { id: 'contact', label: 'Tripod pad contact on the 17T rim (thumb + index + middle)', status: 'pass', value: '3 pads · t ≈ 2.6 s' },
        { id: 'grip', label: 'Grip established before lift', status: 'pass', value: '2.62 s' },
        { id: 'arbor_lift', label: 'Arbor-guided lift clears 5 mm', status: 'pass', value: '6.0 mm peak' },
        { id: 'hold', label: 'Raised gear held for ≥ 1.0 s', status: 'pass', value: '1.4 s hold' },
        { id: 'release', label: 'Gear lowered back onto the locating nest', status: 'pass', value: 'lift → 0.0 mm' },
        { id: 'free_lift', label: 'Free lift clear of the locating arbor / in-hand transport', status: 'not_achieved', value: 'not claimed — arbor-guided only' },
      ],
    },
  };
}

const r5 = (x) => Math.round(x * 1e5) / 1e5;

/* ────────────────────────── P1.5 (11 s, 60 Hz) — illustrative fallback ────────────────────────── */

function kf(keys, t) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1];
      const [t1, v1] = keys[i];
      return v0 + (v1 - v0) * smooth((t - t0) / Math.max(1e-9, t1 - t0));
    }
  }
  return keys[keys.length - 1][1];
}

function buildP15() {
  const fps = 60;
  const duration = 11.0;
  const n = Math.round(duration * fps) + 1;
  const states = [
    ['IDLE', 'Idle', 0.0, 0.9, 'settle hand + gear on locating pin'],
    ['APPROACH', 'Approach', 0.9, 2.7, 'PRE -> UNDER; no object motion'],
    ['GRASP', 'Grasp', 2.7, 3.5, 'thumb-back opposing grasp on the rim; pin still extended'],
    ['VERIFY_GRASP', 'Verify Grasp', 3.5, 3.85, 'measure contacts, force, lift and pin extension for 0.35 s'],
    ['RETRACT_LOCATING_PIN', 'Retract Locating Pin', 3.85, 4.81, 'drive pin 12 mm downward; monitor pin force and gear z'],
    ['VERIFY_PIN_RELEASE', 'Verify Pin Release', 4.81, 4.96, 'check pin stroke, zero pin contact, no upward gear motion, grip retained'],
    ['LIFT', 'Lift', 4.96, 6.16, 'five-finger hand raises the gear off the nest; pin is fully retracted'],
    ['VERIFY_FREE_CLEARANCE', 'Verify Free Clearance', 6.16, 6.56, '0.4 s window: hand-only lift, no pin/nest/table contact, hub clear'],
    ['FREE_TRANSPORT', 'Free Transport', 6.56, 9.41, 'ring/thumb gait carries the gear to the fixed transfer zone'],
    ['VERIFY_TRANSPORT', 'Verify Transport', 9.41, 10.41, '1.0 s stable hold in fixed target region, no fixture contact'],
    ['P1.5_SUCCESS', 'P1.5 Success', 10.41, 11.0, 'gear held free in transfer zone; no insertion claimed'],
  ];
  const stages = states.map(([id, label, start_s, end_s, detail], i) => ({ id, index: i + 1, label, start_s, end_s, status: 'pass', detail }));
  const events = [
    { t: 3.85, type: 'grasp', label: 'VERIFY_GRASP PASS · pin retract enabled' },
    { t: 4.96, type: 'pin_released', label: 'VERIFY_PIN_RELEASE PASS · pin retracted 12.0 mm' },
    { t: 6.56, type: 'verify', label: 'VERIFY_FREE_CLEARANCE PASS · hand-only free lift' },
    { t: 10.41, type: 'success', label: 'VERIFY_TRANSPORT PASS · P1.5 SUCCESS' },
  ];
  const target = [0.0228, 0.0652];
  const liftKeys = [[0, 0], [2.2, 0], [3.4, 5.8], [3.85, 5.63], [4.5, 4.75], [4.96, 4.29], [5.2, 5.08], [5.62, 14.83], [6.0, 12.47], [6.56, 11.58], [7.0, 13.28], [8.0, 12.45], [9.0, 13.26], [9.41, 13.02], [9.8, 12.83], [10.2, 12.63], [10.41, 12.53], [11.0, 12.26]];
  const xKeys = [[0, 0.012], [3.5, 0.012], [5.62, 0.0149], [6.56, 0.0195], [8.0, 0.0201], [9.41, 0.0203], [11.0, 0.0205]];
  const yKeys = [[0, 0.078], [3.5, 0.0775], [4.5, 0.0779], [5.62, 0.0688], [6.56, 0.0687], [7.0, 0.0671], [8.0, 0.0669], [9.41, 0.0666], [10.41, 0.0673], [11.0, 0.0677]];
  const frames = [];
  for (let i = 0; i < n; i++) {
    const t = Math.min(duration, i / fps);
    let state = states[states.length - 1][0];
    for (const s of states) if (t >= s[2] && t < s[3]) { state = s[0]; break; }
    const qpos = -12.0 * smooth((t - 3.92) / 0.5);
    const top = 28 + qpos;
    const travel = Math.max(0, -qpos);
    const retracted = qpos <= -11.9;
    const lift = Math.max(0, kf(liftKeys, t));
    const gx = kf(xKeys, t);
    const gy = kf(yKeys, t);
    const gz = 0.025 + lift / 1000;
    const tdist = Math.hypot(gx * 1000 - target[0] * 1000, gy * 1000 - target[1] * 1000);
    const free = t >= 4.0;
    const grip = t >= 2.7;
    const env = sstep(2.18, 2.85, t);
    const hForce = env * (t < 4.96 ? 3.0 + 0.25 * Math.sin(TAU * 1.7 * t) : t < 9.41 ? 8.2 + 1.4 * Math.sin(TAU * 1.3 * t) : 13.1 + 0.35 * Math.sin(TAU * 1.1 * t));
    const hNcon = t < 2.18 ? 0 : t < 2.7 ? 3 : t < 3.5 ? 6 : t < 4.96 ? 9 : t < 9.41 ? 11 : 15;
    const retractEnv = sstep(3.92, 4.0, t) * (1 - sstep(4.15, 4.32, t));
    const pinContact = t < 3.92 ? 2 : retractEnv > 0.2 ? 2 : 0;
    const pinForce = t < 3.92 ? 1.3 + 0.15 * Math.sin(TAU * 1.9 * t) : retractEnv * 1.4;
    const pinUp = t < 3.92 ? 0.028 * env : Math.max(0, 0.048 * Math.sin(Math.PI * clamp01((t - 3.92) / 0.35)));
    const nestNcon = t < 2.2 ? 208 : t < 2.75 ? Math.round(208 * (1 - smooth((t - 2.2) / 0.55))) : 0;
    const qa = [0.889, 0.456, -0.035, 0.008];
    const skew = smooth((t - 3.5) / 5.2);
    const q = [1 + (qa[0] - 1) * skew, qa[1] * skew, qa[2] * skew, qa[3] * skew];
    const qn = Math.hypot(q[0], q[1], q[2], q[3]) || 1;
    frames.push({
      t: r4(t),
      state,
      stage: state,
      phase: '',
      hand_qpos: dexPose(t).map((v) => Math.round(v * 1e5) / 1e5),
      gears: {
        rig_drive: { p: [-0.18, 0.085, 0.03], q: [1, 0, 0, 0] },
        rig_driven: { p: [-0.132, 0.085, 0.03], q: yawQuat(LAYOUT.gearYaw2).map(r4) },
        handling: { p: [Math.round(gx * 1e5) / 1e5, Math.round(gy * 1e5) / 1e5, Math.round(gz * 1e5) / 1e5], q: q.map((v) => Math.round((v / qn) * 1e5) / 1e5) },
      },
      pin: { qpos_mm: r3(qpos), qvel_mm_s: 0, ctrl_mm: r3(qpos), body_z_mm: r3(top - 5), top_z_mm: r3(top), travel_mm: r3(travel), retracted, extension_mm: r3(Math.max(0, top - 16)), contacts: pinContact, force_n: r3(pinForce), up_force_n: r4(pinUp) },
      hand_ncon: hNcon,
      hand_contact_force_n: r2(Math.max(0, hForce)),
      pin_ncon: pinContact,
      pin_force_n: r3(pinForce),
      pin_up_force_n: r4(pinUp),
      nest_ncon: nestNcon,
      table_ncon: 0,
      lift_mm: r2(lift),
      hub_bottom_mm: r2(18 + lift),
      pin_top_mm: r3(top),
      pin_clearance_mm: r2(18 + lift - top),
      horizontal_offset_mm: r2(tdist),
      target_distance_mm: r2(tdist),
      target_region: tdist <= 8.0,
      grip_established: grip,
      free_of_fixture: free,
      gear_speed_m_s: 0.0005,
      metrics: { lift_mm: r2(lift), hand_contact_force_n: r2(Math.max(0, hForce)), hand_ncon: hNcon, grip_established: grip, pin_extension_mm: r3(Math.max(0, top - 16)), pin_travel_mm: r3(travel), pin_clearance_mm: r2(18 + lift - top), free_of_fixture: free, target_distance_mm: r2(tdist), pin_up_force_n: r4(pinUp), nest_ncon: nestNcon },
    });
  }
  return {
    schema: 'bhl.trajectory.v1',
    run_id: 'preview-p15-001',
    mode: 'p15',
    title: 'P1.5 · Retractable Locating Pin',
    subtitle: 'CRAFT five-finger hand · retractable pin · hand-only free lift & transfer',
    created_at: '2026-12-25T18:48:25+08:00',
    duration_s: duration,
    fps,
    physics: { engine: 'MuJoCo', version: '3.8.1', dt: 0.001, dt_ms: 1.0, integrator: 'implicitfast', solver: 'Newton', iterations: 80, cone: 'pyramidal', sample_hz: 60, gravity_m_s2: 9.81 },
    p15: { scope: 'P1.5 fixture geometry recovery: retractable locating pin + free hand-only lift + free transport hold (no insertion)', target_region: { xy: target, z_range: [0.03, 0.041], xy_radius_mm: 8 }, states: states.map((s) => s[0]), transitions: states.map(([id, , st], k) => ({ t: st, state: id, detail: stages[k].detail })) },
    stages,
    events,
    camera_presets: FALLBACK_PRESETS.p15,
    frames,
    summary: {
      verdict: 'pass',
      headline: 'Pin releases after verified grasp; hand-only free lift 14.8 mm; stable target hold 12.8 mm mean',
      metrics: { pin_travel_mm: 12.015, pin_top_min_mm: 15.985, pin_up_force_max_n: 0.0481, pin_force_max_n: 1.452, pin_contacts_after_release: 0, gear_rise_during_retract_mm: -0.117, grasp_first_contact_s: 2.184, grasp_hand_force_mean_n: 3.011, lift_peak_mm: 14.83, lift_hold_mean_mm: 12.767, free_clearance_min_mm: 13.593, target_distance_max_mm: 3.16, horizontal_offset_at_lift_mm: 9.95, hold_contact_fraction: 1, hold_min_hand_force_n: 12.944, hold_max_gear_speed_m_s: 0.0009, hold_free_fraction: 1, final_pos_mm: [20.48, 67.67, 37.26], duration_s: 11, finite: true, solver_warnings: 0 },
      checks: stages.map((s, i) => ({ id: s.id, label: `${s.label} — ${s.detail}`, status: 'pass', value: '' })),
      stats: { frames: frames.length, steps: 11000, hand_contact_frames: 529, pin_retracted_frames: 404, wall_seconds: 1.16 },
    },
    acceptance: { stage_scope: 'P1.5 fixture geometry recovery: retractable locating pin + free hand-only lift + free transport hold (no insertion)', p15_verdict: 'pass', full_v11_assembly: 'not_claimed', note: 'P1.5 verifies pin release, hand-only free lift and a stable free hold in a fixed transfer zone. Shaft insertion, second gear, lock and hand-driven transmission are NOT claimed.', target_region: { xy: target, z_range: [0.03, 0.041], xy_radius_mm: 8 } },
  };
}

/* ────────────────────────── P2 (14 s, 60 Hz) — illustrative fallback ────────────────────────── */

function buildP2() {
  const fps = 60;
  const duration = 14.0;
  const n = Math.round(duration * fps) + 1;
  const states = [
    ['INITIALIZE', 'Initialize', 0.0, 0.9, 'settle; pin extended; stage parked at x=42.1 mm'],
    ['FIRST_GEAR_APPROACH', 'First Gear Approach', 0.9, 2.7, 'PRE -> UNDER around the 17T rim'],
    ['FIRST_GEAR_GRASP', 'First Gear Grasp', 2.7, 3.85, 'thumb-back opposing grasp; pin extended'],
    ['FIRST_PIN_RETRACT', 'First Pin Retract', 3.85, 4.81, 'retract locating pin 12 mm; monitor force and gear motion'],
    ['FIRST_GEAR_FREE_LIFT', 'First Gear Free Lift', 4.81, 6.41, 'flat free lift off nest; gear axis near vertical'],
    ['FIRST_GEAR_TRANSPORT', 'First Gear Transport', 6.41, 7.91, 'index-guided flat transport to the assembly shaft A'],
    ['FIRST_SHAFT_ALIGNMENT', 'First Shaft Alignment', 7.91, 8.76, 'verify bore/shaft alignment; deploy stage 30 mm (contact-free)'],
    ['FIRST_GEAR_INSERTION', 'First Gear Insertion', 8.76, 10.46, 'hand lowers gear onto tapered shaft; monitor insertion depth/force'],
    ['FIRST_GEAR_SEATING', 'First Gear Seating', 10.46, 12.06, 'open fingers to a 60% UNDER->PRE release pose; gear settles on seat'],
    ['FIRST_GEAR_RELEASE', 'First Gear Release', 12.06, 13.56, 'fingers clear; verify independent seat + 1.5 s retention'],
    ['P2_SUCCESS', 'P2 Success', 13.56, 14.0, 'single gear inserted, seated and independently retained; no hand contact'],
  ];
  const stages = states.map(([id, label, start_s, end_s, detail], i) => ({ id, index: i + 1, label, start_s, end_s, status: 'pass', detail }));
  const events = [
    { t: 3.85, type: 'verify', label: 'VERIFY_GRASP PASS' },
    { t: 3.85, type: 'grasp', label: 'Grasp verified; pin retract enabled' },
    { t: 4.81, type: 'pin_released', label: 'Pin retracted 12.01 mm; no pin contact' },
    { t: 6.41, type: 'free_lift', label: 'Flat free lift; tilt 10.0 deg; lift 11.2 mm' },
    { t: 7.91, type: 'transport', label: 'Gear flat above A: offset 0.06 mm; axis tilt 7.95 deg' },
    { t: 8.76, type: 'stage_deployed', label: 'Stage deployed 30 mm; gear displacement 0.22 mm; 0 contacts' },
    { t: 10.46, type: 'insertion', label: 'Gear lowered onto shaft; depth 8.1 mm; offA 0.25 mm; tilt 2.3 deg' },
    { t: 13.56, type: 'release', label: 'Hand clear; gear seated: offA 0.07 mm; tilt 0.00 deg; drift 0.000 mm' },
    { t: 13.56, type: 'success', label: 'P2 SUCCESS: single-gear insertion + release + independent retention' },
  ];
  const ax = 0.0121;
  const ay = 0.0681;
  const xKeys = [[0, 0.012], [6.41, 0.0114], [7.2, 0.012], [7.91, ax], [14, ax]];
  const yKeys = [[0, 0.078], [3.85, 0.0778], [4.81, 0.0762], [6.2, 0.0705], [6.9, 0.0683], [7.91, ay], [14, ay]];
  const zKeys = [[0, 0.025], [4.81, 0.025], [5.2, 0.027], [5.62, 0.0366], [6.2, 0.0362], [6.41, 0.0362], [7.91, 0.036], [8.76, 0.0358], [9.2, 0.0348], [9.6, 0.027], [9.8, 0.0273], [10.46, 0.0274], [11.2, 0.0269], [13.2, 0.02696], [14, 0.02697]];
  const tiltKeys = [[0, 0], [3.85, 6.4], [5.0, 9.6], [6.2, 10.0], [6.41, 10.0], [7.91, 7.95], [8.76, 7.6], [9.2, 8.8], [9.6, 0.5], [9.8, 1.9], [10.46, 2.27], [10.9, 0.4], [11.5, 0], [14, 0]];
  const frames = [];
  for (let i = 0; i < n; i++) {
    const t = Math.min(duration, i / fps);
    let state = states[states.length - 1][0];
    for (const s of states) if (t >= s[2] && t < s[3]) { state = s[0]; break; }
    const qpos = -12.0 * smooth((t - 3.92) / 0.5);
    const top = 28 + qpos;
    const travel = Math.max(0, -qpos);
    const retracted = qpos <= -11.9;
    const gx = kf(xKeys, t);
    const gy = kf(yKeys, t);
    const gz = kf(zKeys, t);
    const lift = Math.max(0, (gz - 0.025) * 1000);
    const hubBottom = gz * 1000 - 7;
    const offA = Math.hypot(gx - ax, gy - ay) * 1000;
    const tilt = kf(tiltKeys, t);
    const depth = Math.max(0, Math.min(28.5 - hubBottom, 8.5));
    const stageQ = t < 8.06 ? 0 : 30 * smooth((t - 8.06) / 0.45);
    const deployed = stageQ >= 29;
    const ins = t >= 8.76;
    const seatOn = t >= 9.52 && t < 9.66 ? 47 : t >= 9.68 && t < 9.75 ? 0 : t >= 9.75 && t < 9.9 ? 11 : t >= 9.9 && t < 9.98 ? 9 : t >= 9.98 && t < 10.8 ? 8 : t >= 10.8 ? 120 : 0;
    const shaftOn = t >= 9.88 && t < 10.55 ? 1 : 0;
    const p2Ncon = seatOn + shaftOn;
    const p2Force = t >= 9.52 && t < 10.8 ? 0.15 + 0.05 * Math.sin(TAU * 1.3 * t) : t >= 10.8 ? 0.2 + 0.005 * Math.sin(TAU * 0.9 * t) : 0;
    const seated = t >= 10.8;
    const handClear = t >= 10.8;
    const grip = t >= 2.7 && t < 10.8;
    const env = sstep(2.18, 2.85, t);
    const hNcon = t < 2.18 ? 0 : t < 2.7 ? 3 : t < 3.85 ? 6 : t < 4.81 ? 9 : t < 6.41 ? 14 : t < 8.76 ? 15 : t < 9.2 ? 12 : t < 9.6 ? 6 : t < 10.3 ? 4 : t < 10.8 ? 2 : 0;
    const hForce = env * (t < 4.81 ? 3.0 : t < 8.76 ? 8.6 : t < 10.8 ? 0.12 : 0);
    const pinContact = t < 3.92 ? 2 : t >= 3.92 && t < 4.3 ? 2 : 0;
    const pinForce = t < 3.92 ? 1.3 : t >= 3.92 && t < 4.3 ? 0.9 : 0;
    const pinUp = t < 3.92 ? 0.028 * env : Math.max(0, 0.05 * Math.sin(Math.PI * clamp01((t - 3.92) / 0.35)));
    const qa = [0.889, 0.456, -0.035, 0.008];
    const skew = smooth((t - 3.5) / 5.2);
    const q = [1 + (qa[0] - 1) * skew, qa[1] * skew, qa[2] * skew, qa[3] * skew];
    const qn = Math.hypot(q[0], q[1], q[2], q[3]) || 1;
    frames.push({
      t: r4(t),
      state,
      stage: state,
      phase: state.toLowerCase(),
      hand_qpos: dexPose(t).map((v) => Math.round(v * 1e5) / 1e5),
      gears: {
        rig_drive: { p: [-0.18, 0.085, 0.03], q: [1, 0, 0, 0] },
        rig_driven: { p: [-0.132, 0.085, 0.03], q: yawQuat(LAYOUT.gearYaw2).map(r4) },
        handling: { p: [Math.round(gx * 1e5) / 1e5, Math.round(gy * 1e5) / 1e5, Math.round(gz * 1e5) / 1e5], q: q.map((v) => Math.round((v / qn) * 1e5) / 1e5) },
      },
      pin: { qpos_mm: r3(qpos), qvel_mm_s: 0, ctrl_mm: r3(qpos), body_z_mm: r3(top - 5), top_z_mm: r3(top), travel_mm: r3(travel), retracted, extension_mm: r3(Math.max(0, top - 16)), contacts: pinContact, force_n: r3(pinForce), up_force_n: r4(pinUp) },
      stage: { qpos_mm: r2(stageQ), deployed, force_n: 0 },
      hand_ncon: hNcon,
      hand_contact_force_n: r2(Math.max(0, hForce)),
      pin_ncon: pinContact,
      pin_force_n: r3(pinForce),
      pin_up_force_n: r4(pinUp),
      nest_ncon: t < 4.81 ? Math.round(208 * (1 - smooth((t - 2.2) / 2.4))) : 0,
      table_ncon: 0,
      p2_ncon: p2Ncon,
      p2_contact_force_n: r3(p2Force),
      p2_names: p2Ncon ? (shaftOn && seatOn ? ['p2_seat', 'p2_tip_a'] : shaftOn ? ['p2_tip_a'] : ['p2_seat']) : [],
      on_seat_contacts: seatOn,
      on_shaft_contacts: shaftOn,
      lift_mm: r2(lift),
      hub_bottom_mm: r2(hubBottom),
      pin_top_mm: r3(top),
      pin_clearance_mm: r2(18 + lift - top),
      offA_mm: r3(offA),
      axis_tilt_deg: r2(tilt),
      yaw_deg: 0,
      insertion_depth_mm: r3(depth),
      seated,
      hand_clear: handClear,
      grip_established: grip,
      gear_speed_m_s: 0.0008,
      metrics: { lift_mm: r2(lift), hand_contact_force_n: r2(Math.max(0, hForce)), hand_ncon: hNcon, pin_travel_mm: r3(travel), pin_up_force_n: r4(pinUp), offA_mm: r3(offA), axis_tilt_deg: r2(tilt), insertion_depth_mm: r3(depth), stage_travel_mm: r2(stageQ), p2_contact_force_n: r3(p2Force), seated, hand_clear: handClear },
    });
  }
  const metrics = {
    pin_travel_mm: 12.015, pin_up_force_max_n: 0.0507, gear_rise_during_retract_mm: -0.138, pin_contacts_after_release: 0,
    lift_peak_mm: 11.59, lift_verify_min_mm: 11.16, tilt_at_target_deg: 7.95, offA_at_target_mm: 0.062,
    stage_travel_max_mm: 30.04, deploy_gear_displacement_mm: 0.22, deploy_gear_contact_frames: 0,
    insertion_depth_max_mm: 8.5, insertion_offA_mm: 0.25, insertion_tilt_deg: 2.27, insertion_force_max_n: 0.187,
    p2_force_peak_all_n: 3.66, release_hand_clear_fraction: 1, seat_fraction: 0.9889,
    final_tilt_deg: 0, final_offA_mm: 0.067, final_drift_mm: 0, final_speed_m_s: 0.008,
    final_pos_mm: [12.04, 68.12, 26.92], final_seat_contacts: 120, final_shaft_contacts: 0, final_p2_force_n: 0.205,
    duration_s: 14, finite: true, solver_warnings: 0,
  };
  const checks = [
    ['single_hand_fixed', 'One CRAFT hand; fixed base; no arm/wrist', '15 hand actuators; mount unchanged; 0 added arm/wrist DOF'],
    ['pin_release', 'P1.5 pin releases after verified grasp', 'travel 12.02 mm; up force max 0.051 N; pin contacts after release 0'],
    ['free_lift', 'Flat hand-only free lift', 'peak 11.59 mm; verify min 11.16 mm; tilt max 10.0 deg'],
    ['transport', 'Free transport to shaft A above target', 'offA 0.06 mm; axis tilt 7.95 deg; 0 fixture contacts in transport'],
    ['alignment', 'Bore/shaft alignment verified before insertion', 'shaft A=(12.1,68.1) mm; radial clearance 0.1 mm (Ø5.0 shaft in Ø5.2 bore); pre-insert tilt 7.95 deg'],
    ['stage_deploy', 'Stage deploys 30 mm without touching/lifting gear', 'travel 30.04 mm; gear displacement 0.22 mm; gear contact frames during deployment 0'],
    ['insertion', 'Hand-driven lowering onto real shaft with contact', 'insertion depth 8.50 mm (shaft top 28.5 - seat 20.0); offA 0.25 mm; tilt 2.27 deg; contact force max 3.66 N'],
    ['seating', 'Gear seated on fixed stage (no nest/table support)', 'seat contact/hub z guard 99% of release window; z=26.92 mm; seat top 20.0 mm'],
    ['release', 'Fingers clear; gear independently retained', 'hand clear 100%; axis tilt 0.00 deg; offA 0.07 mm; drift 0.000 mm over 1.5 s; speed 0.0080 m/s'],
    ['no_cheat', 'No teleport / fixed grasp constraint / forced object pose', 'free 6-DOF gear; no qpos/qvel writes after init; 0 solver warnings'],
  ].map(([id, label, value]) => ({ id, label, status: 'pass', value }));
  return {
    schema: 'bhl.trajectory.v1',
    run_id: 'preview-p2-001',
    mode: 'p2',
    title: 'P2 · Single-Gear Insertion',
    subtitle: 'CRAFT hand · flat free transport · shaft alignment · hand-driven lowering · release',
    created_at: '2026-12-25T20:12:26+08:00',
    duration_s: duration,
    fps,
    physics: { engine: 'MuJoCo', version: '3.8.1', dt: 0.001, dt_ms: 1.0, integrator: 'implicitfast', solver: 'Newton', iterations: 80, cone: 'pyramidal', sample_hz: 60, gravity_m_s2: 9.81 },
    p2: {
      scope: 'P2', fixture: { xy_m: [ax, ay], radius_mm: 2.5, top_z_mm: 28.5, seat_z_mm: 20, engagement_mm: 8.5, bore_diameter_mm: 5.2, radial_clearance_mm: 0.1 },
      stage: { park_x_mm: 42.1, travel_mm: 30 },
      states: states.map((s) => s[0]),
      transitions: states.map(([id, , st], k) => ({ t: st, state: id, detail: stages[k].detail })),
    },
    stages,
    events,
    camera_presets: FALLBACK_PRESETS.p2,
    frames,
    summary: { verdict: 'pass', headline: 'Single gear inserted: 8.5 mm engagement, offA 0.07 mm, axis tilt 0.00 deg, hand clear', metrics, checks, stats: { frames: frames.length, steps: 14000, hand_contact_frames: 508, seated_frames: 204, wall_seconds: 2.09 } },
    acceptance: { stage_scope: 'P2 single-gear insertion on shaft A', p2_verdict: 'pass', full_v11_assembly: 'not_claimed', note: 'P2 verifies single-gear insertion, seating, release and independent retention. A second gear, phase alignment, lock and hand-driven meshing are NOT claimed.' },
  };
}

export function buildMockTrajectories() {
  return { meshing: buildMeshing(), dexterity: buildDexterity(), p15: buildP15(), p2: buildP2() };
}

/* ────────────────────────── fallback /api/meta ────────────────────────── */

export const MOCK_META = {
  app: {
    name: 'Bionic Hand Lab',
    tagline: 'Precision Dexterous Gear Assembly',
    version: '0.3.0-p2',
    engine: 'MuJoCo 3.8.1',
    project: 'V1.1 · P2 single-gear insertion (PARTIAL)',
  },
  modes: [
    {
      id: 'meshing',
      label: 'Transmission Verification',
      kicker: 'Gear Meshing Test Rig',
      description:
        'A fixed-centre 17T → 31T involute spur gear pair on a velocity-controlled drive servo. The 31T wheel is free on its bearing with a small resistive torque.',
    },
    {
      id: 'dexterity',
      label: 'Hand Dexterity Test',
      kicker: 'Contact Grasp & Arbor-Guided Lift',
      description:
        'The CRAFT hand closes thumb, index and middle fingers around a 17T handling gear on a locating nest, lifts it ≈6 mm along the arbor and holds before lowering it. Not a free lift or assembly.',
    },
    {
      id: 'p15',
      label: 'P1.5 · Retractable Pin',
      kicker: 'Fixture Recovery · Free Lift & Transfer',
      description:
        'A real 30 g locating pin on a Z slide retracts 12 mm after VERIFY_GRASP; the CRAFT hand then lifts the 17T gear free of the fixture and carries it to a fixed transfer zone for a stable 1.0 s free hold. No insertion, second gear, lock or hand-driven meshing.',
      verdict: 'pass',
    },
    {
      id: 'p2',
      label: 'P2 · Single-Gear Insertion',
      kicker: 'Alignment · Insertion · Seating · Release',
      description:
        'Flat free transport to shaft A, contact-free 30 mm stage deployment, hand-driven lowering onto a Ø5.0 mm tapered shaft (8.5 mm engagement), seating, finger release and independent retention. No second gear, phase alignment, lock or hand-driven meshing.',
      verdict: 'pass',
    },
  ],
  acceptance: {
    verdict: 'FAIL',
    scope: 'Full V1.1 end-to-end hand-only assembly',
    headline: 'P1.5 + P2 PASS; P3/P4 and full V1.1 assembly not achieved',
    summary:
      'The fixed-centre 17T → 31T transmission test rig and the CRAFT hand contact grasp & arbor-guided lift test are verified as separate P0/P1 experiments. The V1.1 end-to-end hand-only gear assembly — in-hand transport, shaft insertion, second-gear assembly by hand and hand-driven meshing — has not been demonstrated and is not claimed.',
    passed: [
      'Parametric involute gear pair — Z=17 / Z=31, module 2.0 mm, 20° pressure angle, 48.000 mm centre distance, tooth-thinning backlash',
      'Transmission test rig — fixed-centre meshing, 0.0002% ratio-slope error at dt = 1 ms, tooth contact sustained through the steady window',
      'CRAFT hand audit — 5 fingers, 20 DOF, convex collision proxies and a verified 3-finger precision tripod grasp geometry',
      'Hand dexterity test — contact grasp established and gear lifted ≈6 mm along the locating arbor, held ≈1.4 s, then released',
    ],
    not_achieved: [
      'Precision bore-to-shaft alignment and compliant axial insertion (no shaft insertion stage exists).',
      'Second gear (31T) pick, transport and assembly; center-distance and phase tuning by hand.',
      'Mechanical locking / retention feature.',
      'Hand-driven meshing and transmission: the verified transmission is a fixed-centre test rig with a drive servo.',
      'Any hardware validation; P1.5 target hold is a held transfer-zone state, not placement/insertion on a shaft.',
      'Full V1.1 acceptance verdict is FAIL (not PASS / PASS_WITH_RESERVATIONS).',
    ],
    report_path: '/docs/ACCEPTANCE_REPORT.md',
    p15_verdict: 'PASS',
    p15_scope: 'P1.5 fixture geometry recovery: retractable locating pin + free hand-only lift + free transport hold (no insertion)',
    p15_report_path: '/docs/P1_5_REPORT.md',
    p2_verdict: 'PASS',
    p2_scope: 'P2 single-gear insertion: flat free lift -> shaft alignment -> hand-driven lowering -> seating -> release -> independent retention',
    p2_report_path: '/docs/P2_REPORT.md',
  },
  p15: {
    available: true,
    verdict: 'PASS',
    scope: 'P1.5 fixture geometry recovery: retractable locating pin + free hand-only lift + free transport hold (no insertion)',
    headline: 'Pin releases after verified grasp; hand-only free lift 14.8 mm; stable target hold 12.8 mm mean',
    run_id: 'preview-p15-001',
    duration_s: 11,
    metrics: {
      pin_travel_mm: 12.015, pin_top_min_mm: 15.985, pin_up_force_max_n: 0.0481, pin_force_max_n: 1.452,
      pin_contacts_after_release: 0, gear_rise_during_retract_mm: -0.117, grasp_first_contact_s: 2.184,
      grasp_hand_force_mean_n: 3.011, lift_peak_mm: 14.83, lift_hold_mean_mm: 12.767, free_clearance_min_mm: 13.593,
      target_distance_max_mm: 3.16, horizontal_offset_at_lift_mm: 9.95, hold_contact_fraction: 1,
      hold_min_hand_force_n: 12.944, hold_max_gear_speed_m_s: 0.0009, hold_free_fraction: 1,
      final_pos_mm: [20.48, 67.67, 37.26], duration_s: 11, finite: true, solver_warnings: 0,
    },
    checks: [
      { id: 'single_hand_fixed', label: 'One CRAFT hand; fixed base; no arm/wrist', status: 'pass', value: '15 hand actuators; mount unchanged; 0 added arm DOFs' },
      { id: 'pin_real_slide', label: 'Locating pin is a real slide-joint body with actuator', status: 'pass', value: 'slide travel 12.02 mm; pin top 28.0 -> 16.0 mm; mass 30 g' },
      { id: 'grasp_before_retract', label: 'Pin retract commanded only after VERIFY_GRASP', status: 'pass', value: 'grasp verified t=3.85 s; first pin motion t=3.92 s' },
      { id: 'pin_stroke', label: 'Pin retracts 12 mm; top 2 mm below gear hub bottom', status: 'pass', value: 'travel 12.02 mm; top z 15.98 mm; hub bottom at release 30.26 mm' },
      { id: 'no_pin_up_force', label: 'No upward pin lift force during retraction', status: 'pass', value: 'max upward pin force 0.048 N; gear rise during retract -0.12 mm' },
      { id: 'pin_release_clear', label: 'Pin fully out of bore; zero pin contact before lift', status: 'pass', value: 'pin travel 12.02 mm; pin contacts after release: 0' },
      { id: 'hand_only_lift', label: 'Hand-only lift after pin release', status: 'pass', value: 'peak 14.83 mm at t=5.62 s; hand contacts 9' },
      { id: 'free_clearance', label: 'Gear completely free of pin, nest and table', status: 'pass', value: '24/24 verify frames free; min clearance 13.59 mm' },
      { id: 'free_transport', label: 'Free transport to fixed target region (no fixture contact)', status: 'pass', value: 'hold at target 100% free; target distance max 3.16 mm' },
      { id: 'stable_hold', label: '1.0 s stable target hold', status: 'pass', value: 'contact 100%; min hand force 12.94 N; mean lift 12.77 mm' },
      { id: 'no_cheat', label: 'No teleport / fixed grasp constraint / forced object pose', status: 'pass', value: 'handling gear free 6-DOF all run; 0 solver warnings' },
    ],
    states: ['IDLE', 'APPROACH', 'GRASP', 'VERIFY_GRASP', 'RETRACT_LOCATING_PIN', 'VERIFY_PIN_RELEASE', 'LIFT', 'VERIFY_FREE_CLEARANCE', 'FREE_TRANSPORT', 'VERIFY_TRANSPORT', 'P1.5_SUCCESS'],
    transitions: [
      { t: 0, state: 'IDLE', detail: 'settle hand + gear on locating pin' },
      { t: 0.9, state: 'APPROACH', detail: 'PRE -> UNDER; no object motion' },
      { t: 2.7, state: 'GRASP', detail: 'thumb-back opposing grasp on the rim; pin still extended' },
      { t: 3.5, state: 'VERIFY_GRASP', detail: 'measure contacts, force, lift and pin extension for 0.35 s' },
      { t: 3.85, state: 'RETRACT_LOCATING_PIN', detail: 'drive pin 12 mm downward; monitor pin force and gear z' },
      { t: 4.81, state: 'VERIFY_PIN_RELEASE', detail: 'check pin stroke, zero pin contact, no upward gear motion, grip retained' },
      { t: 4.96, state: 'LIFT', detail: 'five-finger hand raises the gear off the nest; pin is fully retracted' },
      { t: 6.16, state: 'VERIFY_FREE_CLEARANCE', detail: '0.4 s window: hand-only lift, no pin/nest/table contact, hub clear' },
      { t: 6.56, state: 'FREE_TRANSPORT', detail: 'ring/thumb gait carries the gear to the fixed transfer zone' },
      { t: 9.41, state: 'VERIFY_TRANSPORT', detail: '1.0 s stable hold in fixed target region, no fixture contact' },
      { t: 10.41, state: 'P1.5_SUCCESS', detail: 'gear held free in transfer zone; no insertion claimed' },
    ],
    fixture: { pin_radius_mm: 2.4, pin_top_extended_mm: 28, pin_top_retracted_mm: 16, pin_travel_mm: 12, guide_bore_inner_radius_mm: 3.6, guide_bore_radial_clearance_mm: 1.2, pin_mass_kg: 0.03, pin_friction_mu: 0.005, gear_bore_diameter_mm: 5.2, gear_bore_to_pin_radial_clearance_mm: 0.2 },
    target_region: { xy: [0.0228, 0.0652], z_range: [0.03, 0.041], xy_radius_mm: 8 },
    formal: { passed: 20, total: 20, success_rate: 1, all_20_pass: true, all_frames_identical: false, trials: [] },
    failures: { summary: { total: 5, detected: 5, safe_exit: 5, pass: 5, all_pass: true, no_false_success: true }, cases: [] },
    geometry: null,
    video_path: '/docs/media/p15-demo.mp4',
    poster_path: '/docs/media/p15-poster.jpg',
    report_path: '/docs/P1_5_REPORT.md',
  },
  p2: {
    available: true,
    verdict: 'PASS',
    scope: 'P2 single-gear precision placement/insertion on shaft A (no second gear, phase, lock or hand-driven meshing)',
    headline: 'Single gear inserted: 8.5 mm engagement, offA 0.07 mm, axis tilt 0.00 deg, hand clear',
    run_id: 'preview-p2-001',
    duration_s: 14,
    metrics: {
      pin_travel_mm: 12.015, pin_up_force_max_n: 0.0507, lift_peak_mm: 11.59, lift_verify_min_mm: 11.16,
      tilt_at_target_deg: 7.95, offA_at_target_mm: 0.062, stage_travel_max_mm: 30.04,
      deploy_gear_displacement_mm: 0.22, deploy_gear_contact_frames: 0, insertion_depth_max_mm: 8.5,
      insertion_offA_mm: 0.25, insertion_tilt_deg: 2.27, insertion_force_max_n: 0.187, p2_force_peak_all_n: 3.66,
      release_hand_clear_fraction: 1, seat_fraction: 0.9889, final_tilt_deg: 0, final_offA_mm: 0.067,
      final_drift_mm: 0, final_speed_m_s: 0.008, final_pos_mm: [12.04, 68.12, 26.92],
      final_seat_contacts: 120, final_shaft_contacts: 0, final_p2_force_n: 0.205, finite: true, solver_warnings: 0,
    },
    checks: [
      { id: 'single_hand_fixed', label: 'One CRAFT hand; fixed base; no arm/wrist', status: 'pass', value: '15 hand actuators; mount unchanged; 0 added arm/wrist DOF' },
      { id: 'pin_release', label: 'P1.5 pin releases after verified grasp', status: 'pass', value: 'travel 12.02 mm; up force max 0.051 N; pin contacts after release 0' },
      { id: 'free_lift', label: 'Flat hand-only free lift', status: 'pass', value: 'peak 11.59 mm; verify min 11.16 mm; tilt max 10.0 deg' },
      { id: 'transport', label: 'Free transport to shaft A above target', status: 'pass', value: 'offA 0.06 mm; axis tilt 7.95 deg; 0 fixture contacts' },
      { id: 'alignment', label: 'Bore/shaft alignment verified before insertion', status: 'pass', value: 'shaft A=(12.1,68.1) mm; radial clearance 0.1 mm (Ø2.8 mm lead-in tip → Ø5.0 mm shaft in Ø5.2 mm bore); pre-insert tilt 7.95 deg' },
      { id: 'stage_deploy', label: 'Stage deploys 30 mm without touching/lifting gear', status: 'pass', value: 'travel 30.04 mm; gear displacement 0.22 mm; 0 gear contact frames' },
      { id: 'insertion', label: 'Hand-driven lowering onto real shaft with contact', status: 'pass', value: 'insertion depth 8.50 mm; offA 0.25 mm; tilt 2.27 deg; contact force max 3.66 N' },
      { id: 'seating', label: 'Gear seated on fixed stage (no nest/table support)', status: 'pass', value: 'seat guard 99% of release window; z=26.92 mm; seat top 20.0 mm' },
      { id: 'release', label: 'Fingers clear; gear independently retained', status: 'pass', value: 'hand clear 100%; tilt 0.00 deg; offA 0.07 mm; drift 0.000 mm over 1.5 s' },
      { id: 'no_cheat', label: 'No teleport / fixed grasp constraint / forced object pose', status: 'pass', value: 'free 6-DOF gear; 0 solver warnings' },
    ],
    states: ['INITIALIZE', 'FIRST_GEAR_APPROACH', 'FIRST_GEAR_GRASP', 'FIRST_PIN_RETRACT', 'FIRST_GEAR_FREE_LIFT', 'FIRST_GEAR_TRANSPORT', 'FIRST_SHAFT_ALIGNMENT', 'FIRST_GEAR_INSERTION', 'FIRST_GEAR_SEATING', 'FIRST_GEAR_RELEASE', 'P2_SUCCESS'],
    transitions: [
      { t: 0, state: 'INITIALIZE', detail: 'settle; pin extended; stage parked at x=42.1 mm' },
      { t: 0.9, state: 'FIRST_GEAR_APPROACH', detail: 'PRE -> UNDER around the 17T rim' },
      { t: 2.7, state: 'FIRST_GEAR_GRASP', detail: 'thumb-back opposing grasp; pin extended' },
      { t: 3.85, state: 'FIRST_PIN_RETRACT', detail: 'retract locating pin 12 mm; monitor force and gear motion' },
      { t: 4.81, state: 'FIRST_GEAR_FREE_LIFT', detail: 'flat free lift off nest; gear axis near vertical' },
      { t: 6.41, state: 'FIRST_GEAR_TRANSPORT', detail: 'index-guided flat transport to shaft A' },
      { t: 7.91, state: 'FIRST_SHAFT_ALIGNMENT', detail: 'verify bore/shaft alignment; deploy stage 30 mm (contact-free)' },
      { t: 8.76, state: 'FIRST_GEAR_INSERTION', detail: 'hand lowers gear onto tapered shaft; monitor insertion depth/force' },
      { t: 10.46, state: 'FIRST_GEAR_SEATING', detail: 'open fingers to a 60% UNDER->PRE release pose; gear settles on seat' },
      { t: 12.06, state: 'FIRST_GEAR_RELEASE', detail: 'fingers clear; verify independent seat + 1.5 s retention' },
      { t: 13.56, state: 'P2_SUCCESS', detail: 'single gear inserted, seated and independently retained; no hand contact' },
    ],
    fixture: { xy_m: [0.0121, 0.0681], radius_mm: 2.5, top_z_mm: 28.5, seat_z_mm: 20, engagement_mm: 8.5, bore_diameter_mm: 5.2, radial_clearance_mm: 0.1 },
    stage: { park_x_mm: 42.1, travel_mm: 30 },
    formal: { passed: 20, total: 20, success_rate: 1, all_20_pass: true, all_frames_identical: false, trials: [] },
    failures: { summary: { total: 5, detected: 5, safe_exit: 5, pass: 5, all_pass: true, no_false_success: true }, cases: [] },
    geometry: null,
    video_path: '/docs/media/p2-demo.mp4',
    poster_path: '/docs/media/p2-poster.jpg',
    report_path: '/docs/P2_REPORT.md',
  },
  experiments: [
    {
      name: 'Timestep study',
      description:
        'Fixed-centre 17T → 31T transmission repeated across physics timesteps; ratio slope, peak contact force and penetration are compared against the dt = 1 ms baseline.',
      rows: [
        { dt_ms: 0.5, ratio_measured: -0.548386, ratio_error_pct: 0.0002, max_force_n: 3.5, penetration_mm: 0.0, stable: true },
        { dt_ms: 1.0, ratio_measured: -0.548386, ratio_error_pct: 0.0002, max_force_n: 3.5, penetration_mm: 0.0, stable: true },
        { dt_ms: 2.0, ratio_measured: -0.548387, ratio_error_pct: 0.0001, max_force_n: 3.6, penetration_mm: 0.0, stable: true },
        { dt_ms: 5.0, ratio_measured: -0.548389, ratio_error_pct: 0.0004, max_force_n: 3.9, penetration_mm: 0.01, stable: true },
      ],
    },
  ],
  links: [
    { label: 'P2 Demo Video', href: '/docs/media/p2-demo.mp4' },
    { label: 'P2 Report', href: '/docs/P2_REPORT.md' },
    { label: 'P1.5 Demo Video', href: '/docs/media/p15-demo.mp4' },
    { label: 'P1.5 Report', href: '/docs/P1_5_REPORT.md' },
    { label: 'Asset Gallery', href: '/assets/gallery/index.html' },
    { label: 'Acceptance Report', href: '/docs/ACCEPTANCE_REPORT.md' },
    { label: 'Physics Report', href: '/docs/P0_PHYSICS_REPORT.md' },
  ],
  attribution: 'CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven assets (CC0) · gears generated parametrically in-house',
  disclaimer: 'P1.5 and P2 PASS their scopes (retractable pin, free lift/transport, single-gear insertion/release/retention). P3 second-gear assembly, P4 hand-driven meshing, locking and full V1.1 assembly are NOT achieved — final verdict PARTIAL.',
};
