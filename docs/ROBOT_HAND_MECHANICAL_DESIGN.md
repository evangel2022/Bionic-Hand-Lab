# Robot Hand — Mechanical Design, DOF Audit & Grasp Capability

**Project:** Bionic Hand Lab — gear-handling workcell
**Primary hand:** CRAFT Hand (MIT) — `assets/hand/CRAFT-hand-MJCF/`
**Audit owner:** hand-auditor (task-3)
**Evidence:** all figures below are measured from the source MJCF/STLs and the derived models;
machine-readable data lives in [`hand_structure.json`](../assets/hand/hand_structure.json),
[`hand_collision_proxies.json`](../assets/hand/hand_collision_proxies.json),
[`hand_poses.json`](../assets/hand/hand_poses.json) and
[`hand_visual_manifest.json`](../assets/hand/hand_visual_manifest.json).
Tests: [`tests/test_hand_structure.py`](../tests/test_hand_structure.py) — 20 tests, all passing.
Rebuild: `.venv\Scripts\python.exe tools/build_hand_assets.py`.

---

## 1. Executive summary

The CRAFT hand is a **5-finger, 20-joint anthropomorphic hand** driven by **15 position
servos**; the remaining **5 distal joints are passive and slaved 1:1** to their preceding
joint, giving **15 independent (actuated) DOF**. The four fingers (index, middle, ring,
pinky) each have 4 joints and 3 actuators; the thumb has 4 joints and 3 actuators, with a
diagonal **opposition axis** at the base (`thumb_mcp`, 170° travel).

The hand is mechanically sound for a **3-finger precision tripod grasp** (thumb + index +
middle) on both a 38 mm-OD (17T) and a 66 mm-OD (31T) gear, and for a **thumb–index tip
pinch**. It is **not** a dexterous in-hand manipulator: DIP cannot conform independently,
there is no tactile sensing, and the thumb has only 3 motors for 4 joints.

| Quantity | Measured value |
|---|---|
| Fingers | 5 (4 × 4-link fingers + 4-link thumb) |
| Bodies | 21 (base + 20 finger links) |
| Hinge joints / generalized coordinates | 20 (`nq = nv = 20`) |
| Actuators (position servos) | 15 (`nu = 15`) |
| Passive joints (coupled) | 5 (`*_4`) |
| Equality constraints | 5 (`q_4 = q_3`, `polycoef = [0,1,0,0,0]`) |
| Independent / actuated DOF | 15 |
| Total mass | **1.815443 kg** (base 1.598809 kg = 88.07 %; finger links 0.216634 kg = 11.93 %) |
| Base mesh | 88,637 vertices / 177,966 triangles / 8.90 MB STL |
| All meshes | 217,971 vertices / 438,494 triangles / 21.9 MB STL, all watertight |
| Thumb opposition joint | `thumb_mcp`, axis **(-0.5708, 0, -0.8211)**, range **[-170°, 0°]** |
| Thumb pad reach in world Y | **-51.8 … +99.8 mm** (full range); only **75.3 mm** if capped at -45° |
| Fingertip pads | 4 × 8.0 mm + 1 × 9.2 mm soft rubber spheres (proxy) |
| Collision proxies | 20 capsules + 5 pad spheres = 25 geoms; base excluded (optional palm box) |
| Verified grasp contact | 17T: thumb -0.06 / index +0.05 / middle +0.09 mm; 31T: -0.00 / +0.01 / 0.00 mm |
| Verified self-contacts at all 7 presets | **0** |
| Web assets | 24 GLBs, 36.4 MB (PBR materials, smooth normals) |

### 1.1 Findings that change integration (read these first)

1. **Tip sites in the source are wrong.** The XML declares only `index_tip`, `middle_tip`,
   `thumb_tip`, all at local `(0, -0.012, -0.015)`. Because every body frame coincides with
   the base frame, those sites sit at the **wrist origin**, not the fingertips (12.5–17 cm
   from the real tips) and coincide at rest. Ring and pinky have no sites. Our derived
   models replace them with five corrected `*_tip` sites (geometric tip) and five `*_pad`
   sites (tip-pad sphere centres, the contact points used for IK/workspace). See §9.
2. **Thumb actuator `ctrlrange` metadata is inconsistent with the joint range.** Source
   `thumb_mcp` solver range is **[-170°, 0°]** and the actuator declares
   `ctrlrange="[-45, 45]"`. MuJoCo stores `ctrlrange` verbatim in native units (radians
   for hinge position servos) and clamps `data.ctrl` against it, but MuJoCo does **not**
   convert `ctrlrange` from degrees. Numerically ±45 rad therefore **never binds**; the
   original actuator *can* command the full -2.967 rad and the joint range is the real
   limit. The practical risk is tooling that treats `ctrlrange` as degrees and clamps
   commands to 45°: that would cap the thumb pad at world y = 75.3 mm and make the gear
   tripod unreachable. Our derived model normalises `ctrlrange` to the intended degree-like
   joint ranges (`thumb_mcp [-170, 0]`, `index_1 [-10, 45]`) and documents this in
   `hand_structure.json → actuator_ctrlrange_note`. **Send `data.ctrl` in radians.**
   Full thumb travel is essential: without it the 31T/17T tripod cannot be formed.
3. **Every body frame coincides with the base frame at rest** (`body_pos = 0`,
   `body_quat = identity`); hinges pivot about `joint.pos` in that frame. Mesh vertices are
   stored in the same rest frame, so a mesh part moves rigidly about its joint anchor. This
   is why a collision proxy's `fromto`/`pos` in the body frame is directly a base-frame
   rest coordinate.
4. **Finger flexion is toward the palm (-Y); fingers point -Z.** The mesh conversion is
   `p_base = (x, -z_raw, y_raw) × 10⁻³` for STL millimetres (MuJoCo
   `xyaxes="1 0 0 0 0 1"`). We verified every vertex against `d.geom_xpos + geom_xmat @
   mesh_vert` at rest (max error < 1e-8 m). `z` is *not* negated — a raw-STL shortcut
   produces a mirrored/wrong pose (this caused an early tip-position mistake that we
   caught and corrected).
