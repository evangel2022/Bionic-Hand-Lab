/**
 * P3-ANIMATION — deterministic preset choreography for the 17T/31T assembly demo.
 *
 * This module is PURE DATA/FUNCTIONS and contains no physics solver. It is the
 * single source of truth for the timeline, hand joint targets, gear trajectories,
 * pin motion, phase relation and telemetry. The same functions drive the Three.js
 * scene, the UI and the Node tests.
 *
 * !! NOT A PHYSICS EXPERIMENT !!
 * P3 real grasp/assembly was BLOCKED in P3-R1/R2/R4. This is a visually and
 * mechanically informed PRESET ANIMATION. It does not claim that MuJoCo verified
 * the grasp, the fixture release, the in-hand reorientation or the insertion.
 */

export const FPS = 60;
export const DURATION = 72.0;
export const PRODUCT_VERSION = '1.1.0';
export const RATIO = -17 / 31;
export const RATIO_DEG = -17 / 31;
export const A = Object.freeze([0.0121, 0.0681, 0.027]);
export const B = Object.freeze([0.0601, 0.0681, 0.027]);
export const NEST = Object.freeze([0.036, 0.090, 0.050]);
export const PIN_RETRACT_MM = 12.0;
export const PIN_TOP_EXTENDED_MM = 53.0;
export const CENTER_DISTANCE_MM = 48.0;
export const RIG_YAW2 = Math.PI - Math.PI / 31; // 174.193548 deg
export const MESH_YAW31_DEG = (RIG_YAW2 * 180) / Math.PI;
export const DRIVE_START = 54.5;
export const DRIVE_END = 63.0;
export const DRIVE_ANGLE_DEG = 180.0;

/** Camera stations in the workcell's Z-up coordinates. */
export const CAMERAS = [
  { id: 'overview', label: 'Workcell', labelZh: '工作台全景', position: [0.42, -0.50, 0.50], target: [0.010, 0.082, 0.052], fov: 31 },
  { id: 'hand', label: 'Grasp Close-up', labelZh: '手部抓取特写', position: [0.265, -0.125, 0.245], target: [0.030, 0.084, 0.062], fov: 29 },
  { id: 'pin', label: 'Locating Pin', labelZh: '定位销特写', position: [0.130, -0.075, 0.095], target: [0.030, 0.086, 0.043], fov: 29 },
  { id: 'attitude', label: 'Attitude Adjust', labelZh: '姿态调整特写', position: [0.235, -0.055, 0.245], target: [0.048, 0.078, 0.062], fov: 29 },
  { id: 'transport', label: 'Transport', labelZh: '搬运视角', position: [0.275, -0.105, 0.255], target: [0.052, 0.076, 0.056], fov: 29 },
  { id: 'phase', label: 'Phase Align', labelZh: '相位对准特写', position: [0.205, -0.175, 0.205], target: [0.050, 0.068, 0.038], fov: 27 },
  { id: 'mesh', label: 'Mesh & Seat', labelZh: '啮合特写', position: [0.195, -0.195, 0.180], target: [0.038, 0.068, 0.032], fov: 29 },
  { id: 'hero', label: 'Final Product', labelZh: '最终成果展示', position: [0.235, -0.315, 0.285], target: [0.032, 0.078, 0.044], fov: 29 },
];

/**
 * The eight demo stages, 72.0 s total. Each stage owns a camera and a hand/gear
 * choreography segment. Text is intentionally explicit about the preset nature.
 */
