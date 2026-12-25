# P0 Physics Report — Gear Meshing & Hand Contact Verification

**Project:** Bionic Hand Lab — Precision Dexterous Gear Assembly  
**Scope of this report:** P0 precision physics foundation and the P1 contact-grasp subset actually executed.  
**Date:** 2026-12-25 · **Engine:** MuJoCo 3.8.1 · **Python:** 3.14.4 · **OS:** Windows 11  
**Authoritative machine-readable evidence:** [`runs/latest_meshing.json`](../runs/latest_meshing.json), [`runs/latest_dexterity.json`](../runs/latest_dexterity.json), [`experiments/timestep_study.json`](../experiments/timestep_study.json), [`runs/analysis_summary.json`](../runs/analysis_summary.json)  
**Honest headline:** The fixed-centre 17T → 31T gear pair transmits motion at the theoretical ratio; the CRAFT hand performs a real contact grasp and an 8.6 mm *arbor-guided* lift. A free lift, hand transport, shaft insertion, second-gear assembly, lock and hand-driven meshing were **not** achieved. Full V1.1 acceptance is **FAIL**.

---

## 1. What was physically simulated

One deterministic workcell (`simulation/scene.py`) is generated as MJCF and stepped at 1 ms:

| Station | Bodies | Support | Purpose |
|---|---|---|---|
| Transmission test rig (left) | `rig_drive` 17T, `rig_driven` 31T | Fixed-centre hinge bearings, 48.000 mm apart; gear centres at z = 30.0 mm | Gear-meshing / transmission verification (P0). Not claimed as assembled by the hand. |
| Handling nest (right) | `handling` 17T | 40 mm-class raised nest: Ø19 mm pedestal, 18 mm high; Ø4.8 mm locating pin, 10 mm protrusion (top z = 28.0 mm) | Contact grasp and arbor-guided lift test (P1 partial). |
| CRAFT Hand | 21 bodies, 20 hinges, 15 active + 5 coupled passive | Base fixed at `[0, −0.03, 0.17]`, R_x(+90°); no arm, no wrist | Five-finger contact grasp. |

The CRAFT hand collision is a **25-primitive proxy** (20 capsules + 5 tip-pad spheres, 8.0 mm finger pads / 9.2 mm thumb pad) derived and validated against the original 21 STL meshes; the original 438,494-triangle meshes are not used as collision. The base/palm has no collision geom in the delivered hand XML; the hand is mounted above the nest so the palm does not enter the contact region. See [HAND_COLLISION_PROXY.md](HAND_COLLISION_PROXY.md).

Gear collision is the **analytical convex decomposition** delivered in `assets/gears/collision/` — one convex tooth prism per tooth plus 24 annular-sector ring prisms per gear (17+24 = 41 for 17T, 31+24 = 55 for 31T; 96 total). This preserves the tooth gaps; a single convex hull of either gear would fill them (4.00 mm geometric overlap at 48 mm centres). See [GEAR_COLLISION_DESIGN.md](GEAR_COLLISION_DESIGN.md).

### 1.1 Physical parameters used by the production runs

| Parameter | Value | Note |
|---|---|---|
| Timestep | 1.0 ms (study: 0.5 / 1.0 / 2.0 ms) | Integration `implicitfast`; solver Newton; 80 iterations; pyramidal cone |
| Gravity | 9.81 m/s², −Z | Gears on the rig are carried by hinges, so gravity does not load their mesh |
| Gear material (model) | 6061-T6 aluminium, 2700 kg/m³ | Masses 20.2 g (17T), 45.6 g (31T); solid-disc diagonal inertia 1.4e-6 / 2.1e-6 kg·m² and 7.3e-6 / 1.31e-5 kg·m² |
| Rig hinge | damping 0.02 N·m·s/rad; armature 0.01 kg·m² | Armature is the dominant inertia and is essential for stable tooth contact at 0.5–2 ms |
| Drive servo | Velocity actuator, kv = 0.8, force limit ±0.25 N·m, command 0 → 0.8 rad/s over 2 s | No prescribed driven-gear motion |
| Driven-gear load | 25 mN·m resistive motor torque, ramped with the drive | Represents bearing/load drag; not a scripted angle |
| Gear contact | `solref=0.004 1`, `solimp=0.9 0.95 0.001`, friction 0.6, `condim=3` | Same family as the gear-cad smoke test |
| Hand servos | Position PD, kp = 3.0 N·m/rad, kv = 0.2, force limit 1.2 N·m; commands in radians | Deliberately compliant; not a hardware torque claim |
| Hand contact | `condim=4`, friction 1.3, MuJoCo default soft contact (`solref=0.02 1`) | Friction coefficient is a simulation parameter, not measured rubber data |
| Handling gear contact | `solref=-2500 -40`, `solimp=0.95 0.99 0.0005 0.5 2`, friction 0.4 | Tuned for gripper and pin contact |