5. **The base is 88 % of the mass** and the raw base mesh is 177,966 triangles. It is
   excluded from collision; do not use the raw STLs as collision geometry for physics.
6. **31T needs a different thumb approach angle than 17T.** For 17T the thumb contacts the
   rim at 270° (near side); for the larger 31T the thumb approaches from the left at 240°
   so its chunky distal link stays clear of the gear body (only a 0.09 mm capsule graze).
   Index/middle contact azimuths are 150° / 30° in both cases.

---

## 2. Source model and attribution

| | |
|---|---|
| Model | CRAFT Hand, `craft_hand.xml` |
| Upstream | <https://github.com/craft-hand/CRAFT-hand-MJCF.git> (commit `473ea3e`, "license") |
| Author / licence | Copyright (c) 2026 Leo Lin — **MIT** |
| Local copy | `assets/hand/CRAFT-hand-MJCF/` (`craft_hand.xml`, `meshes/*.stl`, `LICENSE`, `README.md`) |
| Modifications | **None** to the upstream XML or STLs. All derived artifacts live outside `CRAFT-hand-MJCF/`. |

The MIT licence text is preserved at `assets/hand/CRAFT-hand-MJCF/LICENSE`. Derived meshes
are re-used original geometry; materials and collision proxies were generated for Bionic
Hand Lab. Upstream README only documents `python3 -m mujoco.viewer --mjcf=craft_hand.xml`.

Derived models (not edits of the source):
- `assets/hand/craft_hand_sim.xml` — collision-only, include-safe, **mounted at the target
  workcell transform**, normalised actuator metadata, corrected sites, exact inertial copies.
- `assets/hand/craft_hand_visual.xml` — standalone visual+physics model (original STL
  visuals + derived proxies + materials) for rendering and the interactive viewer.
- `assets/hand/preview_scene.xml` — visual model + floor, lights and both gear stand-ins.

---

## 3. Frames, mounting and gear datums

### 3.1 CRAFT base frame (rest)

| Axis | Meaning |
|---|---|
| +X | radial direction: index at x ≈ -9 mm, ring at +33 mm, pinky at +54 mm; thumb on the -X side |
| -Y | palm normal / flexion direction: palm faces **-Y**; fingers sit around y ≈ -82 mm, tips at y ≈ -84 mm; flexion moves tips toward -Y |
| -Z | finger direction: fingers extend along -Z from the palm (base top z = +148.6 mm, index tip z = -177.9 mm) |

Rest mesh bounds (base frame, m): x [-0.0705, 0.0809], y [-0.1325, -0.0218],
z [-0.1891, 0.1486]. All 21 body frames are identical to the base frame at rest
(`body_pos=0`, `body_quat=[1,0,0,0]`); a hinge's pivot is `joint.pos` and its axis
`joint.axis` in this frame.

### 3.2 Target workcell mount

```
p_world = R_x(+90°) @ p_base + [0, -0.03, 0.17]
        = (x_base,  -0.03 - z_base,  0.17 + y_base)
```
`base pos = [0, -0.03, 0.17]`, `quat wxyz = [0.7071068, 0.7071068, 0, 0]`. Inverse:
`p_base = (x_w, z_w - 0.17, -(y_w + 0.03))`.

Consequences: the hand hangs palm-down (palm plane world z ≈ 0.0375–0.15), fingers point
**+Y** (forward, over the work area), the wrist/mount extends back to world y ≈ -0.18, and
the finger pad-centre rest positions are:

| Finger | Tip site world (m) | Pad centre world (m) |
|---|---|---|
| index | (-0.0090, 0.1479, 0.0859) | (-0.0090, 0.1411, 0.0866) |
| middle | (0.0122, 0.1579, 0.0859) | (0.0122, 0.1511, 0.0866) |
| ring | (0.0330, 0.1479, 0.0859) | (0.0330, 0.1411, 0.0866) |
| pinky | (0.0540, 0.1379, 0.0859) | (0.0540, 0.1311, 0.0866) |
| thumb | (-0.0604, 0.0689, 0.0873) | (-0.0568, 0.0635, 0.0833) |

### 3.3 Gear / grasp datums used by the pose presets

| Gear | Teeth | OD | Rim radius | Centre (world x, y) | z span | Rim-top plane |
|---|---|---|---|---|---|---|
| 17T | 17 | 38 mm | 19 mm | (0.012, 0.098) | 0.010 … 0.020 m | **z = 0.020 m** |
| 31T | 31 | 66 mm | 33 mm | (0.012, 0.092) | 0.010 … 0.020 m | **z = 0.020 m** |

Table plane z = 0. The pose solver treats each gear as a cylinder of the stated rim
radius and places the three tip-pad spheres **tangent to the top rim circle** (pad centre,
rim circle at radius R, z = 0.020). `hand_poses.json` records the resulting signed
clearances (negative = overlap). **If the real rim top is at a different height `dz`,
shift the hand mount z by `-dz`** (e.g. rim top 0.010 → base z 0.160); the same joint
angles then touch. The gear's real teeth, hub and bore are not in the proxy contact model;
the cylinder is the contact datum.

---

## 4. Mechanical architecture

```
base (palm + wrist/mount, 1.5988 kg)
├─ index1 ─ index2 ─ index3 ─ index4   (index_tip / index_pad)
├─ middle1 ─ middle2 ─ middle3 ─ middle4
├─ ring1 ─ ring2 ─ ring3 ─ ring4
├─ pinky1 ─ pinky2 ─ pinky3 ─ pinky4
└─ thumbmcp ─ thumb2 ─ thumb3 ─ thumb4  (thumb_tip / thumb_pad)
```

- **Finger links:** `*1` = MCP knuckle housing (orange accent in our material design; 17–21 mm
  tall, offset from the palm underside); `*2` = proximal phalanx, the longest link
  (~58 mm mesh, 45 mm joint-to-joint); `*3` = middle phalanx (~23.5 mm); `*4` = distal
  phalanx / fingertip with the soft pad (~26 mm). All four finger chains are geometrically
  identical up to X translation, so the four fingers have identical masses and inertias.
  Neighbouring finger centres are 21 mm apart (index x=-9, middle +12, ring +33, pinky +54 mm).