export const STAGES = [
  {
    id: 'INITIALIZE', label: 'Workcell Initialize', labelZh: '场景初始化', start: 0, end: 4.0, camera: 'overview',
    desc: '17T pinion seated on shaft A; 31T gear staged on the elevated pin nest; hand at open home. All motion below is a preset animation.',
    descZh: '17T 小齿轮已落座于 A 轴；31T 齿轮位于抬高定位销巢；五指手处于张开初始位。以下全部为预设动画。',
  },
  {
    id: 'APPROACH', label: 'Hand Approach', labelZh: '手部接近', start: 4.0, end: 8.5, camera: 'hand',
    desc: 'The open CRAFT hand turns its fingers toward the elevated 31T nest and aligns around the rim.',
    descZh: '张开的 CRAFT 五指手转向抬高的 31T 齿轮巢，指垫围绕轮缘就位。',
  },
  {
    id: 'GRASP', label: 'Finger Closure', labelZh: '手指闭合', start: 8.5, end: 12.5, camera: 'hand',
    desc: 'Thumb-opposed rim closure. The grasp pose is a staged animation pose (informed by, not verified by, MuJoCo); contact markers are illustrative.',
    descZh: '拇指对向轮缘闭合。抓取姿态为预设动画姿态（参考 MuJoCo 候选，但未经物理验证）；接触标记仅作示意。',
  },
  {
    id: 'PIN_RETRACT', label: 'Locating Pin Retract', labelZh: '定位销回缩', start: 12.5, end: 16.5, camera: 'pin',
    desc: 'Modelled Ø5.8 mm pin travels 12.0 mm downward, clear of the Ø6.2 mm bore. The gear remains in the staged grip.',
    descZh: 'Ø5.8 mm 定位销下移 12.0 mm，脱离 Ø6.2 mm 中心孔；齿轮保持在预设抓取姿态中。',
  },
  {
    id: 'LIFT', label: 'Gear Lift', labelZh: '齿轮抬升', start: 16.5, end: 22.0, camera: 'hand',
    desc: 'Hand lifts and draws the 31T gear toward the assembly area; nest and pin are left behind.',
    descZh: '手部抬起 31T 齿轮并向装配区收拢；齿轮巢与定位销留在原位。',
  },
  {
    id: 'ATTITUDE', label: 'Attitude Adjust', labelZh: '姿态调整', start: 22.0, end: 28.5, camera: 'attitude',
    desc: 'Preset in-hand attitude move: the 31T axis tilts up to ≈13.4° and rolls while fingertips counter-rotate; the gear returns level.',
    descZh: '预设手内姿态调整：31T 轴线倾斜至约 13.4° 并侧倾，指垫对向运动；随后齿轮恢复水平。',
  },
  {
    id: 'TRANSPORT', label: 'Transport to B', labelZh: '搬运至目标', start: 28.5, end: 34.5, camera: 'transport',
    desc: 'Hand swings the 31T above the assembly area, approaching the B-axis approach point at a 48.000 mm centre distance.',
    descZh: '手部将 31T 摆运至装配区上方，接近 B 轴接近点；两轴中心距 48.000 mm。',
  },
  {
    id: 'PHASE_ALIGN', label: 'Phase Alignment', labelZh: '相位对准', start: 34.5, end: 41.0, camera: 'phase',
    desc: '31T is brought above B and its yaw rotates to the 17T/31T mesh phase (174.19° for this assembly). Teeth are aligned before lowering.',
    descZh: '31T 移至 B 轴上方，偏航旋转至 17T/31T 啮合相位（本装配为 174.19°），在下降前完成齿相位对齐。',
  },
  {
    id: 'LOWER_MESH', label: 'Lower & Mesh', labelZh: '下放与啮合', start: 41.0, end: 48.0, camera: 'mesh',
    desc: 'Hand lowers the 31T onto shaft B; the teeth enter mesh with the 17T pinion at 48.000 mm; insertion reaches 8.50 mm on the seat.',
    descZh: '手部将 31T 下放到 B 轴；在 48.000 mm 中心距下与 17T 进入啮合；落座后插入深度 8.50 mm。',
  },
  {
    id: 'RELEASE_RETRACT', label: 'Release & Withdraw', labelZh: '手指释放', start: 48.0, end: 54.5, camera: 'overview',
    desc: 'Fingers open and the hand withdraws to its home pose. Both gears remain seated and meshed on their fixed shafts.',
    descZh: '手指张开，手部撤回初始位；两只齿轮保持落座并啮合在固定轴上。',
  },
  {
    id: 'TRANSMISSION', label: 'Transmission Demo', labelZh: '齿轮传动展示', start: 54.5, end: 64.5, camera: 'mesh',
    desc: 'Preset gear-train demo: 17T rotates +180°, 31T responds −98.71° so that ω31/ω17 = −17/31 = −0.548387. This is kinematic animation, not a measured experiment.',
    descZh: '预设轮系展示：17T 旋转 +180°，31T 响应 −98.71°，满足 ω31/ω17 = −17/31 = −0.548387。此为运动学动画，非实测实验。',
  },
  {
    id: 'FINAL', label: 'Final Product', labelZh: '最终产品展示', start: 64.5, end: 72.0, camera: 'hero',
    desc: 'Assembled 17T/31T pair on fixed twin shafts (48.000 mm), hand parked — hero presentation.',
    descZh: '17T/31T 装配完成并落座于固定双轴（48.000 mm），手部停靠——最终成果展示。',
  },
];