**Not claimed:** these are not measured properties of the physical CRAFT hand or of a machined aluminium gear. They are documented simulation inputs chosen for reproducible contact behaviour. No FEA, fatigue, wear or manufacturing tolerance stack was performed.

---

## 2. Gear-meshing verification (P0)

### 2.1 Method

1. The two gear bodies are sibling hinge bodies about +Z at a fixed 48.000 mm centre distance. Gear 1 (17T) is placed with a tooth centre on +X; gear 2 (31T) is placed with a valley centre on −X using yaw₂ = π − π/31 = 174.193548° (`assets/gears/gear_spec.json`).
2. A velocity servo drives gear 1. Gear 2 is free on its hinge and carries a 25 mN·m load. **No actuator, constraint or script sets gear 2's angle or speed.**
3. The run lasts 11 s. `drive_angle` and `driven_angle` are unwrapped from the recorded hinge coordinates. The primary ratio estimator is the ordinary least-squares slope of driven angle versus drive angle over the steady window **5.0–10.8 s** (≈7.9 rad of drive rotation).
4. Contact force, contact count and contact penetration are read from MuJoCo's contact list at 60 Hz. Contact belongs to the rig only when both colliding bodies are the two rig gears; the hand is parked and isolated (regression-tested).

### 2.2 Result — production run `mesh-20261225-132157`

| Metric | Measured | Target / comment |
|---|---|---|
| Transmission ratio (angle slope) | **−0.54838874** | −17/31 = −0.54838710 |
| Ratio error | **0.0003 %** | pass criterion < 1 % |
| Sign | negative (opposite rotation) | correct for an external spur pair |
| Ratio residual RMS about fitted line | 0.0126° | over 5.0–10.8 s |
| Drive rotation (steady window) | 172.5° → 423.5° | mean speed 0.755 rad/s |
| Driven rotation (steady window) | −94.4° → −232.1° | mean speed −0.414 rad/s |
| Contact present in | 20.3 % of 60 Hz frames | light-load backlash coasting; see §2.4 |
| Contact force on contact frames | median 2.01 N · mean 4.12 N · p90 7.54 N · p99 32.1 N | force norm per frame, maximum over simultaneous contacts |
| Peak contact force | **58.74 N at t = 3.917 s** | short impact transient; treated as a numerical/impact risk, not a design load |
| Penetration (contact) | mean 0.0002 mm, max 0.0009 mm | at 60 Hz samples; below the 0.075 mm backlash scale |
| Solver warnings | 0 | finite state throughout |
| First rig contact | t = 0.148 s | event in trajectory |

**Verdict (this experiment): PASS.** The driven gear's motion is produced by tooth contact, reproduces the theoretical external-gear relation to 0.0003 %, and runs without solver warnings at 1 ms.

![Gear geometry verification plate](../assets/gears/gear_geometry_verification.png)

*Gear-cad verification plate: tooth profiles, phase/mesh construction, geometry measurements, and collision study. Full 2400×1540 image at [`assets/gears/gear_geometry_verification.png`](../assets/gears/gear_geometry_verification.png).*

### 2.3 Timestep sensitivity study

Three independent 9 s runs with the same parameters and a 5.0–9.0 s steady window:

| dt | Ratio (angle slope) | Error vs −17/31 | Peak force | Max penetration | Contact fraction | Solver warnings | Verdict |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0.5 ms | −0.54838879 | 0.00031 % | 28.99 N | 0.0013 mm | 22.2 % | 0 | pass |
| 1.0 ms | −0.54839294 | 0.00107 % | 58.74 N | 0.0009 mm | 20.9 % | 0 | pass |
| 2.0 ms | −0.54841053 | 0.00427 % | 29.65 N | 0.0035 mm | 15.7 % | 0 | pass |

Source: [`experiments/timestep_study.json`](../experiments/timestep_study.json), [`timestep_study.csv`](../experiments/timestep_study.csv).

**Interpretation.** All three steps reproduce the ratio within 0.005 %, but peak force is a *transient impact* and is not monotonic in dt (0.5 ms 29 N, 1 ms 59 N, 2 ms 30 N). The 1.0 ms setting is retained as the production demo step; 0.5 ms is the conservative reference. This study covers **the fixed-centre gear rig only** — it does not establish stability for insertion or other contact-rich stages, which were not implemented.

### 2.4 Two estimators, and why the velocity ratio is not the primary one

At a light load the driven gear coasts inside the 0.160 mm circular backlash between tooth engagements. The mean of instantaneous velocities is therefore biased by coasting and by impacts: on the production run the contact-only mean velocity ratio is **−0.5652** (3.1 % away from theory). The angle-slope estimator integrates the same data and is insensitive to the intermittent-contact phase; it returns **−0.548389**. We report both rather than selecting a "nicer" number:

- **Primary:** angle slope = **−0.548389** (0.0003 % error).
- **Secondary diagnostic:** contact-only velocity ratio = −0.5652, not used for pass/fail; it shows that the drivetrain is lightly loaded and impacting.

This is also why the UI's `ratio_error_pct` is computed from the angle slope.

### 2.5 Known limitations of the gear-meshing result

- **Contact forces are high and impulsive.** A 25 mN·m load only implies ≈2 N normal force at the pitch point, yet median on-contact force is 2.0 N and the maximum transient is 58.7 N. The convex tooth prisms are stiff and the servo can excite tooth impacts. Treat the force values as simulation evidence of contact presence, not validated gear-strength data.
- **The hull is an inscribed approximation at the root.** Root-corner fillets are relieved; measured hull tip/root clearance is larger than the true profile (0.50 vs 0.30 mm one way; 0.39 vs 0.33 mm the other). This prevents false root contacts at nominal centres but would matter under >0.5 mm centre-distance error or impact. See [GEAR_COLLISION_DESIGN.md](GEAR_COLLISION_DESIGN.md).
- **Ideal bearings.** The rig gears are hinged at exact centres with finite armature; bearing clearance, shaft bending, eccentricity, lubrication and temperature are not modelled.
- **No load sweep / efficiency measurement.** One 25 mN·m load case was run. Transmission efficiency and backlash play were not measured in the final rig.

---

## 3. Hand dexterity test — contact grasp and arbor-guided lift (P1 partial)

### 3.1 Method

The CRAFT hand is mounted at its native workcell transform; the 17T handling gear rests on the raised nest with its hub on the pedestal and the locating pin through its bore. A scripted, smooth joint-space trajectory moves the 15 active joints:

`INIT → PRE (approach) → UNDER (descend around rim) → LIFT (squeeze and lift) → hold → UNDER (lower) → PRE (release) → INIT (retreat)`.

No object pose, external force or fixed constraint is applied to the handling gear at any point. The gear is a free 6-DOF body. Hand torques come only from position servos. Contact is detected from MuJoCo's contact list; `hand_ncon` counts contacts between the handling gear and hand proxy geoms; `hand_contact_force_n` sums their force norms. The locating pin (Ø4.8 mm, top at z = 28.0 mm) is a physical static geom; the gear hub bottom starts at z = 18.0 mm and the gear centre at z = 25.0 mm.

### 3.2 Result — production run `hand-20261225-132200`