- **Thumb:** `thumbmcp` = CMC/opposition housing at base (x ≈ 0, z ≈ -0.033), `thumb2` =
  metacarpal (long, 46 mm between joints), `thumb3` and `thumb4` = phalanges. The thumb
  chain runs diagonally (-X, -Y, -Z) from the radial base; the opposition joint swings the
  whole thumb about the diagonal axis (-0.57, 0, -0.82), bringing the tip forward (+Y) and
  toward the fingers. `thumb_2` (axis +Y), `thumb_3` and `thumb_4` (diagonal axes) flex it.
- **Joint anchors** are in the base frame and coincide with the `joint.pos` values of the
  source; `hand_structure.json → joints[*].anchor_base_m / anchor_world_m` list all 20.
- **Link lengths (anchor → next anchor):** index/middle/ring/pinky:
  `1→2` 21.4/21.1/21.1/21.1 mm, `2→3` 45.4/46.0/46.0/46.2 mm, `3→4` 23.4/22.0/22.0/22.0 mm,
  `4→tip` 24.4/24.0/24.0/24.0 mm. Thumb: `mcp→2` 21.8, `2→3` 46.1, `3→4` 22.3, `4→tip` 25.8 mm.

No tendons, springs, gears or bearings are modelled: every joint is an ideal 1-DOF hinge
with viscous damping 0 and `armature = 0.01` kg·m² (rotor-inertia approximation).

---

## 5. Degree-of-freedom table (all 20 joints)

Angles in degrees. `qpos` and `dof` addresses are identical (0…19). Axis in base frame.
Ctrl ranges shown are the **source** actuator metadata; the derived sim XML overrides
`thumb_mcp` → [-170, 0] and `index_1` → [-10, 45]. `*` = passive/coupled joint.

| qpos | Joint | Finger | Axis (x, y, z) | Range (°) | Actuator | Source ctrl (°-like) | kp | kv | Coupled |
|---:|---|---|---|---|---|---|---:|---:|---|
| 0 | `index_1` | index | (0, 1, 0) | -10 … 45 | `index_1` | -45 … 45 | 0.5 | 0.1 | — |
| 1 | `index_2` | index | (-1, 0, 0) | 0 … 120 | `index_2` | 0 … 90 | 0.5 | 0.1 | — |
| 2 | `index_3` | index | (-1, 0, 0) | 0 … 110 | `index_3` | 0 … 110 | 0.1 | 0.1 | driver of `index_4` |
| 3 | `index_4` * | index | (-1, 0, 0) | 0 … 110 | — | — | — | — | `= index_3` |
| 4 | `middle_1` | middle | (0, 1, 0) | -45 … 45 | `middle_1` | -45 … 45 | 0.5 | 0.1 | — |
| 5 | `middle_2` | middle | (-1, 0, 0) | 0 … 90 | `middle_2` | 0 … 90 | 0.5 | 0.1 | — |
| 6 | `middle_3` | middle | (-1, 0, 0) | 0 … 110 | `middle_3` | 0 … 110 | 0.1 | 0.1 | driver of `middle_4` |
| 7 | `middle_4` * | middle | (-1, 0, 0) | 0 … 110 | — | — | — | — | `= middle_3` |
| 8 | `ring_1` | ring | (0, 1, 0) | -45 … 45 | `ring_1` | -45 … 45 | 0.5 | 0.1 | — |
| 9 | `ring_2` | ring | (-1, 0, 0) | 0 … 90 | `ring_2` | 0 … 90 | 0.5 | 0.1 | — |
| 10 | `ring_3` | ring | (-1, 0, 0) | 0 … 110 | `ring_3` | 0 … 110 | 0.1 | 0.1 | driver of `ring_4` |
| 11 | `ring_4` * | ring | (-1, 0, 0) | 0 … 110 | — | — | — | — | `= ring_3` |
| 12 | `pinky_1` | pinky | (0, 1, 0) | -45 … 45 | `pinky_1` | -45 … 45 | 0.5 | 0.1 | — |
| 13 | `pinky_2` | pinky | (-1, 0, 0) | 0 … 90 | `pinky_2` | 0 … 90 | 0.5 | 0.1 | — |
| 14 | `pinky_3` | pinky | (-1, 0, 0) | 0 … 110 | `pinky_3` | 0 … 110 | 0.1 | 0.1 | driver of `pinky_4` |
| 15 | `pinky_4` * | pinky | (-1, 0, 0) | 0 … 110 | — | — | — | — | `= pinky_3` |
| 16 | `thumb_mcp` | thumb | **(-0.5708, 0, -0.8211)** | **-170 … 0** | `thumb_mcp` | -45 … 45 → **[-170, 0]** | 0.5 | 0.1 | — |
| 17 | `thumb_2` | thumb | (0, 1, 0) | 0 … 90 | `thumb_2` | 0 … 90 | 0.5 | 0.1 | — |
| 18 | `thumb_3` | thumb | (-0.4695, -0.8191, 0.3296) | 0 … 110 | `thumb_3` | 0 … 110 | 0.1 | 0.1 | driver of `thumb_4` |
| 19 | `thumb_4` * | thumb | (-0.4779, -0.8363, 0.2688) | 0 … 110 | — | — | — | — | `= thumb_3` |

Signature: each finger has **3 actuators**: `*_1` (MCP, axis ±Y — abduction/adduction /
splay), `*_2` (PIP, axis -X — flexion), `*_3` (DIP, axis -X); the passive `*_4` (DIP) mirrors
`*_3`. The thumb: `thumb_mcp` (opposition, diagonal axis), `thumb_2` (flexion about +Y),
`thumb_3` (flexion, diagonal axis), passive `thumb_4 = thumb_3`.

### 5.1 Actuator parameters (identical in source and derived models)

