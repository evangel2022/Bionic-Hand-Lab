/**
 * Three.js workcell — Bionic Hand Lab.
 *
 * World frame inside `world`: metres, +Z up, table top z = 0 (per DATA_CONTRACT).
 * The whole world group is rotated -90° about X so the camera can use a
 * conventional Y-up orbit controller. Lights, camera presets and labels are
 * converted from the contract's Z-up coordinates through `toThree()`.
 *
 * The CRAFT hand is posed every frame from recorded hand_qpos using the axis /
 * qpos_adr table in hand_visual_manifest.json. Gears are three GLB instances
 * (`rig_drive`, `rig_driven`, `handling`) with per-frame world p/q (wxyz → xyzw).
 * All environment art is local (Poly Haven HDRI + GLB decor, CC0).
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { FALLBACK_PRESETS, GEAR_HOME, HAND_PARTS_FALLBACK, LAYOUT, P2_SHAFT, STATION_LABELS } from './layout.js';

const ASSET = '/assets';
const P = LAYOUT.plate;
const PLATE_W = P.xMax - P.xMin;
const PLATE_D = P.yMax - P.yMin;
const PLATE_CX = (P.xMin + P.xMax) / 2;
const PLATE_CY = (P.yMin + P.yMax) / 2;
const FLOOR_Z = -0.22;

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const easeInOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const toThreeVec = (v) => new THREE.Vector3(v[0], v[2], -v[1]); // Z-up → Y-up

/* ────────────────────────────── helpers ────────────────────────────── */

function withTimeout(promise, ms, label = 'asset') {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(`${label} timed out after ${ms} ms`)), ms);
  });
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

function canvasTexture(w, h, draw, { srgb = true } = {}) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  draw(ctx, w, h);
  const tex = new THREE.CanvasTexture(canvas);
  if (srgb) tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

/* ────────────────────────────── stage factory ────────────────────────────── */

