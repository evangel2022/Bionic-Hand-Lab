/**
 * Shared workcell layout constants (metres, +Z up, table top z = 0).
 *
 * Mirrors docs/DATA_CONTRACT.md plus the lead's rig relocation (2026-12-25):
 * the transmission rig moved left to clear the hand's splayed ring/pinky fingers,
 * and the tooling plate was extended to x ∈ [-0.235, 0.130].
 * The trajectory JSON remains authoritative for every recorded pose.
 */
export const LAYOUT = Object.freeze({
  plate: Object.freeze({ xMin: -0.235, xMax: 0.13, yMin: -0.015, yMax: 0.195, thickness: 0.018 }),
  rig: Object.freeze({
    A: Object.freeze([-0.18, 0.085]),
    B: Object.freeze([-0.132, 0.085]),
    gearZ: 0.03,
    plinth: Object.freeze({ cx: -0.156, cy: 0.085, hx: 0.038, hy: 0.037, h: 0.02 }),
  }),
  nest: Object.freeze({
    xy: Object.freeze([0.012, 0.078]),
    pedestalR: 0.0095,
    height: 0.018,
    pinR: 0.0024,
    pinTop: 0.028,
    gearZ: 0.025,
  }),
  hand: Object.freeze({
    mountPos: Object.freeze([0, -0.03, 0.17]),
    mountQuatWxyz: Object.freeze([0.7071068, 0.7071068, 0, 0]),
  }),
  gearYaw2: Math.PI - Math.PI / 31,
  geartooth: Object.freeze({ z17: 17, z31: 31 }),
  ratioTheoretical: -17 / 31,
});

/** Default gear home transforms, used when a frame omits a gear. */
export const GEAR_HOME = Object.freeze({
  rig_drive: { p: [-0.18, 0.085, 0.03], q: [1, 0, 0, 0] },
  rig_driven: {
    p: [-0.132, 0.085, 0.03],
    q: [Math.cos((Math.PI - Math.PI / 31) / 2), 0, 0, Math.sin((Math.PI - Math.PI / 31) / 2)],
  },
  handling: { p: [0.012, 0.078, 0.025], q: [1, 0, 0, 0] },
});

/** Fallback camera presets (per mode). Mirrors the recorded backend presets (2026-12-25). */
export const FALLBACK_PRESETS = Object.freeze({
  meshing: [
    { id: 'overview', label: 'Workcell', position: [-0.165, -0.39, 0.43], target: [-0.065, 0.082, 0.038], fov: 32 },
    { id: 'mesh', label: 'Gear Mesh', position: [-0.13, -0.115, 0.155], target: [-0.156, 0.085, 0.033], fov: 28 },
    { id: 'rig', label: 'Test Rig', position: [-0.085, -0.035, 0.19], target: [-0.156, 0.085, 0.032], fov: 30 },
    { id: 'hand', label: 'Hand & Nest', position: [0.2, -0.24, 0.28], target: [0.012, 0.085, 0.045], fov: 28 },
  ],
  dexterity: [
    { id: 'overview', label: 'Workcell', position: [0.3, -0.34, 0.4], target: [-0.02, 0.09, 0.05], fov: 32 },
    // Finite camera QA at t = 3.4 s (hold, gear lifted ≈6.9 mm): these stations
    // keep the lifted 17T gear, orange thumb pad, silver finger pads and the
    // locating pedestal all readable. Do not move closer — the curled CRAFT
    // fingers occlude the gear if the camera sits inside the grasp.
    { id: 'hand', label: 'Grasp Close-up', position: [0.2, -0.05, 0.23], target: [0.012, 0.084, 0.036], fov: 27 },
    { id: 'mesh', label: 'Front Detail', position: [0.16, -0.12, 0.21], target: [0.012, 0.084, 0.036], fov: 27 },
  ],
  // P1.5 retractable locating pin — stations as recorded in the p15 trajectory.
  p15: [
    { id: 'overview', label: 'Workcell', position: [0.3, -0.34, 0.4], target: [-0.02, 0.09, 0.05], fov: 32 },
    { id: 'hand', label: 'Pin & Grasp', position: [0.2, -0.05, 0.23], target: [0.016, 0.077, 0.036], fov: 27 },
    { id: 'mesh', label: 'Fixture Detail', position: [0.16, -0.12, 0.21], target: [0.016, 0.074, 0.032], fov: 27 },
    { id: 'transport', label: 'Transfer Zone', position: [0.205, -0.01, 0.205], target: [0.021, 0.071, 0.036], fov: 27 },
  ],
  // P2 single-gear insertion — stations as recorded in the p2 trajectory.
  p2: [
    { id: 'overview', label: 'Workcell', position: [0.3, -0.34, 0.4], target: [-0.01, 0.085, 0.05], fov: 32 },
    { id: 'hand', label: 'Grip & Gear', position: [0.2, -0.05, 0.23], target: [0.012, 0.072, 0.036], fov: 27 },
    { id: 'mesh', label: 'Shaft & Seat', position: [0.13, -0.09, 0.15], target: [0.013, 0.069, 0.027], fov: 26 },
    { id: 'transport', label: 'Stage & Shaft', position: [0.15, 0.015, 0.155], target: [0.014, 0.069, 0.028], fov: 26 },
  ],
});

