import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as C from '../src/choreography.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const manifest = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../assets/hand/hand_visual_manifest.json'), 'utf8'));
const parts = manifest.parts;
const qposSample = (t) => C.qposFromManifest(C.stateAt(t).handPose, parts);

test('stage table is contiguous, deterministic and complete', () => {
  assert.equal(C.STAGES.length, 12);
  assert.equal(C.STAGES[0].start, 0);
  assert.equal(C.STAGES.at(-1).end, C.DURATION);
  for (let i = 1; i < C.STAGES.length; i++) {
    assert.equal(C.STAGES[i].start, C.STAGES[i - 1].end);
  }
  for (const s of C.STAGES) {
    assert.ok(s.end > s.start, s.id);
    assert.ok(s.label && s.labelZh && s.desc && s.descZh && s.camera, s.id);
    assert.ok(C.CAMERAS.some((c) => c.id === s.camera), `${s.id} camera ${s.camera}`);
  }
  assert.equal(C.stageAt(-1).id, 'INITIALIZE');
  assert.equal(C.stageAt(0).id, 'INITIALIZE');
  assert.equal(C.stageAt(C.DURATION).id, 'FINAL');
  assert.equal(C.stageAt(999).id, 'FINAL');
  assert.equal(C.stageIndexAt(C.STAGE_BY_ID.GRASP.start), C.STAGES.findIndex((s) => s.id === 'GRASP'));
  assert.equal(C.stageIndexAt(C.STAGE_BY_ID.GRASP.start - 0.001), C.STAGES.findIndex((s) => s.id === 'APPROACH'));
});

test('all hand targets respect real manifest joint ranges', () => {
  const ranges = {};
  for (const p of parts) if (p.qpos_adr != null && Array.isArray(p.range_deg)) ranges[p.qpos_adr] = p.range_deg;
  assert.equal(Object.keys(ranges).length, 20);
  // every named key pose itself (before interpolation) must be within range
  for (const [name, pose] of Object.entries(C.HAND_POSES)) {
    const { qpos, violations } = C.qposFromManifest(pose, parts);
    assert.equal(violations.length, 0, `${name} violates ranges: ${violations}`);
    assert.equal(qpos.length, 20);
    qpos.forEach((v, i) => {
      assert.ok(v >= ranges[i][0] - 1e-9 && v <= ranges[i][1] + 1e-9, `${name} joint ${i} ${v} not in ${ranges[i]}`);
    });
  }
  // sample the whole timeline densely
  let maxViolation = 0;
  for (let t = 0; t <= C.DURATION; t += 0.05) {
    const { qpos, violations } = qposSample(t);
    assert.equal(violations.length, 0, `t=${t}`);
    assert.equal(qpos.length, 20);
    qpos.forEach((v, i) => assert.ok(Number.isFinite(v) && v >= ranges[i][0] - 1e-9 && v <= ranges[i][1] + 1e-9));
    maxViolation = Math.max(maxViolation, ...qpos.map((v, i) => Math.max(0, ranges[i][0] - v, v - ranges[i][1])));
  }
  assert.equal(maxViolation, 0);
});

test('hand pose is continuous across stage boundaries', () => {
  let maxJump = 0;
  let prev = C.stateAt(0).handPose;
  for (let t = 0.01; t <= C.DURATION; t += 0.01) {
    const cur = C.stateAt(t).handPose;
    for (let i = 0; i < 15; i++) maxJump = Math.max(maxJump, Math.abs(cur[i] - prev[i]));
    prev = cur;
  }
  assert.ok(maxJump < 1.2, `hand target jump ${maxJump} deg per 0.01 s`);
  for (const s of C.STAGES.slice(1)) {
    const a = C.handPoseAt(s.start - 0.0005);
    const b = C.handPoseAt(s.start + 0.0005);
    for (let i = 0; i < 15; i++) assert.ok(Math.abs(a[i] - b[i]) < 0.25, `boundary ${s.id} joint ${i}: ${a[i]} -> ${b[i]}`);
  }
});

test('initial state: 17T at A, 31T on nest, pin extended, hand home', () => {
  const s = C.stateAt(0);
  assert.equal(s.stage, 'INITIALIZE');
  assert.deepEqual(s.gear17.p, C.A);
  assert.deepEqual(s.gear31.p, C.NEST);
  assert.equal(s.pin.travelMm, 0);
  assert.equal(s.pin.topZmm, 53.0);
  assert.equal(s.insertionDepthMm, 0);
  assert.equal(s.meshEngaged, false);
  assert.equal(s.seated, false);
  assert.ok(Math.abs(s.phaseErrorDeg + C.MESH_YAW31_DEG) < 1e-9);
  assert.equal(s.handAtHome, true);
  assert.equal(s.physicsVerified, false);
  assert.equal(s.input, 'preset-animation');
});