export const STAGE_BY_ID = Object.freeze(Object.fromEntries(STAGES.map((s) => [s.id, s])));

/** Hand actuator targets (degrees, 15 values) — all joint angles are clamped to
 * the real manifest ranges when applied. Values are animation targets, NOT measured. */
export const HAND_POSES = Object.freeze({
  HOME: [0, 0, 10, 0, 0, 10, 0, 0, 10, 0, 0, 10, -100, 20, 20],
  // PRE approaches with the fingers straight and open (a=0, b=10) so the hand
  // does not sweep through the seated 17T gear at A during closing.
  PRE: [2.79, 0, 10, 0.0, 0, 10, 0.27, 0, 10, -2.7, 0, 10, -110, 25, 25],
  // GRASP is a real settled MuJoCo contact configuration (layout0 c3, 31T at
  // N2=(36,90), pin present): axis tilt ~1.1°, 13 hand contacts, no hand–17T contact.
  // The lift/attitude/carry targets are informed extrapolations (preset, not verified).
  GRASP: [2.79, 1.45, 28.37, 0.0, 9.61, 16.82, 0.27, 4.92, 25.91, -2.70, 0.0, 30.66, -128.79, 42.99, 58.32],
  LIFT: [2.79, 7.45, 38.37, 0.0, 15.61, 26.82, 0.27, 10.92, 35.91, -2.70, 5.99, 38.66, -132.79, 48.99, 64.32],
  ATT: [3.79, 7.45, 38.37, 0.0, 15.61, 26.82, 0.27, 10.92, 35.91, -2.70, 5.99, 38.66, -132.79, 48.99, 64.32],
  CARRY: [4.79, 7.45, 38.37, 0.0, 15.61, 26.82, 0.27, 10.92, 35.91, -2.70, 5.99, 38.66, -132.79, 48.99, 64.32],
  PHASE: [4.79, 7.45, 38.37, 0.0, 15.61, 26.82, 0.27, 10.92, 35.91, -2.70, 5.99, 38.66, -132.79, 48.99, 64.32],
  LOWER: [4.79, 5.45, 36.37, 0.0, 13.61, 24.82, 0.27, 8.92, 33.91, -2.70, 3.99, 37.66, -134.79, 44.99, 60.32],
});

/**
 * 15 actuator targets -> 20 joint angles. This mirrors the MuJoCo hand model:
 * finger joints are [spread, a, b, b(coupled)] for index/middle/ring/pinky and
 * [mcp, t2, t3, t3(coupled)] for the thumb. The pinky spread is actuator c[9].
 */
export function qposFromActuators(c) {
  return [
    c[0], c[1], c[2], c[2],
    c[3], c[4], c[5], c[5],
    c[6], c[7], c[8], c[8],
    c[9], c[10], c[11], c[11],
    c[12], c[13], c[14], c[14],
  ];
}

export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, u) => a + (b - a) * u;
export const easeInOutCubic = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
export const easeOutCubic = (u) => 1 - Math.pow(1 - u, 3);
export const easeInOutCubicDeriv = (u) => (u < 0.5 ? 12 * u * u : 12 * (1 - u) * (1 - u));
export const smooth = (u) => {
  const x = clamp(u, 0, 1);
  return x * x * (3 - 2 * x);
};
export const smoothDeriv = (u) => 6 * u * (1 - u);
export const lerpPose = (a, b, u) => a.map((v, i) => lerp(v, b[i], u));
export const wrapDeg = (v) => ((v + 180) % 360 + 360) % 360 - 180;

export function clampTime(t) {
  return clamp(Number.isFinite(t) ? t : 0, 0, DURATION);
}

export function stageIndexAt(t) {
  const tt = clampTime(t);
  for (let i = STAGES.length - 1; i >= 0; i--) {
    if (tt >= STAGES[i].start) return i;
  }
  return 0;
}

export function stageAt(t) {
  return STAGES[stageIndexAt(t)];
}

/** Local progress 0..1 inside the current stage. */
export function stageProgress(t) {
  const tt = clampTime(t);
  const s = stageAt(tt);
  return clamp((tt - s.start) / (s.end - s.start), 0, 1);
}

