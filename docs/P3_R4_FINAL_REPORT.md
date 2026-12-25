# P3-R4 Final Report — Grasp & Attitude Reorientation Campaign

**Project:** Bionic Hand Lab  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Execution engine:** DeepSeek Harness (DSH) only  
**Task:** P3-R4 — final grasp geometry, in-hand attitude reorientation, passive release, joint path

## 1. Final verdict

> ## **C. P3-R4 BLOCKED**
> - **R4-A** (grasp geometry): **no qualified grasp** — Gate 1 FAIL
> - **R4-B** (in-hand reorientation): **NOT EXECUTABLE / NOT ACHIEVED** — Gate 2 fails by precondition
> - **R4-C** (passive release): **not ready** — collar invalid, pin sweep 0/5, all guides fail
> - **R4-D** (joint path): **NOT EXECUTED**
> - **P3-R3**: **NOT EXECUTED**
> - **P3 formal 20/20**: **NOT RUN**
> - **P3 formal 5/5 fault study**: **NOT RUN**
> - **P3 UI mode / P3 video**: **NOT INTEGRATED / NOT PRODUCED**
> - **P1.5 PASS · P2 PASS** (baseline preserved) · **P4 NOT EXECUTED** · **full V1.1 FAIL** · **project PARTIAL**

No physical success was fabricated. The task-book stop condition is met: after examining grasp geometry, initial pose/layout variation, diametric and cage grasps, attitude-hold attempts and passive release structures, no candidate satisfies Gates 1–4.

## 2. The decisive new finding (R4-A)

**The 31T collision body is a solid disc from the bore to the tooth root, not a narrow hub.**

Direct computation from each collision STL vertex plus its `position_in_gear_frame_m` offset (`gear_collision_extents.json`):

| Part | Pieces | Global radial span | Global z span |
|---|---:|---|---|
| 31T `ring_*` | 24 | **r = 3.13–28.5 mm** | **z = −7…+7 mm** |
| 31T `tooth_*` | 31 | r = 28.5–33.0 mm | z = −5…+5 mm |

There is no open spoke/web gap. The 17T collision body has the same construction (ring r 2.62–14.5, z ±7; teeth 14.5–19, z ±5).

![31T collision radial section](../reports/p3_r4/figures/gear31_solid_disc_section.png)

Consequences:

1. **Hub pinch is geometrically impossible** — there is no exposed Ø19 mm hub side; any pad entering r<28.5 at z 43–57 mm hits the solid disc. Earlier "hub grasp" candidates were invalid under real collision geometry.
2. **A low web/hub collar is impossible** — the r=18.6–20.4 mm collar produced **32 collar geoms / 114 contact points at rest** and could not be lifted out (`r4_collar_invalid.json`).
3. **The only side-grasp surface is the tooth rim**: 4.5 mm radial width (r 28.5–33) × 10 mm height (z 45–55 at rest). Pads of radius 8–9.2 mm touch only small tooth-tip/flank patches. Top/bottom faces are exposed but a top-face normal points down and cannot provide upward support while the gear rests on a nest.

This explains why pin/collar/cage tuning could not solve the prior failure: the contact geometry for a strong anti-tilt grasp is not available with this fixed 5-finger hand on the 31T collision body.

## 3. R4-A experiments (grasp geometry)

### 3.1 Inherited R1 screen (same geometry, re-used as evidence)

- 15,000 hand configurations, pad-centre workspace maps at z-centre 45/50 mm; 96–107 rim centres coverage ≥0.55; hub candidates invalidated by the solid-disc finding.
- 13 compatible (N2, B) layouts × 71 IK-ranked candidates dynamically screened: 12 free lifts, only one with tilt≤20° (19.04°) — at (22.58,53.86,70.29) mm, **50.8 mm from B**, not transportable; **0 usable**.

### 3.2 New diametric thumb-opposed rim pinch search

`tools/p3r4_diametric_search.py` → `reports/p3_r4/experiments/diametric_screen.json`.

- 13 layouts × z-centre 45/50 mm; candidates require thumb + opposing pad(s), |Δz|≤6 mm, angular separation ≥135°, pads in 36–46 mm annulus; **75 candidates**.
- Sequence: settle → open HOME → close 1.0 s → hold 0.5 s → retract pin2 12 mm → hold 0.5 s → curl lift (+6° a, +5° b, +4° t3) → hold 0.8 s.
- **Result: 0/75 passed** the loose free-lift criteria (nest=0, hand≥3, z≥56 mm, tilt≤20°); none met tilt≤15°.
- Flat grasps were common (c44 2.38°, c69 1.36°, c61 2.73°, c66 0.54°) but after pin2 retraction: c44 → 64.04° tilt hand0; c61 → 29.32° hand0; c66 retained nest24 with hand2; c43 (3-pad, 4.01°) → 23.32° then lift 14.91° but **nest5** (still supported).

### 3.3 R4-A conclusion

**Gate 1: FAIL.** No stable, free, low-tilt, transportable 31T grasp. No object-pose writes, no weld, no collision disabling, no fixture carry.

## 4. R4-B — in-hand attitude reorientation