export async function createStage({ canvas, labelLayer, onProgress = () => {}, onCameraChange = () => {} }) {
  const progress = (pct, label) => {
    try {
      onProgress(pct, label);
    } catch {
      /* ignore */
    }
  };

  progress(4, 'Resolving hand manifest');

  /* Renderer */
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.96;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x080b11, 0.62);

  const camera = new THREE.PerspectiveCamera(32, window.innerWidth / window.innerHeight, 0.01, 14);
  camera.up.set(0, 1, 0);

  const world = new THREE.Group();
  world.rotation.x = -Math.PI / 2; // contract +Z-up → camera-friendly Y-up
  scene.add(world);

  const diagnostics = {
    hand: false,
    handDynamic: false,
    gearGLBs: 0,
    env: false,
    decor: [],
    decorFailed: [],
    errors: [],
  };

  /* ───────────────────────────── materials ───────────────────────────── */

  const brushedTex = canvasTexture(512, 512, (ctx, w, h) => {
    ctx.fillStyle = '#8f8f8f';
    ctx.fillRect(0, 0, w, h);
    let seed = 7;
    const rnd = () => {
      seed = (seed * 16807) % 2147483647;
      return seed / 2147483647;
    };
    for (let i = 0; i < 900; i++) {
      const y = rnd() * h;
      const a = 0.03 + rnd() * 0.11;
      ctx.strokeStyle = rnd() > 0.5 ? `rgba(255,255,255,${a})` : `rgba(0,0,0,${a})`;
      ctx.lineWidth = 0.5 + rnd() * 1.4;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y + (rnd() - 0.5) * 4);
      ctx.stroke();
    }
    for (let i = 0; i < 26; i++) {
      const y = rnd() * h;
      ctx.strokeStyle = 'rgba(0,0,0,0.10)';
      ctx.lineWidth = 2 + rnd() * 5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
  });
  brushedTex.wrapS = brushedTex.wrapT = THREE.RepeatWrapping;
  brushedTex.repeat.set(2, 2);

  const M = {
    plate: new THREE.MeshStandardMaterial({ color: 0x1b2027, metalness: 0.9, roughness: 0.82, roughnessMap: brushedTex, envMapIntensity: 0.95 }),
    plateUnder: new THREE.MeshStandardMaterial({ color: 0x0d1015, metalness: 0.7, roughness: 0.5 }),
    anodised: new THREE.MeshStandardMaterial({ color: 0x222831, metalness: 0.88, roughness: 0.34, envMapIntensity: 0.9 }),
    anodisedDark: new THREE.MeshStandardMaterial({ color: 0x14181e, metalness: 0.82, roughness: 0.4, envMapIntensity: 0.85 }),
    graphite: new THREE.MeshStandardMaterial({ color: 0x1a1e24, metalness: 0.62, roughness: 0.42, envMapIntensity: 0.8 }),
    steel: new THREE.MeshStandardMaterial({ color: 0xc6cbd1, metalness: 1.0, roughness: 0.22, envMapIntensity: 1.15 }),
    steelDark: new THREE.MeshStandardMaterial({ color: 0x7c848e, metalness: 1.0, roughness: 0.32, envMapIntensity: 1.0 }),
    steelBlack: new THREE.MeshStandardMaterial({ color: 0x2a2e35, metalness: 0.95, roughness: 0.36, envMapIntensity: 0.9 }),
    bronze: new THREE.MeshStandardMaterial({ color: 0xb9854c, metalness: 1.0, roughness: 0.34, envMapIntensity: 1.1 }),
    amberAnodised: new THREE.MeshStandardMaterial({ color: 0xe07b33, metalness: 0.72, roughness: 0.32, emissive: 0x4a1c04, emissiveIntensity: 0.35, envMapIntensity: 0.9 }),
    amberEmit: new THREE.MeshBasicMaterial({ color: 0xffa25c, toneMapped: false }),
    orangeGlow: new THREE.MeshStandardMaterial({ color: 0xff7a2a, metalness: 0.35, roughness: 0.3, emissive: 0xff5a12, emissiveIntensity: 0.9 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x0c0d10, metalness: 0.0, roughness: 0.86 }),
    plinth: new THREE.MeshStandardMaterial({ color: 0x101318, metalness: 0.5, roughness: 0.58, envMapIntensity: 0.55 }),
    floor: new THREE.MeshStandardMaterial({ color: 0x07090d, metalness: 0.25, roughness: 0.78, envMapIntensity: 0.35 }),
    glowAmber: new THREE.MeshBasicMaterial({ color: 0xffb264, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }),
    glowCyan: new THREE.MeshBasicMaterial({ color: 0x6adce6, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }),
  };

  const make = (geo, mat, { x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, cast = true, receive = true, parent = world, name = '' } = {}) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.rotation.set(rx, ry, rz);
    m.castShadow = cast;
    m.receiveShadow = receive;
    if (name) m.name = name;
    parent.add(m);
    return m;
  };
  const rbox = (w, h, d, r, mat, opts) => make(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, Math.min(w, h, d) * 0.45)), mat, opts);
  const cylZ = (r, h, mat, x, y, z, { seg = 24, cast = true, receive = true, parent = world, open = false } = {}) => {
    const m = make(new THREE.CylinderGeometry(r, r, h, seg, 1, open), mat, { x, y, z, cast, receive, parent });
    m.rotation.x = Math.PI / 2;
    return m;
  };
  const cylX = (r, len, mat, x, y, z, { seg = 28, cast = true, receive = true, parent = world } = {}) => {
    const m = make(new THREE.CylinderGeometry(r, r, len, seg), mat, { x, y, z, cast, receive, parent });
    m.rotation.z = Math.PI / 2;
    return m;
  };
  const rod = (a, b, r, mat, { seg = 16, cast = true, parent = world } = {}) => {
    const va = new THREE.Vector3(...a);
    const vb = new THREE.Vector3(...b);
    const dir = vb.clone().sub(va);
    const len = dir.length();
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, seg), mat);
    m.position.copy(va).addScaledVector(dir, 0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
    m.castShadow = cast;
    m.receiveShadow = true;
    parent.add(m);
    return m;
  };
  const ball = (r, mat, x, y, z, { parent = world, cast = true, seg = 20 } = {}) => {
    const m = make(new THREE.SphereGeometry(r, seg, Math.max(10, Math.round(seg * 0.7))), mat, { x, y, z, cast, parent });
    return m;
  };
  const torusZ = (r, tube, mat, x, y, z, { parent = world, opacity } = {}) => {
    const m = make(new THREE.TorusGeometry(r, tube, 10, 64), mat, { x, y, z, parent, cast: false, receive: false });
    return m;
  };
  const bolt = (x, y, z, r = 0.0026, parent = world, mat = M.steelDark, h = 0.0018) => {
    const head = cylZ(r, h, mat, x, y, z + h / 2, { seg: 6, parent });
    const socket = cylZ(r * 0.48, 0.0004, M.rubber, x, y, z + h + 0.0002, { seg: 6, parent, cast: false });
    return head;
  };

  /* ───────────────────────────── lighting ───────────────────────────── */

  const hemi = new THREE.HemisphereLight(0x9fb4d0, 0x1a1410, 0.34);
  scene.add(hemi);

  const keyLight = new THREE.DirectionalLight(0xf7f4f0, 2.35);
  keyLight.position.copy(toThreeVec([-0.52, -0.42, 0.78]));
  keyLight.target.position.copy(toThreeVec([-0.07, 0.085, 0.03]));
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.left = -0.46;
  keyLight.shadow.camera.right = 0.46;
  keyLight.shadow.camera.top = 0.46;
  keyLight.shadow.camera.bottom = -0.46;
  keyLight.shadow.camera.near = 0.1;
  keyLight.shadow.camera.far = 2.6;
  keyLight.shadow.bias = -0.00035;
  keyLight.shadow.normalBias = 0.0025;
  keyLight.shadow.radius = 3;
  scene.add(keyLight, keyLight.target);

  const rimLight = new THREE.DirectionalLight(0x8fe2ff, 2.35);
  rimLight.position.copy(toThreeVec([0.6, 0.42, 0.34]));
  rimLight.target.position.copy(toThreeVec([-0.02, 0.095, 0.055]));
  scene.add(rimLight, rimLight.target);

  const fillLight = new THREE.DirectionalLight(0x9fb2cf, 0.5);
  fillLight.position.copy(toThreeVec([0.42, -0.32, 0.2]));
  fillLight.target.position.copy(toThreeVec([-0.02, 0.09, 0.05]));
  scene.add(fillLight, fillLight.target);

  const warmBounce = new THREE.PointLight(0xff8444, 0.24, 0.95, 2.0);
  warmBounce.position.copy(toThreeVec([-0.3, 0.0, 0.09]));
  scene.add(warmBounce);

  const rigGlow = new THREE.PointLight(0xffb060, 0.16, 0.42, 2.0);
  rigGlow.position.copy(toThreeVec([-0.156, 0.085, 0.1]));
  scene.add(rigGlow);

  const nestGlow = new THREE.PointLight(0x7de6ff, 0.14, 0.36, 2.0);
  nestGlow.position.copy(toThreeVec([0.012, 0.078, 0.095]));
  scene.add(nestGlow);

  /* ───────────────────────────── static workcell ───────────────────────────── */

  progress(10, 'Machining workcell geometry');

  /* Lower shelf / plinth */
  rbox(0.84, 0.52, 0.032, 0.008, M.plinth, { x: -0.06, y: 0.19, z: FLOOR_Z - 0.016 });
  const ground = make(new THREE.PlaneGeometry(6, 6), M.floor, { x: 0, y: 0, z: FLOOR_Z - 0.034, cast: false, receive: true });
  ground.rotation.x = 0; // plane already XY in Z-up world
  // subtle front-edge highlight strip on the shelf
  rbox(0.6, 0.0014, 0.002, 0.0006, M.amberEmit, { x: -0.06, y: -0.0625, z: FLOOR_Z - 0.008, cast: false, receive: false });

  /* Contact-shadow blobs (soft grounding) */
  const contactTex = canvasTexture(256, 256, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, w / 2);
    g.addColorStop(0, 'rgba(0,0,0,0.82)');
    g.addColorStop(0.5, 'rgba(0,0,0,0.42)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  });
  const contactMat = new THREE.MeshBasicMaterial({ map: contactTex, transparent: true, opacity: 0.74, depthWrite: false, toneMapped: false });
  const blob = (x, y, w, d, z = FLOOR_Z + 0.001) => {
    const m = make(new THREE.PlaneGeometry(w, d), contactMat, { x, y, z, cast: false, receive: false });
    m.renderOrder = 1;
    return m;
  };
  blob(-0.08, 0.095, 0.6, 0.42);
  blob(-0.33, 0.16, 0.28, 0.3);
  blob(0.19, 0.27, 0.32, 0.26);

  /* Machined tooling plate */
  rbox(PLATE_W, PLATE_D, P.thickness, 0.0035, M.plate, { x: PLATE_CX, y: PLATE_CY, z: -P.thickness / 2, name: 'tooling-plate' });
  rbox(PLATE_W - 0.024, PLATE_D - 0.024, 0.006, 0.002, M.plateUnder, { x: PLATE_CX, y: PLATE_CY, z: -P.thickness - 0.002, cast: false });

  /* Plate top decal — engraved station geometry, dimension line, scale bar */
  const decalTex = canvasTexture(2048, Math.round((2048 * PLATE_D) / PLATE_W), (ctx, w, h) => {
    const X = (x) => ((x - P.xMin) / (P.xMax - P.xMin)) * w;
    const Y = (y) => ((P.yMax - y) / (P.yMax - P.yMin)) * h;
    const S = w / (P.xMax - P.xMin);
    const white = (a) => `rgba(226,233,242,${a})`;
    const amber = (a) => `rgba(255,178,100,${a})`;
    const cyan = (a) => `rgba(106,220,230,${a})`;
    ctx.clearRect(0, 0, w, h);

    // station glows
    const gA = ctx.createRadialGradient(X(-0.156), Y(0.085), 10, X(-0.156), Y(0.085), 0.085 * S);
    gA.addColorStop(0, amber(0.16));
    gA.addColorStop(1, amber(0));
    ctx.fillStyle = gA;
    ctx.fillRect(X(-0.25), Y(0.18), 0.2 * S, 0.2 * S);
    const gC = ctx.createRadialGradient(X(0.012), Y(0.078), 6, X(0.012), Y(0.078), 0.055 * S);
    gC.addColorStop(0, cyan(0.13));
    gC.addColorStop(1, cyan(0));
    ctx.fillStyle = gC;
    ctx.fillRect(X(-0.05), Y(0.14), 0.13 * S, 0.13 * S);

    // 10 mm grid + 50 mm major
    for (let x = -0.23; x <= 0.1301; x += 0.01) {
      const major = Math.abs(Math.round(x * 100) % 5) === 0;
      ctx.strokeStyle = white(major ? 0.075 : 0.035);
      ctx.lineWidth = major ? 2 : 1.2;
      ctx.beginPath();
      ctx.moveTo(X(x), 0);
      ctx.lineTo(X(x), h);
      ctx.stroke();
    }
    for (let y = -0.01; y <= 0.1901; y += 0.01) {
      const major = Math.abs(Math.round(y * 100) % 5) === 0;
      ctx.strokeStyle = white(major ? 0.075 : 0.035);
      ctx.lineWidth = major ? 2 : 1.2;
      ctx.beginPath();
      ctx.moveTo(0, Y(y));
      ctx.lineTo(w, Y(y));
      ctx.stroke();
    }

    // border inset + registration crosses
    const inset = 0.0075;
    ctx.strokeStyle = white(0.16);
    ctx.lineWidth = 2;
    ctx.strokeRect(X(P.xMin + inset), Y(P.yMax - inset), (P.xMax - P.xMin - 2 * inset) * S, (P.yMax - P.yMin - 2 * inset) * S);
    ctx.strokeStyle = white(0.3);
    ctx.lineWidth = 2;
    for (const [cx, cy] of [[P.xMin + 0.011, P.yMax - 0.011], [P.xMax - 0.011, P.yMax - 0.011], [P.xMin + 0.011, P.yMin + 0.011], [P.xMax - 0.011, P.yMin + 0.011]]) {
      ctx.beginPath();
      ctx.moveTo(X(cx) - 9, Y(cy));
      ctx.lineTo(X(cx) + 9, Y(cy));
      ctx.moveTo(X(cx), Y(cy) - 9);
      ctx.lineTo(X(cx), Y(cy) + 9);
      ctx.stroke();
    }

    // edge ruler ticks along the back edge
    for (let x = -0.23; x <= 0.1301; x += 0.005) {
      const major = Math.abs(Math.round(x * 1000) % 50) < 1;
      ctx.strokeStyle = white(major ? 0.36 : 0.18);
      ctx.lineWidth = major ? 2.4 : 1.4;
      ctx.beginPath();
      ctx.moveTo(X(x), Y(P.yMax - inset));
      ctx.lineTo(X(x), Y(P.yMax - inset) + (major ? 15 : 8));
      ctx.stroke();
    }

    const fontSans = (px, weight = 600) => `${weight} ${px}px Bahnschrift, 'DIN Alternate', 'Segoe UI', Arial, sans-serif`;
    const fontMono = (px, weight = 500) => `${weight} ${px}px 'Cascadia Mono', Consolas, 'Courier New', monospace`;

    // mesh-zone capsule around A and B
    const midX = (-0.18 + -0.132) / 2;
    ctx.save();
    ctx.strokeStyle = amber(0.42);
    ctx.lineWidth = 2.6;
    ctx.setLineDash([12, 11]);
    ctx.beginPath();
    ctx.ellipse(X(midX), Y(0.085), 0.066 * S, 0.041 * S, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    // station rings
    const ring = (cx, cy, r, color, a, dash = [8, 8], lw = 2.4) => {
      ctx.save();
      ctx.strokeStyle = color(a);
      ctx.lineWidth = lw;
      ctx.setLineDash(dash);
      ctx.beginPath();
      ctx.arc(X(cx), Y(cy), r * S, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    };
    ring(-0.18, 0.085, 0.0255, amber, 0.62, [9, 7], 3);
    ring(-0.132, 0.085, 0.0255, cyan, 0.56, [9, 7], 3);
    ring(0.012, 0.078, 0.021, cyan, 0.62, [7, 6], 3);
    ring(0.012, 0.078, 0.012, cyan, 0.24, [3, 6], 2);

    // crosshairs
    for (const [cx, cy, col] of [[-0.18, 0.085, amber], [-0.132, 0.085, cyan], [0.012, 0.078, cyan]]) {
      ctx.save();
      ctx.strokeStyle = col(0.34);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(X(cx) - 0.031 * S, Y(cy));
      ctx.lineTo(X(cx) + 0.031 * S, Y(cy));
      ctx.moveTo(X(cx), Y(cy) - 0.031 * S);
      ctx.lineTo(X(cx), Y(cy) + 0.031 * S);
      ctx.stroke();
      ctx.restore();
    }

    // dimension line A → B
    const dimY = 0.139;
    ctx.strokeStyle = white(0.42);
    ctx.lineWidth = 2;
    for (const cx of [-0.18, -0.132]) {
      ctx.beginPath();
      ctx.moveTo(X(cx), Y(0.112));
      ctx.lineTo(X(cx), Y(dimY + 0.006));
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.moveTo(X(-0.18), Y(dimY));
    ctx.lineTo(X(-0.132), Y(dimY));
    ctx.stroke();
    for (const [cx, dir] of [[-0.18, 1], [-0.132, -1]]) {
      ctx.beginPath();
      ctx.moveTo(X(cx) + dir * 14, Y(dimY) - 8);
      ctx.lineTo(X(cx), Y(dimY));
      ctx.lineTo(X(cx) + dir * 14, Y(dimY) + 8);
      ctx.stroke();
    }
    ctx.fillStyle = white(0.88);
    ctx.font = fontMono(34, 600);
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('C–C  48.000 mm', X(-0.156), Y(dimY + 0.0115));

    // labels
    ctx.font = fontSans(36, 600);
    ctx.textBaseline = 'middle';
    ctx.fillStyle = amber(0.92);
    ctx.textAlign = 'center';
    ctx.fillText('A · 17T DRIVE', X(-0.18), Y(0.038));
    ctx.fillStyle = cyan(0.9);
    ctx.fillText('B · 31T DRIVEN', X(-0.132), Y(0.0265));
    ctx.fillStyle = cyan(0.9);
    ctx.fillText('C · HANDLING NEST', X(0.012), Y(0.038));
    ctx.fillStyle = white(0.5);
    ctx.font = fontMono(22, 500);
    ctx.fillText('ARBOR Ø4.8', X(0.012), Y(0.0265));

    // top-right title block
    ctx.textAlign = 'right';
    ctx.fillStyle = white(0.82);
    ctx.font = fontSans(42, 600);
    ctx.fillText('BHL / RIG–01', X(0.121), Y(0.183));
    ctx.fillStyle = white(0.45);
    ctx.font = fontMono(24, 500);
    ctx.fillText('17T → 31T · m 2.0 · α 20° · REV A', X(0.121), Y(0.1715));

    // scale bar bottom-right
    const sbX = 0.061;
    const sbY = 0.0075;
    ctx.strokeStyle = white(0.68);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(X(sbX), Y(sbY));
    ctx.lineTo(X(sbX + 0.05), Y(sbY));
    ctx.stroke();
    for (const off of [0, 0.01, 0.02, 0.03, 0.04, 0.05]) {
      ctx.beginPath();
      ctx.moveTo(X(sbX + off), Y(sbY));
      ctx.lineTo(X(sbX + off), Y(sbY) + (off === 0 || off === 0.05 ? 12 : 6));
      ctx.stroke();
    }
    ctx.textAlign = 'left';
    ctx.fillStyle = white(0.58);
    ctx.font = fontMono(22, 500);
    ctx.fillText('50 mm', X(sbX - 0.003), Y(sbY + 0.0075));

    // axes indicator bottom-left
    const ax = -0.223;
    const ay = 0.008;
    ctx.strokeStyle = white(0.62);
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(X(ax), Y(ay));
    ctx.lineTo(X(ax + 0.026), Y(ay));
    ctx.moveTo(X(ax), Y(ay));
    ctx.lineTo(X(ax), Y(ay + 0.02));
    ctx.stroke();
    ctx.fillStyle = white(0.65);
    ctx.font = fontMono(22, 600);
    ctx.textAlign = 'left';
    ctx.fillText('X', X(ax + 0.028), Y(ay));
    ctx.fillText('Y', X(ax), Y(ay + 0.026));
  });
  decalTex.anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy());
  const decal = make(new THREE.PlaneGeometry(PLATE_W - 0.001, PLATE_D - 0.001), new THREE.MeshBasicMaterial({ map: decalTex, transparent: true, depthWrite: false, toneMapped: false, opacity: 0.96 }), {
    x: PLATE_CX,
    y: PLATE_CY,
    z: 0.0009,
    cast: false,
    receive: false,
    name: 'plate-decal',
  });
  decal.renderOrder = 3;

  // perimeter bolts
  const boltXs = [-0.223, -0.18, -0.13, -0.08, -0.03, 0.02, 0.07, 0.118];
  for (const bx of boltXs) {
    bolt(bx, P.yMin + 0.0075, 0);
    bolt(bx, P.yMax - 0.0075, 0);
  }
  for (const by of [0.06, 0.12]) {
    bolt(P.xMin + 0.0075, by, 0);
    bolt(P.xMax - 0.0075, by, 0);
  }

  // amber edge light under the plate front lip
  make(new THREE.BoxGeometry(0.26, 0.0014, 0.0024), M.amberEmit, { x: -0.06, y: P.yMin + 0.0012, z: -P.thickness + 0.004, cast: false, receive: false });
  make(new THREE.BoxGeometry(0.05, 0.0014, 0.0024), M.glowCyan, { x: 0.088, y: P.yMin + 0.0012, z: -P.thickness + 0.004, cast: false, receive: false });

  /* ── Transmission test rig (A = −0.180, B = −0.132, y = 0.085) ── */
  const RIG = LAYOUT.rig;
  const rigBase = rbox(0.076, 0.074, 0.02, 0.0022, M.anodised, { x: RIG.plinth.cx, y: RIG.plinth.cy, z: 0.01, name: 'rig-plinth' });
  // top inlay with fine chamfer + mounting bolts
  rbox(0.068, 0.066, 0.0012, 0.0008, M.anodisedDark, { x: RIG.plinth.cx, y: RIG.plinth.cy, z: 0.0202, cast: false });
  for (const [dx, dy] of [[-0.031, -0.029], [0.031, -0.029], [-0.031, 0.029], [0.031, 0.029]]) bolt(RIG.plinth.cx + dx, RIG.plinth.cy + dy, 0.0208, 0.0024);

  // machine badge on the front face of the plinth (faces −Y)
  const badgeTex = canvasTexture(512, 144, (ctx, w, h) => {
    ctx.fillStyle = '#0b0e13';
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = 'rgba(255,178,100,0.6)';
    ctx.lineWidth = 4;
    ctx.strokeRect(8, 8, w - 16, h - 16);
    ctx.fillStyle = 'rgba(255,178,100,0.95)';
    ctx.font = "600 40px Bahnschrift, 'Segoe UI', Arial, sans-serif";
    ctx.textBaseline = 'middle';
    ctx.fillText('BHL · RIG–01', 28, 52);
    ctx.fillStyle = 'rgba(214,222,232,0.78)';
    ctx.font = "500 26px 'Cascadia Mono', Consolas, monospace";
    ctx.fillText('17T → 31T · 0.80 rad/s', 28, 102);
  });
  const badge = make(new THREE.PlaneGeometry(0.036, 0.0102), new THREE.MeshBasicMaterial({ map: badgeTex, toneMapped: false }), {
    x: RIG.plinth.cx,
    y: RIG.plinth.cy - RIG.plinth.hy - 0.0004,
    z: 0.011,
    cast: false,
    receive: false,
  });
  badge.rotation.x = Math.PI / 2;

  // dark anodised accent band on plinth sides
  make(new THREE.BoxGeometry(0.0764, 0.0018, 0.003), M.amberAnodised, { x: RIG.plinth.cx, y: RIG.plinth.cy - RIG.plinth.hy - 0.0008, z: 0.0175, cast: false });
  make(new THREE.BoxGeometry(0.0018, 0.074, 0.003), M.amberAnodised, { x: RIG.plinth.cx - RIG.plinth.hx - 0.0008, y: RIG.plinth.cy, z: 0.0175, cast: false });

  // shafts, bearings, thrust washers
  for (const [name, x, shaftR, washR] of [['A', -0.18, 0.0025, 0.0065], ['B', -0.132, 0.003, 0.0085]]) {
    // bearing seat
    cylZ(0.0115, 0.0022, M.steelDark, x, 0.085, 0.0215, { seg: 32 });
    cylZ(0.0098, 0.0028, M.steelBlack, x, 0.085, 0.0222, { seg: 32 });
    torusZ(0.0112, 0.0006, M.steel, x, 0.085, 0.0227);
    // thrust washer
    cylZ(washR, 0.0022, name === 'B' ? M.bronze : M.steelDark, x, 0.085, 0.0237, { seg: 32 });
    // shaft
    cylZ(shaftR, 0.0235, M.steel, x, 0.085, 0.0318, { seg: 24 });
    cylZ(shaftR + 0.0011, 0.0032, M.steelDark, x, 0.085, 0.0419, { seg: 20 });
    // chamfer cap
    ball(shaftR + 0.0008, M.steel, x, 0.085, 0.0437, { seg: 14, cast: false });
  }

  /* ── Drive servo left of shaft A, coupled along X ── */
  const servoY = 0.085;
  const servoZ = 0.031;
  rbox(0.032, 0.04, 0.014, 0.003, M.anodisedDark, { x: -0.214, y: servoY, z: 0.007 }); // saddle
  rbox(0.022, 0.05, 0.006, 0.002, M.anodised, { x: -0.214, y: servoY, z: 0.003 }); // foot plate
  for (const [dx, dy] of [[-0.009, -0.02], [0.009, -0.02], [-0.009, 0.02], [0.009, 0.02]]) bolt(-0.214 + dx, servoY + dy, 0.006, 0.0021);
  // motor can
  cylX(0.0162, 0.034, M.graphite, -0.214, servoY, servoZ, { seg: 36 });
  for (const rx of [-0.224, -0.214, -0.204]) cylX(0.0168, 0.0014, M.steelBlack, rx, servoY, servoZ, { seg: 36 });
  cylX(0.0172, 0.0055, M.anodisedDark, -0.2335, servoY, servoZ, { seg: 36 }); // rear cap
  cylX(0.012, 0.004, M.steelBlack, -0.237, servoY, servoZ, { seg: 28 });
  // orange accent ring + luminous lip
  cylX(0.0182, 0.0048, M.amberAnodised, -0.1952, servoY, servoZ, { seg: 40 });
  const servoGlow = torusZ(0.0184, 0.0009, M.orangeGlow, -0.1926, 0, 0);
  servoGlow.position.set(-0.1926, servoY, servoZ);
  servoGlow.rotation.y = Math.PI / 2;
  servoGlow.castShadow = false;
  // front boss + coupling
  cylX(0.0125, 0.004, M.anodised, -0.1912, servoY, servoZ, { seg: 32 });
  cylX(0.0062, 0.018, M.steel, -0.181, servoY, servoZ, { seg: 24 });
  cylX(0.0072, 0.004, M.orangeGlow, -0.186, servoY, servoZ, { seg: 24 });
  cylX(0.0044, 0.005, M.steelDark, -0.1738, servoY, servoZ, { seg: 20 });
  // servo test point LED
  ball(0.0018, M.glowCyan, -0.204, servoY + 0.0142, servoZ + 0.0095, { seg: 10, cast: false });
  // cable loom curving back to the plate
  {
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-0.235, servoY + 0.004, servoZ + 0.01),
      new THREE.Vector3(-0.238, 0.115, 0.026),
      new THREE.Vector3(-0.228, 0.15, 0.008),
      new THREE.Vector3(-0.205, 0.174, 0.0035),
    ]);
    const tube = make(new THREE.TubeGeometry(curve, 26, 0.0015, 8, false), M.rubber, { cast: false, receive: true });
  }

  /* ── Handling nest (C) — anodised pedestal + steel locating pin ── */
  const NX = LAYOUT.nest.xy[0];
  const NY = LAYOUT.nest.xy[1];
  const NEST_RING_TOP = 0.018;
  const NEST_BORE_R = 0.0036; // P1.5 annular guide bore inner radius (Ø7.2 mm)
  const NEST_RING_OUT = 0.0101;
  const boreMat = new THREE.MeshStandardMaterial({ color: 0x0a0c10, metalness: 0.65, roughness: 0.46, side: THREE.DoubleSide, envMapIntensity: 0.35 });
  cylZ(0.0146, 0.0034, M.anodisedDark, NX, NY, 0.0017, { seg: 40 });
  torusZ(0.0138, 0.0007, M.steelDark, NX, NY, 0.0034);
  for (let i = 0; i < 4; i++) {
    const a = Math.PI / 4 + (i * Math.PI) / 2;
    bolt(NX + Math.cos(a) * 0.0112, NY + Math.sin(a) * 0.0112, 0.0035, 0.0016);
  }
  // Orange anodised pedestal body (z 0.0034 → 0.0152), then an ANNULAR guide ring
  // with a central bore (inner r 3.6 mm, outer r 9.5–10.1 mm, top z = 18 mm).
  // P0/P1 keep the pin extended through this bore; P1.5 retracts it 12 mm into it.
  cylZ(0.0095, 0.0118, M.amberAnodised, NX, NY, 0.0093, { seg: 48 });
  torusZ(0.00955, 0.00055, M.orangeGlow, NX, NY, 0.0143, {});
  // outer guide wall (open cylinder) + top annulus + inner bore wall + floor
  cylZ(NEST_RING_OUT, 0.0034, M.anodisedDark, NX, NY, 0.0163, { seg: 56, open: true });
  const ringTop = make(new THREE.RingGeometry(NEST_BORE_R, NEST_RING_OUT, 64, 1), new THREE.MeshStandardMaterial({ color: 0x2b323c, metalness: 0.92, roughness: 0.34, envMapIntensity: 0.9 }), { x: NX, y: NY, z: NEST_RING_TOP + 0.0002, cast: false, receive: true });
  ringTop.rotation.x = 0; // RingGeometry lies in XY → faces +Z in the Z-up workcell frame
  // bore wall (from floor z=5.5 mm to ring top) and dark floor
  cylZ(NEST_BORE_R, 0.0126, boreMat, NX, NY, 0.01185, { seg: 40, open: true, cast: false });
  const boreFloor = make(new THREE.CircleGeometry(NEST_BORE_R + 0.0001, 40), boreMat, { x: NX, y: NY, z: 0.00555, cast: false, receive: true });
  boreFloor.rotation.x = 0;
  // machined rims: steel at the bore mouth, amber anodised at the outer edge
  torusZ(NEST_BORE_R + 0.00015, 0.00035, M.steel, NX, NY, NEST_RING_TOP + 0.0003, {});
  torusZ(NEST_RING_OUT - 0.0002, 0.00055, M.amberAnodised, NX, NY, NEST_RING_TOP + 0.00015, {});
  // two tiny guide set-screw marks on the annular face
  for (const ang of [0.55, 2.5]) {
    cylZ(0.00065, 0.0005, M.steelBlack, NX + Math.cos(ang) * 0.0072, NY + Math.sin(ang) * 0.0072, NEST_RING_TOP + 0.00035, { seg: 12, cast: false });
  }

  // ── Moving locating pin: separate steel body on a Z slide (P1.5).
  // Geometry spans local z 0..0.010 m; `pinGroup.position.z = top_z − 0.010`.
  // Extended: top 28 mm (18..28); retracted: top 16 mm (6..16) inside the bore.
  const pinGroup = new THREE.Group();
  pinGroup.name = 'retractable-locating-pin';
  pinGroup.position.set(NX, NY, 0.018);
  world.add(pinGroup);
  const pinBody = make(new THREE.CylinderGeometry(0.0024, 0.0024, 0.0096, 28), M.steel, { x: 0, y: 0, z: 0.0048, parent: pinGroup });
  pinBody.rotation.x = Math.PI / 2;
  const pinTip2 = make(new THREE.ConeGeometry(0.0024, 0.0014, 24), M.steel, { x: 0, y: 0, z: 0.0102, parent: pinGroup, cast: false });
  pinTip2.rotation.x = Math.PI / 2;
  const pinGroove = torusZ(0.00242, 0.00022, M.steelDark, 0, 0, 0.0082, { parent: pinGroup });
  // subtle brass wear band near the base so the moving body reads even inside the bore
  const pinBaseRing = torusZ(0.00244, 0.0003, M.bronze, 0, 0, 0.0009, { parent: pinGroup });

  /* ── P1.5 overlay: fixed transfer target ring + on-plate annotations ── */
  const P15_TARGET = { x: 0.0228, y: 0.0652, r: 0.008 };
  const p15Group = new THREE.Group();
  p15Group.name = 'p15-transfer-zone';
  p15Group.visible = false;
  world.add(p15Group);
  {
    const ringMat = new THREE.MeshBasicMaterial({ color: 0xffb264, transparent: true, opacity: 0.95, toneMapped: false, depthWrite: false, side: THREE.DoubleSide });
    const ringMatDim = new THREE.MeshBasicMaterial({ color: 0xffb264, transparent: true, opacity: 0.34, toneMapped: false, depthWrite: false, side: THREE.DoubleSide });
    const zr = 0.0019;
    for (let k = 0; k < 20; k++) {
      const a0 = (k / 20) * Math.PI * 2;
      const arc = new THREE.Mesh(new THREE.RingGeometry(0.00715, 0.0083, 8, 1, a0, 0.21), ringMat);
      arc.position.set(P15_TARGET.x, P15_TARGET.y, zr);
      arc.renderOrder = 6;
      arc.castShadow = false;
      arc.receiveShadow = false;
      p15Group.add(arc);
    }
    const outer = new THREE.Mesh(new THREE.RingGeometry(0.0093, 0.00955, 72), ringMatDim);
    outer.position.set(P15_TARGET.x, P15_TARGET.y, zr);
    outer.renderOrder = 6;
    p15Group.add(outer);
    // crosshair ticks + centre dot
    for (const [dx, dy, w, h] of [[0, 0.0102, 0.00035, 0.0044], [0, -0.0102, 0.00035, 0.0044], [0.0102, 0, 0.0044, 0.00035], [-0.0102, 0, 0.0044, 0.00035]]) {
      const tick = new THREE.Mesh(new THREE.PlaneGeometry(w, h), ringMat);
      tick.position.set(P15_TARGET.x + dx, P15_TARGET.y + dy, zr);
      tick.renderOrder = 6;
      p15Group.add(tick);
    }
    const dot = new THREE.Mesh(new THREE.CircleGeometry(0.0008, 20), ringMat);
    dot.position.set(P15_TARGET.x, P15_TARGET.y, zr);
    dot.renderOrder = 6;
    p15Group.add(dot);

    // on-plate annotation plane (x 0.000–0.125, y 0.040–0.120) — text leaders only
    const tex = canvasTexture(1600, 1024, (ctx, w, h) => {
      const X = (x) => ((x - 0.0) / 0.125) * w;
      const Y = (y) => ((0.12 - y) / 0.08) * h;
      const amber = (a) => `rgba(255,178,100,${a})`;
      const white = (a) => `rgba(232,236,242,${a})`;
      ctx.clearRect(0, 0, w, h);
      ctx.textBaseline = 'middle';
      const sans = (px) => `600 ${px}px Bahnschrift, 'DIN Alternate', 'Segoe UI', Arial, sans-serif`;
      const mono = (px) => `500 ${px}px 'Cascadia Mono', Consolas, monospace`;
      // leader: transfer zone → text block
      ctx.strokeStyle = amber(0.5);
      ctx.lineWidth = 2.4;
      ctx.setLineDash([7, 6]);
      ctx.beginPath();
      ctx.moveTo(X(0.0312), Y(0.0638));
      ctx.lineTo(X(0.054), Y(0.0638));
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.beginPath();
      ctx.arc(X(0.0312), Y(0.0638), 5, 0, Math.PI * 2);
      ctx.fillStyle = amber(0.9);
      ctx.fill();
      ctx.textAlign = 'left';
      ctx.fillStyle = amber(0.95);
      ctx.font = sans(40);
      ctx.fillText('P1.5 TRANSFER ZONE', X(0.056), Y(0.0648));
      ctx.fillStyle = white(0.62);
      ctx.font = mono(24);
      ctx.fillText('Ø16 mm target · z 30–41 mm · held free — NOT insertion', X(0.056), Y(0.0562));

      // leader: retractable pin → text block
      ctx.strokeStyle = amber(0.5);
      ctx.lineWidth = 2.4;
      ctx.setLineDash([7, 6]);
      ctx.beginPath();
      ctx.moveTo(X(0.0236), Y(0.0836));
      ctx.lineTo(X(0.043), Y(0.0965));
      ctx.lineTo(X(0.054), Y(0.0965));
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.beginPath();
      ctx.arc(X(0.0236), Y(0.0836), 5, 0, Math.PI * 2);
      ctx.fillStyle = amber(0.9);
      ctx.fill();
      ctx.fillStyle = amber(0.95);
      ctx.font = sans(40);
      ctx.fillText('RETRACTABLE LOCATING PIN ↓', X(0.056), Y(0.0975));
      ctx.fillStyle = white(0.62);
      ctx.font = mono(24);
      ctx.fillText('Ø4.8 mm · 12.0 mm stroke · guide bore Ø7.2 · top 28 → 16 mm', X(0.056), Y(0.0888));
    });
    tex.anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy());
    const labelPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(0.125, 0.08),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false, opacity: 0.96 }),
    );
    labelPlane.position.set(0.0625, 0.08, 0.00135);
    labelPlane.renderOrder = 5;
    labelPlane.castShadow = false;
    labelPlane.receiveShadow = false;
    p15Group.add(labelPlane);
  }

  /* ── P2 assembly station A: horizontal deployable stage + Ø20 mm seat + Ø5.0 mm tapered shaft ──
   * Mirrors simulation/scene.py: a parked support stem at x=42.1 mm; the sliding
   * stage body carries the seat (top z=20 mm, r=10 mm) and tapered shaft (top
   * z=28.5 mm) 30 mm toward −X to x=12.1 mm, y=68.1 mm. Only the recorded
   * frame.stage.qpos_mm drives the slide. It is a separate fixture from the
   * P1.5 annular guide nest / retractable pin (which remain visible behind it). */
  const p2Group = new THREE.Group();
  p2Group.name = 'p2-insertion-station';
  p2Group.visible = false;
  world.add(p2Group);
  const p2Stage = new THREE.Group();
  p2Stage.name = 'p2-stage-slide';
  p2Stage.position.set(P2_SHAFT.parkX, P2_SHAFT.y, 0);
  p2Group.add(p2Stage);
  {
    const P2 = P2_SHAFT;
    const midX = (P2.x + P2.parkX) / 2;
    // fixed guide rails on the plate along X, with amber witness strips + end stops
    for (const dy of [-0.0142, 0.0142]) {
      rbox(0.058, 0.0044, 0.0046, 0.0012, M.steelBlack, { x: midX, y: P2.y + dy, z: 0.003, parent: p2Group });
      rbox(0.06, 0.0015, 0.0009, 0.0004, M.amberAnodised, { x: midX, y: P2.y + dy, z: 0.0057, parent: p2Group, cast: false });
    }
    for (const ex of [P2.x - 0.0165, P2.parkX + 0.0175]) {
      rbox(0.006, 0.034, 0.0075, 0.0018, M.anodisedDark, { x: ex, y: P2.y, z: 0.0045, parent: p2Group });
      bolt(ex, P2.y - 0.0115, 0.0082, 0.002, p2Group);
      bolt(ex, P2.y + 0.0115, 0.0082, 0.002, p2Group);
    }
    // travel witness ticks every 5 mm along the front rail (park x 42.1 → deploy x 12.1)
    for (let k = 0; k <= 6; k++) {
      const tx = P2.parkX - k * 0.005;
      rbox(0.0011, 0.0032, 0.0008, 0.0003, k === 0 || k === 6 ? M.amberAnodised : M.steelDark, { x: tx, y: P2.y + 0.0202, z: 0.0011, parent: p2Group, cast: false });
    }
    // fixed parked-position support stem (dark anodised pedestal r=4 mm, z 0..18 mm)
    cylZ(0.0078, 0.0035, M.anodisedDark, P2.parkX, P2.y, 0.0035, { seg: 32, parent: p2Group });
    cylZ(0.0040, 0.0142, M.steelDark, P2.parkX, P2.y, 0.0112, { seg: 24, parent: p2Group });
    torusZ(0.00415, 0.00055, M.amberAnodised, P2.parkX, P2.y, 0.0176, { parent: p2Group });
    // actuator housing + lead screw on the park end (clear of the nest and hand)
    rbox(0.018, 0.026, 0.014, 0.003, M.anodised, { x: P2.parkX + 0.027, y: P2.y, z: 0.008, parent: p2Group });
    cylX(0.0046, 0.014, M.steelDark, P2.parkX + 0.0195, P2.y, 0.0105, { seg: 20, parent: p2Group });
    cylX(0.0038, 0.005, M.amberAnodised, P2.parkX + 0.025, P2.y, 0.0105, { seg: 20, parent: p2Group });
    cylX(0.0017, 0.05, M.steel, P2.parkX - 0.001, P2.y - 0.0105, 0.0082, { seg: 12, parent: p2Group });
    // cyan target footprint ring fixed on the plate at deployed shaft A (x=12.1, y=68.1)
    {
      const baseMat = new THREE.MeshBasicMaterial({ color: 0x6adce6, transparent: true, opacity: 0.3, toneMapped: false, depthWrite: false, side: THREE.DoubleSide });
      const baseRing = new THREE.Mesh(new THREE.RingGeometry(0.0147, 0.0151, 72), baseMat);
      baseRing.position.set(P2.x, P2.y, 0.0015);
      baseRing.renderOrder = 5;
      baseRing.castShadow = false;
      baseRing.receiveShadow = false;
      p2Group.add(baseRing);
    }

    /* sliding carriage (moves with frame.stage.qpos_mm) */
    rbox(0.024, 0.031, 0.0085, 0.0024, M.anodisedDark, { x: 0, y: 0, z: 0.0118, parent: p2Stage });
    rbox(0.019, 0.025, 0.0016, 0.0007, M.amberAnodised, { x: 0, y: 0, z: 0.0162, parent: p2Stage, cast: false });
    rbox(0.006, 0.024, 0.004, 0.001, M.steelDark, { x: -0.011, y: 0, z: 0.0105, parent: p2Stage });
    cylZ(0.0042, 0.005, M.steelDark, 0, 0, 0.0175, { seg: 20, parent: p2Stage });
    // seat disc: Ø20 mm, top z = 20.0 mm (thin steel plate over a dark support collar)
    cylZ(P2.seatR * 0.86, 0.0018, M.steelDark, 0, 0, P2.seatZ - 0.0023, { seg: 56, parent: p2Stage });
    cylZ(P2.seatR, 0.0014, M.steel, 0, 0, P2.seatZ - 0.0007, { seg: 72, parent: p2Stage });
    torusZ(P2.seatR - 0.00065, 0.00052, M.amberAnodised, 0, 0, P2.seatZ + 0.00005, { parent: p2Stage });
    torusZ(P2.seatR * 0.62, 0.00026, M.steelDark, 0, 0, P2.seatZ + 0.0002, { parent: p2Stage });
    for (const a of [0.35, 1.92, 3.49, 5.06]) bolt(Math.cos(a) * 0.0082, Math.sin(a) * 0.0082, P2.seatZ - 0.0001, 0.0011, p2Stage, M.steelDark, 0.0009);
    // tapered shaft: Ø5.0 mm base at seat (z=20) → chamfered lead-in → rounded top at z=28.5 mm
    {
      const prof = [
        [0.0025, 0.0], [0.0025, 0.0036], [0.00248, 0.0045], [0.00234, 0.0055],
        [0.00212, 0.0065], [0.00182, 0.00735], [0.00145, 0.00795], [0.0010, 0.00832],
        [0.00048, 0.00847], [0.0, 0.0085],
      ].map(([r, z]) => new THREE.Vector2(r, z));
      const shaftGeo = new THREE.LatheGeometry(prof, 56);
      const shaft = new THREE.Mesh(shaftGeo, M.steel);
      shaft.position.set(0, 0, P2.seatZ);
      shaft.castShadow = true;
      shaft.receiveShadow = true;
      shaft.name = 'p2-shaft-A';
      p2Stage.add(shaft);
      torusZ(0.00256, 0.00034, M.bronze, 0, 0, P2.seatZ + 0.00075, { parent: p2Stage });
      torusZ(0.00251, 0.0002, M.steelDark, 0, 0, P2.seatZ + 0.0031, { parent: p2Stage });
    }
    // cyan station ring that travels with the shaft (reads as the stage's live target marker)
    {
      const arcMat = new THREE.MeshBasicMaterial({ color: 0x6adce6, transparent: true, opacity: 0.78, toneMapped: false, depthWrite: false, side: THREE.DoubleSide });
      for (let k = 0; k < 16; k++) {
        const a0 = (k / 16) * Math.PI * 2;
        const arc = new THREE.Mesh(new THREE.RingGeometry(0.0127, 0.0141, 8, 1, a0, 0.235), arcMat);
        arc.position.set(0, 0, 0.0018);
        arc.renderOrder = 6;
        arc.castShadow = false;
        arc.receiveShadow = false;
        p2Stage.add(arc);
      }
    }
  }

  /* ── Overhead hand gantry: back-right column, cantilever boom, wrist clamp ── */
  const GX = 0.112;
  const GY = 0.178;
  rbox(0.036, 0.036, 0.006, 0.003, M.anodisedDark, { x: GX, y: GY, z: 0.003 }); // column flange
  for (const [dx, dy] of [[-0.012, -0.012], [0.012, -0.012], [-0.012, 0.012], [0.012, 0.012]]) bolt(GX + dx, GY + dy, 0.006, 0.0022);
  cylZ(0.0092, 0.014, M.anodised, GX, GY, 0.013, { seg: 28 });
  cylZ(0.0056, 0.19, M.anodised, GX, GY, 0.101, { seg: 24 }); // column
  cylZ(0.0068, 0.011, M.amberAnodised, GX, GY, 0.092, { seg: 24 });
  cylZ(0.0062, 0.007, M.steelDark, GX, GY, 0.198, { seg: 24 });
  ball(0.0098, M.steelDark, GX, GY, 0.205, { seg: 24 });
  // small cable guide on column
  cylZ(0.0024, 0.03, M.steelBlack, GX + 0.0078, GY, 0.15, { seg: 12 });

  const elbow = [0.086, -0.045, 0.2];
  const wristTop = [0.062, -0.118, 0.198];
  rod([GX, GY - 0.004, 0.205], elbow, 0.0048, M.anodised, { seg: 18 });
  ball(0.0082, M.steelDark, elbow[0], elbow[1], elbow[2], { seg: 22 });
  const elbowRing = torusZ(0.0083, 0.0009, M.amberAnodised, 0, 0, 0);
  elbowRing.position.set(...elbow);
  elbowRing.rotation.set(0, Math.PI / 2, 0);
  rod(elbow, wristTop, 0.0042, M.anodised, { seg: 18 });
  ball(0.0068, M.steelDark, wristTop[0], wristTop[1], wristTop[2], { seg: 18 });
  // drop rod + collar
  rod([wristTop[0], wristTop[1], wristTop[2]], [0.062, -0.118, 0.168], 0.0036, M.steelDark, { seg: 16 });
  cylZ(0.0062, 0.007, M.amberAnodised, 0.062, -0.118, 0.187, { seg: 24 });
  cylZ(0.0056, 0.005, M.steelDark, 0.062, -0.118, 0.176, { seg: 20 });
  // wrist clamp: top plate, saddle, two side jaws
  rbox(0.064, 0.052, 0.011, 0.003, M.anodised, { x: 0.044, y: -0.118, z: 0.160 });
  rbox(0.036, 0.036, 0.009, 0.0025, M.amberAnodised, { x: 0.05, y: -0.118, z: 0.151 });
  rbox(0.006, 0.054, 0.036, 0.002, M.anodised, { x: 0.0105, y: -0.118, z: 0.14 });
  rbox(0.006, 0.054, 0.036, 0.002, M.anodised, { x: 0.0775, y: -0.118, z: 0.14 });
  bolt(0.03, -0.137, 0.1655, 0.0022);
  bolt(0.062, -0.137, 0.1655, 0.0022);
  bolt(0.03, -0.099, 0.1655, 0.0022);
  bolt(0.062, -0.099, 0.1655, 0.0022);

  /* Station glow rings (animated opacity in update) */
  const glowRings = [];
  const mkRing = (x, y, rIn, rOut, mat, base, phase) => {
    const geo = new THREE.RingGeometry(rIn, rOut, 96);
    const m = new THREE.Mesh(geo, mat.clone());
    m.position.set(x, y, 0.0014);
    m.renderOrder = 4;
    m.castShadow = false;
    m.receiveShadow = false;
    world.add(m);
    glowRings.push({ mesh: m, base, phase });
    return m;
  };
  const glowA = mkRing(-0.18, 0.085, 0.0265, 0.0282, M.glowAmber, 0.55, 0);
  const glowB = mkRing(-0.132, 0.085, 0.0265, 0.0282, M.glowCyan, 0.45, 0.9);
  const glowC = mkRing(NX, NY, 0.0215, 0.0232, M.glowCyan, 0.6, 1.8);
  const glowC2 = mkRing(NX, NY, 0.0115, 0.0122, M.glowCyan, 0.35, 2.4);

  /* ───────────────────────────── asset loading ───────────────────────────── */

  const gltfLoader = new GLTFLoader();

  // 1) hand manifest (pose table)
  let handParts = HAND_PARTS_FALLBACK.slice();
  let handMount = { pos_m: LAYOUT.hand.mountPos, quat_wxyz: LAYOUT.hand.mountQuatWxyz };
  try {
    const r = await withTimeout(fetch(`${ASSET}/hand/hand_visual_manifest.json`, { cache: 'force-cache' }), 3500, 'hand manifest');
    if (r.ok) {
      const j = await r.json();
      if (Array.isArray(j.parts)) {
        const valid = j.parts.filter((p) => p && p.body && Array.isArray(p.axis) && p.qpos_adr !== null && p.qpos_adr !== undefined && p.qpos_adr >= 0);
        if (valid.length >= 18) handParts = valid;
      }
      if (j.mount && Array.isArray(j.mount.pos_m) && Array.isArray(j.mount.quat_wxyz)) handMount = { pos_m: j.mount.pos_m, quat_wxyz: j.mount.quat_wxyz };
    }
  } catch (err) {
    diagnostics.errors.push(`manifest: ${err.message}`);
  }

  progress(18, 'Loading CRAFT hand rig');

  // 2) hand + gears + HDRI in parallel
  const loadHand = async () => {
    try {
      const gltf = await withTimeout(gltfLoader.loadAsync(`${ASSET}/hand/web/hand_rig.glb`), 14000, 'hand rig');
      diagnostics.hand = true;
      diagnostics.handDynamic = true;
      return { root: gltf.scene, dynamic: true };
    } catch (err) {
      diagnostics.errors.push(`hand_rig: ${err.message}`);
      try {
        const gltf = await withTimeout(gltfLoader.loadAsync(`${ASSET}/hand/web/hand_rest_mounted.glb`), 14000, 'hand static');
        diagnostics.hand = true;
        diagnostics.handDynamic = false;
        return { root: gltf.scene, dynamic: false };
      } catch (err2) {
        diagnostics.errors.push(`hand_rest: ${err2.message}`);
        return null;
      }
    }
  };

  const loadGear = async (file, teeth, color) => {
    try {
      const gltf = await withTimeout(gltfLoader.loadAsync(`${ASSET}/gears/${file}`), 14000, file);
      diagnostics.gearGLBs += 1;
      return gltf.scene;
    } catch (err) {
      diagnostics.errors.push(`${file}: ${err.message}`);
      return makeFallbackGear(teeth, color);
    }
  };

  const loadEnv = async () => {
    try {
      const rgbe = new RGBELoader();
      const tex = await withTimeout(rgbe.loadAsync(`${ASSET}/polyhaven/hdris/aerodynamics_workshop_1k.hdr`), 14000, 'hdri');
      tex.mapping = THREE.EquirectangularReflectionMapping;
      const pmrem = new THREE.PMREMGenerator(renderer);
      pmrem.compileEquirectangularShader();
      const rt = pmrem.fromEquirectangular(tex);
      scene.environment = rt.texture;
      scene.environmentIntensity = 0.44;
      tex.dispose();
      pmrem.dispose();
      diagnostics.env = true;
      return true;
    } catch (err) {
      diagnostics.errors.push(`hdri: ${err.message}`);
      return false;
    }
  };

  // 3) decor (Poly Haven GLTF) — loaded after hand/gears, non-fatal
  const DECOR = [
    { key: 'chest', file: 'metal_tool_chest/metal_tool_chest_1k.gltf', orient: 'yup', scale: 0.48, x: -0.08, y: 0.095, zTop: -0.018, yaw: 0, prepare: closeChestLid, shadow: true },
    { key: 'vice', file: 'bench_vice_01/bench_vice_01_1k.gltf', orient: 'yup', scale: 0.58, x: -0.343, y: 0.17, zBase: FLOOR_Z, yaw: 0.22, shadow: true },
    { key: 'crate', file: 'plastic_crate_03/plastic_crate_03_1k.gltf', orient: 'yup', scale: 0.44, x: 0.2, y: 0.285, zBase: FLOOR_Z, yaw: -0.34, shadow: true },
    { key: 'wrench', file: 'adjustable_wrench/adjustable_wrench_1k.gltf', orient: 'raw', scale: 0.72, x: -0.33, y: 0.355, zBase: FLOOR_Z, yaw: 0.36, shadow: true },
    { key: 'screwdriver', file: 'flathead_screwdriver/flathead_screwdriver_1k.gltf', orient: 'raw', scale: 0.72, x: -0.262, y: 0.358, zBase: FLOOR_Z, yaw: -0.2, shadow: true },
  ];

  const loadDecor = async (def) => {
    try {
      const gltf = await withTimeout(gltfLoader.loadAsync(`${ASSET}/polyhaven/models/${def.file}`), 14000, def.key);
      const root = gltf.scene;
      if (def.prepare) def.prepare(root);
      root.traverse((o) => {
        if (o.isMesh) {
          o.castShadow = !!def.shadow;
          o.receiveShadow = true;
          o.frustumCulled = true;
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) {
            if (!m) continue;
            m.envMapIntensity = 0.58;
            for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) {
              if (m[k]) m[k].anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
            }
          }
        }
      });
      placeDecor(root, def);
      diagnostics.decor.push(def.key);
    } catch (err) {
      diagnostics.errors.push(`decor ${def.key}: ${err.message}`);
      diagnostics.decorFailed.push(def.key);
    }
  };

  const handPromise = loadHand();
  const gear17Promise = loadGear('gear_z17.glb', 17, 0xb9c0c9);
  const gear31Promise = loadGear('gear_z31.glb', 31, 0xc08b4c);
  const envPromise = loadEnv();

  const [handRes, gear17Src, gear31Src] = await Promise.all([handPromise, gear17Promise, gear31Promise]);
  progress(48, 'Assembling gear meshing test rig');

  /* ── hand node map + apply ── */
  let handRoot = null;
  let handNodes = null;
  let handDynamic = false;
  if (handRes) {
    handRoot = handRes.root;
    handDynamic = handRes.dynamic;
    handRoot.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (m) m.envMapIntensity = 0.55;
        }
      }
    });
    world.add(handRoot);
    if (handDynamic) {
      const base = handRoot.getObjectByName('base');
      if (base) {
        base.position.set(...handMount.pos_m);
        const q = handMount.quat_wxyz;
        base.quaternion.set(q[1], q[2], q[3], q[0]);
      }
      handNodes = handParts
        .filter((p) => p.axis && p.qpos_adr !== null && p.qpos_adr !== undefined)
        .map((p) => ({ node: handRoot.getObjectByName(p.body), axis: new THREE.Vector3(p.axis[0], p.axis[1], p.axis[2]).normalize(), adr: p.qpos_adr }))
        .filter((p) => p.node);
    }
  } else {
    diagnostics.errors.push('hand unavailable');
  }

  /* ── gear instances ── */
  const rigDrive = gear17Src.clone(true);
  const handlingGear = gear17Src.clone(true);
  const rigDriven = gear31Src.clone(true);
  const gears = { rig_drive: rigDrive, rig_driven: rigDriven, handling: handlingGear };
  for (const [name, g] of Object.entries(gears)) {
    g.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (m) {
            if (name === 'rig_driven') {
              m.envMapIntensity = 0.9;
              m.color.setRGB(0.48, 0.31, 0.16);
              m.roughness = 0.38;
              m.metalness = 0.92;
            } else {
              m.envMapIntensity = 0.78;
              m.color.setRGB(0.52, 0.57, 0.64);
              m.roughness = 0.34;
              m.metalness = 0.92;
            }
          }
        }
      }
    });
    g.position.set(...GEAR_HOME[name].p);
    world.add(g);
  }
  progress(64, 'Loading Poly Haven workshop');

  // wait for environment + decor (env is essential-ish; decor is optional)
  const envOk = await envPromise;
  progress(74, 'Composing Poly Haven decor');
  const decorPromise = Promise.all(DECOR.map(loadDecor));
  await Promise.race([decorPromise, new Promise((r) => setTimeout(r, 9000))]);

  progress(94, 'Composing scientific camera');

  /* ───────────────────────────── camera / orbit ───────────────────────────── */

  const cam = {
    presets: (FALLBACK_PRESETS.meshing || []).map((p) => ({ ...p, position: p.position.slice(), target: p.target.slice() })),
    mode: 'meshing',
    activeId: 'overview',
    target: new THREE.Vector3(),
    fov: 32,
    tween: null,
    dragging: false,
    lastX: 0,
    lastY: 0,
    moved: 0,
  };
  /**
   * Visually tuned camera overrides for the dexterity run.
   *
   * The recorded presets for the hand run (overview / grasp close-up / front
   * detail) were authored against the collision scene and put the camera
   * inside the CRAFT wrist, hiding the arbor-guided grasp. Preset ids, labels
   * and the recorded targets are kept; only the camera station is moved to a
   * right-hand three-quarter view that actually shows the fingers, the 17T
   * gear and the locating arbor. Meshing presets are used as recorded (with a
   * viewport fit on the wide overview shot only).
   */
  const CAMERA_OVERRIDES = {
    meshing: {
      mesh: { position: [-0.13, -0.115, 0.155], target: [-0.156, 0.085, 0.033], fov: 28 },
      rig: { position: [-0.085, -0.035, 0.19], target: [-0.156, 0.085, 0.032], fov: 30 },
      hand: { position: [0.2, -0.24, 0.28], target: [0.012, 0.085, 0.045], fov: 28 },
    },
    dexterity: {
      overview: { position: [0.30, -0.34, 0.40], target: [-0.02, 0.09, 0.05], fov: 32 },
      hand: { position: [0.2, -0.05, 0.23], target: [0.012, 0.084, 0.036], fov: 27 },
      mesh: { position: [0.16, -0.12, 0.21], target: [0.012, 0.084, 0.036], fov: 27 },
    },
  };
  const clampTarget = new THREE.Vector3();
  /**
   * Presets come from the recorded trajectory. For the wide `overview` shot we
   * keep the preset's direction, target and fov, but guarantee the whole
   * workcell (rig + hand + pedestal + Poly Haven decor) fits the viewport by
   * pushing the camera back along the same ray when the preset is tighter than
   * the composition needs. Close-ups are always used exactly as recorded.
   */
  function resolvePreset(preset) {
    const override = CAMERA_OVERRIDES[cam.mode]?.[preset.id];
    const src = override ? { ...preset, ...override } : preset;
    const pos = toThreeVec(src.position);
    const tgt = toThreeVec(src.target);
    if (preset.id === 'overview' || preset.id === 'hero') {
      const baseDist = pos.distanceTo(tgt);
      const aspect = window.innerWidth / Math.max(1, window.innerHeight);
      const half = Math.tan((src.fov * Math.PI) / 360);
      const fitDist = 0.405 / Math.max(0.2, half * aspect);
      const d = Math.max(baseDist, fitDist);
      if (d > baseDist + 0.001) {
        const offset = pos.clone().sub(tgt).normalize().multiplyScalar(d);
        pos.copy(tgt).add(offset);
      }
    }
    return { pos, tgt, fov: src.fov };
  }
  function applyPresetNow(preset) {
    const rp = resolvePreset(preset);
    cam.target.copy(rp.tgt);
    camera.position.copy(rp.pos);
    camera.fov = rp.fov;
    camera.up.set(0, 1, 0);
    camera.lookAt(cam.target);
    camera.updateProjectionMatrix();
    cam.fov = rp.fov;
    cam.tween = null;
  }
  function setCamera(id, { immediate = false, notify = true } = {}) {
    const p = cam.presets.find((x) => x.id === id) || cam.presets[0];
    if (!p) return;
    cam.activeId = p.id;
    if (immediate) {
      applyPresetNow(p);
    } else {
      const rp = resolvePreset(p);
      cam.tween = {
        start: performance.now(),
        dur: 1000,
        p0: camera.position.clone(),
        t0: cam.target.clone(),
        f0: camera.fov,
        p1: rp.pos,
        t1: rp.tgt,
        f1: rp.fov,
      };
    }
    if (notify) {
      try {
        onCameraChange(p.id);
      } catch {
        /* ignore */
      }
    }
  }
  function cycleCamera() {
    const list = cam.presets;
    if (!list.length) return;
    const i = list.findIndex((x) => x.id === cam.activeId);
    const next = list[(i + 1 + list.length) % list.length];
    setCamera(next.id);
  }
  /** Arbitrary camera pose (Z-up contract coords) — used by the QA probe hook. */
  function setCameraPose(pose, { immediate = true } = {}) {
    if (!pose || !Array.isArray(pose.position) || !Array.isArray(pose.target)) return false;
    const rp = { pos: toThreeVec(pose.position), tgt: toThreeVec(pose.target), fov: Number.isFinite(Number(pose.fov)) ? Number(pose.fov) : 30 };
    if (immediate) {
      cam.target.copy(rp.tgt);
      camera.position.copy(rp.pos);
      camera.fov = rp.fov;
      camera.up.set(0, 1, 0);
      camera.lookAt(cam.target);
      camera.updateProjectionMatrix();
      cam.tween = null;
    } else {
      cam.tween = { start: performance.now(), dur: 700, p0: camera.position.clone(), t0: cam.target.clone(), f0: camera.fov, p1: rp.pos, t1: rp.tgt, f1: rp.fov };
    }
    return true;
  }
  function snapNow() {
    cam.tween = null;
  }
  function orbitFromCamera() {
    const off = camera.position.clone().sub(cam.target);
    const sph = new THREE.Spherical().setFromVector3(off);
    return sph;
  }
  function applyOrbit(sph) {
    sph.phi = clamp(sph.phi, 0.22, 1.5);
    sph.radius = clamp(sph.radius, 0.07, 1.6);
    camera.position.copy(cam.target).add(new THREE.Vector3().setFromSpherical(sph));
    camera.lookAt(cam.target);
  }
  function updateCamera(now) {
    if (cam.tween) {
      const tw = cam.tween;
      const k = clamp((now - tw.start) / tw.dur, 0, 1);
      const e = easeInOutCubic(k);
      camera.position.lerpVectors(tw.p0, tw.p1, e);
      cam.target.lerpVectors(tw.t0, tw.t1, e);
      camera.fov = tw.f0 + (tw.f1 - tw.f0) * e;
      camera.lookAt(cam.target);
      camera.updateProjectionMatrix();
      if (k >= 1) cam.tween = null;
    }
  }

  const onPointerDown = (ev) => {
    if (ev.button !== 0) return;
    cam.dragging = true;
    cam.lastX = ev.clientX;
    cam.lastY = ev.clientY;
    cam.moved = 0;
    snapNow();
    try {
      canvas.setPointerCapture(ev.pointerId);
    } catch {
      /* ignore */
    }
    canvas.classList.add('dragging');
  };
  const onPointerMove = (ev) => {
    if (!cam.dragging) return;
    const dx = ev.clientX - cam.lastX;
    const dy = ev.clientY - cam.lastY;
    cam.lastX = ev.clientX;
    cam.lastY = ev.clientY;
    cam.moved += Math.abs(dx) + Math.abs(dy);
    const sph = orbitFromCamera();
    sph.theta -= dx * 0.0052;
    sph.phi -= dy * 0.0045;
    applyOrbit(sph);
  };
  const onPointerUp = (ev) => {
    if (!cam.dragging) return;
    cam.dragging = false;
    canvas.classList.remove('dragging');
    try {
      canvas.releasePointerCapture(ev.pointerId);
    } catch {
      /* ignore */
    }
  };
  const onWheel = (ev) => {
    ev.preventDefault();
    snapNow();
    const sph = orbitFromCamera();
    sph.radius *= Math.exp(clamp(ev.deltaY, -120, 120) * 0.0011);
    applyOrbit(sph);
  };
  const onDblClick = () => {
    setCamera(cam.activeId || 'overview', { immediate: false, notify: false });
  };
  canvas.addEventListener('pointerdown', onPointerDown);
  canvas.addEventListener('pointermove', onPointerMove);
  canvas.addEventListener('pointerup', onPointerUp);
  canvas.addEventListener('pointercancel', onPointerUp);
  canvas.addEventListener('wheel', onWheel, { passive: false });
  canvas.addEventListener('dblclick', onDblClick);

  /* ───────────────────────────── station labels ───────────────────────────── */

  let labelDefs = [];
  let labelEls = [];
  let pinCue = null;
  let p2Cue = null;
  let activeMode = 'meshing';
  let p15Target = { x: P15_TARGET.x, y: P15_TARGET.y, r: P15_TARGET.r };
  const labelState = { W: window.innerWidth, H: window.innerHeight, bounds: null };

  function buildLabels(mode) {
    labelLayer.innerHTML = '';
    pinCue = null;
    p2Cue = null;
    const defs = STATION_LABELS[mode] || [];
    labelDefs = defs;
    labelEls = defs.map((d) => {
      const el = document.createElement('div');
      el.className = `slabel tone-${d.tone}`;
      el.dataset.id = d.id;
      el.innerHTML = `<span class="slabel-dot"></span><span class="slabel-stem"></span><span class="slabel-text"><b>${escapeHtml(d.title)}</b><i>${escapeHtml(d.sub)}</i></span>`;
      labelLayer.appendChild(el);
      return { def: d, el };
    });
    if (mode === 'p15') {
      pinCue = document.createElement('div');
      pinCue.className = 'pin-cue';
      pinCue.setAttribute('aria-hidden', 'true');
      labelLayer.appendChild(pinCue);
    }
    if (mode === 'p2') {
      p2Cue = document.createElement('div');
      p2Cue.className = 'pin-cue p2-cue';
      p2Cue.setAttribute('aria-hidden', 'true');
      labelLayer.appendChild(p2Cue);
    }
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function anchorFor(anchor, sample) {
    const g = (sample && sample.gears) || GEAR_HOME;
    const gp = (name, dz) => {
      const p = g[name]?.p || GEAR_HOME[name].p;
      return [p[0], p[1], p[2] + dz];
    };
    switch (anchor) {
      case 'rig_center':
        return [-0.156, 0.085, 0.087];
      case 'rig_drive':
        return gp('rig_drive', 0.036);
      case 'rig_driven':
        return gp('rig_driven', 0.036);
      case 'handling':
        return gp('handling', 0.034);
      case 'nest_pin':
        return [NX, NY, 0.066];
      case 'target':
        return [p15Target.x, p15Target.y, 0.019];
      case 'shaft': {
        const sx = P2_SHAFT.parkX - clamp(sample?.p2Stage?.qpos_mm ?? 0, 0, 30.04) / 1000;
        return [sx, P2_SHAFT.y, P2_SHAFT.topZ + 0.0105];
      }
      case 'hand':
        return [0.0, 0.055, 0.168];
      case 'servo':
        return [-0.213, 0.085, 0.062];
      default:
        return [0, 0.09, 0.06];
    }
  }

  function computeLabelBounds() {
    const W = labelState.W;
    const H = labelState.H;
    const rail = document.getElementById('rail');
    const tel = document.getElementById('telemetry');
    const dock = document.getElementById('dock');
    const railR = rail && rail.offsetParent !== null ? rail.getBoundingClientRect() : null;
    const telR = tel && tel.offsetParent !== null ? tel.getBoundingClientRect() : null;
    const dockR = dock ? dock.getBoundingClientRect() : null;
    let minX = railR && railR.width > 0 ? railR.right + 6 : 8;
    let maxX = W - 10;
    let top = 76;
    let bottom = (dockR ? dockR.top : H) - 8;
    return { minX, maxX, top, bottom, telR, railR };
  }
  const proj = new THREE.Vector3();
  function updateLabels(sample) {
    if (!labelEls.length && !pinCue && !p2Cue) return;
    const b = labelState.bounds || computeLabelBounds();
    const telR = b.telR;
    for (const { def, el } of labelEls) {
      let show = (def.presets || []).includes(cam.activeId);
      if (show) {
        const w = anchorFor(def.anchor, sample);
        proj.set(w[0], w[2], -w[1]).project(camera);
        const px = (proj.x * 0.5 + 0.5) * labelState.W;
        const py = (-proj.y * 0.5 + 0.5) * labelState.H;
        if (proj.z > 1 || proj.z < -1 || px < b.minX + 6 || px > b.maxX - 4 || py < b.top || py > b.bottom) show = false;
        if (show && telR && telR.width > 0 && px > telR.left - 16 && px < telR.right && py > telR.top - 10 && py < telR.bottom + 10) show = false;
        if (show) {
          el.style.transform = `translate3d(${px.toFixed(1)}px, ${py.toFixed(1)}px, 0)`;
        }
      }
      el.classList.toggle('visible', show);
    }
    updatePinCue(sample, b);
    updateP2Cue(sample, b);
    // In the wide P2 overview the shaft label and the live insertion cue would
    // stack on the same anchor; the cue takes over while it is visible.
    if (activeMode === 'p2' && p2Cue && p2Cue.classList.contains('visible') && cam.activeId === 'overview') {
      const sl = labelEls.find((l) => l.def.id === 'shaft');
      if (sl) sl.el.classList.remove('visible');
    }
  }

  /** Live P1.5 cue: retract motion, pin-clear confirmation, free-hold readout. */
  function updatePinCue(sample, b) {
    if (!pinCue || activeMode !== 'p15' || !sample) return;
    const camId = cam.activeId;
    const pin = sample.pin;
    const state = sample.state || '';
    let text = '';
    let tone = 'amber';
    let anchor = null;
    if (state === 'RETRACT_LOCATING_PIN' && pin && pin.extension_mm > 0.05) {
      text = `PIN RETRACTING · ${(pin.travel_mm || 0).toFixed(2)} mm`;
      anchor = [NX + 0.004, NY, pin.top_z_mm / 1000 + 0.017];
    } else if (state === 'VERIFY_PIN_RELEASE' && pin) {
      text = `PIN CLEAR · ${Math.round(pin.contacts || 0)} contacts · travel ${(pin.travel_mm || 0).toFixed(2)} mm`;
      tone = 'mint';
      anchor = [NX + 0.004, NY, 0.047];
    } else if ((state === 'VERIFY_TRANSPORT' || state === 'P1.5_SUCCESS') && camId === 'transport') {
      const p = sample.gears?.handling?.p || [p15Target.x, p15Target.y, 0.0375];
      text = `FREE HOLD · target err ${(sample.target_distance_mm || 0).toFixed(2)} mm`;
      tone = 'mint';
      anchor = [p[0], p[1], p[2] + 0.03];
    }
    if (!text) {
      pinCue.classList.remove('visible');
      return;
    }
    proj.set(anchor[0], anchor[2], -anchor[1]).project(camera);
    const px = (proj.x * 0.5 + 0.5) * labelState.W;
    const py = (-proj.y * 0.5 + 0.5) * labelState.H;
    if (proj.z > 1 || proj.z < -1 || px < b.minX + 16 || px > b.maxX - 180 || py < b.top + 16 || py > b.bottom - 10) {
      pinCue.classList.remove('visible');
      return;
    }
    pinCue.innerHTML = `<span class="pin-cue-ico">${tone === 'mint' ? '✓' : '↓'}</span><span class="pin-cue-text">${text}</span>`;
    pinCue.dataset.tone = tone;
    pinCue.style.transform = `translate3d(${(px + 14).toFixed(1)}px, ${(py - 12).toFixed(1)}px, 0)`;
    pinCue.classList.add('visible');
  }

  /** Live P2 cue: alignment → stage deployment → INSERT during lowering → seated / retained. */
  function updateP2Cue(sample, b) {
    if (!p2Cue || activeMode !== 'p2' || !sample) return;
    const st = sample.state || '';
    const stageQ = sample.p2Stage?.qpos_mm ?? 0;
    const deployed = !!sample.p2Stage?.deployed;
    const sx = P2_SHAFT.parkX - clamp(stageQ, 0, 30.04) / 1000;
    const gp = sample.gears?.handling?.p || [P2_SHAFT.x, P2_SHAFT.y, 0.04];
    const insStates = ['FIRST_GEAR_INSERTION', 'FIRST_GEAR_SEATING', 'FIRST_GEAR_RELEASE', 'P2_SUCCESS'];
    const depth = insStates.includes(st) ? sample.insertion_depth_mm ?? 0 : 0;
    const seatN = Math.round(sample.on_seat_contacts ?? 0);
    const handN = Math.round(sample.hand_ncon ?? 0);
    let text = '';
    let tone = 'amber';
    let anchor = null;
    if (st === 'FIRST_SHAFT_ALIGNMENT') {
      anchor = [sx, P2_SHAFT.y, P2_SHAFT.topZ + 0.012];
      if (stageQ > 0.05 && !deployed) {
        text = `STAGE DEPLOYING · ${stageQ.toFixed(1)} mm`;
        tone = 'amber';
      } else if (deployed) {
        text = 'STAGE DEPLOYED · 30 mm · 0 gear contacts';
        tone = 'mint';
      } else {
        text = `ALIGNED · offA ${(sample.offA_mm ?? 0).toFixed(2)} mm · tilt ${(sample.axis_tilt_deg ?? 0).toFixed(1)}°`;
        tone = 'cyan';
      }
    } else if (st === 'FIRST_GEAR_INSERTION') {
      anchor = [gp[0], gp[1], gp[2] + 0.034];
      if (depth >= 8.42) {
        text = 'SEATED · HAND RELEASING';
        tone = 'mint';
      } else {
        text = `INSERT · depth ${depth.toFixed(2)} mm`;
        tone = 'amber';
      }
    } else if (st === 'FIRST_GEAR_SEATING') {
      anchor = [gp[0], gp[1], gp[2] + 0.034];
      if (sample.hand_clear) {
        text = `✓ SEATED · HAND CLEAR · ${seatN} seat contacts`;
        tone = 'mint';
      } else {
        text = `SEATED · hand ${handN} contacts · seat ${seatN}`;
        tone = 'cyan';
      }
    } else if (st === 'FIRST_GEAR_RELEASE' || st === 'P2_SUCCESS') {
      anchor = [gp[0], gp[1], gp[2] + 0.034];
      text = `RETAINED · 0 hand contacts · ${seatN} seat contacts`;
      tone = 'mint';
    }
    if (!text) {
      p2Cue.classList.remove('visible');
      return;
    }
    proj.set(anchor[0], anchor[2], -anchor[1]).project(camera);
    const px = (proj.x * 0.5 + 0.5) * labelState.W;
    const py = (-proj.y * 0.5 + 0.5) * labelState.H;
    const telLeft = b.telR && b.telR.width > 0 ? b.telR.left : b.maxX;
    if (proj.z > 1 || proj.z < -1 || px < b.minX + 16 || px > telLeft - 268 || py < b.top + 16 || py > b.bottom - 10 || (b.telR && px + 250 > b.telR.left && py > b.telR.top - 10 && py < b.telR.bottom + 10)) {
      p2Cue.classList.remove('visible');
      return;
    }
    const ico = tone === 'mint' ? '✓' : text.startsWith('STAGE') ? '→' : text.startsWith('INSERT') ? '↓' : '◎';
    p2Cue.innerHTML = `<span class="pin-cue-ico">${ico}</span><span class="pin-cue-text">${escapeHtml(text)}</span>`;
    p2Cue.dataset.tone = tone;
    p2Cue.style.transform = `translate3d(${(px + 14).toFixed(1)}px, ${(py - 12).toFixed(1)}px, 0)`;
    p2Cue.classList.add('visible');
  }

  /* ───────────────────────────── resize ───────────────────────────── */

  function resize() {
    const W = window.innerWidth;
    const H = window.innerHeight;
    labelState.W = W;
    labelState.H = H;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(W, H, false);
    camera.aspect = W / Math.max(1, H);
    camera.updateProjectionMatrix();
    labelState.bounds = computeLabelBounds();
    if (cam.activeId === 'overview' || cam.activeId === 'hero') {
      const p = cam.presets.find((x) => x.id === cam.activeId);
      if (p) applyPresetNow(p);
    }
  }
  window.addEventListener('resize', resize);
  labelState.bounds = computeLabelBounds();

  /* ───────────────────────────── per-frame update ───────────────────────────── */

  const tmpQ = new THREE.Quaternion();
  const tmpV = new THREE.Vector3();

  function applyHand(qpos) {
    if (!handDynamic || !handNodes) return;
    for (let i = 0; i < handNodes.length; i++) {
      const h = handNodes[i];
      const q = qpos[h.adr] ?? 0;
      h.node.quaternion.setFromAxisAngle(h.axis, q);
    }
  }
  function applyGears(gearData) {
    for (const name of ['rig_drive', 'rig_driven', 'handling']) {
      const inst = gears[name];
      const src = gearData && gearData[name];
      const p = src?.p || GEAR_HOME[name].p;
      const q = src?.q || GEAR_HOME[name].q;
      inst.position.set(p[0], p[1], p[2]);
      inst.quaternion.set(q[1], q[2], q[3], q[0]);
    }
  }
  function applyGlow(t) {
    for (const g of glowRings) {
      const pulse = 0.5 + 0.5 * Math.sin(t * 1.15 + g.phase);
      g.mesh.material.opacity = g.base * (0.62 + 0.38 * pulse);
    }
  }

  let frameCount = 0;
  let lastSample = null;
  let lastT = 0;

  function update(sample, t = 0) {
    lastSample = sample;
    lastT = t;
    if (sample) {
      applyHand(sample.hand_qpos || []);
      applyGears(sample.gears || GEAR_HOME);
      // P1.5: the locating pin is a real moving body — follow the recorded
      // top_z_mm (extended 28 mm → retracted 16 mm). P0/P1 frames have no pin
      // record, so the pin stays extended at 28 mm (arbor / grasp held).
      const pinTop = sample.pin && Number.isFinite(sample.pin.top_z_mm) ? clamp(sample.pin.top_z_mm / 1000, 0.0055, 0.0285) : 0.028;
      pinGroup.position.z = pinTop - 0.01;
      // P2: horizontal stage slides from x=42.1 mm to x=12.1 mm with recorded stage.qpos_mm.
      const q2 = clamp(sample.p2Stage?.qpos_mm ?? 0, 0, 30.04);
      p2Stage.position.x = P2_SHAFT.parkX - q2 / 1000;
      p2Stage.position.y = P2_SHAFT.y;
    }
    updateCamera(performance.now());
    applyGlow(t);
    updateLabels(sample);
    renderer.render(scene, camera);
    frameCount++;
  }

  function setTrajectory(traj, mode) {
    cam.mode = mode;
    activeMode = mode;
    p15Group.visible = mode === 'p15';
    p2Group.visible = mode === 'p2';
    p2Stage.position.set(P2_SHAFT.parkX, P2_SHAFT.y, 0);
    const tr = traj?.p15?.target_region || traj?.acceptance?.target_region;
    if (tr && Array.isArray(tr.xy) && tr.xy.length >= 2) {
      p15Target = { x: Number(tr.xy[0]), y: Number(tr.xy[1]), r: Number(tr.xy_radius_mm || 8) / 1000 };
    } else {
      p15Target = { x: P15_TARGET.x, y: P15_TARGET.y, r: P15_TARGET.r };
    }
    cam.presets = (traj?.cameraPresets?.length ? traj.cameraPresets : FALLBACK_PRESETS[mode] || FALLBACK_PRESETS.meshing).map((p) => ({ ...p, position: p.position.slice(), target: p.target.slice() }));
    buildLabels(mode);
    labelState.bounds = computeLabelBounds();
    // default view for the mode; called again explicitly by the app
    setCamera('overview', { immediate: true, notify: false });
  }

  /* ───────────────────────────── diagnostics / debug ───────────────────────────── */

  function debugInfo() {
    return {
      ...diagnostics,
      camera: cam.activeId,
      cameraPos: camera.position.toArray().map((v) => +v.toFixed(3)),
      cameraTarget: cam.target.toArray().map((v) => +v.toFixed(3)),
      fov: +camera.fov.toFixed(1),
      frames: frameCount,
      render: { ...renderer.info.render },
      memory: { ...renderer.info.memory },
      labels: labelEls.map((l) => ({ id: l.def.id, visible: l.el.classList.contains('visible') })),
      gears: Object.fromEntries(Object.entries(gears).map(([k, v]) => [k, v.position.toArray().map((n) => +n.toFixed(4))])),
      pinTopMm: +((pinGroup.position.z + 0.01) * 1000).toFixed(3),
      pinWorldZ: +pinGroup.position.z.toFixed(5),
      p15Overlay: p15Group.visible,
      p2Overlay: p2Group.visible,
      p2StageXmm: +(p2Stage.position.x * 1000).toFixed(2),
      p2StageQmm: +((P2_SHAFT.parkX - p2Stage.position.x) * 1000).toFixed(2),
      mode: activeMode,
      decor: diagnostics.decor,
    };
  }

  function dispose() {
    window.removeEventListener('resize', resize);
    canvas.removeEventListener('pointerdown', onPointerDown);
    canvas.removeEventListener('pointermove', onPointerMove);
    canvas.removeEventListener('pointerup', onPointerUp);
    canvas.removeEventListener('pointercancel', onPointerUp);
    canvas.removeEventListener('wheel', onWheel);
    canvas.removeEventListener('dblclick', onDblClick);
    renderer.dispose();
  }

  progress(100, 'Workcell ready');

  return {
    update,
    setTrajectory,
    setCamera,
    setCameraPose,
    cycleCamera,
    resize,
    dispose,
    debugInfo,
    getActiveCamera: () => cam.activeId,
    getPresets: () => cam.presets.map((p) => ({ id: p.id, label: p.label })),
    isReady: () => diagnostics.hand || diagnostics.gearGLBs > 0,
    envOk,
  };

  /* ───────────────────────────── local builders ───────────────────────────── */

  function closeChestLid(root) {
    // The Poly Haven chest is posed open; close the lid for a clean pedestal cabinet.
    const lid = root.getObjectByName('metal_tool_chest_lid');
    if (lid) lid.rotation.x = Math.PI / 2;
    const hingeLid = root.getObjectByName('metal_tool_chest_hinge_lid');
    if (hingeLid) hingeLid.visible = false;
  }

  function placeDecor(obj, def) {
    const yawG = new THREE.Group();
    yawG.rotation.z = def.yaw || 0;
    const holder = new THREE.Group();
    if (def.orient === 'yup') {
      // Y-up glTF → Z-up workcell
      const wrap = new THREE.Group();
      wrap.rotation.x = Math.PI / 2;
      wrap.add(obj);
      holder.add(wrap);
    } else {
      // raw Z-up (tools modelled lying flat along Y)
      holder.add(obj);
    }
    yawG.add(holder);
    yawG.scale.setScalar(def.scale || 1);
    yawG.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(yawG);
    const c = box.getCenter(new THREE.Vector3());
    yawG.position.x += def.x - c.x;
    yawG.position.y += def.y - c.y;
    if (def.zTop !== undefined) yawG.position.z += def.zTop - box.max.z;
    else yawG.position.z += (def.zBase ?? FLOOR_Z) - box.min.z;
    world.add(yawG);
    yawG.updateMatrixWorld(true);
    def._box = box;
    def._final = { x: def.x, y: def.y, zMin: +box.min.z.toFixed(4), zMax: +box.max.z.toFixed(4) };
  }

  function makeFallbackGear(teeth, color) {
    const g = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ color, metalness: 0.9, roughness: 0.32 });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.01, 48), mat);
    body.rotation.x = Math.PI / 2;
    body.castShadow = true;
    g.add(body);
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.0075, 0.0075, 0.014, 32), mat);
    hub.rotation.x = Math.PI / 2;
    hub.castShadow = true;
    g.add(hub);
    const toothGeo = new THREE.BoxGeometry(0.0042, 0.0055, 0.01);
    for (let i = 0; i < teeth; i++) {
      const a = (i / teeth) * Math.PI * 2;
      const t = new THREE.Mesh(toothGeo, mat);
      t.position.set(Math.cos(a) * 0.0178, Math.sin(a) * 0.0178, 0);
      t.rotation.z = a;
      t.castShadow = true;
      g.add(t);
    }
    return g;
  }
}