/** Linear blend of whole-pose targets; stage-specific micro-motion is added by handPoseAt. */
export function handPoseAt(t) {
  const tt = clampTime(t);
  const s = stageAt(tt);
  const u = stageProgress(tt);
  const H = HAND_POSES;
  switch (s.id) {
    case 'INITIALIZE':
      return H.HOME.slice();
    case 'APPROACH': {
      if (u < 0.55) return lerpPose(H.HOME, H.PRE, smooth(u / 0.55));
      return lerpPose(H.PRE, lerpPose(H.PRE, H.GRASP, 0.35), smooth((u - 0.55) / 0.45));
    }
    case 'GRASP':
      return lerpPose(lerpPose(H.PRE, H.GRASP, 0.35), H.GRASP, easeInOutCubic(clamp(u / 0.62, 0, 1)));
    case 'PIN_RETRACT':
      return H.GRASP.slice();
    case 'LIFT':
      return lerpPose(H.GRASP, H.LIFT, easeInOutCubic(u));
    case 'ATTITUDE': {
      if (u < 0.5) return lerpPose(H.LIFT, H.ATT, easeInOutCubic(u / 0.5));
      return lerpPose(H.ATT, H.CARRY, easeInOutCubic((u - 0.5) / 0.5));
    }
    case 'TRANSPORT': {
      return H.CARRY.slice();
    }
    case 'PHASE_ALIGN': {
      const base = u < 0.45 ? lerpPose(H.CARRY, H.PHASE, easeInOutCubic(u / 0.45)) : H.PHASE.slice();
      return base;
    }
    case 'LOWER_MESH':
      return lerpPose(H.PHASE, H.LOWER, easeInOutCubic(clamp(u / 0.85, 0, 1)));
    case 'RELEASE_RETRACT':
      return lerpPose(H.LOWER, H.HOME, easeInOutCubic(clamp(u / 0.72, 0, 1)));
    case 'TRANSMISSION':
    case 'FINAL':
    default:
      return H.HOME.slice();
  }
}

/** Solve binary-search time inside a stage where a monotonic predicate becomes true. */
function findTime(stage, pred) {
  let a = stage.start, b = stage.end;
  if (pred(a)) return a;
  if (!pred(b)) return b;
  for (let i = 0; i < 40; i++) {
    const m = 0.5 * (a + b);
    if (pred(m)) b = m; else a = m;
  }
  return b;
}

function gear31PoseNoDrive(t) {
  const tt = clampTime(t);
  const s = stageAt(tt);
  const u = stageProgress(tt);
  // rest on nest
  let p = NEST.slice();
  let yaw = 0, tiltX = 0, tiltY = 0;
  // Collision-solved hold points (see animation/evidence/grip_solver.json):
  // L = lift, C = attitude end, Pc = carry end, Pb = phase point above B.
  const L = [0.0480, 0.0640, 0.0600];
  const C = [0.0480, 0.0640, 0.0600];
  const Pc = [0.0600, 0.0600, 0.0680];
  const Pb = [0.0600, 0.0700, 0.0520];
  switch (s.id) {
    case 'INITIALIZE':
    case 'APPROACH':
    case 'GRASP':
    case 'PIN_RETRACT':
      p = NEST.slice();
      break;
    case 'LIFT': {
      const e = easeInOutCubic(clamp(u / 0.55, 0, 1));
      p = [lerp(NEST[0], L[0], e), lerp(NEST[1], L[1], e), lerp(NEST[2], L[2], e) + 0.0025 * Math.sin(Math.PI * clamp(u / 0.55, 0, 1))];
      yaw = 0;
      tiltX = 0;
      break;
    }
    case 'ATTITUDE': {
      const e = easeInOutCubic(u);
      p = [lerp(L[0], C[0], e), lerp(L[1], C[1], e), lerp(L[2], C[2], e)];
      yaw = lerp(0, 30, smooth(u));
      tiltX = 12 * Math.sin(Math.PI * u);
      tiltY = 6 * Math.sin(Math.PI * u);
      break;
    }
    case 'TRANSPORT': {
      const e = easeInOutCubic(u);
      p = [lerp(C[0], Pc[0], e), lerp(C[1], Pc[1], e), lerp(C[2], Pc[2], e)];
      yaw = lerp(30, 65, e);
      break;
    }
    case 'PHASE_ALIGN': {
      const em = u < 0.45 ? easeInOutCubic(u / 0.45) : 1;
      p = [lerp(Pc[0], Pb[0], em), lerp(Pc[1], Pb[1], em), lerp(Pc[2], Pb[2], em)];
      const e = easeInOutCubic(clamp((u - 0.20) / 0.65, 0, 1));
      yaw = lerp(65, MESH_YAW31_DEG, e);
      break;
    }
    case 'LOWER_MESH': {
      const e = easeInOutCubic(clamp(u / 0.9, 0, 1));
      p = [lerp(Pb[0], B[0], e), lerp(Pb[1], B[1], e), lerp(Pb[2], B[2], e)];
      yaw = MESH_YAW31_DEG;
      break;
    }
    case 'RELEASE_RETRACT':
      p = B.slice(); yaw = MESH_YAW31_DEG; break;
    case 'TRANSMISSION':
    case 'FINAL':
      p = B.slice(); yaw = MESH_YAW31_DEG; break;
    default:
      break;
  }
  return { p, yawDeg: yaw, tiltXDeg: tiltX, tiltYDeg: tiltY };
}

