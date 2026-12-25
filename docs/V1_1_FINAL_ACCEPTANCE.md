# V1.1 Final Acceptance Report — P2–P4 Continuation

**Project:** Bionic Hand Lab · V1.1 fixed-base CRAFT five-finger hand gear assembly  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Package version:** `0.3.0-p2`  
**Final verdict: PARTIAL** — P1.5 and P2 PASS their scopes; P3 second-gear assembly, P4 hand-driven meshing, locking and full V1.1 are **not achieved**. Full V1.1 acceptance: **FAIL**.

> Verdict vocabulary: **PASS** = scope fully met; **PASS_WITH_RESERVATIONS** = met with documented limits; **PARTIAL** = some milestones proven, full objective not met; **FAIL** = not met. Here the **project verdict is PARTIAL**, while **full V1.1 is FAIL** (not all required stages exist).

## 1. Executive summary

P2 is a genuine, measurable advance over P1.5:

- flat hand-only free lift (peak 11.59 mm, axis tilt ≤ 10° in the verify window);
- free transport to shaft A (0.06 mm XY offset, 7.95° tilt at target);
- a 30 mm horizontal stage deploys **contact-free** underneath (0 gear-contact frames, gear displacement 0.22 mm);
- the hand lowers the gear 8.5 mm into engagement on a real Ø5.0 mm tapered shaft in a Ø5.2 mm bore (0.1 mm radial clearance);
- final: **offA 0.07 mm, axis tilt 0.00°, hand clear 100 %, 120 seat contacts, 0.000 mm drift over 1.5 s**;
- **20/20** formal trials, all frames byte-identical; **5/5** injected faults detected → SAFE_ABORT, no false success.

