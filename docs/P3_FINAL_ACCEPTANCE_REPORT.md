# P3 Continuation — Final Acceptance Report (P3-R1/R2/R3)

**Project:** Bionic Hand Lab · P3 second-gear (31T) assembly continuation  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Baseline:** P1.5 PASS, P2 PASS, P3 BLOCKED, P4 NOT EXECUTED (preserved)  
**Continuation task:** P3-R1 feasibility → P3-R2 grasp + passive fixture optimisation → P3-R3 full P3 assembly

## 1. Final verdict

> ## **P3: BLOCKED (option D)**
> **P3-R1: `INFEASIBLE_WITH_CURRENT_HARDWARE`**  
> **P3-R2: `INFEASIBLE_WITH_CURRENT_HARDWARE` / `NOT_READY`**  
> **P3-R3: NOT EXECUTED**  
> **Full V1.1: FAIL** (P4 not executed; P3 blocked)  
> **Project verdict: PARTIAL** (P1.5 PASS · P2 PASS · P3 BLOCKED · P4 NOT EXECUTED)

This is **not** a P3 PASS or PASS_WITH_RESERVATIONS. No 31T grasp was frozen, no P3 production run was performed, no 20/20 or 5/5 P3 formal acceptance was run, and no P3 UI/video was fabricated. The conclusion is supported by systematic workspace mapping, 13-layout × 71-candidate MuJoCo dynamic screening, cross-process reproducibility tests, and two passive fixture families.

## 2. Stage results

| Stage | Result | Evidence |
|---|---|---|
| **P3-R1** workspace/geometry | 31T Ø66 mm / 45.6 g / Ø6.2 bore; A–B 48.000 mm; every reachable 31T centre ≲46 mm from A while tip radii sum 52 mm → elevated N2 (gear centre z 50 mm) required for 17T clearance | `P3_R1_GRASP_FEASIBILITY_REPORT.md`; `workspace31_map.json`; 3 map figures |
| **P3-R1** strategy analysis / layered search | 15,000-config workspace map (96–107 rim centres ≥0.55 at z 45/50; 334 hub centres ≥0.40); 13 compatible layouts; 71 IK-ranked candidates dynamically tested; frozen thresholds | `multi_layout_screen.json`, `r1_summary.json`, `r1_thresholds.json` |
| **P3-R1** outcome | **0 usable** for 48 mm assembly; 12 free lifts, only 1 with tilt ≤20° — at (22.58,53.86,70.29) mm, 50.8 mm from its B, 19.0° tilt; flat grasps tilt 30–90° on pin2 retract | `r1_summary.json`, `dynamic_screen_summary.png` |
| **P3-R2** pose/fixture optimisation | Controlled test bed layout 2 c0 (N2=(48,88), B=(60.1,68.1), 0°): flat grasp 1.9°, but 60.7° tilt on pin2 retract without guide. Post cage and C-wall tested; **no mode gives a free flat hand-only lift**; posts allow escape (30–37°, force 0.68 N), wall wedges/supports (5 guide contacts, 37.5°, z unchanged 57.2 mm) | `P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md`; `r2_fixture_comparison.json`; `fixture_comparison.png` |
| **P3-R2** outcome | **`INFEASIBLE_WITH_CURRENT_HARDWARE` / `NOT_READY`**; no grasp strategy frozen | same |
| **P3-R3** | **NOT EXECUTED** (R2 not READY). No grasp/lift/transport/phase/insertion/seating/release/retention/meshing; no P3 20/20 or fault study | `P3_R3_ASSEMBLY_REPORT.md` |
| **P3 UI / video** | **NOT DELIVERED** — four-mode UI preserved unchanged; no P3 mode/video/screenshots fabricated | `P3_R3_ASSEMBLY_REPORT.md`; `web/dist` hash unchanged |

## 3. Why P3 is blocked (concrete condition)

1. **Workspace boundary:** the fixed CRAFT hand can kinematically surround the 31T only in a narrow region; most configurations give 3 pads with coverage 0.35–0.65. Hub pinch is also limited (2 pads in most samples; prior 0/16 dynamic).
2. **Pin2 retract destabilises the grip:** the 31T is at the edge of the hand's workspace, so closing forces are poorly opposed. While pin2 guides the gear, flat grasps (1.9–4.5°) are possible; withdrawing pin2 removes the only lateral guide and the gear is pushed out or tilts 30–90°. Pin clearance/engagement, partial closing, approach/home pose, B angle and layout variations all failed to fix it.
3. **Passive fixtures cannot square the requirement:** to stop the slip/tilt a guide must remain in contact (support/wedge); to satisfy “fixture fully released during free lift/carry” it must not be in contact. Post cage → gear escapes; C-wall → gear wedges and is partly supported. Neither yields a free flat lift.
4. **No transportable candidate:** the only low-tilt free lift is ~51 mm from B at 19°; a Ø66 mm gear cannot be reoriented/transported to B, aligned in phase, lowered onto shaft B and released from that state.
5. **Chaos/sensitivity:** same restored constants/C2 grip gave lift tilt 11.8° vs 25–31° in different processes; changing only B angle 20°→3° changed lift from (53.66,70.29,60.26) to (20.85,75.19,60.82) mm. A single nominal success is not a repeatable grasp and cannot support P3 20/20.