test('pin retracts 12 mm and stays clear while the gear is lifted', () => {
  let prev = -1;
  for (let t = 12.5; t <= 16.5; t += 0.01) {
    const v = C.stateAt(t).pin.travelMm;
    assert.ok(v >= prev - 1e-9, 'pin monotonic');
    prev = v;
  }
  assert.ok(Math.abs(C.stateAt(16.4).pin.travelMm - 12) < 0.05);
  assert.equal(C.stateAt(20).pin.travelMm, 12);
  assert.equal(C.stateAt(20).pin.topZmm, 41);
  assert.ok(C.stateAt(16.5).gear31.p[2] >= 0.05 - 1e-9);
  assert.ok(C.stateAt(22).gear31.p[2] > 0.058, 'gear lifted at end of LIFT');
});

test('gear path is continuous; lift reaches > 9 mm; transport stays above 17T', () => {
  let prev = C.stateAt(0).gear31.p;
  let maxStep = 0;
  for (let t = 0.01; t <= C.DURATION; t += 0.01) {
    const p = C.stateAt(t).gear31.p;
    const d = Math.hypot(p[0] - prev[0], p[1] - prev[1], p[2] - prev[2]);
    maxStep = Math.max(maxStep, d);
    prev = p;
  }
  assert.ok(maxStep < 0.0015, `gear step too large: ${maxStep}`);
  const lift = C.stateAt(21.5);
  assert.ok(lift.gear31.p[2] - C.NEST[2] >= 0.009, 'lift >= 9 mm');
  // during transport, above B z >= 0.046: 31T tooth bottom = z-0.005 >= 0.041 > 17T top 0.034
  for (let t = 30; t <= 41; t += 0.1) {
    const s = C.stateAt(t);
    assert.ok(s.gear31.p[2] - 0.005 > 0.027 + 0.007 + 0.001, `clearance at ${t}: ${s.gear31.p[2]}`);
  }
});

test('attitude adjustment: tilt peaks at 14 deg, yaw advances, returns level', () => {
  const mid = C.stateAt(25.0);
  assert.equal(mid.stage, 'ATTITUDE');
  assert.ok(mid.gear31.tiltDeg > 12.5 && mid.gear31.tiltDeg <= 14.5, `tilt ${mid.gear31.tiltDeg}`);
  assert.ok(mid.gear31.yawDeg > 0 && mid.gear31.yawDeg < 60);
  const end = C.stateAt(28.499);
  assert.ok(end.gear31.tiltDeg < 0.2);
  assert.ok(Math.abs(end.gear31.yawDeg - 30) < 0.5);
});

test('center distance is always exactly 48.000 mm (A, B and final 31T position)', () => {
  assert.ok(Math.abs(Math.hypot(C.B[0] - C.A[0], C.B[1] - C.A[1]) * 1000 - 48) < 1e-9);
  for (let t = 0; t <= C.DURATION; t += 0.25) {
    const s = C.stateAt(t);
    assert.ok(Math.abs(s.centerDistanceMm - 48) < 1e-9, `t=${t}`);
  }
  const fin = C.stateAt(C.DURATION);
  assert.deepEqual(fin.gear31.p, C.B);
  assert.deepEqual(fin.gear17.p, C.A);
});

test('phase alignment: error decreases to zero; yaw target 174.193548 deg', () => {
  assert.ok(Math.abs(C.MESH_YAW31_DEG - (180 - 180 / 31)) < 1e-9);
  let minErr = 1e9;
  for (let t = 34.5; t <= 48; t += 0.05) {
    const e = Math.abs(C.stateAt(t).phaseErrorDeg);
    minErr = Math.min(minErr, e);
  }
  assert.ok(minErr < 0.05);
  assert.ok(Math.abs(C.stateAt(41).phaseErrorDeg) < 0.05);
  assert.equal(C.stateAt(41).phaseAligned, true);
  assert.ok(Math.abs(C.stateAt(30).phaseErrorDeg) > 5, 'not aligned during transport');
  assert.equal(C.stateAt(47.9).phaseAligned, true);
});