P3 and P4 were **not completed**. In goal rounds 1–3 a **P3.1/P3.2 experimental scene** was added: a free 31T gear (Ø66 mm, 45.6 g, Ø6.2 mm bore), an elevated second nest + Ø5.8 mm retractable pin, shaft B at exactly 48.000 mm from A (20°), and a 42 mm stage B. Dynamic screening of 31T rim grasps (2 strict IK postures from 30k samples; 9 broad/rim candidates), 16 hub-pinch postures from 25k samples, `open_low` home approaches, pin2 clearance/engagement variants (r=2.7/2.8/2.9 mm; 4 vs 10 mm), partial-close-before-retract (45–100 %) and a B-angle sensitivity test produced **no robust flat 31T grasp/lift** (0/9 rim and 0/16 hub screens passed; best single-run lift 9.7 mm/tilt 10.9° was not repeatable; changing only B angle 20°→3° or restarting the process changed the same grip's outcome to tilt 25–31°). No transport to B, insertion, phase alignment, lock, 20/20 or P4 exists; the P3 scene is not wired into the server/UI. The P0/P1 servo-driven meshing rig is preserved and counted only as P0/P1. Final project verdict: **PARTIAL**; full V1.1: **FAIL**.

## 2. Milestone status

| Milestone | Scope | Verdict | Key evidence |
|---|---|---|---|
| P0 assets & CAD | CRAFT Hand, Poly Haven, parametric 17T/31T gears, 96 collision pieces | **PASS** (preserved) | `assets/manifest.json`, `GEAR_GEOMETRY_AUDIT.md`, P0 tests |
| P0/P1 rig transmission | Servo-driven 17T→31T on fixed 48 mm centres | **PASS** (preserved, historical) | `latest_meshing.json`, ratio −0.548389 (0.0003 % error) |
| P1 hand dexterity | Contact grasp + arbor-guided lift, pin stays engaged | **PARTIAL** (historical) | `latest_dexterity.json`, 8.55 mm peak, returned to nest |
| P1.5 retractable pin | Pin release, hand-only free lift, free transport hold | **PASS** (preserved, frozen) | `latest_p15.json`, `P1_5_REPORT.md`, 20/20, 5/5 faults |
| **P2 single-gear insertion** | Flat lift → alignment → contact-free stage → hand-driven lowering → seating → release → retention | **PASS** | `latest_p2.json`, `P2_REPORT.md`, 20/20, 5/5 faults |
| P3 two-gear assembly | 31T second gear, shaft B 48 mm, phase, lock, both gears | **NOT ACHIEVED (FAIL)** | `P3_REPORT.md`, `p3_reach_analysis.json`, `p3_scene_attempts.json` (P3.1 scene + failed 31T grasp screens; no validated handling) |
| P4 hand-driven meshing | Hand drives assembled pair; real 17T→31T transmission | **NOT EXECUTED (FAIL)** | `P4_REPORT.md`; blocked by P3; servo rig excluded |
| Full V1.1 | Complete hand-only assembly + lock + hand-driven meshing, 20/20, video | **FAIL** | P3/P4 missing |

**Project verdict: PARTIAL.**

## 3. P2 requirement-by-requirement

| Requirement | Status | Evidence |
|---|---|---|
| Reuse P1.5 retractable pin / nest / grasp-release logic | PASS | P1.5 nest and 16-box ring intact; pin travel 12.015 mm, up force 0.051 N, 0 pin contacts after release |
| Hand-only 5-finger grasp and transport, no teleport/fixed constraints | PASS | free 6-DOF gear; flat lift, index-guided transport; no qpos writes after init |
| Align gear axis with shaft axis | PASS | target axis tilt 7.95° → insertion 2.27° → final 0.00° |
| Axis/bore alignment controlled during lowering | PASS | offA 0.06 mm at target, ≤ 1.16 mm during lead-in, 0.25 mm at insertion end, final 0.07 mm |
| Hand-driven axial insertion onto real shaft | PASS | gear lowered 9 mm; 8.50 mm engagement; hand contact throughout lowering; tip/shank/seat contacts; no fixture lift/push |
| Seating at designed height without leaning | PASS | hub bottom 19.90 mm vs seat top 20.00 mm; axis tilt 0.00°; 120 seat contacts |
| No over-insertion / wedge / hard collision | PASS | tapered 1.4→2.0→2.5 mm tip; peak P2 force 3.66 N; insertion-window max 0.19 N; no solver warnings |
| Finger release and clearance | PASS | hand clear 100 % over 1.5 s; 0 hand contacts |
| Independent retention | PASS | seat support 100 % of release window (minus the release transition sample); 0.000 mm drift; 0.008 m/s max speed; shaft inside bore |
| Tilt/slip/fault handling | PASS | 5/5 fault classes detected, all SAFE_ABORT; no false success |
| 20/20 formal repeatability | PASS | 20/20, identical frames, 90 s wall |
| New UI mode, telemetry, charts, evidence | PASS (web-engineer, P2 mode) | `web/`, `docs/media/p2-*.png`, `VISUAL_QUALITY_REPORT.md` |
| New mode evidence boundary | PASS | P2 tab reports single-gear scope; top bar states P3/P4 not achieved, project PARTIAL |

## 4. P2–P4 original brief checklist

| # | Brief item | Result |
|---|---|---|
| 1 | Real shaft insertion: align, insert, seat, release | **PASS — single gear only (P2)** |
| 2 | No teleport, fixed grasp constraints, forced motion | **PASS for P2**; P3/P4 absent |
| 3 | Keep P1.5 pin/free-lift logic, all P0/P1/P1.5 | **PASS** — 66 tests, old runs/media preserved |
| 4 | Fixture optimization only as allowed; no fixture transport or active push | **PASS with disclosure** — 80 g horizontal stage positions shaft/seat only; 0 gear contact during deploy; hand lowers gear |
| 5 | Two-gear assembly at 48 mm (P3) | **NOT ACHIEVED** |
| 6 | Phase alignment / locking (P3) | **NOT ACHIEVED** |
| 7 | Hand-driven meshing/transmission (P4) | **NOT EXECUTED** |
| 8 | Unified state machine for P2/P3/P4/V1.1 | **Partial** — P2 has an 11-state machine; P1.5 11-state preserved; no P3/P4/V1.1 full-assembly states implemented |
| 9 | New Three.js modes P2/P3/P4/V1.1 | **P2 mode delivered**; P3/P4/V1.1 modes not built (no backend runs; no fabricated animation) |
| 10 | 20/20 formal + perturbations/failure studies | **P2 20/20 + 5/5 faults**; P3/P4 none |
| 11 | P2/P3/P4 reports, V1.1 acceptance | **Delivered** (`P2_REPORT.md`, `P3_REPORT.md`, `P4_REPORT.md`, this file) |
| 12 | Geometry/physics authenticity review | **Delivered** (`PHYSICS_AUTHENTICITY_REPORT.md`, `ROBUSTNESS_REPORT.md`, `FAULT_RECOVERY_REPORT.md`) |
| 13 | Tests | **66/66 pass** (adds 5 P2 tests + 2 P3 experimental guards + API updates) |
| 14 | Screenshots/video | P1.5/P2 media delivered; **no full V1.1 video** (P3/P4 not achieved) |
| 15 | Bilingual README (EN + zh-CN), author Lei Meng / evangel2022@163.com | **Delivered** (see README files) |
| 16 | Licenses / NOTICE | **Delivered/updated** (`LICENSE`, `NOTICE`, `docs/THIRD_PARTY_LICENSES.md`, `assets/LICENSES.md`) |
| 17 | Release package, SHA-256 manifest, Git change list | **Delivered** (`release/`, `SHA256SUMS.txt`, this report §8); no commit/push/tag/Release |
| 18 | Negative/failure cases | P2 5 faults; P3/P4 not executed; historical P0/P1 faults preserved |
| 19 | Honest verdict PASS / PASS_WITH_RESERVATIONS / FAIL / PARTIAL | **PARTIAL** (full V1.1: FAIL) |
| 20 | Do not stop at first failure; try alternatives | P2 required multiple rejected designs before success; P3 reach probed and boundary documented; P4 not faked |

## 5. Tests & audit

- `pytest tests -q`: **66 passed** (21 gear + 20 hand + 6 simulation + 5 API + 7 P1.5 + 5 P2).
- `tools/audit_project.py`: run at final packaging; see release manifest and `EXPERIMENT_LOG.md`.
- Production source: `simulation/scene.py`, `simulation/p2.py` (+ formal/failures/geometry), `simulation/server.py`; `simulation/p15.py`, `p0`/`p1` runners unchanged.
- No commit/push/tag/GitHub Release: Git still has **no commits**; all files untracked. Remote `https://github.com/evangel2022/Bionic-Hand-Lab.git` was 404 when checked earlier; not published.

## 6. What would make full V1.1 pass

1. **P3**: begin with a **repeatable flat 31T grasp/lift** (P3.1 already adds the elevated second nest/pin2, 31T free body, shaft B at 48.000 mm/20°, stage B and negative rim/hub grasp evidence); then find a 31T grasp + flat lift; transport 21.9 mm from N2 to B; insert, seat and release gear 2 without disturbing gear 1; add a phase/key/lock mechanism (or verified hand phase adjustment) so teeth mesh at a = 48.000 mm.
2. **P4**: with both gears assembled, have the fixed hand contact/drive the 17T drive gear; measure real 17T/31T angles, ratio, signs, contact/torque, faults; no servo, no hidden actuator.
3. 20/20 two-gear and hand-driven-meshing formal runs; P3/P4 fault studies; full V1.1 state machine, UI mode(s) only if backed by real runs, and a full V1.1 video.
4. Locking (if required) and end-to-end V1.1 acceptance.

## 7. Residual risks / reserves

- Fixture has a small active stage (80 g, 30 mm X-slide). Scope-wise this is a disclosed fixture-optimization; a stricter reading of “fixed shaft” could reject any motion of the shaft/seat carrier.
- P2's flat grip differs from P1.5's thumb-back carry; P1.5 remains frozen and was not re-tuned, but the “same grasp” claim should not be overstated.
- Pin μ = 0.005, gear μ, contact stiffness and 1 ms time step are simulation assumptions; no hardware validation.
- P2 has only one gear; no tooth-phase, collision-with-first-gear, or transmission evidence.
- P3 reach probe is coarse (random pads; 6000 samples) and is not proof of impossibility or feasibility.
- UI P2 mode must be verified against the final recorded run and screenshots (see `VISUAL_QUALITY_REPORT.md`); P2 video capture uses the recorded frames only.

## 8. Git / change inventory (uncommitted)

- Modified: `simulation/scene.py`, `simulation/server.py`, `simulation/__init__.py`, `tests/test_api.py`, `tools/audit_project.py`, `scripts/run_all.ps1`, `simulation/run_all.py`, `README.md`, `docs/ACCEPTANCE_REPORT.md`, `docs/EXPERIMENT_LOG.md`, `docs/CONTROL_ARCHITECTURE.md`, `docs/DATA_CONTRACT.md`, `docs/VISUAL_QUALITY_REPORT.md`, `docs/media/README.md`, `runs/index.json`, `web/` sources/build.
- Added: `simulation/p2.py`, `p2_formal.py`, `p2_failures.py`, `p2_geometry.py`, `p3_reach.py`; `tests/test_p2.py`; `experiments/p2_formal_20.json|.csv`, `p2_failures.json`, `p2_geometry.json`, `p3_reach_analysis.json`; `runs/p2-20261225-201808/`, `latest_p2.json`; P2 docs, bilingual README, NOTICE/third-party licenses, release package, SHA-256 manifest, P2 media.
- P3.1 exploratory (uncommitted, not wired to UI/server): `simulation/scene.py` experimental `assembly="p3"/"p4"` block (handling2/nest2/pin2/shaft B/stage B, P2/P1.5 unchanged and regression-verified); `tools/p3_grasp_ik.py`, `p3_grasp_search.py`, `p3_hub_ik.py`, `p3_hub_dyn.py`, `make_p3_attempts.py`; `experiments/p3_grasp_ik.json`, `p3_grasp_search.json`, `p3_hub_ik.json`, `p3_hub_dyn.json`, `p3_scene_attempts.json`; `docs/P3_REPORT.md` §6.
- Historical P0/P1/P1.5 runs, media, reports and tests are preserved (P1.5 frozen at its 19:03 build; new build adds P2 as a fourth mode).
- **No commits, tags, pushes or GitHub Releases.** All work is uncommitted; user retains control of publication.

**Final: PARTIAL (P1.5 PASS · P2 PASS · P3 NOT ACHIEVED · P4 NOT EXECUTED · full V1.1 FAIL).**