**NOT EXECUTABLE / NOT ACHIEVED.** Gate 1 is a prerequisite. A diagnostic yaw-perturbation test (`r4b_yaw_prelim.json`) with pin2 retracted from the start and no guide: during the close, the gear was ejected to **(60.97, 62.96, 32.86) mm, tilt 90.75°, hand contacts 0**; no held state existed for applying differential finger motion. No yaw/tilt reorientation trajectory, no attitude control data, no pose writes.

## 5. R4-C — passive locating / release interfaces

`tools/p3r4_pin_sweep.py` → `pin_engagement_sweep.json`; `r4_collar_invalid.json`; R2 comparison retained.

| Interface | Result |
|---|---|
| Full pin2 (10 mm engagement) | Flat grasp 1.9° → **60.7°** tilt after retract; gear pushed out |
| Pin2 engagement 2 mm | Grasp destroyed during close: (64.48,69.81,32.86) mm, 93.3° |
| Pin2 engagement 4 mm | 62.8° at close → 75.1° after retract, 71.7° at lift |
| Pin2 engagement 6/8/10 mm | Grasp 5.1°/3.1°/1.9° → after retract **59.7°/60.8°/60.7°** tilt |
| Low web/hub collar (r18.6–20.4) | Invalid: solid disc; 114 collar contacts at rest; cannot lift out |
| 7-post cage (R2) | Gear rides out/escapes; lift 36.6°, hand force 0.68 N, guide contact remains |
| C-shaped wall (R2) | Gear wedges/supported; 5 guide contacts, 37.5°, z stuck 57.2 mm |

**No passive release interface yields Gate 1.** A locating pin cannot be both shallow enough not to bind and deep enough to guide; a lateral guide that prevents tilt either remains in contact (support/wedge) or lets the gear escape.

## 6. R4-D — joint path

**NOT EXECUTED.** No grasp→release→reorientation→transport→B→phase→lower→insert→seat→release→retention chain exists; stage B/shaft B are geometry only. Per the task book, no isolated-stage claims or fabricated P3 video/UI are made.

## 7. Gates and acceptance

| Gate | Requirement | Status |
|---|---|---|
| 1 | Stable independent 31T grasp, fixture release | **FAIL** |
| 2 | In-hand attitude control to assembly orientation | **NOT ACHIEVED** (by Gate 1) |
| 3 | Free transport to B without support/slip | **NOT EXECUTED** |
| 4 | Assembly readiness (position/attitude/velocity/clearance) | **NOT EXECUTED** |
| 5 | P3 20/20, 5/5 faults, P3 UI/video | **NOT RUN / NOT DELIVERED** |

P3-R3 not executed; formal P3 20/20 not completed; formal P3 5/5 not completed; P3 UI not integrated. These are not hidden in reservations.

## 8. Baseline protection

| Item | Status |
|---|---|
| P1.5 | PASS, frozen; tests 7/7 |
| P2 | PASS, frozen; `p2.run_p2(write=False)` frame hash `acee4ddc…` matches formal; P2 20/20/5/5 artifacts untouched; P2 original release zip `f1c63054…` untouched |
| P0/P1 | unchanged; historical runs/media/reports preserved |
| R1/R2 artifacts | preserved under `reports/p3_continuation/`; not overwritten |
| Four-mode UI | frozen P2 build unchanged; no P3 mode |
| Tests | **67/67 passed** |
| Git | no commits; no commit/tag/push/Release; working tree uncommitted |

## 9. Deliverables (independent R4 directory)

`reports/p3_r4/`:

- reports copies: `P3_R4A_GRASP_GEOMETRY_REPORT.md`, `P3_R4B_ATTITUDE_REORIENTATION_REPORT.md`, `P3_R4C_PASSIVE_RELEASE_REPORT.md`, `P3_R4D_JOINT_PATH_REPORT.md`, `P3_R4_FINAL_REPORT.md`
- `experiments/`: `gear_collision_extents.json`, `diametric_screen.json`, `r4_collar_invalid.json`, `r4_collar_c0_lift.json`, `pin_engagement_sweep.json`, `r4b_yaw_prelim.json`, `r4_summary.json`, scripts (`p3r4_*.py`)
- `figures/gear31_solid_disc_section.png`, `screenshots/` copy
- `telemetry/` (CSV/JSON), `videos/README.md` (no P3 success video)
- `baseline/` R4 baseline snapshot
- `P3_R4_SHA256_MANIFEST.txt`
- `release/` independent release candidate + SHA256SUMS + README

## 10. What remains unexplored (not claimed impossible in general)

- A fundamentally different 31T handling feature/trajectory beyond rim tooth-tip contacts.
- Slotted passive sleeve/guide with dedicated finger channels and a verified release sequence.
- Relaxed hardware: larger-aperture/stronger hand, wrist/arm, second hand.
- Actively retractable guide/actuator (extra actuator; currently outside the fixed-hand/fixture boundary).
- Hardware experiments (none available).

**Final: P3-R4 BLOCKED (C). P3-R3 NOT EXECUTED. Full V1.1 FAIL. Project PARTIAL.**