| Metric | Measured |
|---|---|
| First hand–gear contact | 1.284 s |
| Peak lift above nest | **8.55 mm at t = 2.367 s** |
| Hold-window (2.8–4.2 s) mean lift | **6.91 mm** (min 6.39, max 7.80 mm) |
| Hold-window hand contact | **100 % of 84 frames**; mean force 0.18 N during hold |
| Maximum hand contact force | 9.90 N (closure transient) |
| Mean hand force while in contact | 3.70 N |
| Handling gear yaw excursion | 6.46° maximum, incidental (contact-driven) |
| Final seat offset after lower/release | **0.141 mm** from nest centre; lift −0.001 mm |
| Pin clearance at peak lift | **−1.45 mm** (hub bottom 26.55 mm vs pin top 28.00 mm) |
| Finite / warnings | finite; no solver warnings triggered |

Timeline events: contact 1.284 s; lift > 3 mm at 2.100 s; peak 8.55 mm at 2.367 s.

![Hand lift trajectory](../assets/hand/hand_preview.png)

*CRAFT hand preview (rest pose) from the hand audit; full articulated web asset is in the live UI.*

### 3.3 What this proves — and what it does not

**Proven in physics:**

- The five-finger CRAFT hand model, with a corrected thumb range, can close thumb + index + middle (+ ring assist) around the 17T rim and generate real contact.
- Finger flexion lifts the gear by 8.55 mm (6.91 mm mean during a 1.4 s hold) without any direct object manipulation or constraint.
- The part is lowered and released back onto the nest within 0.14 mm of its initial in-plane position, so the gesture is repeatable in the deterministic setting.

**Not proven / not achieved:**

- **Free lift.** At peak the hub bottom is still 1.45 mm below the pin top. The locating pin remains partially engaged; the motion is an *arbor-guided* lift, not a free lift out of the nest.
- **Controlled in-hand reorientation.** The 6.46° yaw excursion is incidental, not a commanded, measured reorientation stage. No contact-point handover sequence was implemented.
- **Transport.** The gear never leaves the nest region horizontally; there is no trajectory to an assembly shaft.
- **Insertion, second gear, lock, hand-driven meshing.** Not implemented for the hand. The meshing in §2 is a fixed-centre rig.
- **Hardware transfer.** Proxy contact mechanics, ideal position servos and a friction coefficient of 1.3 are simulation assumptions; no CRAFT hardware was available or tested.

**Verdict (this experiment): PARTIAL.** The UI and all reports render `partial` and explicitly list free lift and transport as `not_achieved`.

---

### 3.4 Additional studies: free-lift limit, fault recovery, experimental sweeps

These were added after the production runs; they leave the recorded runs/UI media unchanged and do not alter the verdict.

- **Free-lift gait search** ([`simulation/free_lift_study.py`](../simulation/free_lift_study.py), [`experiments/free_lift_attempt.json`](../experiments/free_lift_attempt.json)): 147 lift-target variants from the production PRE→UNDER state. **0/147** clear the pin. Best centre z = 34.0 mm (hub bottom 27.0 mm vs pin top 28.0 mm → −1.0 mm), 3 hand contacts, 0.15 N. This shows the blocker is contact geometry within the fixed-hand gait space, not simply grip gain.
- **Controller-fault detection and recovery** ([`simulation/recovery_study.py`](../simulation/recovery_study.py), [`experiments/recovery_study.json`](../experiments/recovery_study.json)): detuning hand gains to kp = 0.1 N·m/rad produces a real lift failure (peak 0.038 mm, hold mean 0.002 mm, hold contact 23.9 %). The planner detects timeout at `lift`, enters recovery, restores nominal gains and re-grasps the same free gear: retry peak 7.62 mm, hold mean 6.83 mm, contact 100 %, final seat offset 0.133 mm. **Scope:** controller-gain recovery for the grasp/lift test only; not full-assembly recovery.
- **Experimental-mode sweeps** ([`simulation/experimental_study.py`](../simulation/experimental_study.py), [`experiments/experimental_study.json`](../experiments/experimental_study.json)): mesh load 10/25/40 mN·m all pass (ratio error 0.0101/0.0011/0.0016 %); handling gear mass 20–150 g, hand friction 0.3–1.7 and initial XY offsets ±1.5 mm all still produce an arbor-guided lift (4.83–8.63 mm peaks); pin never clears. All hand cases remain `partial`.