test('lowering: first tooth contact then shaft entry, 8.5 mm insertion and seated', () => {
  assert.ok(C.TOOTH_CONTACT_TIME > C.STAGE_BY_ID.LOWER_MESH.start && C.TOOTH_CONTACT_TIME < C.SHAFT_ENTRY_TIME);
  assert.ok(C.SHAFT_ENTRY_TIME < C.STAGE_BY_ID.LOWER_MESH.end);
  assert.equal(C.stateAt(41).insertionDepthMm, 0);
  assert.equal(C.stateAt(C.TOOTH_CONTACT_TIME - 0.05).meshEngaged, false);
  assert.equal(C.stateAt(C.TOOTH_CONTACT_TIME + 0.05).meshEngaged, true);
  assert.ok(C.stateAt(C.SHAFT_ENTRY_TIME).insertionDepthMm < 0.6);
  assert.ok(C.stateAt(47.9).insertionDepthMm > 8.2);
  assert.ok(Math.abs(C.stateAt(48).insertionDepthMm - 8.5) < 1e-6);
  assert.equal(C.stateAt(48).seated, true);
  assert.equal(C.stateAt(C.DURATION).seated, true);
});

test('transmission: opposite direction, |ratio| = 17/31, continuous phase, no jump', () => {
  const mid = 0.5 * (C.DRIVE_START + C.DRIVE_END);
  const s = C.stateAt(mid);
  assert.ok(s.omega17DegS > 20, `omega17 ${s.omega17DegS}`);
  assert.ok(s.omega31DegS < -10, `omega31 ${s.omega31DegS}`);
  assert.ok(Math.abs(s.omega31DegS / s.omega17DegS - (-17 / 31)) < 1e-12);
  assert.ok(Math.abs(s.omega31DegS / s.omega17DegS - C.RATIO) < 1e-12);
  assert.ok(s.gear17.yawDeg > 0 && s.gear31.yawDeg < C.MESH_YAW31_DEG);
  // analytic ratio at all drive samples (excluding endpoints where both are ~0)
  for (let t = C.DRIVE_START + 0.2; t <= C.DRIVE_END - 0.2; t += 0.25) {
    const x = C.stateAt(t);
    assert.ok(Math.abs(x.omega31DegS / x.omega17DegS + 17 / 31) < 1e-12);
    assert.ok(Math.abs(x.phaseErrorDeg) < 1e-9, `phase error during drive at ${t}: ${x.phaseErrorDeg}`);
  }
  // final angles
  const fin = C.stateAt(C.DURATION);
  assert.ok(Math.abs(fin.gear17.yawDeg - 180) < 1e-9);
  assert.ok(Math.abs(fin.gear31.yawDeg - (C.MESH_YAW31_DEG - (17 / 31) * 180)) < 1e-9);
  assert.ok(Math.abs(fin.omega17DegS) < 1e-12);
  assert.ok(Math.abs(fin.omega31DegS) < 1e-12);
  // no angular jumps anywhere
  let prev17 = C.stateAt(0).gear17.yawDeg, prev31 = C.stateAt(0).gear31.yawDeg, maxJump = 0;
  for (let t = 0.005; t <= C.DURATION; t += 0.005) {
    const x = C.stateAt(t);
    maxJump = Math.max(maxJump, Math.abs(x.gear17.yawDeg - prev17), Math.abs(x.gear31.yawDeg - prev31));
    prev17 = x.gear17.yawDeg; prev31 = x.gear31.yawDeg;
  }
  assert.ok(maxJump < 2.0, `yaw jump ${maxJump} deg / 5 ms`);
});

test('events are sorted, in-range and include required phases', () => {
  const ev = C.EVENTS;
  assert.ok(ev.length >= 15);
  for (let i = 0; i < ev.length; i++) {
    assert.ok(ev[i].t >= 0 && ev[i].t <= C.DURATION);
    if (i) assert.ok(ev[i].t >= ev[i - 1].t, `event order ${i}`);
    assert.ok(ev[i].label && ev[i].labelZh);
  }
  for (const type of ['approach', 'contact', 'pin', 'lift', 'attitude', 'transport', 'phase', 'mesh', 'insert', 'seat', 'release', 'drive', 'final']) {
    assert.ok(ev.some((e) => e.type === type), `missing event type ${type}`);
  }
});

test('deterministic repeat and seek: same t always returns identical state', () => {
  const times = [0, 3.14159, 8.5, 10, 14.2, 19.7, 25.2, 31.4, 38.9, 44.4, 48, 53.3, 59.6, 64.5, 72];
  const first = times.map((t) => JSON.stringify(C.stateAt(t)));
  for (let k = 0; k < 20; k++) {
    const shuffled = [...times].sort(() => Math.random() - 0.5);
    for (const t of shuffled) assert.equal(JSON.stringify(C.stateAt(t)), first[times.indexOf(t)]);
  }
  const frameTimes = Array.from({ length: Math.round(C.DURATION * C.FPS) + 1 }, (_, i) => i / C.FPS);
  const a = frameTimes.map((t) => JSON.stringify(C.stateAt(t)));
  const b = frameTimes.map((t) => JSON.stringify(C.stateAt(t)));
  assert.deepEqual(a, b);
});
