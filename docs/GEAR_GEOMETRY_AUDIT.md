# Gear Geometry Audit — Parametric Involute Spur Pair (Z1 = 17, Z2 = 31)

**Task:** task-2 · **Owner:** gear-cad · **Status:** delivered; 21/21 asset tests pass; generator deterministic
**Date:** 2026-12-25 · **Generator:** `tools/generate_gears.py` v1.0.0 (single source of truth)
**Companion document:** [GEAR_COLLISION_DESIGN.md](GEAR_COLLISION_DESIGN.md) · **Machine-readable record:** `assets/gears/gear_spec.json`

---

## 0. TL;DR

| Item | Value |
|---|---|
| Pair | external involute spur gears, Z1 = 17 (drive pinion), Z2 = 31 (driven) |
| Module / pressure angle / profile shift | m = 2.000 mm / α = 20.000° / x = 0 (standard full depth, ISO-53-style basic rack) |
| Addendum / dedendum / clearance | 1.00 m = 2.000 mm / 1.25 m = 2.500 mm / c = 0.500 mm |
| Centre distance | a = m(Z1+Z2)/2 = **48.000 mm** exactly (zero shift, standard centre distance) |
| Face width | 10.000 mm (z ∈ [−5, +5] mm); visual hub z ∈ [−7, +7] mm; web z ∈ [−1.8, +1.8] mm |
| Pitch / base / tip / root diameter | Z17: Ø34.000 / Ø31.950 / Ø38.000 / Ø29.000 mm · Z31: Ø62.000 / Ø58.261 / Ø66.000 / Ø57.000 mm |
| Bore (keyed, +X) | Z17: Ø5.200 mm (keyway 2.0 × 1.0) · Z31: Ø6.200 mm (keyway 2.0 × 1.0); nominal shafts 5.0 / 6.0 mm → 0.10 mm radial clearance |
| Backlash | 0.040 mm circular thinning **per flank** at the pitch circle → s_pitch = 3.06159 mm (nominal 3.14159); pair j_t = 0.160 mm circumferential, j_n = 0.15035 mm normal |
| Contact ratio εα | **1.58777** (path of contact 9.37461 mm / base pitch 5.90426 mm) |
| Undercut | Z1 = 17 is 0.097 teeth below the sharp-cutter limit 17.097, but the 0.38 m rounded rack tip yields **no undercut** (involute starts at r_j = 15.97481 mm ≈ rb = 15.97477 mm); Z2 clear. See §5. |
| Phase | local tooth k at θk = 2πk/Z; **gear1 yaw 0°** → tooth 0 on +X; **gear2 yaw = π − π/31 = 174.193548°** → valley 0 on 180° (toward gear1); θ2 = yaw2 − (17/31)·θ1. See §6. |
| Visual mesh | STL: multi-shell watertight, 24,524 tris (Z17) / 39,784 tris (Z31); GLB: 9 / 10 named meshes + PBR metal, vertex normals; metres |
| Collision | 41 pieces (17 tooth + 24 ring) / 55 pieces (31 tooth + 24 ring) = **96 convex STLs**; all convex, watertight, tiled; see collision design doc |
| Verification | `assets/gears/gear_geometry_verification.png` (6-panel plate); `collision_study.json`; `mujoco_smoke/smoke_result.json`; 21 tests pass |
| Determinism | two consecutive full runs → all 106 files under `assets/gears/` byte-identical (SHA-256) |

---

## 1. Scope, ownership and reproducibility

Owned / written by this task:

- `tools/generate_gears.py` — parametric generator, 2D meshing study, verification plate, MuJoCo smoke test, spec writer
- `assets/gears/` — `gear_z17.stl`, `gear_z17.glb`, `gear_z31.stl`, `gear_z31.glb`, `gear_spec.json`, `collision_study.json`, `gear_geometry_verification.png`
- `assets/gears/collision/` — 96 convex STL pieces (`gear_z{17,31}_tooth_NN.stl`, `gear_z{17,31}_ring_NN.stl`)
- `assets/gears/mujoco_smoke/` — `gear_pair.xml`, `gear_pair_loaded.xml`, `smoke_result.json`
- `docs/GEAR_GEOMETRY_AUDIT.md` (this file), `docs/GEAR_COLLISION_DESIGN.md`
- `tests/test_gear_geometry.py` — 21 asset-level tests

Not touched: `simulation/`, `web/`, `assets/hand/`, `assets/polyhaven/`, `assets/manifest.json`, other docs. Nothing committed or pushed.