The 11-stage V1.1 planner contract is now explicit in [`simulation/planner.py`](../simulation/planner.py) and [CONTROL_ARCHITECTURE.md](CONTROL_ARCHITECTURE.md); fed the measured dexterity run it stops at `lift` with a timeout and proposes recovery to `grasp`. Unexecuted stages remain pending — the planner is a contract, not evidence of completion.

---

## 4. P0/P1 checklist against the V1.1 brief

| P0 item | Status | Evidence |
|---|---|---|
| Check directory / Git state | PASS | Empty workspace, no remote (404); local Git initialised, no commits; see [ACCEPTANCE_REPORT.md](ACCEPTANCE_REPORT.md) |
| Professional assets + license audit | PASS | 36 Poly Haven files / 20.59 MB / SHA-256; CRAFT MIT; [ASSET_SELECTION_REPORT.md](ASSET_SELECTION_REPORT.md), [manifest.json](../assets/manifest.json) |
| Asset gallery (visual, not URLs only) | PASS | 45-item self-contained [gallery](../assets/gallery/index.html) |
| Hand mechanical structure + joint audit | PASS (model) | 20 hinges = 15 active + 5 coupled; 20/20 tests; [ROBOT_HAND_MECHANICAL_DESIGN.md](ROBOT_HAND_MECHANICAL_DESIGN.md) |
| Gear parameters & geometry audit | PASS | [GEAR_GEOMETRY_AUDIT.md](GEAR_GEOMETRY_AUDIT.md), 21/21 tests |
| Gear collision design & tests | PASS | 96 convex pieces; hull-vs-decomposed study; [GEAR_COLLISION_DESIGN.md](GEAR_COLLISION_DESIGN.md) |
| Gear meshing + transmission verification | PASS | This report §2; ratio −0.548389 vs −0.548387 |
| Timestep contrast 0.5 / 1 / 2 ms | PASS (rig only) | This report §2.3 |
| Runnable base scene / UI | PASS | Three.js + FastAPI; see [README](../README.md) |
| P1 reliable grasp + free lift + transport | **PARTIAL / NOT ACHIEVED** | Sections 3.2–3.3 |

---

## 5. Reproduce

```powershell
cd Bionic-Hand-Lab
.\.venv\Scripts\python.exe -m simulation.runner
.\.venv\Scripts\python.exe -m simulation.timestep_study
.\.venv\Scripts\python.exe -m simulation.analyze_runs
.\.venv\Scripts\python.exe -m pytest tests -q
```

Expected: the P0/P1 suite is 52 tests (41 gear/hand + 11 simulation/API); with P1.5 the full suite is **59 tests**. The two production runs are deterministic for fixed inputs; run IDs embed a timestamp. `scripts/run_all.ps1` performs the sequence (and P1.5 studies) and starts the server.

---

## 6. Numerical and modelling recommendations

1. **Before claiming precision assembly**, build a free-lift test (pin clearance > 2 mm), then a hand-to-shaft insertion test with a chamfered peg and a defined capture funnel. Start at 0.25 ms for insertion until contact stability is demonstrated.
2. **Replace the armature-dominated rig** with a physical bearing model if bearing dynamics matter; 0.01 kg·m² is large compared with the 20–46 g gear inertias.
3. **Add a tooth-root split variant** if centre-distance errors >0.4 mm or impact cases must be studied; the current trimmed hulls deliberately relieve root corners.
4. **Instrument contact forces** in the rig beyond scalar maxima: per-tooth normal/tangent, contact duration and impulse; the current 59 N peak is an impact transient and should not be interpreted as a design load.
5. **Do not transfer numeric friction, torque limits or stiffness values to hardware** without measurement. The CRAFT hand is a 3D-printed research platform with approximated soft-joint/tendon dynamics.
