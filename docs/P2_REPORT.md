# P2 — Single-Gear Alignment, Axial Insertion, Seating & Release

**Project:** Bionic Hand Lab · V1.1 fixed-base CRAFT hand gear assembly  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Production run:** `p2-20261225-201808` (14.0 s, 841 frames @ 60 Hz, dt = 1 ms)  
**Software:** MuJoCo 3.8.1 · Python 3.14.4 · package version `0.3.0-p2`

> **P2 verdict: PASS (single-gear scope).** The fixed-base CRAFT hand picks the 17T gear from the P1.5 retractable-pin nest, lifts it **flat** off the pin, carries it over shaft A, holds position while a 30 mm horizontal stage deploys **contact-free** underneath, lowers the gear **~9 mm onto a real Ø5.0 mm tapered shaft**, seats it on the fixed seat (8.50 mm engagement), releases all fingers and leaves it independently retained: **offA 0.07 mm, axis tilt 0.00°, hand clear 100 %, 120 seat contacts, drift 0.000 mm over 1.5 s**, **20/20** formal trials with byte-identical frames, **5/5** injected faults detected and safely aborted.  
> **Not in scope / not claimed:** second gear, 48 mm two-shaft assembly, phase alignment, locking, hand-driven meshing, full V1.1. Full-project verdict remains **PARTIAL** (see `V1_1_FINAL_ACCEPTANCE.md`).

---

## 1. Why P1.5 could not be reused directly

P1.5 ends in a **tilted held transfer-hold** (P1.5 target hold axis tilt ≈ 53.9°; gear centre ≈ (20.4, 67.1, 37.6) mm, 13.4 mm from the nest). P2's requirements are different:

1. the gear must be **flat / axis vertical** before insertion — a 53.9° tilted gear cannot enter a vertical shaft;
2. the P1.5 target zone lies inside the gear-at-rest footprint (13.4 mm from the nest centre; the 17T tip radius is 19 mm), so a **fixed raised shaft or seat there would collide with the gear while it is still on the nest**;
3. any funnel/seat tall enough to guide the gear must not collide with the hand. At the P1.5 hold, the thumb cap reaches down to z ≈ 6.6 mm at radial distance ≈ 21 mm from the target centre — a full annular funnel collides with it;
4. the hand must actually lower the gear onto the shaft; dropping it from the tilted carry lands it back on the nest or on the fixture arm.

These constraints drove a new P2 sequence and fixture.

## 2. Design exploration and rejected alternatives

All attempts were simulated in MuJoCo; rejected variants are not counted as successes.

| Attempt | Result | Reason / measurement |
|---|---|---|
| Full annular funnel + raised static shaft at P1.5 target | **Rejected** | Funnel collides with thumb cap/pad; P1.5 transport knocked the gear onto the table (`(-160, 168, 7)` mm in one run). |
| Raised static shaft/seat at P1.5 target with P1.5 tilted carry | **Rejected** | Geometry conflict: target is inside the rest-gear footprint; also gear tilt 53.9° at target makes bore/shaft entry impossible. |
| Low fixed shaft (top 17.5 mm, seat 4 mm) at P1.5 target | **Rejected** | Clear at rest, but the ~26 mm drop to the seat was uncontrolled: opening fingers returned the gear to the nest; UNDER gave tilt ≈ 50° leaning on the arm. |
| Horizontal stage parked outside nest footprint, P1.5 tilted carry | **Rejected** | Gear was still tilted ~54° above the shaft, so stage deployment was blocked/insertion could not proceed. |
| Flat free-lift grasp (this work) | **Adopted** | Random search over ring/thumb/other finger targets found flat free lifts at ~11 mm lift with axis tilt ≈ 8–10°. |
| Low static stage with ring gap (south arc removed) | **Rejected** | Removing ring boxes changed the rest/grasp state and degraded flat lift (target drifted to (11.4, 71.4, 31.0), tilt 17.8°). P1.5 nest must remain intact. |
| Vertical deployable stage at target | **Rejected** | Retracted arm/seat overlapped the nest ring at z < 18 mm; jammed the stage (`qpos` went negative, table contact). |
| **Horizontal deployable stage + flat carry (final)** | **PASS** | Stage parked at x = 42.1 mm outside the rest gear and nest ring; deploys 30 mm above ring top (z ≥ 19 mm); contact-free; hand lowers gear 8.5 mm into engagement. |

