# P3-R1 — 31T Grasp Feasibility Study

**Project:** Bionic Hand Lab · fixed-base CRAFT five-finger hand · second-gear (31T) assembly  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Scope:** P3-R1 only (feasibility analysis + systematic candidate search + limited MuJoCo dynamic validation).  
**R1 conclusion:** **`INFEASIBLE_WITH_CURRENT_HARDWARE`** for a transportable 31T assembly grasp at the required 48 mm two-shaft layout. This is a screening-and-dynamics conclusion for the tested workspace and candidate space, not a mathematical impossibility proof for every conceivable finger trajectory.

> **P3 verdict: BLOCKED.** No qualified 31T grasp candidate was found; R2 passive fixtures did not rescue it (`P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md`); R3 was **not executed**. P1.5/P2 remain PASS and unchanged; full V1.1 remains FAIL; project verdict PARTIAL.

---

## 1. Target and geometry verified

Source of truth: `assets/gears/gear_spec.json` (not mesh bounding boxes).

| Property | 31T target | 17T seated gear |
|---|---:|---:|
| Tooth count | 31 | 17 |
| Module / pressure angle | 2 mm / 20° (shared design) | 2 mm / 20° |
| Tip radius / diameter | **33.0 mm / 66.0 mm** | 19.0 mm / 38.0 mm |
| Root radius | 28.5 mm | 14.5 mm |
| Face width | 10 mm (tooth z ±5 mm) | 10 mm |
| Hub | Ø19 mm, z ±7 mm (14 mm long) | Ø15 mm, z ±7 mm |
| Bore | **Ø6.2 mm** (r 3.1 mm) | Ø5.2 mm |
| Mass | **45.6 g** | 20.2 g |
| Tooth space at pitch | 3.222 mm arc (root arc ≈ 0.31 mm) | 3.222 mm arc |
| Tip chamfer | 0.45 mm × 45° both faces | same design |
| A–B centre distance | **48.000 mm** | — |
| 17T top at seat (z centre 27 mm) | — | z ≈ 34.0 mm |

**Key geometric finding — why the second nest must be elevated.** Every reachable 31T centre in the sampled CRAFT workspace lies ≲46 mm from shaft A, while the 31T + 17T tip radii sum to **52 mm**. A 31T gear in the same z-plane near A would therefore overlap the already-seated 17T. Raising nest N2 so the 31T hub bottom is at z = 43 mm (centre z = 50 mm) leaves ≈9 mm vertical clearance above the seated 17T top (~34 mm) while keeping the gear in hand reach. This is a **fixture-geometry consequence of the fixed hand/base**, not a free choice.

The earlier rounds' random IK (30k/12k/25k samples, one layout) are archived as prior evidence (`experiments/p3_*`), but R1 replaces that with a **layered, objective-driven search** described below.

## 2. R1.1 — workspace map

Method: `tools/p3r1_workspace.py`; **15,000 random hand configurations** (seed 31415, joint range documented in the script), pad-centre positions from MuJoCo kinematics (`col_index4_pad`, `col_middle4_pad`, `col_ring4_pad`, `col_pinky4_pad`, `col_thumb4_pad`). Saved: `reports/p3_continuation/experiments/workspace31_pads.npy`, `workspace31_ctrls.npy`, `workspace31_map.json`.

Screening (pad-centre proxy, **frozen before dynamics** in `r1_thresholds.json`):

- rim grasp: ≥3 pads with centre distance 36–46 mm from the 31T centre, |Δz| ≤ 10 mm, ≥2 non-thumb pads, angular coverage ≥0.55 (best per 4 mm grid centre);
- hub grasp: 14–23 mm annulus, ≥2 opposing pads with coverage ≥0.40 (exploratory, hub radius 9.5 mm + pad radius);
- grid: x = −16…60 mm, y = 52…120 mm, z = 45 mm and 50 mm (rim), 50 mm (hub).

![Workspace map, 31T rim at z=50 mm](../reports/p3_continuation/figures/workspace31_rim_z50.png)

*Workspace coverage map (bigger square = 4 pads). Feasible centres cluster mainly near the forward/right edge; the seated 17T occupies the yellow circle at A. `workspace31_rim_z45.png` and `workspace31_hub_z50.png` are also in `reports/p3_continuation/figures/`.*

Map statistics:

- 31T rim, z = 45 mm: **107** centres reach coverage ≥0.55 (max 0.65, mostly 3 pads);
- 31T rim, z = 50 mm: **96** centres reach ≥0.55 (max 0.65);
- hub, z = 50 mm: **334** centres reach coverage ≥0.40 with ≥2 pads.

High kinematic coverage is **not** a grasp: these are pad-centre proxies with no closing path, no contact normal, no force closure and no pin/support dynamics. This is exactly why R1.3 dynamics screening was required.