Position servos, `ctrllimited=true`, **gear = 1**, `armature = 0.01` kg·m² on every joint,
damping 0, frictionloss 0. `kp = 0.5 N·m/rad`, `kv = 0.1 N·m·s/rad` for MCP/PIP and thumb
base/metacarpal; **`kp = 0.1 N·m/rad`, `kv = 0.1`** for the DIP drivers (`*_3`, `thumb_3`).
There are no torque limits, no torque sensors and no gravity compensation. The weak kp on
the DIP drivers means gear contact forces can back-drive the distal joints; the hand also
droops slightly under gravity if the base is not fixed / gravity-compensated (we saw
~2–3° passive flexion in free stepping).

### 5.2 Coupling and independence — measured

- Equality: 5 × `mjEQ_JOINT`, `q_follower = 0 + 1·q_driver` (`polycoef=[0,1,0,0,0]`),
  follower = `index_4, middle_4, ring_4, pinky_4, thumb_4`.
- **`mj_forward` residual test** (in tests): setting `index_3 = 30°`, `index_4 = 0°` yields
  `d.efc_pos[0] = 0.5236 rad`; setting `index_4 = index_3` clears it to `< 1e-9`.
- **Dynamic step test** (gravity off, 2 ms step, 2500 steps): commanding `index_3 = 30°`
  moves `index_3` to 32.07° and `index_4` to 32.074° (mismatch 1.1e-5 rad); `index_1`,
  `index_2` and all other fingers move < 0.05°. Commanding `middle_2 = 40°` moves
  `middle_2` to 41.38° with `middle_3/middle_4` passive (< 0.2°) and all other fingers
  < 0.05°. Independence holds kinematically too: flexing one finger's joints moves only
  its own pad in `mj_forward`.
- Therefore effective mobility = 20 − 5 = **15**, matching the 15 motors; there is no
  redundancy and no underactuated *within-chain* free DOF besides the slaved DIP.

---

## 6. Mass, centre of mass and inertia

Compiler values from the source mesh geoms (uniform density); copied exactly into the
derived XML via explicit `<inertial>` (`mass` diff 4e-10 kg, inertia tensor diff < 1e-9).
Collision proxies add **no mass**.

| Part | Mass (g) | Principal inertia (kg·m²) | COM in base frame (mm) |
|---|---:|---|---|
| base | 1598.809 | 6.135e-3, 6.065e-3, 1.022e-3 | (22.11, -78.15, 64.44) |
| finger link1 (×4) | 7.3256 each | 7.14e-7, 6.50e-7, 3.27e-7 | (±, -81.02, -75.66…) |
| finger link2 (×4) | 18.8729 each | 3.50e-6, 3.46e-6, 6.59e-7 | (…, -82.02, -108.29…) |
| finger link3 (×4) | 6.2085 each | 2.67e-7, 2.32e-7, 2.03e-7 | (…, -81.10, -142.99…) |
| finger link4 (×4) | 10.8885 each | 5.94e-7, 5.36e-7, 4.02e-7 | (…, -82.42, -167.24…) |
| thumbmcp | 7.0865 | 6.29e-7, 5.69e-7, 3.26e-7 | (-1.72, -91.72, -31.43) |
| thumb2 | 19.2680 | 3.63e-6, 3.58e-6, 6.89e-7 | (-22.14, -92.84, -42.19) |
| thumb3 | 6.2089 | 2.67e-7, 2.32e-7, 2.04e-7 | (-41.98, -91.80, -70.09) |
| thumb4 | 10.8881 | 5.94e-7, 5.36e-7, 4.02e-7 | (-56.53, -89.81, -89.44) |

- Per-finger mass: index/middle/ring/pinky **43.296 g** each, thumb **43.451 g**.
- Total COM (base frame): (20.90, -78.83, 43.71) mm; world: (20.90, -73.71, 91.17) mm.
- Whole-hand inertia about the total COM: diag(1.221e-2, 1.250e-2, 1.270e-3) kg·m² — the
  base dominates (inertia about its own COM is 6.1e-3, 6.1e-3, 1.0e-3).
- Full inertia frames use non-identity `iquat`; the derived XML preserves them via
  `<inertial ... quat="...">` (the attribute is `quat`, not `iquat`). `hand_structure.json`
  lists each body's `inertia_frame_iquat_wxyz`, COM, mass and inertia.
- Because the links are only 0.2 % of total inertia, the hand's dynamics are dominated by
  the base/arm; finger contact forces are small (a 1 N tip force over a ~0.18 m lever is
  0.18 N·m, far above what kp = 0.5 on a 0.01 kg·m² link can resist, so contacts will
  back-drive the fingers unless the gear is light / friction is low).

---

## 7. Mesh inventory and material design

All 21 STLs are watertight; total 217,971 vertices, 438,494 triangles, 21,926,464 bytes.
`hand_structure.json → bodies[*].mesh` has vertices, triangles, bytes, volume, area, raw-mm
bbox and base-frame bbox per part.

| Part | Verts | Tris | Bytes | Volume (mm³) | Material category |
|---|---:|---:|---:|---:|---|
| base | 88,637 | 177,966 | 8,898,384 | 405,733 | gunmetal |
| `*1` (each of 4) | 4,084 | 8,208 | 410,484 | 4,251 | orange_accent |
| `*2` (each of 4) | 11,163 | 22,438 | 1,121,984 | 9,980 | graphite_polymer |
| `*3` (each of 4) | 5,074 | 10,260 | 513,084 | 2,861 | satin_titanium |
| `*4` (each of 4) | 5,919 | 11,946 | 597,384 | 4,902 | soft_black_rubber |
| thumbmcp | 3,369 | 6,778 | 338,984 | 4,266 | orange_accent |
| thumb2 | 10,734 | 21,580 | 1,079,084 | 9,974 | graphite_polymer |
| thumb3 | 4,760 | 9,632 | 481,684 | 2,861 | satin_titanium |
| thumb4 | 5,511 | 11,130 | 556,584 | 4,902 | soft_black_rubber |

Design language (also applied to MuJoCo materials and GLB PBR factors):