## 3. Final P2 fixture geometry

Coordinates in metres in the world frame; measured in millimetres in the UI/report.

| Element | Value / geometry |
|---|---|
| Source nest | unchanged P1.5 nest at (12.0, 78.0) mm; 16 ring boxes, top z = 18 mm; retractable locating pin Ø4.8 mm, 12 mm travel |
| Shaft A | (12.1, 68.1) mm — 9.90 mm from nest centre; body Ø5.0 mm (r = 2.5 mm); shaft top z = 28.5 mm |
| Lead-in tip | stepped spherical tip: r = 1.4 mm at z = 27.1 mm → r = 2.0 mm at z = 26.0 mm → r = 2.5 mm at z = 24.0 mm; below that Ø5.0 mm cylinder from z = 20 to 24 mm |
| Gear bore | Ø5.2 mm (r = 2.6 mm); radial clearance **0.1 mm**; gear friction μ = 0.25 on shaft/tip |
| Seat | Ø20 mm pad (r = 10 mm), top z = 20.0 mm, thickness 1 mm; μ = 0.8; gear hub bottom (z = centre − 7 mm) rests on it |
| Engagement | shaft top 28.5 − seat top 20.0 = **8.5 mm** |
| Stage body | 80 g sliding body on a real X slide joint (`p2_stage_slide`, range 0…30 mm, damping 0.8, armature 0.006) with position servo `p2_stage_lift` (kp 3000, kv 40, ±60 N) |
| Stage park / deploy | park x = 42.1 mm; travel 30 mm → x = 12.1 mm = shaft A; seat bottom z = 19.0 mm (1 mm above nest ring top); carriage/seat all at z ≥ 19 mm |
| Park clearance | nearest seat edge x = 32.1 mm vs rest 17T tip x = 31.0 mm → **1.1 mm**; fixed stem at (42.1, 68.1) mm, 31.7 mm from nest centre, top z = 18 mm |
| Nest ring | **intact** in P2 (16/16 boxes); no ring gap, no nest modification |

The shaft, seat and stem are fixed to the world except the 80 g stage slide. The stage **only positions the shaft/seat**; it is deployed while the gear is held 0.4+ mm above it and is verified to make **zero contact** with the gear. It never lifts, carries or pushes the gear.

### 3.1 Hand clearance to stage (mj_geomDistance, min over hand `col_*` vs `p2_*` geoms)

| Pose | Min clearance |
|---|---|
| Flat target above A (t = 7.91 s) | 5.6 mm |
| Stage deployed (t = 8.60 s) | 5.1 mm |
| Gear lowered / inserted (t = 10.46 s) | 1.8 mm |
| Released / seated (t = 13.56 s) | 11.6 mm |

No hand–stage contact occurred at any point.

## 4. Flat transportation grasp

The P2 flat grasp was found by a constrained random search over opposing ring/thumb postures from the post-retract state (320 candidates; ring a/b/spread, thumb mcp/t2/t3, optional other-finger perturbation), retaining only free holds with lift ≥ 6.5 mm. The selected posture:

```
fingers: spread, a, b  →  index (9.2, 27.5, 69.5), middle (0, 19.4, 69.5),
                          ring (0, 27.7, 69.5), pinky (−9.2, 21.9, 69.5)
thumb:  mcp −88.7, t2 82.7, t3 78.7
```

Free-lift verify window (6.01–6.41 s): **peak lift 11.59 mm**, verify minimum **11.16 mm**, minimum hand contacts ≥ 3, **max axis tilt 10.0°** (geometry summary uses the full post-ramp window; target tilt 7.95°).  
Transport adds a single index extension (index_2 27.5 → 42.0°, 0.8 s) which moves the flat-held gear from ≈ (9.3, 70.5) to **(12.05, 68.06) mm**, 0.06 mm from shaft A, axis tilt 7.95°, no fixture contact. This was deliberately kept simple and low-tilt; the P1.5 carry is untouched.

## 5. State machine and timeline

`simulation/p2.py` implements the 11-state P2 sequence; every transition is timestamped in the trajectory:

| # | State | Time (s) | What happens / guard |
|---|---|---|---|
| 1 | INITIALIZE | 0.00–0.90 | settle; pin extended; stage parked at x = 42.1 mm |
| 2 | FIRST_GEAR_APPROACH | 0.90–2.70 | PRE → UNDER around the 17T rim |
| 3 | FIRST_GEAR_GRASP | 2.70–3.85 | thumb-back opposing grasp; VERIFY_GRASP: ≥ 3 hand contacts, mean force ≥ 1 N, lift ≥ 2 mm, pin travel ≤ 0.6 mm |
| 4 | FIRST_PIN_RETRACT | 3.85–4.81 | retract pin 12 mm; VERIFY_PIN_RELEASE: travel ≥ 11.5 mm, no pin contact after release, up force ≤ 0.12 N, hand still holding |
| 5 | FIRST_GEAR_FREE_LIFT | 4.81–6.41 | flat lift to 11+ mm; VERIFY_FREE_LIFT: lift ≥ 7.5 mm, tilt ≤ 18°, no nest/pin/table/fixture contact |
| 6 | FIRST_GEAR_TRANSPORT | 6.41–7.91 | index-guided flat transport over shaft A; VERIFY_TRANSPORT: offA ≤ 1.0 mm, tilt ≤ 12°, lift ≥ 7 mm, no fixture contact |
| 7 | FIRST_SHAFT_ALIGNMENT | 7.91–8.76 | record alignment; deploy stage 0→30 mm (8.06–8.51 s); VERIFY_STAGE_DEPLOY: travel ≥ 29.5 mm, **0 gear contacts**, gear displacement ≤ 0.5 mm |
| 8 | FIRST_GEAR_INSERTION | 8.76–10.46 | hand ramps to UNDER over 1.2 s, lowering the gear 9 mm; VERIFY_INSERTION: insertion depth ≥ 5 mm, offA ≤ 1.2 mm, tilt ≤ 8°, on-shaft contact, hand still in contact, no nest/table |
| 9 | FIRST_GEAR_SEATING | 10.46–12.06 | fingers open to a 60 % UNDER→PRE release pose over 0.9 s; gear settles on the seat |
| 10 | FIRST_GEAR_RELEASE | 12.06–13.56 | hold 1.5 s: 100 % hand clear, seat/hub z, offA ≤ 0.4 mm, tilt ≤ 1°, drift ≤ 0.1 mm, no nest/table/pin |
| 11 | P2_SUCCESS | 13.56–14.00 | final hold; success recorded |

Any failed guard transitions to `RECOVERY` → `SAFE_ABORT`; the faulty run never reaches P2_SUCCESS.

## 6. Measured results (production run)

| Metric | Value |
|---|---|
| Pin travel | 12.015 mm (top 28.0 → 15.985 mm) |
| Max upward pin force during retract | 0.0507 N (25.6 % of 0.198 N gear weight) |
| Gear rise during pin retract | −0.138 mm (drops slightly; no lift by pin) |
| Pin contacts after release | 0 |
| Free-lift peak / verify minimum | 11.589 mm / 11.156 mm |
| Target offset from shaft A | 0.062 mm |
| Target axis tilt | 7.95° |
| Stage travel | 30.038 mm |
| Gear displacement during stage deploy | 0.223 mm (from hand motion; stage made **no** gear contact) |
| Gear contacts during stage deploy | **0 frames** |
| Insertion depth (final) | **8.50 mm** |
| Offset at insertion end | 0.25 mm |
| Axis tilt at insertion end | 2.27° |
| Insertion-window contact force (final 0.5 s) | 0.187 N max |
| Peak P2 contact force at any time | 3.659 N (tip lead-in contact during lowering) |
| Release hand-clear fraction | **100 %** (1.5 s window) |
| Seated guard fraction | 98.9 % (first sample is the release transition) |
| Final gear centre | (12.04, 68.12, 26.90) mm → hub bottom 19.90 mm on seat top 20.00 mm |
| Final offset / axis tilt | **0.067 mm / 0.00°** |
| Final drift / max speed over 1.5 s | **0.000 mm / 0.008 m/s** |
| Final seat contacts / shaft contacts | **120 / 0** (gear rests on seat; shaft is inside the bore with 0.1 mm radial clearance) |
| Final hand contacts | **0** |
| Solver warnings / non-finite | 0 / 0 |