## 3. R1.2 — strategies analysed

| Strategy | Geometry / reach | Collision / closing-path check | Contact distribution / stability | Dynamics verdict |
|---|---|---|---|---|
| **Rim multi-pad (2–4 pads, thumb-opposed)** | The only broad feasible family; 96–107 centres at z 45/50 mm | Fingers can approach through gaps; pin2 and nest ring occupy the centre; many candidates leave only 3 pads | Candidates had 3 pads from middle/pinky/thumb or index/ring/thumb; coverage 0.35–0.65; fingers close on the rim and tip gear before pin2 retract | **0 qualified** in 13-layout screen (71 starts); flat grasps tilted 30–90° on pin2 retract |
| **Hub pinch (2–3 opposing pads on Ø19 mm hub)** | 334 hub candidates kinematically; 16/25k in the prior target search; 0 required 3-pad coverage in earlier target sample | Pads can reach hub outer but the closing path is narrow; hub is only 19 mm wide, 14 mm tall, and sits 43 mm high | Mostly 2 pads (ring/pinky + thumb); tilt 7–34°; finger collision with nest/pin common | **0/16** passed the prior dynamic screen; not robust (prior rounds) |
| **Tooth-space grasp** | Tooth space at pitch 3.222 mm, root arc ≈0.31 mm; pad radius 8–9.2 mm | A pad cannot enter the tooth gap; only tooth tips/flanks or rim can be contacted | Not a separate viable grasp; rim/tooth-tip contact is what all rim candidates actually use | No independent candidate |
| **3-finger vs 4-finger cage / full encirclement** | 4-pad strict coverage existed only in a few z=45/50 cells (e.g., (0,92), (16,72)); most cells 3 pads | Wrist/finger workspace cannot encircle Ø66 mm at N2: sparse 4-pad configs; closing pushes gear | 4-pad candidates were tested in dynamic screen where coverage allowed; none passed | **No qualified 4-pad encirclement** |
| **Different N2 / B layout** | 13 layouts around A (B angle 0–38°, N2 x 26–48, y 80–108 mm); see below | Layout affects finger approach direction and distance to stage B; only layouts with N2–B ≥20.5 mm and clear of seated 17T were kept | Coverage max 0.65; geometry not the only limit — dynamics failed | **0/13 layouts** produced a usable grasp |
| **Initial gear height** | z centre 45 mm and 50 mm maps; elevated at 43–50 mm for 17T clearance | Lower z violates 17T vertical clearance; higher z reduces reach | z=50 mm was used for dynamics; z=45 mm contains similar coverage | Not fully swept dynamically; no evidence of a better height |
| **Initial gear yaw / tilt** | Initial yaw 0° in screening; tilt not an allowed rest state (nest ring + pin2 require approximately flat) | Tilt would reduce pin2 engagement and change meshing phase | Not systematically swept; prior B-angle/tilts showed high sensitivity | **Unresolved**, not claimed feasible |

No strategy achieved all of: real multi-pad contact, no nest/pin/fixture support, free lift, tilt within 15°, and transportable position near B.

## 4. R1.3 — layered search and objective

`tools/p3r1_multi_screen.py` (report in `multi_layout_screen.json` / `.log`):

1. **Layout generation:** 13 candidate (N2, B) layouts compatible with gear A, stage-B seat clearance (N2–B ≥20.5 mm) and hand region: N2 = (36,90), (44,88), (48,88), (40,86), (34,96), (30,98), (34,98), (28,96), (28,100), (36,84), (40,80), (32,84), (26,92); B at 0–38° from A, A–B exactly 48 mm.
2. **Geometric prefilter / candidate generation:** from the 15k configs, for each N2 take pad contacts in 36–46 mm annulus, |Δz|≤10 mm, ≥3 pads, ≥2 non-thumb, coverage ≥0.35; rank by coverage and deduplicate by joint target. 71 candidates across 13 layouts (1–10 per layout).
3. **Dynamic validation (MuJoCo 3.8.1, dt 1 ms):** settle → open `HOME` (0 hand contacts) → close to candidate in 1.0 s → hold 0.5 s → retract pin2 12 mm in 0.8 s → hold 0.5 s → curl lift (+6° a, +5° b, +4° thumb t3) in 0.8 s → hold 0.8 s. No object-pose writes.
4. **Frozen criteria:** after pin2 retract: hand≥3, nest≤5, tilt≤25°; lift: hand≥3, nest=0, other fixture=0, z≥56 mm, tilt≤20°, guide contacts 0. Stricter transportability: tilt≤15° and lift within 12 mm of B.

Thresholds: `r1_thresholds.json` (set before screening; not relaxed after failures).

![Dynamic screening summary](../reports/p3_continuation/figures/dynamic_screen_summary.png)