| Category | Hex | Metallic | Roughness | Applied to |
|---|---|---:|---:|---|
| gunmetal | `#555C66` | 0.86 | 0.42 | base housing / palm / wrist |
| satin_titanium | `#C9CDD3` | 0.90 | 0.34 | middle phalanges (`*3`, `thumb3`) |
| graphite_polymer | `#34383F` | 0.05 | 0.72 | proximal phalanges (`*2`, `thumb2`) |
| orange_accent | `#FF6A1A` | 0.35 | 0.42 | knuckle housings (`*1`) and thumb CMC (`thumbmcp`) |
| soft_black_rubber | `#1A1B1D` | 0.00 | 0.93 | distal phalanges / fingertip pads (`*4`, `thumb4`) |

No textures are used; PBR factors are embedded in each GLB. Geometry is preserved
(original triangles, smooth vertex normals generated on export). See §13 for the web
delivery format and `hand_visual_manifest.json`.

---

## 8. Fingertip structures

Each finger terminates in a distal phalanx (`*4`) whose visible rubber tip is a ~17 mm-wide,
flat-ended pad. For contact we model it as a **sphere** (the "tip pad") plus a short
proximal capsule:

| Finger | Pad radius | Pad centre base (m) | Pad centre world (m) | Tip site base | Tip site world |
|---|---:|---|---|---|---|
| index | 8.0 mm | (-0.00900, -0.08341, -0.17106) | (-0.00900, 0.14106, 0.08659) | (-0.00902, -0.08414, -0.17793) | (-0.00902, 0.14793, 0.08587) |
| middle | 8.0 mm | (0.01220, -0.08341, -0.18106) | (0.01220, 0.15106, 0.08659) | (0.01218, -0.08414, -0.18793) | (0.01218, 0.15793, 0.08587) |
| ring | 8.0 mm | (0.03300, -0.08341, -0.17106) | (0.03300, 0.14106, 0.08659) | (0.03298, -0.08414, -0.17793) | (0.03298, 0.14793, 0.08587) |
| pinky | 8.0 mm | (0.05400, -0.08341, -0.16106) | (0.05400, 0.13106, 0.08659) | (0.05398, -0.08414, -0.16793) | (0.05398, 0.13793, 0.08587) |
| thumb | 9.2 mm | (-0.05677, -0.08673, -0.09353) | (-0.05677, 0.06353, 0.08327) | (-0.06044, -0.08273, -0.09891) | (-0.06044, 0.06891, 0.08727) |

- **Tip site** = centroid of the distal-most 3 mm slab of the distal mesh (fingers:
  `z ≤ z_min + 3 mm`; thumb: `t ≥ t_max - 3 mm` along the distal link axis from `thumb_4`).
  This is the geometric fingertip point used for workspace reporting.
- **Pad centre** = the contact-sphere centre: 8.0 mm (9.2 mm thumb) behind the distal
  extreme along the distal axis. The sphere is tangent to the real tip extreme
  (tangency error 0.000 mm), sits inside the lateral silhouette and is the primary contact
  for grasp IK and physics.
- Thumb tip is a larger, rounder pad: the thumb4 mesh is 28.7 mm wide; its pad sphere is
  9.2 mm radius and covers 100 % of the distal 3 mm slab in projection.
- The pad sphere intentionally does **not** enclose the flat corners of the 17 mm finger
  tip: its radius is 8.0 mm vs a 10.3 mm tip-face corner radius (77.5 %), i.e. the rubber
  corners stay ~2.5 mm outside the proxy. This keeps contacts at the pad centre and avoids
  a fat bulb pushing the fingers apart.

### 8.1 Tip-site defect in the source model

- Source XML: `<site name="index_tip" pos="0 -0.012 -0.015">`, same for `middle_tip`,
  `thumb_tip`; ring/pinky have none. Because body frames coincide with the base frame and
  sites are expressed in the body frame, all three sites sit at the **base origin** area
  (base-frame (0, -0.012, -0.015) → world (0, -0.015, 0.158)) — 12.5 cm (thumb) to 17 cm
  (index) from the true tips, and all three coincide at rest.
- Derived sim/visual XML: five corrected `*_tip` sites plus five `*_pad` sites on the
  distal bodies; `base_origin` site added for reference. `hand_structure.json →
  tip_sites.declared_in_source` keeps the original values and marks `site_valid: false`.
- The original `CRAFT-hand-MJCF/craft_hand.xml` is untouched — always use the derived XML
  (or the `*_tip`/`*_pad` values in the JSON) for IK/workspace.

---

## 9. Workspace calculations

Method: sample the **pad centre** forward kinematics in the mounted world frame over the
joint ranges (`q4 = q3`; uniform grids: fingers 9×10×12 = 1,080 samples; thumb 18×10×12 =
2,160 samples). Reported envelope is the axis-aligned bbox of pad centres and the convex
hull volume; distances are from the mount point (0, -0.03, 0.17). The grids are
independent per finger and include self-colliding configurations, so the envelope is a
reach upper bound, not a collision-free workspace. Distal link length ≈ 24–26 mm means the
pad centre sits ~7–9 mm behind the tip site; tip-site reach is ~10 mm further.

| Chain | World X range (mm) | World Y range (mm) | World Z range (mm) | Extent (mm) | Hull volume (L) | Distance from mount (mm) |
|---|---|---|---|---|---:|---|
| index | -81.7 … 24.5 | -9.0 … 140.9 | 2.5 … 86.6 | 106 × 150 × 84 | 0.567 | 101.3 … 204.7 |
| middle | -60.5 … 84.8 | 27.3 … 151.1 | 2.9 … 86.6 | 145 × 124 × 84 | 0.556 | 130.5 … 212.2 |
| ring | -39.7 … 105.7 | 17.3 … 141.1 | 2.9 … 86.6 | 145 × 124 × 84 | 0.556 | 128.7 … 209.5 |
| pinky | -18.7 … 126.7 | 7.3 … 131.1 | 2.9 … 86.6 | 145 × 124 × 84 | 0.556 | 130.6 … 212.4 |
| thumb (full range) | -98.5 … 83.1 | -51.8 … **99.8** | -26.3 … 105.6 | 182 × 152 × 132 | **1.101** | 93.2 … 202.5 |
| thumb, hypothetical 45° cap | -98.5 … 2.0 | -51.8 … **75.3** | 6.8 … 83.3 | 101 × 127 × 76 | 0.325 | 111.3 … 178.0 |