### 6.1 Insertion trajectory

| t (s) | Hub bottom (mm) | Insertion depth (mm) | offA (mm) | Axis tilt (°) | P2 contact force (N) | P2 contacts |
|---|---|---|---|---|---|---|
| 8.77 | 28.99 | 0.00 | 0.20 | 7.60 | 0.00 | — |
| 9.10 | 27.16 | 0.93 | 1.16 | 5.70 | 2.47 | lead-in tip |
| 9.40 | 20.07 | 8.50 | 0.13 | 1.35 | 0.29 | seat/tip |
| 9.70 | 20.38 | 8.45 | 0.17 | 0.85 | 0.54 | tip/seat |
| 9.97 | 20.24 | 8.11 | 0.26 | 2.38 | 0.19 | tip/seat |
| 10.47 | 20.12 | 8.13 | 0.25 | 2.27 | 0.17 | seat/tip_a |

The gear is lowered by the fingers; the stepped tip centres the bore (max offA during lowering 1.16 mm, tilt falls from 7.6° to ~1–2°), then the gear seats and the fingers open. The gear is never held by a fixed constraint.

### 6.2 P2 acceptance checks (all pass)

1. Single hand, fixed base, no arm/wrist/second hand.
2. P1.5 pin releases only after verified grasp; no gear lift by pin.
3. Flat hand-only free lift.
4. Free transport to shaft A above target.
5. Bore/shaft alignment verified before insertion (Ø5.0 in Ø5.2, 0.1 mm radial clearance).
6. Stage deploys 30 mm without touching/lifting gear.
7. Hand-driven lowering onto real shaft with contact; 8.5 mm engagement.
8. Gear seated on fixed stage (no nest/table support).
9. Fingers clear; gear independently retained for 1.5 s.
10. No teleport / fixed grasp constraint / forced object pose; 0 solver warnings.

## 7. Repeatability — 20/20 formal trials

`simulation/p2_formal.py` → `experiments/p2_formal_20.json` / `.csv`.

- 20 independent fresh MuJoCo runs; identical model, parameters, state machine, controller and timing; no tuning, skips or selection.
- **20/20 PASS**; **all 20 trajectories byte-identical** (one frame hash, `acee4ddc8204396f9c0a2df9465596df6ffb2400bcbd771e26c7297e8bef44bf`).
- Every trial: insertion depth 8.50 mm, final offA 0.07 mm, final tilt 0.00°, hand clear 100 %, 0 solver warnings.
- Wall time: 90 s.

## 8. Failure detection & recovery — 5/5

`simulation/p2_failures.py` → `experiments/p2_failures.json`. Faults alter controller/model parameters only; no object-state writes. No fault counts as a formal success.

| Fault | Injected | Detected code | Terminal | Outcome |
|---|---|---|---|---|
| Grasp failure | hand gains detuned kp = 0.1 | `P2_GRASP_VERIFY_FAILED` | SAFE_ABORT | pin command never sent; no retract |
| Alignment failure | transport index extension omitted | `P2_TRANSPORT_ALIGNMENT_FAILED` (offA 2.94 mm > 1.0 mm) | SAFE_ABORT | stage not deployed |
| Stage deployment failure | stage actuator force limited to 3 mN | `P2_STAGE_DEPLOY_FAILED` (travel 2.2 mm < 29.5 mm) | SAFE_ABORT | no insertion attempted |
| Lift failure | hand force limit collapses at free lift | `P2_FREE_LIFT_VERIFY_FAILED` | SAFE_ABORT | pin released, no transport |
| Insertion failure | hand force limit collapses at insertion | `P2_INSERTION_VERIFY_FAILED` | SAFE_ABORT | no release/success |

**5/5 detected, 5/5 SAFE_ABORT, 0 false successes.** See `FAULT_RECOVERY_REPORT.md`.

## 9. Authenticity