### 4.1 Results — 71 dynamic candidates, 13 layouts

| Metric | Count |
|---|---:|
| Candidates screened | **71** |
| Free lift (nest=0, hand≥3) | 12 |
| Lift z ≥56 mm | 21 |
| Lift tilt ≤15° | 3 (all with nest contact or far from B) |
| After-retract tilt ≤15° | 2 |
| Passed loose screen (free, z≥56, tilt≤20, no nest/other) | **1** |
| **Usable for 48 mm assembly** (free, tilt≤15°, within 12 mm of B) | **0** |

The single "loose OK" candidate was layout 12, N2=(26,92), B=(51.42,95.63), c6: grasp tilt 8.65°; after retract gear at (20.55,55.48,70.06) mm, 21.5°; lift at **(22.58,53.86,70.29) mm, 19.04°, 42 hand contacts**; it ended **≈50.8 mm from B**, far outside any transport/insertion path, and at 19° tilt. It is not an assembly grasp.

**Dominant failure:** pin2 retract. Flat grasps (1.9–4.5°) were pushed/tilted to 30–90° when the pin was withdrawn; gears slid out of the hand or wedged on the nest. Successful-looking lifts either retained nest contact or carried the gear far from B.

Representative candidates (from `multi_layout_screen.json`):

| Layout | N2 (mm) | B (mm) | cov | grasp tilt | after-retract | lift |
|---:|---|---|---:|---:|---|---|
| 0 c0 | (36,90) | (57.21,84.52) | .53 | 6.0° | (39.8,91.1,54.8), 30.3°, hand18, nest5 | (44.0,77.7,57.6), 29.9°, hand22, nest4 |
| 2 c0 | (48,88) | (60.10,68.10) | .58 | **1.9°** | (63.9,79.5,52.0), 61.5°, hand17, nest5 | (64.4,74.1,47.1), 70.1°, hand15, nest5 |
| 2 c3 | (48,88) | (60.10,68.10) | .46 | 2.2° | (58.9,69.0,53.1), 74.3°, hand19, nest4 | (54.5,62.2,45.1), 64.8°, hand17, nest6 |
| 7 c1 | (28,96) | (49.92,97.65) | .59 | 2.4° | (25.5,94.3,58.1), 29.9°, hand13, nest4 | (16.2,78.4,60.7), 24.5°, hand20, nest3 |
| 12 c6 | (26,92) | (51.42,95.63) | .38 | 8.7° | (20.6,55.5,70.1), 21.5°, hand27, nest0 | (22.6,53.9,70.3), 19.0°, hand42, nest0 |

## 5. R1 conclusion and limits

**`INFEASIBLE_WITH_CURRENT_HARDWARE`** for the tested P3 requirement (a stable 31T grasp that can be lifted free and carried to a 48 mm B shaft).

Evidence chain:

1. Systematic workspace sampling shows 31T rim contact is confined to a narrow forward/right region and mostly 3-pad; hub pinch rarely gets 3 pads.
2. 13 compatible N2–B layouts × 71 IK-ranked candidates were dynamically tested with the fixed CRAFT hand, the elevated N2, real pin2 and real staged B. Only 1 candidate passed loose criteria, and it was not transportable (50.8 mm from B, 19° tilt).
3. Flat grasps reliably tilt 30–90° when pin2 retracts; no pin clearance/engagement, partial close, B-angle or guide-fixture variant tested so far fixes this (R2 report and earlier `p3_*_sensitivity.json`).
4. Prior rounds showed the result is sensitive to model/process perturbations; a single apparent success cannot be treated as repeatable.

**Not proved:** mathematical impossibility for every possible trajectory, every passive fixture, or a redesigned hand. We did not exhaust continuous trajectory optimization or all possible guide/wall geometries. If the hardware constraint is relaxed (larger-aperture gripper, wrist/arm, second hand, or a fundamentally different 31T handling concept), the conclusion should be revisited.

## 6. Files

- `reports/p3_continuation/experiments/workspace31_map.json`, `workspace31_pads.npy`, `workspace31_ctrls.npy`
- `reports/p3_continuation/experiments/multi_layout_screen.json`, `.log`, `r1_summary.json`, `r1_thresholds.json`
- `reports/p3_continuation/experiments/dyn_screen_N2_40_108.json` (first layout probe)
- `reports/p3_continuation/figures/workspace31_rim_z50.png`, `workspace31_rim_z45.png`, `workspace31_hub_z50.png`, `dynamic_screen_summary.png`
- scripts: `tools/p3r1_workspace.py`, `p3r1_multi_screen.py`, `p3r1_dynamic_screen.py`, `p3r1_figures.py` (copied under `reports/p3_continuation/experiments/`)
- prior-round evidence: `experiments/p3_*` (copied as `prev_*` under `reports/p3_continuation/experiments/`)