- **Rest aperture:** thumb–index pad distance 91.1 mm; thumb–middle 111.5 mm.
- The index workspace reaches the least in X (its MCP range is only -10…45°, vs ±45° for
  the other fingers) and the thumb reaches the most volume because its base joint sweeps
  170°.
- **Thumb opposition is the critical reach:** with full range the pad reaches world
  y = 99.8 mm (the gear-contact zone is y ≈ 84–118 mm for our poses) and z down to
  -26.3 mm; a 45° cap stops at y = 75.3 mm, short of the 17T/31T rim contact. See §1.1(2)
  for the precise `ctrlrange` semantics.
- Workspace samples are kinematic only; no joint torque limits, no self-collision, no
  table contact (table z = 0; at full curl the pad centre can go to ~2.5 mm and the
  rubber bottom slightly below z = 0 — that is why the presets avoid full curl).
- Individual finger hull volumes are ~0.56 L; thumb 1.10 L. Convex hulls overestimate
  reachable volume where the chain is non-convex; they are for scale comparison only.

---

## 10. Grip capability assessment

### 10.1 Three-finger precision (tripod) with thumb opposition — supported

Target: thumb + index + middle pads tangent to a gear's top rim circle; ring and pinky
splayed to +X and curled clear. Contact azimuths are measured in world XY from the gear
centre; pad centres sit at the top-edge contact radius `R + sqrt(r_pad² − (z_pad − 0.020)²)`.

| Gear | Contact azimuths (thumb / index / middle) | Pad centres world (m): thumb; index; middle | Pad-to-rim clearance (mm): thumb / index / middle |
|---|---|---|---|
| 17T (R = 19 mm) | 270° / 150° / 30° | (0.0112, 0.0714, 0.0251); (-0.0101, 0.1109, 0.0246); (0.0342, 0.1108, 0.0246) | **-0.06 / +0.05 / +0.09** |
| 31T (R = 33 mm) | 240° / 150° / 30° | (-0.0086, 0.0562, 0.0240); (-0.0224, 0.1117, 0.0245); (0.0463, 0.1118, 0.0246) | **-0.00 / +0.01 / 0.00** |

- Clearances are `distance(pad centre, cylinder rim) − pad radius`: 0 = tangent, positive
  = gap, negative = overlap. Both grasps are tangent within 0.1 mm.
- **17T:** thumb approaches from the near side (270°); its tip sits at the gear's near
  rim top edge; index and middle straddle the far-left/far-right rim. The tripod contact
  points are 120° apart. Material contact in MuJoCo: only `col_thumb4_pad ↔ gear` at
  -0.06 mm (index/middle are 0.05–0.09 mm above tangent, i.e. just barely not registering;
  they close the remaining sub-0.1 mm under gravity/servo error). **No link–gear contact.**
- **31T:** the thumb approaches from the left (240°) because a 270° approach forces the
  chunky thumb4 link through the 66 mm gear body; with 240° the tripod contact points are
  90°/120°/150° apart (still surrounding the centre) and the MuJoCo scene has only the
  intended pad contact plus a **0.09 mm thumb4-capsule graze** on the rim. The thumb is
  tangent at -0.00 mm. This pose uses `thumb_2 = 75.5°` (not at its limit) and `thumb_3 =
  69.4°`.
- **Pre-grasps** hold the pads ~20 mm above contact height with ~18–24 mm radial clearance
  and make **zero** gear or table contacts: 17T pre-grasp clearances 18.1 / 22.0 / 22.0 mm;
  31T pre-grasp 20.0 / 23.7 / 23.7 mm.
- **MuJoCo contact check** (table + a cylinder of the gear's rim radius, 10 mm thick,
  z 0.010–0.020, included sim hand): at the two `grasp_*` presets the only contacts are
  gear↔pad (and the 0.09 mm thumb4-capsule graze for 31T); at `rest`, `open`, both
  `pre_grasp_*` and `pinch` there are **zero contacts**. At all 7 presets there are
  **zero self-contacts** among the 25 proxy geoms. See `tests/test_hand_structure.py`.

**Assessment:** a stable, symmetric 3-finger tripod on both gears is geometrically
supported with the derived model; 38 mm is comfortably inside the hand's aperture and
66 mm is near the comfortable limit (index/middle splay ~30° and thumb at ~-92° with fingers
flexed). A 66 mm gear leaves little margin: the index and middle links pass close to the
gear and the thumb's distal link grazes the rim. Grip security in physics will depend on
contact friction (`μ ≥ 1` recommended for rubber-on-metal), servo stiffness (DIP kp = 0.1 is
soft) and whether the gear is fixed/light. The thumb is the limiting chain; the 31T pose
uses `thumb_2 = 75.5°` and `thumb_3 = 69.4°`, leaving 14.5° and 40.6° of headroom.

### 10.2 Thumb–index pinch — supported

`pinch` preset: thumb pad (0.0011, 0.0826, 0.0297), index pad (0.0020, 0.1007, 0.0300);
centre separation **18.13 mm**, surface gap **0.93 mm** (pad radii 9.2 + 8.0 mm). Thumb
opposition -119.17°, thumb_2 58.82°, thumb_3 40.19°; index q1 = -9.99° (at its MCP limit),
q2 = 20.02°, q3 = 47.99°. Middle, ring and pinky are splayed +X and curled clear. Pad
bottom z = 0.0205 m, so there is ~20 mm table clearance under the pinch for a small part.
This is a tip-to-tip pad pinch (facing spheres), not a lateral/key pinch.

### 10.3 What the hand cannot do / limitations

- **Underactuation:** 4 joints per finger, 3 motors; DIP is slaved 1:1 to PIP. The finger
  cannot wrap independently around a gear tooth or conform to a curved rim; the whole
  distal segment is a rigid two-link chain with a fixed DIP/PIP ratio. The thumb has 3
  motors and `thumb_4 = thumb_3`; there is no independent thumb CMC abduction/adduction or
  palmar abduction beyond `thumb_mcp`'s single diagonal axis.