- The handling gear is a free 6-DOF body from t = 0 to the end; `qpos`/`qvel` are never written after initialisation.
- No fixed grasp constraint, no weld, no attachment, no teleport, no force on the gear other than MuJoCo contacts and gravity.
- The shaft, tip and seat are real collision geoms on a real sliding stage; contact forces and insertion depth are computed from `mj_contactForce` and body poses, not from target variables.
- The stage's deployment is verified contact-free (0 gear-contact frames; gear displacement 0.22 mm, consistent with the hand's own hold jitter).
- The hand's lowering is what brings the gear from z ≈ 36 mm to the seat at z ≈ 27 mm centre; no fixture pushes it.
- See `PHYSICS_AUTHENTICITY_REPORT.md` for full review.

## 10. Limitations and honest boundary

- P2 is a **single 17T gear on one shaft**. It does not demonstrate a second gear, 48 mm two-shaft assembly, phase alignment, locking, or hand-driven meshing.
- The stage is a slightly active fixture (80 g X-slide) — allowed under the brief's fixture-optimization clause, but it is more than a pure passive block. Its only role is to position the shaft/seat; it is contact-free during deployment and never carries the gear. This is disclosed, not hidden.
- The flat carry is a different, lower-tilt grasp than P1.5's thumb-back pinch; P1.5's own run/media remain unchanged. P2 pulls the pin and uses the same nest, pin and general approach/grasp family, but its lift/transport gait differs.
- Seat contact allows ~0.1 mm penetration (hub bottom 19.90 mm vs seat top 20.00 mm, standard compliant-contact penetration); it is not a rigid-body exact-stop claim.
- Pin friction μ = 0.005 remains the P1.5 assumption; this is a simulation, not hardware validation.
- The 31T second gear is Ø66 mm, 45.6 g, Ø6.2 mm bore; P3 requires a new nest/pin, grasp, transport and phase/lock design and was **not** achieved. The coarse P3 reach probe is analysis only (see `P3_REPORT.md`).

## 11. Reproduce

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -m simulation.p2            # production run -> runs/latest_p2.json
.\.venv\Scripts\python.exe -m simulation.p2_geometry   # alignment/insertion/clearance -> experiments/p2_geometry.json
.\.venv\Scripts\python.exe -m simulation.p2_formal     # 20/20 -> experiments/p2_formal_20.json/.csv
.\.venv\Scripts\python.exe -m simulation.p2_failures   # 5 faults -> experiments/p2_failures.json
.\.venv\Scripts\python.exe -m simulation.p3_reach      # P3.0 analysis only -> experiments/p3_reach_analysis.json
.\.venv\Scripts\python.exe -m pytest tests -q          # 66 tests
```

Server: `.\.venv\Scripts\python.exe -m simulation.server` → http://127.0.0.1:8765 · UI `?mode=p2`.

## 12. Files changed / added for P2

- `simulation/scene.py` — P2 constants/fixture: shaft A, lead-in tip, seat, fixed stem, 80 g horizontal stage slide/actuator; P1.5 code path unchanged (no P2 body when `assembly=None`).
- `simulation/p2.py`, `simulation/p2_formal.py`, `simulation/p2_failures.py`, `simulation/p2_geometry.py`, `simulation/p3_reach.py` — new.
- `simulation/__init__.py` — version `0.3.0-p2`.
- `simulation/server.py` — fourth mode `p2`, `meta.p2`, `/api/trajectory?mode=p2`, P2 links/reports, honest overall FAIL/PARTIAL wording.
- `scripts/run_all.ps1` / `tools/audit_project.py` — P2 integration.
- `tests/test_p2.py` — new; `tests/test_api.py` — extended to 4 modes/P2.
- `experiments/p2_formal_20.json|.csv`, `p2_failures.json`, `p2_geometry.json`, `p3_reach_analysis.json`.
- `runs/p2-20261225-201808/`, `runs/latest_p2.json`, `runs/index.json`.
- `web/` — P2 mode, stage/shaft visualization, P2 telemetry/charts/evidence, new build/screenshots (see `VISUAL_QUALITY_REPORT.md`).
- `docs/P2_REPORT.md`, `docs/P3_REPORT.md`, `docs/P4_REPORT.md`, `docs/V1_1_FINAL_ACCEPTANCE.md`, `docs/PHYSICS_AUTHENTICITY_REPORT.md`, `docs/FAULT_RECOVERY_REPORT.md`, `docs/ROBUSTNESS_REPORT.md`, bilingual README, release package & manifest.

No git commit, tag, push or GitHub Release was created. Git remains `No commits yet on master`; all work is uncommitted.
