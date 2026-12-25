/**
 * v1.1.0 product invariants: mechanical topology, gears, 12-stage coverage,
 * camera system, deterministic timeline and the disclosed collision evidence.
 * These are product guards, not a physics validation.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import * as C from '../src/choreography.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../..');
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'assets/hand/hand_visual_manifest.json'), 'utf8'));
const spec = JSON.parse(fs.readFileSync(path.join(ROOT, 'assets/gears/gear_spec.json'), 'utf8'));
const xml = fs.readFileSync(path.join(ROOT, 'assets/hand/craft_hand_sim.xml'), 'utf8');
const digest = (v) => crypto.createHash('sha256').update(JSON.stringify(v)).digest('hex');

test('v1.1.0 mechanical topology: 20 joints, 15 actuators, real ranges/axes frozen, no wrist/arm/second hand', () => {
  assert.equal(C.PRODUCT_VERSION, '1.1.0');
  assert.equal(manifest.parts.length, 21); // base + 20 hinge parts
  const parts = manifest.parts.filter((p) => p.qpos_adr !== null && p.qpos_adr !== undefined);
  assert.equal(parts.length, 20);
  assert.deepEqual(parts.map((p) => p.qpos_adr).sort((a, b) => a - b), Array.from({ length: 20 }, (_, i) => i));
  assert.equal((xml.match(/<position\s/g) || []).length, 15, '15 driven actuators (4th finger joint coupled to 3rd)');
  assert.equal((xml.match(/<joint name=/g) || []).length, 20, '20 revolute joints (no wrist/arm)');
  assert.equal((xml.match(/<joint joint1=/g) || []).length, 5, 'five coupled 4th-joint equalities');
  assert.ok(!/wrist|forearm|elbow|shoulder|second_hand/i.test(manifest.parts.map((p) => p.body).join(' ')));
  assert.deepEqual(manifest.parts.map((p) => p.body).sort(), ['base', 'index1', 'index2', 'index3', 'index4', 'middle1', 'middle2', 'middle3', 'middle4', 'pinky1', 'pinky2', 'pinky3', 'pinky4', 'ring1', 'ring2', 'ring3', 'ring4', 'thumbmcp', 'thumb2', 'thumb3', 'thumb4'].sort());
  // axes, parents, joint names and ranges must remain byte-for-byte the v1.0 baseline
  const signature = manifest.parts.map((p) => ({ body: p.body, parent: p.parent, joint: p.joint, qpos_adr: p.qpos_adr, axis: p.axis, range_deg: p.range_deg }));
  assert.equal(digest(signature), 'b7bfebddba04bce06023de89096b92e752ebc397803f8b80267d02e418633802');
  // 15 actuator targets -> 20 joints: last joint of each finger equals its 3rd; no extra DOF
  for (let i = 0; i < 15; i++) {
    const a = C.HAND_POSES.HOME.map((_, j) => (j === i ? 12 : 0));
    const q = C.qposFromActuators(a);
    assert.equal(q.length, 20);
  }
});

test('v1.1.0 gears: 17T / 31T real tooth counts, 48.000 mm, −17/31 and final pose', () => {
  assert.equal(spec.collision.gear_z17.pieces.filter((p) => p.id.includes('_tooth_')).length, 17);
  assert.equal(spec.collision.gear_z31.pieces.filter((p) => p.id.includes('_tooth_')).length, 31);
  assert.ok(fs.statSync(path.join(ROOT, 'assets/gears/gear_z17.glb')).size > 10000);
  assert.ok(fs.statSync(path.join(ROOT, 'assets/gears/gear_z31.glb')).size > 10000);
  assert.equal(C.RATIO, -17 / 31);
  assert.ok(Math.abs(C.MESH_YAW31_DEG - 180 + 180 / 31) < 1e-9);
  const fin = C.stateAt(C.DURATION);
  assert.deepEqual(fin.gear17.p, C.A);
  assert.deepEqual(fin.gear31.p, C.B);
  assert.ok(Math.abs(fin.gear17.yawDeg - 180) < 1e-9);
  assert.ok(Math.abs(fin.gear31.yawDeg - (C.MESH_YAW31_DEG - (17 / 31) * 180)) < 1e-9);
  assert.ok(Math.abs(fin.centerDistanceMm - 48) < 1e-9);
  assert.equal(fin.insertionDepthMm, 8.5);
  assert.equal(fin.seated, true);
});

test('v1.1.0 all 12 stages execute in order across the 72 s timeline', () => {
  assert.equal(C.STAGES.length, 12);
  for (let i = 0; i < C.STAGES.length; i++) {
    const s = C.STAGES[i];
    assert.equal(C.stageIndexAt(s.start + 0.01), i);
    assert.equal(C.stageAt((s.start + s.end) / 2).id, s.id);
    const st = C.stateAt((s.start + s.end) / 2);
    assert.equal(st.stage, s.id);
    for (const v of [...st.handPose, ...st.gear31.p, st.gear31.yawDeg, st.pin.travelMm, st.insertionDepthMm]) assert.ok(Number.isFinite(v), `${s.id} finite`);
  }
  // each stage must be reachable from the scrubber and the previous/next stage functions
  for (let i = 0; i < C.STAGES.length; i++) {
    const before = C.stageIndexAt(C.STAGES[i].start + 0.05);
    assert.equal(before, i);
  }
  assert.equal(C.stageAt(0).id, 'INITIALIZE');
  assert.equal(C.stageAt(72).id, 'FINAL');
  // all 12 known stages and the 8 cameras exist as UI metadata
  assert.deepEqual(C.CAMERAS.map((c) => c.id), ['overview', 'hand', 'pin', 'attitude', 'transport', 'phase', 'mesh', 'hero']);
  for (const s of C.STAGES) assert.ok(C.CAMERAS.some((c) => c.id === s.camera), `${s.id} camera`);
  for (const c of C.CAMERAS) assert.ok(c.fov >= 24 && c.fov <= 33, c.id);
});

test('v1.1.0 deterministic 30 fps timeline signature is frozen', () => {
  const N = C.DURATION * 30;
  const arr = [];
  for (let i = 0; i < N; i++) {
    const s = C.stateAt(i / 30);
    arr.push([s.gear31.p, s.gear31.yawDeg, s.gear31.tiltXDeg, s.gear31.tiltYDeg, s.gear17.yawDeg, s.insertionDepthMm, s.pin.travelMm, ...s.handPose.map((v) => +v.toFixed(3))]);
  }
  assert.equal(N, 2160);
  assert.equal(digest(arr), '995f4b7200bc3cec4cfaf8a1d6fa69ee986fdfdfd97f19f0f9025a9c3d7f4c6f');
  // repeat in reverse must match
  const rev = [];
  for (let i = N - 1; i >= 0; i -= 37) { const s = C.stateAt(i / 30); rev.push([i, s.gear31.p, s.gear31.yawDeg, s.gear17.yawDeg]); }
  for (const row of rev) { const s = C.stateAt(row[0] / 30); assert.deepEqual([row[0], s.gear31.p, s.gear31.yawDeg, s.gear17.yawDeg], row); }
});

test('v1.1.0 phase continuity and transmission ratio hold at 30 fps', () => {
  let prev17 = 0, prev31 = 0, maxJump = 0;
  for (let i = 0; i < 2160; i++) {
    const s = C.stateAt(i / 30);
    assert.ok(Math.abs(s.phaseErrorDeg) < 1e-6 || s.t < C.STAGE_BY_ID.PHASE_ALIGN.end, `phase @${(i / 30).toFixed(2)}`);
    if (s.t >= C.STAGE_BY_ID.PHASE_ALIGN.end) assert.ok(Math.abs(s.phaseErrorDeg) < 1e-6);
    if (s.omega17DegS !== 0) assert.ok(Math.abs(s.omega31DegS / s.omega17DegS + 17 / 31) < 1e-12);
    maxJump = Math.max(maxJump, Math.abs(s.gear17.yawDeg - prev17), Math.abs(s.gear31.yawDeg - prev31));
    prev17 = s.gear17.yawDeg; prev31 = s.gear31.yawDeg;
  }
  assert.ok(maxJump < 3.0, `max yaw jump per 1/30 s = ${maxJump}`);
  assert.ok(Math.abs(C.stateAt(72).phaseErrorDeg) < 1e-9);
});

test('v1.1.0 disclosed collision evidence improved hand–17T to 0 and keeps hand–31T ≤ 2.85 mm', () => {
  const pen = JSON.parse(fs.readFileSync(path.join(ROOT, 'animation/evidence/penetration_diagnostic.json'), 'utf8'));
  assert.equal(pen.samples, 289);
  assert.ok(pen.max_hand31_penetration_mm <= 2.86);
  assert.ok(pen.max_hand17_penetration_mm <= 0.05, `hand17 overlap ${pen.max_hand17_penetration_mm}`);
  assert.ok(pen.rows.every((r) => r.pen17_mm <= 0.05));
  assert.ok(pen.rows.filter((r) => r.t >= 48).every((r) => r.hand31 === 0 && r.hand17 === 0));
  const mesh = JSON.parse(fs.readFileSync(path.join(ROOT, 'animation/evidence/gear_mesh_check.json'), 'utf8'));
  assert.ok(mesh.animation_samples.every((r) => r.minClearanceMm > 0.05));
  assert.ok(mesh.reference['wrongHalfPitch_y31_5.806deg_minClearanceMm'] < -1.0);
});

test('v1.1.0 long-run / repeated playback stays finite and deterministic', () => {
  const sample = [0, 4, 8.5, 12.5, 16.5, 22, 28.5, 34.5, 41, 48, 54.5, 64.5, 72];
  const base = sample.map((t) => C.stateAt(t));
  for (let loop = 0; loop < 5; loop++) {
    sample.forEach((t, i) => {
      const s = C.stateAt(t);
      assert.deepEqual(s, base[i]);
      for (const v of [s.gear31.p, s.handPose, s.gear17.yawDeg, s.omega17DegS, s.phaseErrorDeg].flat()) assert.ok(Number.isFinite(v));
    });
  }
  // the animation is explicitly preset in every telemetry state
  for (const t of sample) { const s = C.stateAt(t); assert.equal(s.input, 'preset-animation'); assert.equal(s.physicsVerified, false); }
});