- **No tendons / soft joints:** the model is rigid hinges + position servos. There is no
  tendon routing, no series elasticity, no joint compliance, no friction/backlash model,
  no torque saturation. `armature = 0.01` is the only rotor inertia; stiffness is fixed by
  `kp` (0.5 / 0.1), damping by `kv = 0.1`. Link3 (DIP driver) `kp = 0.1` is weak — gear
  contact can back-drive the fingertip.
- **No tactile / force sensing:** rigid-body contact only; no pressure, slip or force
  feedback. A real grasp controller would need the pad contact forces from `d.contact`
  or additional sensors.
- **Collision approximation:** the source used convex-hull mesh collision on all 438k
  triangles (raw base = 88.6k verts / 178k tris); we replace it with 20 capsules + 5
  spheres (see `HAND_COLLISION_PROXY.md`). Proxies cover 81–93 % of finger link vertices
  and 78.6 % of thumb4; flat rubber corners lie outside the pad sphere; base and wrist are
  excluded. Tooth-level contact is not modelled (the gear is a rim cylinder in tests).
- **Thumb–index interference:** at rest, the source thumb swings into the index mesh at
  about -93° (mesh collision), which is why the original model cannot demonstrate full
  opposition with a straight index finger; our grasp poses flex index/middle, leaving
  clearance. Proxy-vs-proxy rest gaps are ≥ 1.18 mm (middle2–ring2).
- **Base and wrist** are not collision-enabled; the palm cannot push against the table
  or a gear unless the optional `col_base_palm` box is added.
- **Table:** poses are verified against a plane at z = 0; the lowest pad bottom at a preset
  is 0.0159 m (17T grasp); at full curl the kinematic pad centre can reach z = 2.5 mm and
  the pad sphere would intersect a z = 0 table.
- **Gear datum:** contacts assume the gear rim top at z = 0.020 and centre at the values in
  §3.3; shift the mount z by -dz or re-solve for other gear heights. A real gear with
  teeth/hub will contact earlier than the ideal cylinder.

---

## 11. Recommended grip presets

`hand_poses.json` is authoritative: `ctrl_deg` (15 values, order below), `qpos_deg` (20
values), pad/tip world positions, contact clearances, FK-checked. Send `data.ctrl =
deg2rad(ctrl_deg)` or set `qpos = deg2rad(qpos_deg)`; followers `*_4` copy `*_3`.

**Actuator order:** `index_1, index_2, index_3, middle_1, middle_2, middle_3, ring_1, ring_2,
ring_3, pinky_1, pinky_2, pinky_3, thumb_mcp, thumb_2, thumb_3`
**qpos order:** `index_1..4, middle_1..4, ring_1..4, pinky_1..4, thumb_mcp, thumb_2..4`.

| Preset | Description | ctrl_deg (15) |
|---|---|---|
| `rest` | neutral, q = 0 | 0,0,0, 0,0,0, 0,0,0, 0,0,0, 0,0,0 |
| `open` | fanned flat hand (index +8°, ring -8°, pinky -16° MCP) | 8,0,0, 0,0,0, -8,0,0, -16,0,0, 0,0,0 |
| `pre_grasp_17T` | tripod above 17T, pads 37–38 mm from axis, ~20 mm high | 8.0,5.6,45.1, -25.0,6.5,47.1, -40,80,100, -40,80,100, -117.1,82.9,80.5 |
| `grasp_17T` | tripod on 17T rim, azimuths 270/150/30 | 0.9,32.6,23.7, -19.4,30.5,32.4, -40,80,100, -40,80,100, -115.4,77.2,56.7 |
| `pre_grasp_31T` | tripod above 31T, pads ~50 mm from axis, ~20 mm high | 16.3,4.9,41.6, -32.4,6.8,39.2, -40,80,100, -40,80,100, -82.4,64.7,87.4 |
| `grasp_31T` | tripod on 31T rim, azimuths 240/150/30 | 10.3,37.0,15.5, -28.2,34.6,21.1, -40,80,100, -40,80,100, -92.1,75.5,69.4 |
| `pinch` | thumb–index tip pinches (0.93 mm gap) | -9.99,20.02,47.99, -45.0,70.0,100.0, -40,80,100, -40,80,100, -119.17,58.82,40.19 |

Integration notes:
- `ring_1 = pinky_1 = -40°` splays ring/pinky outward (+X) and `q2/q3 = 80°/100°` curls
  them clear of the thumb/gear; this was chosen by search specifically because a naive
  inward tuck collides with the thumb (pre-grasp 17T) or casts the middle link into ring
  (31T). In `pinch`, middle is also splayed to -45° / 70° / 100° for the same reason.
- All presets: ctrl within derived ctrlrange (degree-like), qpos within joint ranges,
  `q4 = q3`, fingertips above the table, zero self-contacts. Gear presets: pad-to-rim
  tangent within 0.1 mm.
- `rest`/`open` pads are 74 mm above the table; pre-grasp pad bottoms are 16.3 mm above
  table; grasps 15.9–16.3 mm; the same gear at z 0.010–0.020 fits under all of them.
- For a smooth approach, interpolate `ctrl_deg` from pre-grasp to grasp in joint space
  (linear or min-jerk); the two poses share the same splay/tuck, so only the thumb,
  index and middle move. Clearance at pre-grasp is ~10 mm radial / ~20 mm vertical.

---

## 12. Derived simulation model (`craft_hand_sim.xml`)

- **Include-safe:** no `<mesh>`, no external asset files, no `<option>`, no default
  classes; only `<compiler angle="degree">`, `<worldbody>` (base mounted at the target
  transform), `<contact>` (same 20 adjacent-body exclusions as source), `<equality>` (5
  coupling constraints), `<actuator>` (15 position servos). Include from a main MJCF whose
  compiler angle is degree: `<include file="assets/hand/craft_hand_sim.xml"/>` (verified
  from workspace root and from a subdirectory).
- **Collision = 25 proxy geoms** named `col_<body>_cap` (capsules) and `col_<body>_pad`
  (spheres on the five distal bodies). No base geom. Visual meshes are **not** in the sim
  XML (keeps it include-safe and fast); use `craft_hand_visual.xml` or `preview_scene.xml`
  for MuJoCo rendering, and the web GLBs for Three.js.
