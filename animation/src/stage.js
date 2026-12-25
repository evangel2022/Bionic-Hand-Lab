/**
 * P3-ANIMATION — Three.js presentation stage.
 *
 * Reuses the real CRAFT hand rig (hand_rig.glb + hand_visual_manifest.json),
 * the real 17T/31T gear GLBs, the project workcell conventions and the local
 * Poly Haven HDRI/decor. Everything is rendered live from the deterministic
 * preset choreography; no MuJoCo solver runs here.
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import * as C from './choreography.js';

const ASSET = '/assets';
const FLOOR_Z = -0.20;
const D2R = Math.PI / 180;
const toThree = (x, y, z) => new THREE.Vector3(x, z, -y);
const toThreeV = (v) => toThree(v[0], v[1], v[2]);

function withTimeout(p, ms, label) {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(`${label} timed out after ${ms} ms`)), ms);
  });
  return Promise.race([p, timeout]).finally(() => clearTimeout(timer));
}

function canvasTexture(w, h, draw, srgb = true) {
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  draw(cv.getContext('2d'), w, h);
  const tex = new THREE.CanvasTexture(cv);
  if (srgb) tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

function closeChestLid(root) {
  const lid = root.getObjectByName('metal_tool_chest_lid');
  if (lid) lid.rotation.x = Math.PI / 2;
  const hinge = root.getObjectByName('metal_tool_chest_hinge_lid');
  if (hinge) hinge.visible = false;
}

export async function createStage({ canvas, onProgress = () => {} }) {
  const progress = (pct, label) => { try { onProgress(pct, label); } catch { /* ignore */ } };

  /* ── renderer / scene / camera ─────────────────────────────────────── */
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.98;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0x05080c, 1);

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x070b11, 0.30);

  const camera = new THREE.PerspectiveCamera(32, window.innerWidth / window.innerHeight, 0.008, 12);
  camera.up.set(0, 1, 0);

  const world = new THREE.Group();
  world.rotation.x = -Math.PI / 2; // contract +Z-up → Three Y-up
  scene.add(world);

  // v1.1.0 cinematic backdrop: deep petrol gradient with restrained cyan/amber halos.
  const bgTex = canvasTexture(1024, 512, (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, '#03060a'); g.addColorStop(0.48, '#071019'); g.addColorStop(1, '#0a1620');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    const halo = (x, y, r, c) => {
      const rg = ctx.createRadialGradient(x, y, 0, x, y, r);
      rg.addColorStop(0, c); rg.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = rg; ctx.fillRect(0, 0, w, h);
    };
    halo(w * 0.73, h * 0.30, w * 0.34, 'rgba(48,112,138,0.22)');
    halo(w * 0.18, h * 0.82, w * 0.28, 'rgba(160,92,40,0.10)');
  });
  scene.background = bgTex;

  // v1.1.0 subtle bloom / filmic finishing (query ?fx=0 disables for low-end GPUs).
  const FX_ON = new URLSearchParams(location.search).get('fx') !== '0';
  let composer = null;
  if (FX_ON) {
    const rt = new THREE.WebGLRenderTarget(window.innerWidth, window.innerHeight, { samples: 4, type: THREE.HalfFloatType });
    composer = new EffectComposer(renderer, rt);
    composer.addPass(new RenderPass(scene, camera));
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(window.innerWidth, window.innerHeight), 0.085, 0.40, 0.92));
    composer.addPass(new OutputPass());
    composer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    composer.setSize(window.innerWidth, window.innerHeight);
  }

  const diagnostics = { handDynamic: false, gearGLBs: 0, env: false, decor: [], errors: [] };

  /* ── canvas textures / materials ───────────────────────────────────── */
  const brushed = canvasTexture(512, 512, (ctx, w, h) => {
    ctx.fillStyle = '#8f8f8f'; ctx.fillRect(0, 0, w, h);
    let seed = 17; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < 1200; i++) {
      const y = rnd() * h, a = 0.025 + rnd() * 0.1;
      ctx.strokeStyle = rnd() > 0.5 ? `rgba(255,255,255,${a})` : `rgba(0,0,0,${a})`;
      ctx.lineWidth = 0.4 + rnd() * 1.5;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y + (rnd() - 0.5) * 4); ctx.stroke();
    }
    for (let i = 0; i < 28; i++) {
      const y = rnd() * h; ctx.strokeStyle = 'rgba(0,0,0,0.10)'; ctx.lineWidth = 2 + rnd() * 6;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }
  });
  brushed.wrapS = brushed.wrapT = THREE.RepeatWrapping;
  brushed.repeat.set(2.2, 1.1);

  const M = {
    plate: new THREE.MeshStandardMaterial({ color: 0x2b333d, metalness: 0.92, roughness: 0.46, roughnessMap: brushed, envMapIntensity: 1.12 }),
    plinth: new THREE.MeshStandardMaterial({ color: 0x0e1319, metalness: 0.68, roughness: 0.48, envMapIntensity: 0.6 }),
    anodised: new THREE.MeshStandardMaterial({ color: 0x1e252e, metalness: 0.9, roughness: 0.32, envMapIntensity: 0.95 }),
    anodisedDark: new THREE.MeshStandardMaterial({ color: 0x12171d, metalness: 0.84, roughness: 0.4, envMapIntensity: 0.85 }),
    graphite: new THREE.MeshStandardMaterial({ color: 0x171b21, metalness: 0.58, roughness: 0.44, envMapIntensity: 0.8 }),
    steel: new THREE.MeshStandardMaterial({ color: 0xd0d8e0, metalness: 1.0, roughness: 0.19, envMapIntensity: 1.3 }),
    steelDark: new THREE.MeshStandardMaterial({ color: 0x858f9a, metalness: 1.0, roughness: 0.3, envMapIntensity: 1.12 }),
    steelBlack: new THREE.MeshStandardMaterial({ color: 0x2a3038, metalness: 0.95, roughness: 0.34, envMapIntensity: 0.9 }),
    bronze: new THREE.MeshStandardMaterial({ color: 0xd19454, metalness: 1.0, roughness: 0.29, envMapIntensity: 1.25 }),
    amberAnodised: new THREE.MeshStandardMaterial({ color: 0xe68034, metalness: 0.72, roughness: 0.3, emissive: 0x4a1c04, emissiveIntensity: 0.35, envMapIntensity: 0.95 }),
    amberEmit: new THREE.MeshBasicMaterial({ color: 0xffb264, toneMapped: false }),
    cyanEmit: new THREE.MeshBasicMaterial({ color: 0x67e3ea, toneMapped: false }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x0b0d10, metalness: 0.0, roughness: 0.88 }),
    floor: new THREE.MeshStandardMaterial({ color: 0x080b0f, metalness: 0.25, roughness: 0.82, envMapIntensity: 0.3 }),
  };

  const make = (geo, mat, { x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, cast = true, receive = true, parent = world, name = '' } = {}) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z); m.rotation.set(rx, ry, rz);
    m.castShadow = cast; m.receiveShadow = receive;
    if (name) m.name = name;
    parent.add(m);
    return m;
  };
  const rbox = (w, h, d, r, mat, opts = {}) => make(new RoundedBoxGeometry(w, h, d, 4, Math.min(r, Math.min(w, h, d) * 0.45)), mat, opts);
  const cylZ = (r, h, mat, x, y, z, { seg = 32, cast = true, receive = true, parent = world, open = false } = {}) => {
    const m = make(new THREE.CylinderGeometry(r, r, h, seg, 1, open), mat, { x, y, z, cast, receive, parent });
    m.rotation.x = Math.PI / 2;
    return m;
  };
  // local-coordinate rod helper (workcell Z-up)
  const lrod = (a, b, r, mat, opts = {}) => {
    const va = toThreeV(a), vb = toThreeV(b);
    const d = vb.clone().sub(va), len = d.length();
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, opts.seg || 18), mat);
    m.position.copy(va).addScaledVector(d, 0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
    m.castShadow = opts.cast !== false; m.receiveShadow = true; world.add(m);
    return m;
  };
  const ball = (r, mat, x, y, z, { parent = world, cast = true, seg = 22 } = {}) => make(new THREE.SphereGeometry(r, seg, Math.max(10, Math.round(seg * 0.7))), mat, { x, y, z, parent, cast });
  const torusZ = (r, tube, mat, x, y, z, { parent = world } = {}) => {
    const m = make(new THREE.TorusGeometry(r, tube, 12, 72), mat, { x, y, z, parent, cast: false, receive: false });
    return m;
  };
  const bolt = (x, y, z, r = 0.0024, parent = world, mat = M.steelDark, h = 0.0016) => {
    const head = cylZ(r, h, mat, x, y, z + h / 2, { seg: 6, parent });
    cylZ(r * 0.46, 0.0004, M.rubber, x, y, z + h + 0.0002, { seg: 6, parent, cast: false });
    return head;
  };

  /* ── lighting ──────────────────────────────────────────────────────── */
  scene.add(new THREE.HemisphereLight(0xa7bdd6, 0x1a1410, 0.40));

  const key = new THREE.DirectionalLight(0xfff4e8, 2.65);
  key.position.copy(toThree(-0.52, -0.42, 0.82));
  key.target.position.copy(toThree(-0.01, 0.09, 0.03));
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = -0.44; key.shadow.camera.right = 0.44;
  key.shadow.camera.top = 0.44; key.shadow.camera.bottom = -0.44;
  key.shadow.camera.near = 0.1; key.shadow.camera.far = 2.8;
  key.shadow.bias = -0.00032; key.shadow.normalBias = 0.0022; key.shadow.radius = 3.5;
  scene.add(key, key.target);

  const rim = new THREE.DirectionalLight(0x8fe4ff, 2.6);
  rim.position.copy(toThree(0.58, 0.42, 0.36));
  rim.target.position.copy(toThree(0.0, 0.09, 0.055));
  scene.add(rim, rim.target);

  const fill = new THREE.DirectionalLight(0xa4b6cf, 0.62);
  fill.position.copy(toThree(0.42, -0.30, 0.22));
  fill.target.position.copy(toThree(0.0, 0.09, 0.05));
  scene.add(fill, fill.target);

  const warm = new THREE.PointLight(0xffb36a, 0.68, 0.7, 2);
  warm.position.copy(toThree(0.035, 0.09, 0.13));
  scene.add(warm);

  /* ── floor, table, mounting plate ──────────────────────────────────── */
  {
    const g = new THREE.PlaneGeometry(3.4, 3.4);
    const floor = new THREE.Mesh(g, M.floor);
    floor.rotation.x = -Math.PI / 2;
    floor.position.set(0.0, FLOOR_Z, 0.05);
    floor.receiveShadow = true;
    scene.add(floor);
  }
  // heavy machine plinth
  rbox(0.36, 0.185, 0.188, 0.004, M.plinth, { x: 0.025, y: 0.095, z: -0.106 });
  // front inset strip + small amber accent on the plinth
  rbox(0.34, 0.002, 0.05, 0.001, M.anodisedDark, { x: 0.025, y: 0.001, z: -0.10, cast: false });
  rbox(0.09, 0.0014, 0.0016, 0.0005, M.amberAnodised, { x: 0.025, y: -0.0009, z: -0.068, cast: false });
  rbox(0.26, 0.0010, 0.0012, 0.0004, M.steelDark, { x: 0.025, y: -0.0009, z: -0.134, cast: false });
  // top tooling plate
  rbox(0.372, 0.192, 0.012, 0.0035, M.plate, { x: 0.025, y: 0.10, z: -0.006 });
  // corner fasteners
  for (const [bx, by] of [[-0.148, 0.018], [0.198, 0.018], [-0.148, 0.182], [0.198, 0.182], [0.025, 0.012], [0.025, 0.188]]) bolt(bx, by, 0.0, 0.0023);
  // raised assembly sub-plate under A/B
  rbox(0.086, 0.046, 0.0032, 0.0012, M.anodisedDark, { x: 0.036, y: 0.068, z: 0.0020 });
  for (const [bx, by] of [[-0.001, 0.050], [0.073, 0.050], [-0.001, 0.086], [0.073, 0.086]]) bolt(bx, by, 0.0032, 0.0019);

  /* ── stations A and B ──────────────────────────────────────────────── */
  function station(x, y, shaftR, accentMat, seed) {
    // pedestal
    cylZ(0.0076, 0.014, M.anodised, x, y, 0.0105, { seg: 32 });
    cylZ(0.0084, 0.0018, accentMat, x, y, 0.0040, { seg: 32 });
    cylZ(0.0062, 0.0030, M.steelDark, x, y, 0.0184, { seg: 28 });
    // seat disc, top at z = 20.0 mm
    cylZ(0.0108, 0.0014, M.steelDark, x, y, 0.0194, { seg: 56 });
    cylZ(0.0102, 0.0010, M.steel, x, y, 0.0197, { seg: 56 });
    torusZ(0.0099, 0.00042, accentMat, x, y, 0.02025);
    torusZ(0.0062, 0.00022, M.steelDark, x, y, 0.02025);
    for (const a of [0.42, 1.98, 3.55, 5.12]) bolt(x + Math.cos(a) * 0.0082, y + Math.sin(a) * 0.0082, 0.0201, 0.00105, world, M.steelDark, 0.0007);
    // tapered locating shaft, top 28.5 mm
    const prof = [
      [shaftR, 0], [shaftR, 0.0038], [shaftR * 0.985, 0.0048], [shaftR * 0.92, 0.0058],
      [shaftR * 0.82, 0.0068], [shaftR * 0.68, 0.0076], [shaftR * 0.50, 0.0082], [shaftR * 0.26, 0.00845], [0.00001, 0.0085],
    ].map(([r, z]) => new THREE.Vector2(r, z));
    const shaft = new THREE.Mesh(new THREE.LatheGeometry(prof, 48), M.steel);
    shaft.position.set(x, y, 0.020);
    shaft.castShadow = true; shaft.receiveShadow = true;
    world.add(shaft);
    torusZ(shaftR * 1.04, 0.00028, accentMat, x, y, 0.0212);
    torusZ(shaftR * 0.72, 0.00018, M.steelDark, x, y, 0.0268);
    return shaft;
  }
  station(C.A[0], C.A[1], 0.0025, M.amberAnodised);
  station(C.B[0], C.B[1], 0.0030, new THREE.MeshStandardMaterial({ color: 0x58c7ce, metalness: 0.75, roughness: 0.3, emissive: 0x06363a, emissiveIntensity: 0.35 }));

  /* ── source nest N2 + retractable locating pin + indicator ─────────── */
  const nestGroup = new THREE.Group(); world.add(nestGroup);
  {
    const n = C.NEST;
    // pedestal
    cylZ(0.0086, 0.0030, M.anodised, n[0], n[1], 0.0045, { seg: 32, parent: nestGroup });
    cylZ(0.0074, 0.0230, M.anodisedDark, n[0], n[1], 0.0170, { seg: 28, parent: nestGroup });
    cylZ(0.0092, 0.0018, M.amberAnodised, n[0], n[1], 0.0290, { seg: 32, parent: nestGroup });
    // static guide bushing for the pin (below the ring plane)
    cylZ(0.0048, 0.0190, M.steelDark, n[0], n[1], 0.0305, { seg: 28, parent: nestGroup });
    cylZ(0.0054, 0.0016, M.bronze, n[0], n[1], 0.0392, { seg: 28, parent: nestGroup });
    // ring top at 43.0 mm: 24 segments, inner r 4.2, outer r 10.5
    const rc = 0.5 * (0.0042 + 0.0105), halfR = 0.5 * (0.0105 - 0.0042);
    const halfT = Math.PI * rc / 24 * 1.03;
    for (let k = 0; k < 24; k++) {
      const a = 2 * Math.PI * k / 24;
      rbox(halfR * 2, halfT * 2, 0.0016, 0.0004, M.steelDark, { x: n[0] + rc * Math.cos(a), y: n[1] + rc * Math.sin(a), z: 0.0422, parent: nestGroup });
    }
    torusZ(0.0112, 0.00042, M.amberAnodised, n[0], n[1], 0.0432, { parent: nestGroup });
    // four slim supports from pedestal to ring
    for (let k = 0; k < 4; k++) {
      const a = Math.PI / 4 + k * Math.PI / 2;
      const sx = n[0] + 0.0095 * Math.cos(a), sy = n[1] + 0.0095 * Math.sin(a);
      rbox(0.0014, 0.0014, 0.0090, 0.0004, M.steelBlack, { x: sx, y: sy, z: 0.0352, parent: nestGroup });
    }
    // pin travel rail + ticks on the open front side of the nest, clear of both gears
    rbox(0.0016, 0.0016, 0.026, 0.0004, M.steelDark, { x: n[0], y: n[1] - 0.0400, z: 0.0230, parent: nestGroup });
    for (let k = 0; k <= 6; k++) {
      rbox(0.0050, 0.0007, 0.0005, 0.0002, k === 0 || k === 6 ? M.amberAnodised : M.steelDark, { x: n[0] - 0.0040, y: n[1] - 0.0400, z: 0.0110 + k * 0.0040, parent: nestGroup, cast: false });
    }
    // a tiny amber "HOME" pointer next to the extended pin
    rbox(0.0012, 0.0012, 0.0008, 0.0002, M.amberEmit, { x: n[0], y: n[1] - 0.0400, z: 0.0340, parent: nestGroup, cast: false });
  }

  const pinGroup = new THREE.Group();
  pinGroup.position.set(C.NEST[0], C.NEST[1], 0);
  world.add(pinGroup);
  {
    // pin shaft Ø5.8 mm, top 53.0 mm at home; 12 mm of travel
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.0029, 0.0029, 0.0220, 36), M.steel);
    shaft.rotation.x = Math.PI / 2;
    shaft.position.set(0, 0, 0.0420); // 31..53 mm
    shaft.castShadow = true; shaft.receiveShadow = true; pinGroup.add(shaft);
    const tip = new THREE.Mesh(new THREE.ConeGeometry(0.00235, 0.0014, 32), M.steel);
    tip.rotation.x = Math.PI / 2; tip.position.set(0, 0, 0.0536); pinGroup.add(tip);
    // lower pushrod, visible below the ring; moves 12 mm with the pin
    const push = new THREE.Mesh(new THREE.CylinderGeometry(0.0018, 0.0018, 0.0140, 24), M.steelDark);
    push.rotation.x = Math.PI / 2; push.position.set(0, 0, 0.0250);
    push.castShadow = true; pinGroup.add(push);
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.0034, 0.0034, 0.0018, 28), M.amberAnodised);
    collar.rotation.x = Math.PI / 2; collar.position.set(0, 0, 0.0298); collar.castShadow = true; pinGroup.add(collar);
    // moving pointer on the travel rail
    const ptr = new THREE.Mesh(new THREE.BoxGeometry(0.0038, 0.0034, 0.0014), M.amberEmit);
    ptr.position.set(0.0000, -0.0400, 0.0340); pinGroup.add(ptr);
  }

  /* ── gantry / fixed hand mount ─────────────────────────────────────── */
  {
    const GX = 0.112, GY = 0.160;
    rbox(0.036, 0.036, 0.006, 0.003, M.anodisedDark, { x: GX, y: GY, z: 0.003 });
    for (const [dx, dy] of [[-0.012, -0.012], [0.012, -0.012], [-0.012, 0.012], [0.012, 0.012]]) bolt(GX + dx, GY + dy, 0.006, 0.0021);
    cylZ(0.0092, 0.014, M.anodised, GX, GY, 0.013, { seg: 28 });
    cylZ(0.0056, 0.190, M.anodised, GX, GY, 0.101, { seg: 24 });
    cylZ(0.0066, 0.010, M.amberAnodised, GX, GY, 0.086, { seg: 24 });
    cylZ(0.0062, 0.008, M.steelDark, GX, GY, 0.199, { seg: 24 });
    ball(0.0096, M.steelDark, GX, GY, 0.206, { seg: 24 });
    cylZ(0.0022, 0.030, M.steelBlack, GX + 0.0078, GY, 0.150, { seg: 12 });
    const elbow = [0.086, -0.045, 0.200], wristTop = [0.062, -0.118, 0.198];
    lrod([GX, GY - 0.004, 0.206], elbow, 0.0047, M.anodised);
    ball(0.0082, M.steelDark, ...elbow, { seg: 22 });
    const er = torusZ(0.0083, 0.0009, M.amberAnodised, ...elbow); er.rotation.set(0, Math.PI / 2, 0);
    lrod(elbow, wristTop, 0.0042, M.anodised);
    ball(0.0066, M.steelDark, ...wristTop, { seg: 18 });
    lrod([wristTop[0], wristTop[1], wristTop[2]], [0.062, -0.118, 0.168], 0.0036, M.steelDark);
    cylZ(0.0062, 0.007, M.amberAnodised, 0.062, -0.118, 0.187, { seg: 24 });
    cylZ(0.0056, 0.005, M.steelDark, 0.062, -0.118, 0.176, { seg: 20 });
    rbox(0.064, 0.052, 0.011, 0.003, M.anodised, { x: 0.044, y: -0.118, z: 0.160 });
    rbox(0.036, 0.036, 0.009, 0.0025, M.amberAnodised, { x: 0.050, y: -0.118, z: 0.151 });
    rbox(0.006, 0.054, 0.036, 0.002, M.anodised, { x: 0.0105, y: -0.118, z: 0.140 });
    rbox(0.006, 0.054, 0.036, 0.002, M.anodised, { x: 0.0775, y: -0.118, z: 0.140 });
    bolt(0.030, -0.137, 0.1655, 0.0021); bolt(0.062, -0.137, 0.1655, 0.0021);
    bolt(0.030, -0.099, 0.1655, 0.0021); bolt(0.062, -0.099, 0.1655, 0.0021);
  }

  /* ── station target rings + A↔B dimension line + phase ring + contact glow ── */
  const glowMatA = new THREE.MeshBasicMaterial({ color: 0xffb264, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
  const glowMatB = new THREE.MeshBasicMaterial({ color: 0x67e3ea, transparent: true, opacity: 0.42, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
  const ringA = make(new THREE.RingGeometry(0.0260, 0.0272, 96), glowMatA, { x: C.A[0], y: C.A[1], z: 0.0016, cast: false, receive: false });
  ringA.renderOrder = 5;
  const ringB = make(new THREE.RingGeometry(0.0370, 0.0386, 96), glowMatB, { x: C.B[0], y: C.B[1], z: 0.0016, cast: false, receive: false });
  ringB.renderOrder = 5;
  // 48 mm dimension: brass scale bar in front of the two axes
  {
    const y = 0.0435;
    rbox(0.048, 0.0009, 0.00035, 0.0002, M.bronze, { x: 0.0361, y, z: 0.0018, cast: false });
    for (const xx of [C.A[0], C.B[0]]) {
      rbox(0.0009, 0.0042, 0.0004, 0.0002, M.bronze, { x: xx, y, z: 0.0018, cast: false });
      rbox(0.0012, 0.0012, 0.0005, 0.0002, M.amberEmit, { x: xx, y, z: 0.0021, cast: false });
    }
    for (let k = 1; k <= 5; k++) rbox(0.00035, 0.0020, 0.0003, 0.0001, M.steelDark, { x: C.A[0] + k * 0.008, y, z: 0.0018, cast: false });
  }
  // v1.1.0 etched station legends on the sub-plate (A, B, 48.000 mm)
  {
    const mkLegend = (text, color, x, y, z, w) => {
      const tex = canvasTexture(512, 160, (ctx, cw, ch) => {
        ctx.clearRect(0, 0, cw, ch);
        ctx.font = '600 92px Bahnschrift, Segoe UI, sans-serif';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillStyle = color; ctx.fillText(text, cw / 2, ch / 2 + 5);
      });
      const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.86, depthWrite: false, toneMapped: false });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, w * 160 / 512), mat);
      mesh.position.set(x, y, z); mesh.renderOrder = 3; world.add(mesh);
      return mesh;
    };
    mkLegend('A', '#ffc07a', C.A[0], 0.0482, 0.0044, 0.0080);
    mkLegend('B', '#8ff3f7', C.B[0], 0.0482, 0.0044, 0.0080);
    mkLegend('48.000 mm', '#dbe5ee', 0.0361, 0.0482, 0.0044, 0.0200);
  }
  const phaseMat = new THREE.MeshBasicMaterial({ color: 0xffb264, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
  const phaseRing = make(new THREE.TorusGeometry(0.0380, 0.00055, 10, 96), phaseMat, { x: C.B[0], y: C.B[1], z: 0.0470, cast: false, receive: false });
  // the mesh contact glow sits at the pitch point between the two axes
  const contactMat = new THREE.MeshBasicMaterial({ color: 0xffe0b0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
  const contactGlow = make(new THREE.SphereGeometry(0.0018, 16, 12), contactMat, { x: 0.0361, y: 0.0681, z: 0.0298, cast: false, receive: false });
  const contactHalo = make(new THREE.RingGeometry(0.0025, 0.0033, 32), contactMat, { x: 0.0361, y: 0.0681, z: 0.0299, cast: false, receive: false });

  /* ── load assets ───────────────────────────────────────────────────── */
  const gltfLoader = new GLTFLoader();
  progress(8, 'Resolving CRAFT hand manifest');
  const manifestRes = await withTimeout(fetch(`${ASSET}/hand/hand_visual_manifest.json`, { cache: 'force-cache' }), 5000, 'hand manifest');
  if (!manifestRes.ok) throw new Error('hand manifest unavailable');
  const manifest = await manifestRes.json();
  const manifestParts = manifest.parts.filter((p) => p && p.body && Array.isArray(p.axis) && p.qpos_adr != null);
  const mount = manifest.mount || { pos_m: [0, -0.03, 0.17], quat_wxyz: [0.7071068, 0.7071068, 0, 0] };

  progress(18, 'Loading real CRAFT hand rig · 31T / 17T gear meshes');
  const [handGltf, gear17Gltf, gear31Gltf] = await Promise.all([
    withTimeout(gltfLoader.loadAsync(`${ASSET}/hand/web/hand_rig.glb`), 16000, 'hand rig'),
    withTimeout(gltfLoader.loadAsync(`${ASSET}/gears/gear_z17.glb`), 16000, 'gear_z17'),
    withTimeout(gltfLoader.loadAsync(`${ASSET}/gears/gear_z31.glb`), 16000, 'gear_z31'),
  ]);

  const handRoot = handGltf.scene;
  handRoot.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true; o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) if (m) m.envMapIntensity = Math.max(m.envMapIntensity || 0.8, 1.0);
    }
  });
  world.add(handRoot);
  const baseNode = handRoot.getObjectByName('base');
  if (baseNode) {
    baseNode.position.set(...mount.pos_m);
    const q = mount.quat_wxyz;
    baseNode.quaternion.set(q[1], q[2], q[3], q[0]);
  } else {
    diagnostics.errors.push('hand base node missing');
  }
  const jointNodes = manifestParts.map((p) => ({
    node: handRoot.getObjectByName(p.body),
    axis: new THREE.Vector3(p.axis[0], p.axis[1], p.axis[2]).normalize(),
    adr: p.qpos_adr,
  })).filter((j) => j.node);
  diagnostics.handDynamic = jointNodes.length >= 18;

  const styleGear = (root, kind) => {
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) {
        if (!m) continue;
        if (kind === '17') { m.color = new THREE.Color(0xbcc9d6); m.metalness = 0.95; m.roughness = 0.25; m.envMapIntensity = 1.25; }
        else { m.color = new THREE.Color(0xd5a063); m.metalness = 0.95; m.roughness = 0.28; m.envMapIntensity = 1.25; }
        m.needsUpdate = true;
      }
    });
    return root;
  };
  const gear17 = styleGear(gear17Gltf.scene, '17');
  const gear31 = styleGear(gear31Gltf.scene, '31');
  gear17.position.set(...C.A);
  gear31.position.set(...C.NEST);
  world.add(gear17, gear31);
  diagnostics.gearGLBs = 2;

  progress(48, 'Loading Poly Haven workshop HDRI');
  try {
    const rgbe = new RGBELoader();
    const tex = await withTimeout(rgbe.loadAsync(`${ASSET}/polyhaven/hdris/aerodynamics_workshop_1k.hdr`), 14000, 'hdri');
    tex.mapping = THREE.EquirectangularReflectionMapping;
    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    const rt = pmrem.fromEquirectangular(tex);
    scene.environment = rt.texture;
    scene.environmentIntensity = 0.60;
    tex.dispose(); pmrem.dispose();
    diagnostics.env = true;
  } catch (e) {
    diagnostics.errors.push(`hdri: ${e.message}`);
  }

  progress(62, 'Setting the workshop scene');
  // Local Poly Haven decor (CC0) for depth and industrial context
  const DECOR = [
    { key: 'chest', file: 'metal_tool_chest/metal_tool_chest_1k.gltf', orient: 'yup', scale: 0.42, x: -0.255, y: 0.180, zTop: -0.018, yaw: 0.12, prepare: closeChestLid, tint: 0.48 },
    { key: 'vice', file: 'bench_vice_01/bench_vice_01_1k.gltf', orient: 'yup', scale: 0.56, x: -0.305, y: 0.055, zBase: FLOOR_Z, yaw: 0.22, tint: 0.72 },
    { key: 'crate', file: 'plastic_crate_03/plastic_crate_03_1k.gltf', orient: 'yup', scale: 0.40, x: 0.260, y: 0.290, zBase: FLOOR_Z, yaw: -0.34, tint: 0.42 },
    { key: 'wrench', file: 'adjustable_wrench/adjustable_wrench_1k.gltf', orient: 'raw', scale: 0.70, x: -0.300, y: 0.320, zBase: FLOOR_Z, yaw: 0.36 },
    { key: 'screwdriver', file: 'flathead_screwdriver/flathead_screwdriver_1k.gltf', orient: 'raw', scale: 0.70, x: -0.225, y: 0.320, zBase: FLOOR_Z, yaw: -0.2 },
  ];
  const placeDecor = (obj, def) => {
    const yawG = new THREE.Group(); yawG.rotation.z = def.yaw || 0;
    const holder = new THREE.Group();
    if (def.orient === 'yup') { const wrap = new THREE.Group(); wrap.rotation.x = Math.PI / 2; wrap.add(obj); holder.add(wrap); } else holder.add(obj);
    yawG.add(holder); yawG.scale.setScalar(def.scale || 1);
    world.add(yawG); yawG.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(yawG);
    const c = box.getCenter(new THREE.Vector3());
    yawG.position.x += def.x - c.x; yawG.position.y += def.y - c.y;
    if (def.zTop !== undefined) yawG.position.z += def.zTop - box.max.z; else yawG.position.z += (def.zBase ?? FLOOR_Z) - box.min.z;
    yawG.updateMatrixWorld(true);
  };
  const decorPromises = DECOR.map(async (def) => {
    try {
      const gltf = await withTimeout(gltfLoader.loadAsync(`${ASSET}/polyhaven/models/${def.file}`), 12000, def.key);
      if (def.prepare) def.prepare(gltf.scene);
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true; o.receiveShadow = true;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (!m) continue;
          m.envMapIntensity = 0.62;
          if (def.tint && m.color) m.color.multiplyScalar(def.tint);
          for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) if (m[k]) m[k].anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
        }
      });
      placeDecor(gltf.scene, def);
      diagnostics.decor.push(def.key);
    } catch (e) { diagnostics.errors.push(`decor ${def.key}: ${e.message}`); }
  });
  await Promise.race([Promise.all(decorPromises), new Promise((r) => setTimeout(r, 11000))]);

  progress(88, 'Calibrating cameras & lights');

  /* ── camera controller ─────────────────────────────────────────────── */
  const camState = {
    pos: new THREE.Vector3(), target: new THREE.Vector3(), fov: 32,
    snapNext: true,
  };
  function cameraTargetFor(cameraId, t) {
    const c = C.CAMERAS.find((x) => x.id === cameraId) || C.CAMERAS[0];
    const idx = C.CAMERAS.indexOf(c);
    const u = C.stageProgress(t);
    const sm = u * u * (3 - 2 * u);
    const target = toThreeV(c.target);
    let pos = toThreeV(c.position);
    // v1.1.0 direction: gentle per-stage push-in / orbit, deterministic so seek frames are stable.
    const pushByCam = { overview: -0.020, hand: -0.070, pin: -0.055, attitude: -0.060, transport: -0.040, phase: -0.050, mesh: -0.055, hero: -0.020 };
    const push = (pushByCam[c.id] || 0) * sm;
    let yawDrift = c.id === 'hero'
      ? 0.18 * Math.sin(((t - C.STAGE_BY_ID.FINAL.start) / (C.DURATION - C.STAGE_BY_ID.FINAL.start)) * Math.PI * 0.85)
      : 0.032 * Math.sin(t * 0.16 + idx * 0.9);
    if (c.id === 'attitude') yawDrift += 0.055 * Math.sin(Math.PI * u);
    if (c.id === 'transport') yawDrift += 0.040 * Math.sin(Math.PI * u);
    if (c.id === 'mesh') yawDrift += 0.035 * Math.sin(Math.PI * u);
    const rel = pos.clone().sub(target).multiplyScalar(1 + push).applyAxisAngle(new THREE.Vector3(0, 1, 0), yawDrift);
    pos = target.clone().add(rel);
    return { pos, target, fov: c.fov };
  }
  function snapCamera(cameraId, t) {
    const tg = cameraTargetFor(cameraId, t);
    camState.pos.copy(tg.pos); camState.target.copy(tg.target); camState.fov = tg.fov; camState.snapNext = true;
  }
  function updateCamera(cameraId, t, dt, snap) {
    const tg = cameraTargetFor(cameraId, t);
    if (snap || camState.snapNext) {
      camState.pos.copy(tg.pos); camState.target.copy(tg.target); camState.fov = tg.fov;
      camState.snapNext = false;
    } else {
      const k = 1 - Math.exp(-dt * 6.0);
      camState.pos.lerp(tg.pos, k); camState.target.lerp(tg.target, k);
      camState.fov += (tg.fov - camState.fov) * k;
    }
    camera.position.copy(camState.pos);
    camera.lookAt(camState.target);
    if (camera.fov !== camState.fov) { camera.fov = camState.fov; camera.updateProjectionMatrix(); }
  }

  /* ── runtime update ────────────────────────────────────────────────── */
  const zero = new THREE.Quaternion();
  let lastQ = new Array(20).fill(null);
  function update(state, { cameraId = 'overview', snap = false, dt = 1 / 60 } = {}) {
    // hand joints — real 20-DOF topology, target clamped to manifest ranges
    const { qpos } = C.qposFromManifest(state.handPose, manifestParts);
    for (const j of jointNodes) {
      const q = qpos[j.adr] * D2R;
      j.node.quaternion.setFromAxisAngle(j.axis, q);
    }
    // 17T drive gear (fixed at A)
    gear17.position.set(...C.A);
    gear17.rotation.set(0, 0, state.gear17.yawDeg * D2R);
    // 31T assembly gear (preset trajectory; tilt + yaw)
    gear31.position.set(...state.gear31.p);
    gear31.rotation.order = 'ZXY';
    gear31.rotation.set(state.gear31.tiltXDeg * D2R, state.gear31.tiltYDeg * D2R, state.gear31.yawDeg * D2R);
    // pin2 translation
    pinGroup.position.z = -state.pin.travelMm / 1000;
    // target ring glow: amber A always; B glows cyan when phase is locked / seated
    const pulse = 0.5 + 0.5 * Math.sin(state.t * 1.9);
    glowMatA.opacity = 0.30 + 0.10 * pulse;
    glowMatB.opacity = 0.30 + 0.12 * pulse + (state.phaseAligned ? 0.18 : 0);
    // phase ring: visible during PHASE_ALIGN and LOWER_MESH, fades after release
    let phaseOpacity = 0;
    if (state.t >= C.STAGE_BY_ID.PHASE_ALIGN.start && state.t < C.STAGE_BY_ID.RELEASE_RETRACT.start) {
      phaseOpacity = 0.55;
      if (state.t < C.STAGE_BY_ID.LOWER_MESH.start) phaseOpacity = 0.25 + 0.45 * Math.min(1, state.stageProgress / 0.7);
      if (state.t >= C.STAGE_BY_ID.LOWER_MESH.start) phaseOpacity = 0.55 * (1 - Math.max(0, (state.t - 46.8) / 1.2));
    }
    phaseMat.opacity = Math.max(0, phaseOpacity);
    phaseMat.color.set(state.phaseAligned ? 0x67e3ea : 0xffb264);
    // contact glow at the pitch point when teeth engage
    const engage = state.meshEngaged ? 1 : 0;
    contactMat.opacity = engage * (0.35 + 0.4 * (0.5 + 0.5 * Math.sin(state.t * 4.0))) + (state.seated ? 0.15 : 0);
    contactGlow.scale.setScalar(0.8 + 0.3 * pulse);
    // camera
    updateCamera(cameraId, state.t, dt, snap);
    if (composer) composer.render(); else renderer.render(scene, camera);
  }

  function resize() {
    const w = window.innerWidth, h = window.innerHeight;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h, false);
    if (composer) {
      composer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      composer.setSize(w, h);
    }
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  let disposed = false;
  function dispose() {
    if (disposed) return;
    disposed = true;
    try { bgTex.dispose(); } catch { /* ignore */ }
    try { composer?.dispose(); } catch { /* ignore */ }
    const mats = new Set();
    scene.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      const mm = Array.isArray(o.material) ? o.material : (o.material ? [o.material] : []);
      for (const m of mm) {
        mats.add(m);
        for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap']) {
          if (m[k] && m[k].dispose) m[k].dispose();
        }
      }
    });
    for (const m of mats) { try { m.dispose(); } catch { /* ignore */ } }
    try { renderer.dispose(); } catch { /* ignore */ }
    try { renderer.forceContextLoss?.(); } catch { /* ignore */ }
  }

  progress(100, 'Ready');
  return {
    update, resize, snapCamera, renderer, camera, dispose,
    manifestParts, diagnostics,
    getInfo: () => ({
      disposed,
      composer: !!composer,
      render: { ...renderer.info.render },
      memory: { ...renderer.info.memory },
    }),
    anchors: {
      A: [C.A[0], C.A[1], C.A[2] + 0.036],
      NEST: [C.NEST[0], C.NEST[1], C.NEST[2] + 0.042],
      DIM: [0.0361, 0.0435, 0.006],
    },
  };
}