**Not proved:** mathematical impossibility for every possible trajectory/fixture/hand. The conclusion is limited to the tested fixed CRAFT hand, workspace, layouts and fixture concepts. Relaxing the hardware constraint (larger hand, wrist/arm, second hand) or an entirely different 31T handling concept would require a new study.

## 4. Deliverables

Primary delivery directory: `reports/p3_continuation/` (reports copies, experiments, telemetry, figures, baseline, release candidate); canonical reports in `docs/`.

| Deliverable | Path |
|---|---|
| R1 feasibility report | `docs/P3_R1_GRASP_FEASIBILITY_REPORT.md` |
| R2 fixture/grasp optimisation report | `docs/P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md` |
| R3 assembly report (NOT EXECUTED) | `docs/P3_R3_ASSEMBLY_REPORT.md` |
| Final acceptance (this file) | `docs/P3_FINAL_ACCEPTANCE_REPORT.md` |
| Test matrix / failure analysis / licence audit | `docs/P3_TEST_MATRIX.md`, `docs/P3_FAILURE_ANALYSIS.md`, `docs/P3_ASSET_LICENSE_AUDIT.md` |
| Workspace maps & stats | `reports/p3_continuation/experiments/workspace31_map.json` (+ `.npy`, figures) |
| Dynamic screen (13 layouts, 71 candidates) | `reports/p3_continuation/experiments/multi_layout_screen.json`, `.log`, `telemetry/dynamic_screen_71.csv` |
| R1 summary / frozen thresholds | `reports/p3_continuation/experiments/r1_summary.json`, `r1_thresholds.json` |
| R2 fixture comparison & lift searches | `reports/p3_continuation/experiments/r2_fixture_comparison.json`, `cage_lift_search.json`, `cwall_lift_search.json` |
| Figures | `reports/p3_continuation/figures/_*.png` (5) |
| Prior-round P3 evidence | `reports/p3_continuation/experiments/prev_*` |
| Baseline snapshot | `reports/p3_continuation/baseline/` |
| P3 manifest | `reports/p3_continuation/P3_SHA256_MANIFEST.txt` |
| New release candidate | `reports/p3_continuation/release/Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip` (+ `release/README.md`, `release/SHA256SUMS.txt`) |
| P2 original release (untouched) | `release/Bionic-Hand-Lab-v0.3.0-p2.zip`, SHA-256 `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a` |

No P3 production trajectory/20-20/fault JSON, no P3 UI mode, no P3 video/screenshots were generated. R1/R2 figures are data visualisations, not simulated success renders.

## 5. Baseline protection & verification

- P1.5: frozen model/results untouched; tests 7/7.
- P2: `assembly="p2"` model path unchanged (no P3 guide/wall geoms); `p2.run_p2(write=False)` → pass, frames hash `acee4ddc…` matches `experiments/p2_formal_20.json`; P2 20/20, 5/5, geometry artifacts unchanged; original P2 release zip unchanged (`f1c63054…`).
- P0/P1 assets & historical runs/media untouched; four-mode UI frozen build unchanged.
- Automated tests: **67/67 passed** (`pytest tests -q`); delivery audit script not run over P2 release (unchanged); P3 evidence files verified by tests and P3 manifest.
- No git commit/tag/push/GitHub Release; Git still has **no commits**; all changes untracked/uncommitted. Git state snapshot: `reports/p3_continuation/baseline/git_status.txt` / `git_log.txt`.

## 6. Release candidate

- Archive: `reports/p3_continuation/release/Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip`
- Exact SHA-256: see `reports/p3_continuation/release/SHA256SUMS.txt` and `reports/p3_continuation/P3_SHA256_MANIFEST.txt` (recorded after packaging; also repeated in the final chat response).
- Contents: full current project working tree except `.venv`, `web/node_modules`, `captures`, previous `release/` (P2 archive preserved separately), nested `.git`, screenshots caches; includes all P3 docs/evidence, current simulation/tests/tools, assets, runs, experiments, docs and frozen UI.
- The P2 release zip is **not** overwritten or modified.

## 7. Tasks not done / next options

1. **If hardware is fixed:** explore fundamentally different 31T handling concepts (e.g., a slotted passive sleeve with dedicated finger channels, grasp at a different gear feature, or a controlled reorientation strategy) — not exhausted; requires a new R1.
2. **If hardware can be relaxed:** larger-aperture/stronger hand, wrist/arm or second hand; or allow an actively retractable guide (additional actuator, currently out of scope) — decide and re-scope.
3. **If accepting current state:** freeze P2 as the delivered milestone (P3 BLOCKED, P4 NOT EXECUTED, V1.1 FAIL/PARTIAL); no publication performed.
4. **Publication:** git commit/tag/push/GitHub Release remains explicitly unauthorized and unexecuted.

**Final: P3 BLOCKED · P3-R1/R2 INFEASIBLE_WITH_CURRENT_HARDWARE · P3-R3 NOT EXECUTED · P1.5 PASS · P2 PASS · P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.**