- **Exact physics:** explicit `<inertial pos mass diaginertia quat>` copies each body's
  source mass/COM/inertia frame; total mass 1.815443 kg. Joint anchors, axes, ranges, qpos
  order, equality and actuator gains match the source (tests assert parity).
- **Sites:** corrected `*_tip`, `*_pad`, `base_origin`.
- **Actuator metadata:** degree-like `ctrlrange` normalised to joint ranges (thumb_mcp
  [-170,0], index_1 [-10,45]); `data.ctrl` in radians. (MuJoCo clamps `data.ctrl` to
  `ctrlrange`; the normalised ranges allow the full intended commands.)
- **Contact parameters** are not set on the proxies (MuJoCo defaults). Recommended scene
  settings for rubber-on-metal gear contact: `friction = [1.0, 0.02, 0.001]`,
  `solref = [0.01, 0.7]`, `solimp = [0.9, 0.95, 0.001]`, `condim = 4`, timestep 2 ms.
  Check your gear-body mass/inertia: the hand is much heavier (1.8 kg incl. base, 0.22 kg
  fingers), so a light gear will be pushed rather than the fingers deflecting.
- Contact excludes: 20 pairs, same as source: base↔`*1`, `*1↔*2`, `*2↔*3`, `*3↔*4` for
  all fingers, plus base↔thumbmcp and thumb chain pairs. All other pairs (including
  thumb↔finger, finger↔finger, link↔gear) collide.

---

## 13. Web visual delivery (GLBs + manifest)

`assets/hand/hand_visual_manifest.json` is authoritative; 24 GLBs, 36.4 MB total, 5 PBR
metallic–roughness materials (no textures), smooth vertex normals, geometry preserved.

| File | Frame | Use |
|---|---|---|
| `web/hand_rest_mounted.glb` | lead's workcell world frame (mount baked) | drop-in static rest hand for Three.js |
| `web/hand_rest.glb` | base rest frame | static hand if you apply the mount yourself |
| `web/hand_rig.glb` | base-frame hierarchy, 21 nodes named = body names | **posable**: node.translation = joint anchor relative to parent, rest rotation identity; set `node.quaternion.setFromAxisAngle(axis, q)` with q = qpos in radians (manifest `parts[*].axis/qpos_adr`); put the mount on the root `base` node (translation [0,-0.03,0.17], quat [0.7071,0.7071,0,0]) |
| `web/parts/<body>.glb` | pivot-local: vertices = base-rest − joint anchor | alternative per-part loading; apply own hierarchy/mount |

Manifest fields: `materials` (hex, linear baseColorFactor, metallic, roughness, MuJoCo
rgba), `material_assignment` (body → category), `parts` (body, parent, joint, qpos_adr,
pivot_base_m, axis, range_deg, material, color, glb path, vertex/triangle counts, source
STL, scale), `combined`, `coordinate_frames`, `threejs_usage`, `mount`, `license`.
STL fallback: raw STL is in mm; scale 0.001 and map `(x,y,z) → (x,-z,y)` to base frame;
then apply pivot/mount transforms; STL carries no material/normals.

Preview assets: `hand_preview.png` (mounted rest pose, both gear stand-ins),
`hand_poses_preview.png` (open / pre-grasp 17T / grasp 17T / pre-grasp 31T / grasp 31T /
pinch), `hand_collision_debug.png` (capsule+pad proxy skeleton). MuJoCo viewer:
`python -m mujoco.viewer --mjcf=assets/hand/preview_scene.xml` (visual meshes shown,
proxy group 3 hidden by default; set `geomgroup[3]=1` / `geomgroup[2]=0` to inspect
proxies).

---

## 14. Verification & reproduction

- **Mesh↔frame:** base-frame STL vertices vs compiled MuJoCo mesh geometry at rest: max
  abs error < 1e-8 m (all 21 parts).
- **Model parity:** source vs `craft_hand_sim.xml`: bodies 22, nq/nv 20, nu 15, neq 5;
  mass diff 4e-10 kg; inertia tensor diff < 1e-9; joint pos/axis/range/adr identical;
  actuator names/joints/gains identical; ctrlranges equal except the two normalised ones.
- **Kinematics:** per-finger pad FK in `hand_poses.json` re-derived in tests (tol 0.1 mm);
  workspace samples; tip-site placement vs distal mesh slabs (< 1 mm); pad tangency 0.000 mm.
- **Coupling/independence:** `mj_forward` equality residuals and 2500-step dynamics tests
  (§5.2); per-finger kinematic independence exact to 1e-9 m.
- **Proxies:** AABB overhang ≤ 1.57 mm, uncovered ≤ 1.7 mm; coverage and pad metrics in
  `HAND_COLLISION_PROXY.md`; rest gap min 1.18 mm.
- **Presets:** ranges/coupling/FK/table/self-contact/gear-contact checks, plus gear
  cylinder scene tests (grasp contact, pre-grasp free).
- **Web:** GLB files exist/reload; rig hierarchy, node names, materials and normals
  asserted.
- **Run:** `.venv\Scripts\python.exe -m pytest tests/test_hand_structure.py -q` → **20 passed**.
- **Rebuild everything:** `.venv\Scripts\python.exe tools/build_hand_assets.py`
  (~40 s; `--skip-glb`, `--skip-preview` optional). Deterministic except file mtimes.

### Appendix — files owned by this audit

`assets/hand/hand_structure.json`, `assets/hand/hand_collision_proxies.json`,
`assets/hand/hand_poses.json`, `assets/hand/hand_visual_manifest.json`,
`assets/hand/craft_hand_sim.xml`, `assets/hand/craft_hand_visual.xml`,
`assets/hand/preview_scene.xml`, `assets/hand/web/**`, `assets/hand/hand_*.png`,
`tools/build_hand_assets.py`, `tests/test_hand_structure.py`,
`docs/ROBOT_HAND_MECHANICAL_DESIGN.md`, `docs/HAND_COLLISION_PROXY.md`.
`assets/hand/CRAFT-hand-MJCF/**` is unmodified upstream.