```powershell
# full regeneration (visual + collision + study + render + MuJoCo smoke + spec), ~15 s
.venv\Scripts\python.exe tools\generate_gears.py
# partial modes
.venv\Scripts\python.exe tools\generate_gears.py --only visual
.venv\Scripts\python.exe tools\generate_gears.py --only collision
.venv\Scripts\python.exe tools\generate_gears.py --only study      # study + render + smoke + spec, reusing assets
.venv\Scripts\python.exe tools\generate_gears.py --skip-mujoco --skip-render
# verification tests
.venv\Scripts\python.exe -m pytest tests/test_gear_geometry.py -q
```

The generator uses **no randomness and writes no wall-clock data** into any asset (timing values are printed to the console only). Regenerating twice produces byte-identical STL, GLB, PNG, XML and JSON files — verified over all 106 files.

---

## 2. Coordinates, units and conventions

- **Frame:** right-handed Cartesian; gear axis = +Z; bore along Z; all gears centred on z = 0. Local tooth 0 is centred on **+X** (polar angle 0).
- **Rotation:** right-handed, **CCW positive about +Z** in the XY plane. World transform: `p_world = Rz(q + yaw) · p_local + [x0, y0, 0]`.
- **Units:** all generator internals and every `_mm` / `_deg` field are millimetres / degrees. **STL, GLB, collision STL vertices and all `*_m` / `position_in_gear_frame_m` / hull-vertex fields are metres.** The verification plate is drawn in mm (labelled).
- **Gear order:** gear 1 = 17T pinion at the origin, yaw 0; gear 2 = 31T gear at (0.048, 0, 0), yaw 174.193548°.
- **Tooth index:** k = 0…Z−1, local centre θk = 2πk/Z; tooth 0 is on +X. Valley centres are halfway between teeth: θk + π/Z.

---

## 3. Tooth geometry — closed-form definition

All flank geometry is exact involute; the root fillet is the exact trochoid envelope of the rounded basic-rack cutter tip; the tip is chamfered; nothing is a spline approximation.

### 3.1 Reference radii

| Quantity | Formula | Z17 | Z31 |
|---|---|---|---|
| Reference pitch radius r | mZ/2 | 17.000000 mm | 31.000000 mm |
| Base radius rb | r cos α | 15.974775 mm | 29.130471 mm |
| Tip radius ra | r + ha*·m | 19.000000 mm | 33.000000 mm |
| Root radius rf | r − hf*·m | 14.500000 mm | 28.500000 mm |
| Base pitch pb | π m cos α | 5.904263 mm | 5.904263 mm |
| Angular pitch | 2π/Z | 21.176471° | 11.612903° |

### 3.2 Involute flank and tooth thinning

With δ = **0.040 mm per flank** (circular arc length at the reference pitch circle), the circular tooth thickness at the pitch circle is

```
s_ref = π m / 2 − 2δ = 3.141592654 − 0.080 = 3.061592654 mm
```

The tooth half-angle at radius r (involute branch, r ≥ rb) is

```
ψ(r) = π/(2Z) − δ/r + inv(α) − inv(α_r),     α_r = arccos(rb/r),     inv(x) = tan x − x
```

The tooth k spans polar angles θk ± ψ(r) on the involute; the right (CCW) flank is θk + ψ(r). The generator solves the inverse involute (tan α_r − α_r = y) with a deterministic Newton iteration (40 iterations, bracketed initial guess), so the profile is evaluated directly from the closed form.

Tooth thickness at any radius: `s(r) = 2 r ψ(r)`. At the tip:

| | Z17 | Z31 |
|---|---|---|
| s at pitch circle | 3.061593 mm | 3.061593 mm |
| s at tip circle (full addendum) | 1.258746 mm | 1.395472 mm |
| s at base circle | 3.353144 mm | 3.745299 mm |
| s at root corner (r = rf) | 5.071383 mm | 5.466263 mm |
| ψ at pitch / base / root corner | 5.1593° / 6.0133° / 10.0196° | 2.8293° / 3.6833° / 5.4946° |
| ψ at tip (full / chamfered face) | 1.8979° / 2.7456° | 1.2114° / 1.6170° |

**Backlash convention (exact).** δ = 0.04 mm is the *circular-arc* thinning of *each flank* at the *reference pitch circle* (not normal, not diametral). Each gear loses 2δ = 0.08 mm of tooth thickness at the pitch circle. For the pair:

```
j_t = 4δ = 0.160000 mm   (circumferential backlash at the pitch circle)
j_n = j_t cos α = 0.150351 mm   (normal backlash, along the line of action)
```

Equivalent angular play: gear 2 fixed → gear 1 can rotate 2·(j_t/2)/r1 = 0.539254°; gear 1 fixed → gear 2 can rotate 2·(j_t/2)/r2 = 0.295720° (±0.147860° from the symmetric pose).