/** Steady drive progress: 0..1 over DRIVE_START..DRIVE_END, smooth in/out, then 1. */
export function driveProgress(t) {
  const u = clamp((clampTime(t) - DRIVE_START) / (DRIVE_END - DRIVE_START), 0, 1);
  return easeInOutCubic(u);
}

/** Instantaneous drive angular velocity (deg/s) of the 17T gear. */
export function driveOmega17Deg(t) {
  const tt = clampTime(t);
  const span = DRIVE_END - DRIVE_START;
  const u = (tt - DRIVE_START) / span;
  if (u <= 0 || u >= 1) return 0;
  return (DRIVE_ANGLE_DEG * easeInOutCubicDeriv(u)) / span;
}

export function pinTravelAt(t) {
  const tt = clampTime(t);
  const s = stageAt(tt);
  if (s.id === 'PIN_RETRACT') return PIN_RETRACT_MM * easeInOutCubic(clamp(stageProgress(tt) / 0.72, 0, 1));
  if (tt < STAGE_BY_ID.PIN_RETRACT.start) return 0;
  return PIN_RETRACT_MM;
}

export const INSERTION_DEPTH_MM = 8.5;

export function stateAt(tIn) {
  const t = clampTime(tIn);
  const s = stageAt(t);
  const u = stageProgress(t);
  const g31 = gear31PoseNoDrive(t);
  const y17 = (DRIVE_ANGLE_DEG * driveProgress(t));
  const driveDelta = y17;
  const yaw31 = g31.yawDeg + (RATIO_DEG * driveDelta);
  const idealYaw31 = MESH_YAW31_DEG + RATIO_DEG * driveDelta;
  const phaseError = wrapDeg(yaw31 - idealYaw31);
  const hubBottomMm = g31.p[2] * 1000 - 7;
  const insertionDepthMm = clamp(28.5 - hubBottomMm, 0, INSERTION_DEPTH_MM);
  const centerDistanceMm = Math.hypot(B[0] - A[0], B[1] - A[1]) * 1000;
  const omega17 = driveOmega17Deg(t);
  const omega31 = omega17 === 0 ? 0 : RATIO * omega17;
  const tiltDeg = Math.hypot(g31.tiltXDeg, g31.tiltYDeg);
  const pinTravelMm = pinTravelAt(t);
  return {
    t, stage: s.id, stageIndex: stageIndexAt(t), stageProgress: u,
    handPose: handPoseAt(t),
    pin: { travelMm: pinTravelMm, topZmm: PIN_TOP_EXTENDED_MM - pinTravelMm },
    gear17: { p: A.slice(), yawDeg: y17, tiltXDeg: 0, tiltYDeg: 0 },
    gear31: { p: g31.p.slice(), yawDeg: yaw31, tiltXDeg: g31.tiltXDeg, tiltYDeg: g31.tiltYDeg, tiltDeg },
    centerDistanceMm,
    phaseErrorDeg: phaseError,
    phaseAligned: Math.abs(phaseError) <= 0.05 && t >= 40.95,
    insertionDepthMm,
    meshEngaged: t >= STAGE_BY_ID.LOWER_MESH.start && g31.p[2] <= 0.0375 + 1e-9,
    seated: g31.p[2] <= B[2] + 1e-6 && g31.p[0] === B[0] && g31.p[1] === B[1] && t >= 47.0,
    handAtHome: handPoseAt(t).every((v, i) => Math.abs(v - HAND_POSES.HOME[i]) < 0.05),
    omega17DegS: omega17,
    omega31DegS: omega31,
    ratio: Math.abs(omega17) > 1e-6 ? omega31 / omega17 : null,
    driveAngleDeg: y17,
    input: 'preset-animation',
    physicsVerified: false,
  };
}