/** P1.5 fixed transfer target region (metres; from trajectory.p15.target_region). */
export const P15_TARGET_REGION = Object.freeze({ xy: Object.freeze([0.0228, 0.0652]), zRange: Object.freeze([0.03, 0.041]), radius: 0.008 });

/**
 * P2 assembly station A (metres; from trajectory.p2.fixture / .stage).
 * The seat + tapered shaft ride on a horizontal slide: parked at x=42.1 mm,
 * deployed 30 mm toward −X to x=12.1 mm, y=68.1 mm. Seat top z=20 mm, shaft
 * top z=28.5 mm (8.5 mm engagement); seat disc r=10 mm, shaft Ø5.0 mm.
 */
export const P2_SHAFT = Object.freeze({
  x: 0.0121,
  y: 0.0681,
  parkX: 0.0421,
  travel: 0.030,
  seatZ: 0.020,
  topZ: 0.0285,
  seatR: 0.010,
  shaftR: 0.0025,
});

/** Embedded copy of the posed-part table from assets/hand/hand_visual_manifest.json. */
export const HAND_PARTS_FALLBACK = Object.freeze([
  { body: 'index1', parent: 'base', qpos_adr: 0, axis: [0, 1, 0], pivot_base_m: [-0.008969, -0.092739, -0.068253] },
  { body: 'index2', parent: 'index1', qpos_adr: 1, axis: [-1, 0, 0], pivot_base_m: [-0.0139, -0.0821, -0.0862] },
  { body: 'index3', parent: 'index2', qpos_adr: 2, axis: [-1, 0, 0], pivot_base_m: [-0.016077, -0.086888, -0.131325] },
  { body: 'index4', parent: 'index3', qpos_adr: 3, axis: [-1, 0, 0], pivot_base_m: [-0.0161, -0.0869, -0.1547] },
  { body: 'middle1', parent: 'base', qpos_adr: 4, axis: [0, 1, 0], pivot_base_m: [0.012, -0.0927, -0.0783] },
  { body: 'middle2', parent: 'middle1', qpos_adr: 5, axis: [-1, 0, 0], pivot_base_m: [0.0085, -0.0821, -0.0962] },
  { body: 'middle3', parent: 'middle2', qpos_adr: 6, axis: [-1, 0, 0], pivot_base_m: [0.0107, -0.0859, -0.142] },
  { body: 'middle4', parent: 'middle3', qpos_adr: 7, axis: [-1, 0, 0], pivot_base_m: [0.0107, -0.0859, -0.164] },
  { body: 'ring1', parent: 'base', qpos_adr: 8, axis: [0, 1, 0], pivot_base_m: [0.033, -0.0927, -0.0683] },
  { body: 'ring2', parent: 'ring1', qpos_adr: 9, axis: [-1, 0, 0], pivot_base_m: [0.0293, -0.0821, -0.0862] },
  { body: 'ring3', parent: 'ring2', qpos_adr: 10, axis: [-1, 0, 0], pivot_base_m: [0.0301, -0.0859, -0.132] },
  { body: 'ring4', parent: 'ring3', qpos_adr: 11, axis: [-1, 0, 0], pivot_base_m: [0.0315, -0.0859, -0.154] },
  { body: 'pinky1', parent: 'base', qpos_adr: 12, axis: [0, 1, 0], pivot_base_m: [0.054, -0.0927, -0.0583] },
  { body: 'pinky2', parent: 'pinky1', qpos_adr: 13, axis: [-1, 0, 0], pivot_base_m: [0.0574, -0.0821, -0.0762] },
  { body: 'pinky3', parent: 'pinky2', qpos_adr: 14, axis: [-1, 0, 0], pivot_base_m: [0.0525, -0.0859, -0.122] },
  { body: 'pinky4', parent: 'pinky3', qpos_adr: 15, axis: [-1, 0, 0], pivot_base_m: [0.0525, -0.0859, -0.144] },
  { body: 'thumbmcp', parent: 'base', qpos_adr: 16, axis: [-0.570771, 0, -0.821109], pivot_base_m: [0.006, -0.092, -0.029] },
  { body: 'thumb2', parent: 'thumbmcp', qpos_adr: 17, axis: [0, 1, 0], pivot_base_m: [-0.013, -0.1, -0.022] },
  { body: 'thumb3', parent: 'thumb2', qpos_adr: 18, axis: [-0.469484, -0.819099, 0.329638], pivot_base_m: [-0.034, -0.098, -0.063] },
  { body: 'thumb4', parent: 'thumb3', qpos_adr: 19, axis: [-0.477878, -0.836287, 0.268806], pivot_base_m: [-0.047, -0.096, -0.081] },
]);