### 3.3 Root fillet — rack-generated trochoid

The root is not a drawn arc; it is the **exact envelope of the ISO-53-style basic rack tip corner** (tip radius ρ = 0.38 m = 0.76 mm, cutter addendum 1.25 m = 2.5 mm), rolled against the gear. Rack coordinates (u, v), pitch line v = 0, cutter tooth centred at u = 0, flank half-thickness at pitch u0 = πm/4 + δ = 1.610796 mm (this includes the thinning, so the cutter cuts the widened space). The rounded tip centre is

```
vc = −hf + ρ = −1.740000 mm
uc = u0 − hf tan α + ρ tan α − ρ sec α = 0.168713 mm
```

The corner arc is `q(φ) = (uc + ρ cos φ, vc + ρ sin φ)`, φ ∈ [−α, −π/2]. Its envelope in the gear frame (rack rolls with `rθ`; `φ` chosen so the envelope tangent matches the arc tangent) is

```
r·θ_roll(φ) = uc − vc·cot φ
p(φ) = R(−θ_roll) · [ uc + ρ cos φ − r·θ_roll,   r + vc + ρ sin φ ]ᵀ
```

rotated so the generated flank belongs to the tooth centred at 0. At φ = −α the envelope joins the involute; at φ = −π/2 it meets the root circle at r = rf.

| Junction | Z17 | Z31 |
|---|---|---|
| Involute start radius r_j | 15.974809 mm (≈ rb, +0.000034 mm) | 29.516035 mm (above rb = 29.130471 mm) |
| Junction half-angle ψ_j | 6.013263° | 3.601483° |
| Flag `tangent_to_involute_at_junction` | true | true |

For Z17 the rounded tip consumes the lowest 0.000034 mm of the theoretical involute; the junction is effectively on the base circle. For Z31 the rack flank ends (rounded corner begins) at r_j = 29.516 mm, so the involute starts above the base circle and the trochoid bridges 28.5 → 29.516 mm. This is the physically correct rack-generated profile.

Root arc (bottom of the tooth space): half-angle = π/Z − ψ_root; width at root circle: **0.2878 mm** (Z17) / **0.3102 mm** (Z31). The root circle is the bottom of the gap only; under the teeth the material is continuous to the bore.

### 3.4 Tip chamfer

Both tooth end faces carry a **45° bevel**: tip radius is ra for |z| ≤ 4.55 mm and decreases linearly to ra − 0.45 mm at z = ±5.00 mm. This shortens the tooth (conical tip land) and slightly widens the tip arc at the face (ψ_a from 1.8979° to 2.7456° on Z17, 1.2114° to 1.6170° on Z31). Axial chamfer length = radial shortening = 0.45 mm. Measured on the exported STL: max tip radius at z = ±5.0 is 18.550 / 32.550 mm; at z = ±4.55 it is 19.000 / 33.000 mm. Collision tooth prisms intentionally use the un-chamfered nominal ra (conservative; see §10 and collision doc).

---

## 4. Contact ratio and meshing

Standard full-depth, zero profile shift, nominal centre distance. Base pitch pb = π m cos α = 5.904263 mm.

```
path of approach = sqrt(ra2² − rb2²) − r2 sin α = 15.50534 − 10.60262 = 4.902718 mm
path of recess   = sqrt(ra1² − rb1²) − r1 sin α = 10.28623 −  5.81434 = 4.471890 mm
path of contact  = 9.374608 mm
εα = 9.374608 / 5.904263 = 1.587769
```

εα = **1.58777 > 1**: at least one tooth pair is always in contact; 58.8 % of the cycle has two pairs. Checked independently in `test_contact_ratio_independent` from the exported tip/base radii.