/** Derived event times (used by UI timeline markers and tests). */
export const EVENTS = (() => {
  const lower = STAGE_BY_ID.LOWER_MESH;
  const zAtLower = (tt) => gear31PoseNoDrive(tt).p[2];
  const toothContact = findTime(lower, (tt) => zAtLower(tt) <= 0.0375);
  const shaftEntry = findTime(lower, (tt) => zAtLower(tt) <= 0.0355);
  return [
    { t: 4.2, type: 'approach', label: 'Open hand approaches nest', labelZh: '张开手部接近齿轮巢' },
    { t: 9.6, type: 'contact', label: 'Fingers close around 31T rim', labelZh: '手指围绕 31T 轮缘闭合' },
    { t: 12.7, type: 'grasp', label: 'Staged grasp pose held', labelZh: '预设抓取姿态保持' },
    { t: 13.1, type: 'pin', label: 'Pin begins to retract', labelZh: '定位销开始回缩' },
    { t: 16.0, type: 'pin', label: 'Pin clear — 12.0 mm travel', labelZh: '定位销脱离 — 行程 12.0 mm' },
    { t: 18.2, type: 'lift', label: 'Gear leaves nest', labelZh: '齿轮离开齿轮巢' },
    { t: 22.0, type: 'lift', label: 'Lift complete', labelZh: '抬升完成' },
    { t: 25.0, type: 'attitude', label: 'In-hand tilt reaches ≈13.4°', labelZh: '手内倾角达到约 13.4°' },
    { t: 28.5, type: 'attitude', label: 'Attitude returns level', labelZh: '姿态恢复水平' },
    { t: 32.6, type: 'transport', label: 'Swinging above the assembly area', labelZh: '摆运至装配区上方' },
    { t: 34.5, type: 'transport', label: 'Carry complete — approaching above B', labelZh: '搬运完成 — 接近 B 轴上方' },
    { t: 37.8, type: 'transport', label: 'Hovering above B — 48.000 mm', labelZh: '悬停于 B 轴上方 — 48.000 mm' },
    { t: 38.8, type: 'phase', label: 'Phase entering lock band', labelZh: '相位进入锁定区间' },
    { t: 41.0, type: 'phase', label: 'Phase locked — 174.19°', labelZh: '相位锁定 — 174.19°' },
    { t: toothContact, type: 'mesh', label: 'First tooth contact', labelZh: '齿面首次接触' },
    { t: shaftEntry, type: 'insert', label: 'Shaft entry — insertion begins', labelZh: '进入轴孔 — 开始插入' },
    { t: 48.0, type: 'seat', label: 'Seated — insertion depth 8.50 mm', labelZh: '落座 — 插入深度 8.50 mm' },
    { t: 50.4, type: 'release', label: 'Fingers clear of gear', labelZh: '手指完全脱离齿轮' },
    { t: 54.5, type: 'release', label: 'Hand parked — assembly independent', labelZh: '手部停靠 — 装配体独立保持' },
    { t: 55.8, type: 'drive', label: '17T drive starts', labelZh: '17T 主动轮启动' },
    { t: 63.0, type: 'drive', label: 'Drive ends — 180.0° / −98.71°', labelZh: '驱动结束 — 180.0° / −98.71°' },
    { t: 64.5, type: 'final', label: 'Transmission hold', labelZh: '传动保持' },
    { t: 72.0, type: 'final', label: 'Final product presentation', labelZh: '最终产品展示' },
  ];
})();

export const TOOTH_CONTACT_TIME = EVENTS.find((e) => e.type === 'mesh').t;
export const SHAFT_ENTRY_TIME = EVENTS.find((e) => e.type === 'insert').t;

export function eventsBetween(a, b) {
  return EVENTS.filter((e) => e.t >= a && e.t < b);
}

export function nextEventAfter(t) {
  return EVENTS.find((e) => e.t > t + 1e-6) || null;
}

/** Hand-joint targets to a 20-element joint vector clamped to real manifest ranges. */
export function qposFromManifest(pose15, parts) {
  const raw = qposFromActuators(pose15);
  const lim = Array.from({ length: 20 }, () => [-180, 180]);
  for (const p of parts) {
    if (p.qpos_adr !== null && p.qpos_adr !== undefined && Array.isArray(p.range_deg)) {
      lim[p.qpos_adr] = p.range_deg;
    }
  }
  const clamped = raw.map((v, i) => clamp(v, lim[i][0], lim[i][1]));
  const violations = raw.map((v, i) => Math.max(0, lim[i][0] - v, v - lim[i][1])).filter((x) => x > 1e-9);
  return { qpos: clamped, violations };
}