/**
 * Camera-anchored station labels (anchors resolved by the 3D stage in world +Z-up).
 * `presets` lists the camera ids on which each label is shown; close-ups get fewer,
 * more precise tags so the stage never reads as a cluttered dashboard.
 */
export const STATION_LABELS = Object.freeze({
  meshing: [
    { id: 'rig', anchor: 'rig_center', tone: 'amber', title: 'A–B · TEST RIG', sub: '17T drive → 31T driven · 48.000 mm', presets: ['overview'] },
    { id: 'hand', anchor: 'hand', tone: 'cyan', title: 'CRAFT HAND · PARKED', sub: 'safe observation pose · 20 DOF', presets: ['overview'] },
  ],
  dexterity: [
    { id: 'hand', anchor: 'hand', tone: 'amber', title: 'CRAFT HAND', sub: '5 fingers · 20 DOF', presets: ['overview'] },
    { id: 'nest', anchor: 'handling', tone: 'cyan', title: 'C · HANDLING NEST', sub: '17T gear · locating arbor', presets: ['overview'] },
  ],
  p15: [
    { id: 'pin', anchor: 'nest_pin', tone: 'amber', title: 'RETRACTABLE PIN · 17T NEST', sub: 'Ø4.8 mm pin · 12.0 mm stroke · annular guide', presets: ['overview'] },
    { id: 'hand', anchor: 'hand', tone: 'cyan', title: 'CRAFT HAND', sub: '5 fingers · 20 DOF · no arm / wrist', presets: ['overview'] },
    { id: 'zone', anchor: 'target', tone: 'amber', title: 'P1.5 TRANSFER ZONE', sub: 'held free hold · NOT insertion / placement', presets: ['transport'] },
  ],
  p2: [
    { id: 'hand', anchor: 'hand', tone: 'cyan', title: 'CRAFT HAND · FLAT GRASP', sub: '5 fingers · 20 DOF · hand-driven lowering', presets: ['overview'] },
    { id: 'shaft', anchor: 'shaft', tone: 'amber', title: 'SHAFT A · SEAT Ø20 mm', sub: 'Ø5.0 mm tapered shaft · top 28.5 mm · engagement 8.5 mm', presets: ['overview'] },
    { id: 'shaftMesh', anchor: 'shaft', tone: 'amber', title: 'SHAFT A · Ø5.0 → Ø5.2 BORE', sub: '0.1 mm radial clearance · seat top 20 mm · 8.5 mm engagement', presets: ['mesh'] },
    { id: 'stage', anchor: 'shaft', tone: 'cyan', title: 'DEPLOYABLE STAGE + SHAFT A', sub: 'park x 42.1 mm → 30 mm slide → x 12.1 mm · deployed contact-free', presets: ['transport'] },
  ],
});