Tip/root clearance at deepest engagement (one tooth pointing along the line of centres, the mating gear's gap centred there):

| Case | Tip corner radius from root centre | Tip corner offset from gap centre | True gap half-angle | True clearance/flank | Trimmed-hull clearance/flank |
|---|---|---|---|---|---|
| Z31 tip in Z17 root | 15.0236 mm | 2.6617° | 3.8051° | **0.2998 mm** | 0.5038 mm |
| Z17 tip in Z31 root | 29.0172 mm | 1.2426° | 1.8999° | **0.3329 mm** | 0.3901 mm |

Geometric radial clearance = a − ra2 − rf1 = a − ra1 − rf2 = 48 − 33 − 14.5 = 48 − 19 − 28.5 = **0.500 mm** in both directions. The true profiles clear each other by ~0.30–0.33 mm per flank at the deepest point in addition to the radial clearance.

---

## 5. Undercut check (Z1 = 17, α = 20°)

Sharp-cutter criterion: `z_min = 2 ha* / sin²α = 2 / sin²20° = 17.097264`. Z1 = 17 is **0.097 teeth below** this classic limit; Z2 = 31 has +13.90 teeth margin, so only the pinion is marginal.

The generator does not use a sharp rack tip: the standard basic-rack tip radius ρ = 0.38 m = 0.76 mm is used. Its trochoid envelope (derived in §3.3) meets the involute at **r_j = 15.974809 mm vs rb = 15.974775 mm**, i.e. at the base circle, with a tangent junction. The trochoid never cuts below the active involute above r_j; the generated pinion is therefore **not undercut** in the classical sense — it is the rounded-tip rack-generated profile at the limit, with a full, intact involute from the base circle to the tip. The root fillet is deeper than a radial line would be, giving a small root stress concentration typical of a 17T pinion; a high-torque design could apply a small positive profile shift (x1 ≈ +0.2, x2 = −0.2 at the same 48 mm centre distance) or increase Z1. These were **not** applied because the task fixes x = 0 addendum/dedendum and 48.000 mm centre distance.

Verification: `test_undercut_check` checks the limit, the margin and the junction radii; the profile table for Z17 shows the fillet spans r = 14.500 → 15.9748 mm and the involute 15.9748 → 19.000 mm.

---

## 6. Phase contract (gears 1 & 2)

### 6.1 Local profile

```
tooth centres:  θk = 2πk/Z,          k = 0…Z−1
valley centres: θk + π/Z
right flank:    θk + ψ(r);   left flank: θk − ψ(r);   ψ(r) as in §3.2
```

### 6.2 Placement and yaw

- **Gear 1 (17T, drive):** origin (0, 0, 0), **yaw1 = 0**. Tooth 0 is centred on +X; since gear 2 is at +X, a gear-1 tooth points at gear 2.
- **Gear 2 (31T, driven):** origin **(+0.048, 0, 0) m**, **yaw2 = π − π/Z2 = π − π/31 = 30π/31 rad = 3.040250955 rad = 174.193548387°**.
  A local tooth centre at 2πk/31 maps to world angle yaw2 + 2πk/31. Valley 0 (local π/31, between tooth 0 at 174.19° and tooth 1 at 185.81°) maps to **yaw2 + π/31 = 180.000000°**, exactly toward gear 1, which lies on the −X side of gear 2. The nearest gear-2 teeth to the line of centres are at 180° ± 5.806°; **no gear-2 tooth centre ever coincides with 180°** (for any k: yaw2 + 2πk/31 = π ⇒ 2k = 1, impossible for integer k).

General family: `yaw2 = π − π/Z2 + 2πk/Z2` (k ∈ ℤ); canonical k = 0. Equivalent: `yaw2 = π + (2m+1)π/Z2`. A phase-timing shift of one gear-2 tooth pitch is k = ±1; a half-pitch phase error (tooth on line of centres) is **not** allowed.

MuJoCo / scene placement: body pos = (0.048, 0, 0), body quat (w, x, y, z) = `[cos(yaw2/2), 0, 0, sin(yaw2/2)] = [0.050649169, 0, 0, 0.998716507]`, hinge about local +Z. Gear 1: pos (0,0,0), quat (1,0,0,0).

### 6.3 Meshing kinematics

```
theta2_world = yaw2 − (Z1/Z2) · theta1_world = yaw2 − (17/31) · theta1_world
```

i.e. gear 2 rotates in the opposite sense at −17/31 = −0.548387. For an incremental input rotation dq1 of gear 1, gear 2 rotates −(17/31) dq1 (plus backlash take-up). The physical keyway in each bore is centred on local +X, providing a visible phase reference: gear 1 keyway points at gear 2 and is aligned with tooth 0; gear 2 keyway is at 174.19° world and is aligned with gear-2 tooth 0 (the tooth just above the valley that faces gear 1).

### 6.4 Phase verification

- `test_phase_contract_formulae` checks yaw2, quaternion, equivalences, nearest tooth centres (±π/31) and the absence of a tooth at π.
- `test_phase_geometric_tooth_and_valley` evaluates the analytic profile: Z17 r(0°) = ra = 19.0; Z17 r(π/17) = rf = 14.5; Z31 local r(π/31) = rf = 28.5 and world yaw2 + π/31 = π; all 31 gear-2 tooth centres map to r = 33.0.
- `test_visual_stl_phase_from_mesh_vertices` recovers tip clusters and valley root arcs **directly from the exported STL vertices**: every tooth centre has a tip vertex within 5 mrad, and at each valley centre the rim material is limited to the root radius.
- `test_phase_reduces_to_no_collision_and_correct_nesting`: 2D polygon distance at the symmetric pose = 0.0754 mm (half-backlash), and a 120-step cycle sweep gives no collisions (min 0.0738 mm).
- The verification plate panel 03 draws both gears at the nominal pose with tooth 0 of gear 1 nested in gear 2's valley 0.

---

## 7. Visual CAD asset design and audit

### 7.1 Components (all generated analytically; no CSG/boolean library)

| Shell (GLB node) | Geometry | Z17 | Z31 |
|---|---|---|---|
| `<name>_rim` | toothed rim: full involute + rack fillet + root arc, 45° tip chamfer; inner radius 12.0 / 26.0 mm | ✓ | ✓ |
| `<name>_hub` | raised hub: outer radius 7.5 / 9.5 mm, z ∈ [−7, +7], 0.5 mm outer edge chamfer, 0.3 mm bore edge chamfer; **keyed bore** (2.0 mm wide × 1.0 mm radial depth at +X) | ✓ | ✓ |
| `<name>_web_inner_collar` | annular prism 7.0–8.4 / 9.0–11.2 mm, z ±1.8, 0.25 mm edge bevel | ✓ | ✓ |
| `<name>_web_outer_collar` | annular prism 11.2–12.8 / 23.2–26.8 mm, z ±1.8, 0.25 mm edge bevel | ✓ | ✓ |
| `<name>_spoke_00…04` / `…05` | 5 / 6 radial spokes, half-width 1.7 / 3.0 mm, radial 6.9–13.0 / 9.0–27.0 mm, z ±1.8, 0.25 mm bevel, at 0°, 72°… / 0°, 60°… | 5 | 6 |
| **Shells total** | | **9** | **10** |

Lightening windows are the N openings between adjacent spokes and the two collars: Z17 = 5 windows (≈ 3.1 mm radial height, at radius ≈ 9.7 mm), Z31 = 6 windows (≈ 12.0 mm radial height, at radius ≈ 17.2 mm). The keyway is a true slot in the bore boundary (exact circle + flat back + side walls); the hub boundary is a star-shaped polar profile so it can be zipped without a polygon boolean. The 45° tip chamfer is built as a radial tip-radius reduction in the last 0.45 mm of each face so the involute flanks stay exact and only the tip is beveled.

### 7.2 Mesh validity (measured on the exported files)

| | gear_z17 | gear_z31 |
|---|---|---|
| STL vertices / triangles | 12,272 / 24,524 | 19,904 / 39,784 |
| STL watertight / consistent winding / volume | True / True / True | True / True / True |
| STL volume | 7,481.33 mm³ | 16,887.76 mm³ |
| STL bounds (m) | [−0.018782, −0.018967, −0.007] … [0.019000, 0.018967, 0.007] | [−0.032894, −0.032986, −0.007] … [0.033000, 0.032986, 0.007] |
| Euler characteristic (V − E + F) | 10 | 12 |
| GLB size / meshes / material | 0.572 MB / 9 named meshes / steel (metallic 0.95, roughness 0.30, base 0.62 0.65 0.68) | 0.939 MB / 10 named meshes / phosphor bronze (metallic 0.95, roughness 0.36, base 0.72 0.50 0.26) |
| GLB vertex attributes | POSITION, NORMAL | POSITION, NORMAL |

- Euler numbers 10 / 12 are exactly `2 × (number of spokes)` = 5×2 / 6×2: the spoked web splits the body into 5/6 genus-0 spokes plus the genus-1 annular rims/hub/collars, giving the expected topology sum.
- STL round-trip: reloading with vertex merging reproduces a clean 2-manifold (`is_watertight`, `is_winding_consistent`, `is_volume`) and all vertices are distinct. An earlier draft had duplicated seam vertices at tooth centres; this was found by the round-trip test and fixed in `_rim_angle_samples` (the mirrored half now excludes both seam angles).
- **Structural note:** the STL is a *multi-shell assembly* — 9 (Z17) / 10 (Z31) independently watertight shells that overlap slightly at the joints (hub ↔ inner collar, collar ↔ spokes, outer collar ↔ rim). There is no boolean union; this is deliberate (no CSG dependency, deterministic, robust) and is visually seamless. The total STL is watertight in the closed-shell sense and has positive volume; individual shells are also listed with their own vertex/face/volume stats in `gear_spec.json → gears[].visual_mesh.shells`.
- **GLB:** one node + mesh per shell (named `<gear>_rim`, `_hub`, `_web_inner_collar`, `_web_outer_collar`, `_spoke_00…`), one PBR material per gear; trimesh exports baseColorFactor quantised to 8-bit (0.62 → 0.619608), which the tests allow (2/255). Materials are metallic-roughness PBR (steel for the pinion; phosphor bronze for the driven gear) so the pair reads as a real machined steel-on-bronze gearset.
- **Bore / keyway / chamfer** verified directly on STL vertices: min vertex radius equals the bore radius; keyway back face at x = rb + 1.0 mm, corner radius √((rb+1)² + 1²); tip radius at the face = ra − 0.45 mm; full ra at z = ±4.55 mm.
- **Origin and units:** gear centre at (0,0,0); bore along Z; z centred at 0; STL/GLB in metres. Rotation applied only in the scene/spec (`mesh_pair`).

### 7.3 Verification plate

`assets/gears/gear_geometry_verification.png` — 2400 × 1540 px, 0.74 MB, dark technical plate with six panels:
1. iso render of `gear_z17` (steel) — software z-buffer render of the exported STL, 2× supersampled;
2. iso render of `gear_z31` (bronze);
3. mesh engagement & phase contract (both gears at nominal pose, tooth 0 of gear 1 in valley 0 of gear 2, pitch circles, line of action, yaw/offset annotations, εα, j_t, j_n);
4. Z17 tooth profile with tip/pitch/base/root circles, rack fillet, involute, trimmed convex hull overlay and all key values;
5. Z31 tooth profile (same);
6. convex collision decomposition (gear_z31: 24 ring sectors + 31 tooth prisms + true outline; inset gear_z17: 17 + 24).

---

## 8. Collision decomposition summary

Full reasoning, contact recommendation and alternatives are in [GEAR_COLLISION_DESIGN.md](GEAR_COLLISION_DESIGN.md). Summary of measured results (360-step mesh cycle, θ1 ∈ [0, 2π/17), θ2 = yaw2 − (17/31)θ1):

| Proxy / baseline | min signed gap over cycle | penetrating steps | comment |
|---|---|---|---|
| True profiles (non-convex, polygon distance) | **+0.0738 mm** | 0 | half-backlash clearance 0.0752 mm expected; discretisation ~0.001–0.002 mm |
| **Final: root-trimmed tooth prisms + 24 ring sectors** (SAT) | **+0.0756 mm** | **0 / 360** | preserves the half-backlash gap; no false contact; root-corner relief |
| Naive one convex hull per tooth, full root corner | −0.3319 mm (min), −0.2382 mm (max) | 360 / 360 | hull bridges the concave root fillet into the tooth space |
| One convex hull per whole gear | 4.000 mm analytical overlap (SAT −3.83 mm mean) | all | R19 + R33 = 52 mm at a = 48 mm; all tooth gaps filled; unusable |

Backlash test at the symmetric pose (gear 1 fixed, gear 2 rotated): measured symmetric clearance **0.07542 mm** vs j_n/2 = 0.075175 mm (+0.00025 mm); first flank contact at **0.14705°** vs expected 0.14786°; total gear-2 play **0.29409°** vs expected 0.29572° (−0.0016°); gear-1 play 0.539254°. The small deviations are the polygonal discretisation of the flanks in the 2D study, not a design error.

Ring sector validation: 24 sectors × 15°, all convex CCW, exact tiling (max mismatch 0.0 mm), inner chord inradius = bore radius (2.6 / 3.1 mm), across-flats exactly 5.2 / 6.2 mm, inner corner radius 2.6224 / 3.1268 mm, outer max radius = root radius (14.5 / 28.5 mm), z ∈ [−7, +7] mm, polygon area 638.689 / 2519.573 mm² (99.91 / 99.92 % of the nominal annulus; the difference is the inscribed outer arc and the circumscribed bore polygon), volume 8,941.65 / 35,274.02 mm³.

MuJoCo smoke test (`mujoco 3.8.1`, 96 mesh geoms, sibling hinge bodies, velocity servo 0.4 rad/s, 1.2 s, dt 0.2 ms, pyramidal cone):

| Case | velocity ratio (target −0.548387) | ratio error | measured lag | ncon max | contact fraction |
|---|---|---|---|---|---|
| unloaded | −0.548500 | 0.000113 | 0.1505° ± 0.0024° | 4 | 8.5 % |
| loaded, 20 mN·m resisting torque on gear 2 | −0.549360 | 0.000973 | 0.1512° ± 0.0018° | 4 | 27.8 % |

Expected backlash take-up lag = `(j_t/2)/r1 · (17/31)` = 0.14786°; measured 0.150–0.151°, the +0.003° offset being contact compliance. In the unloaded case the driven gear coasts inside the backlash, so contact is intermittent (ncon > 0 in 8.5 % of 0.2 ms steps) yet the ratio and lag remain stable; with 20 mN·m load contact fraction rises to 27.8 %. No solver warnings and no non-finite state in the final runs. The lead owns final meshing physics; these proxies are ready for that integration.

---

## 9. Deviations, tolerances and limitations

**Design-level (intentional):**

1. **x = 0** standard full depth exactly as specified. Z1 = 17 sits at the rounded-cutter undercut limit; no profile shift was added. If the final hand needs higher torque capacity, consider x1 = +0.2 / x2 = −0.2 (same 48 mm centre distance) — the generator supports it only through code changes, not as a CLI option.
2. **Tooth thinning** is a circular-arc shift at the pitch circle (δ = 0.04 mm/flank), not a normal-direction or angular shift. This is the standard rack-cutter tooth-thickness allowance convention; the resulting normal backlash is 0.15035 mm.
3. **Tip chamfer** is a simple 45° conical tip bevel (0.45 mm); no tip relief, lead crowning, or root stress relief other than the rack trochoid.
4. **Root fillet** is the true rack trochoid, not a circular arc; the resulting root gap at the root circle is narrow (0.29 / 0.31 mm) — this is a property of a standard 20° full-depth rack with ρ = 0.38 m.

**Visual/mesh:**

5. Multi-shell STL (no boolean union); overlaps at joints are internal and invisible. If a single-manifold solid is required for printing/CFD, a boolean union (manifold3d/Blender) would be a separate step; it was not available in this environment and is not needed for rendering/simulation.
6. The STL is triangle-faceted: involute, fillet and circles are finely sampled. Chord error: involute sampled at 16 angle points (max sagitta ≈ 1–2 µm near the tip); circles 120–240 points; tooth tip arc 5 angles; root arc 4 angles. Measured contact ratio and clearances are exact closed-form; the 2D gap/backlash study shows ~1–2 µm discretisation differences.
7. STL has no units metadata (STL is unitless): geometry is in **metres**, as required for GLB/MuJoCo. Importers that assume mm will see a 1000× smaller part.
8. GLB baseColorFactor is 8-bit quantised by trimesh; metallic/roughness factors are exact. No texture maps (plain PBR metal factors + normals). The plate renders use a simple analytic material, not the GLB exporter, so they are an illustration of the same geometry, not a glTF screenshot.
9. Keyway is at +X for both gears in their local frames; for gear 2 this maps to 174.19° world (aligned with gear-2 tooth 0), not to the line of centres. It is a phase mark and a drive feature; the collision ring bore is a plain 24-gon (keyway not represented).
10. Lightening windows are open through the web only (z ±1.8); hub and rim are solid; the visual gear is not a weight-optimised topology.

**Collision (details in the companion doc):**

11. Collision tooth prisms are convex; the concave root corner is **relieved** (root stem trimmed to β = 6.0° for Z17, 4.0° for Z31). At nominal centre distance the hulls are *inscribed* (gap ≥ true gap; min SAT gap 0.0756 mm), so they never cause false contact; tip/root clearance is larger than true for the hulls. The trade-off is that the root-corner fillet wedge is not covered; see collision doc §5 for the overload guidance and the optional root-split improvement.
12. Collision tooth prisms use nominal ra (no 0.45 mm tip chamfer) and z ±5; ring sectors use z ±7 (hub envelope) and r = root, so the collision is a conservative envelope of the visual part at the face edges and web. Ring vs mating tooth radial clearance is ≥ 0.5 mm at nominal a; no ring–tooth contacts occurred.
13. Collision is 2D-extruded (spur gear, no helix); no lead error, no crowning, no axial play; contact is line contact across z ±5 for a perfectly aligned pair. With shaft misalignment or axial offset the true contact would move to the tooth edges — not modelled here.
14. MuJoCo smoke is a kinematic feasibility test at 0–20 mN·m, not a torque rating or wear/FEA study.
15. The 2D study uses a discretised root fillet (22 points) and tip arc (12 points); reported clearances are accurate to ~2 µm.
16. No manufacturing tolerance stack (ISO 1328 grade, runout, tooth alignment, pitch error) is included; dimensions are nominal CAD values. Suggested tolerances for manufacture: tooth thickness −0.02/−0.04 mm per flank, bore H7, hub OD h8, face runout ≤ 0.02 mm, centre distance 48.000 ± 0.02 mm. (Recommendation only; not simulated.)

---

## 10. File manifest and hashes (key files)

Full per-file SHA-256 and sizes for all 105 hashed files are in `gear_spec.json → files` and `file_hashes` (the spec does not hash itself). Key files at delivery:

| File | Bytes | SHA-256 (first 16 hex) |
|---|---|---|
| `assets/gears/gear_z17.stl` | 1,226,284 | `cf42a3d32543b3a7` |
| `assets/gears/gear_z17.glb` | 572,080 | `57ae050a99d94b18` |
| `assets/gears/gear_z31.stl` | 1,989,284 | `63093fc9d4092609` |
| `assets/gears/gear_z31.glb` | 938,776 | `47cbd7f82f0f0358` |
| `assets/gears/gear_geometry_verification.png` | 743,460 | `1ac1ddc5f450cbba` |
| `assets/gears/collision_study.json` | 23,188 | `a8526428dffd9ba3` |
| `assets/gears/mujoco_smoke/gear_pair.xml` | 33,606 | `bd0dcfaf045f43bd` |
| `assets/gears/mujoco_smoke/gear_pair_loaded.xml` | 33,680 | `8fa9804ef2360072` |
| `assets/gears/mujoco_smoke/smoke_result.json` | 7,539 | `43f23cb7a7a56aa6` |
| `assets/gears/collision/*.stl` | 96 files | hashes in `gear_spec.json → collision.gear_z*.pieces[].stl_sha256` |
| `assets/gears/gear_spec.json` | 958,747 | (manifest; hash it with `Get-FileHash` / `sha256sum` after delivery) |
| `tools/generate_gears.py` | ~110 kB | source |
| `tests/test_gear_geometry.py` | ~30 kB | 21 tests |

Counts: 106 files under `assets/gears/` = 96 collision STL + 2 visual STL + 2 visual GLB + spec + study + plate + 3 MuJoCo smoke files (XML ×2 + result). 105 of them are hashed inside the spec (`gear_spec.json → total_files = 105`); the only unhashed file is `gear_spec.json` itself. `MUJOCO_LOG.TXT` is not part of the deliverable and no MuJoCo solver warnings are produced by the final runs.

---

## 11. Verification performed

| Check | Method | Result |
|---|---|---|
| Dimensions & relations | recomputed from spec + closed forms | pass (`test_basic_design_quantities`) |
| Contact ratio | independent closed form | 1.587769, pass |
| Undercut | sharp-cutter limit + generator junction | pass; Z17 marginal-but-clear (no undercut with rounded rack tip) |
| Backlash | analytic + 2D polygon contact + MuJoCo lag | 0.2941° vs 0.2957° expected; clearance 0.0754 vs 0.0752 mm; MuJoCo lag 0.150–0.151° vs 0.1479° |
| Phase | formulas + analytic profile + STL vertex clustering + 2D nesting | pass |
| Visual STL | watertight, winding, volume, bounds, vertex counts, tip chamfer, keyway, bore, phase, duplicate-vertex check | pass |
| GLB | reload scene, node names, mesh count, PBR values, normals | pass |
| Collision pieces | convexity, watertight, volume vs convex hull, local↔gear-frame recovery, counts, z ranges, tiling, bore inradius, root trim, gap non-intrusion | pass |
| Study | headline results, ordering of baselines, tip/root clearance, ring validation | pass |
| MuJoCo smoke | two cases, ratio, lag, contact, monotonic motion | pass |
| Determinism | two full runs, all files hashed | 106/106 identical |
| Tests | `.venv\Scripts\python.exe -m pytest tests/test_gear_geometry.py -q` | **21 passed** |

All tests are asset-level and can be rerun without regenerating; `tests/test_gear_geometry.py` also re-exports one collision piece to a temp dir to confirm byte-identical deterministic export.

---

## 12. Handoff notes for the simulation lead

- Use `gear_spec.json → mesh_pair` / `phase_contract` for placement; **do not re-derive yaw** and do not centre gear 2's tooth on the line of centres.
- Use `gear_spec.json → collision.gear_z17|gear_z31.pieces[]` (position also duplicated in per-piece record) to instantiate MuJoCo mesh geoms; the generated `mujoco_smoke/gear_pair*.xml` is a working minimal template (sibling bodies, hinge +Z, 96 convex mesh geoms, velocity servo, optional load motor).
- The ring sectors' outer radius is the root radius and z ±7; mating teeth never touch the ring at nominal a (≥ 0.5 mm radial clearance), so ring–tooth contact pairs can be ignored or left enabled.
- Suggested contact parameters: friction `0.6 0.005 0.0001`, solref `0.004 1`, solimp `0.9 0.95 0.001`, condim 3, pyramidal cone (elliptic was less stable in early trials with a root-bridging hull; final runs are clean with pyramidal), dt 0.2 ms, hinge damping 0.02, armature 0.01. Tune against the final benchmark; see collision doc §6.
- If the final simulation pushes the pair hard (> ~0.5 mm root interpenetration) or runs at high torque, ask gear-cad for the optional root-fillet split prisms (see collision doc §5.4); this is the only known fidelity gap of the convex decomposition.

---

*End of audit.*
