# Bionic Hand Lab — V1.1 Acceptance Report

> **UPDATE 2026-12-25 20:20 (P2–P4 continuation):** This report documents the **P1.5** milestone (version `0.2.0-p15`) and is preserved as history. Superseding final status is in **[V1_1_FINAL_ACCEPTANCE.md](V1_1_FINAL_ACCEPTANCE.md)** (version `0.3.0-p2`): **P1.5 PASS (preserved) · P2 single-gear insertion PASS (20/20, 5/5 faults) · P3 NOT ACHIEVED · P4 NOT EXECUTED · full V1.1 FAIL · project verdict PARTIAL.** P2 does **not** change any P1.5/P0/P1 result below; see [P2_REPORT.md](P2_REPORT.md), [P3_REPORT.md](P3_REPORT.md), [P4_REPORT.md](P4_REPORT.md).

**Date:** 2026-12-25  
**Workspace:** `Bionic-Hand-Lab`  
**Delivery type:** P1.5 fixture-geometry recovery on top of P0/P1 — retractable locating pin, hand-only free lift and held free transport, 20/20 formal trials, failure handling, Three.js presentation, reproducible tests/reports  
**Project version:** `0.2.0-p15`

---

## 1. Verdict

> ## **Full V1.1 end-to-end assembly: FAIL**  
> ## **P1.5 fixture recovery / free lift / free transport hold: PASS**
>
> P0/P1 remains as recorded: fixed-centre transmission passes; the original hand run is an arbor-guided grasp/lift. Under the user's P1.5 authorization the fixture was changed to a **physically retracting locating pin**: after VERIFY_GRASP the pin retracts 12 mm without lifting the gear; the hand alone lifts it **14.83 mm** clear of pin and nest and carries it **13.4 mm** to a fixed transfer zone for a stable free hold, **20/20** formal trials. The hand still does **not** place/release the gear on a shaft, insert it, assemble the second gear, actuate a lock, or drive the final mesh; full V1.1 therefore remains **FAIL**.
>
> **What is accepted here:** (a) professional, license-audited assets; (b) CRAFT five-finger mechanical/collision foundation; (c) parametric gears with audited geometry/collision; (d) gear-meshing transmission at the theoretical ratio; (e) truthful historical P0/P1 grasp/lift; **(f) P1.5 retractable-pin release, hand-only free lift, free transport hold, 20/20 and 5/5 fault handling**; (g) Three.js lab UI (three modes) and evidence pipeline.

This verdict follows §16 of the V1.1 brief: *“FAIL: core grasp, insertion, meshing or physical credibility did not pass.”* Core hand-driven insertion, second-gear assembly, locking and hand-driven meshing did not pass. **P1.5 has its own PASS verdict** for the fixture-recovery scope; the UI and reports keep the two verdicts separate and do not label P1.5 as an assembly.

---

## 2. What was delivered (and what was not)

### 2.1 Delivered and verified

| Area | Deliverable | Evidence |
|---|---|---|
| Assets | CRAFT Hand (five fingers, 15 active + 5 passive DOF, MIT); 6 Poly Haven industrial models, 1k workshop HDRI, 1k metal PBR set (CC0); 36 downloaded files, 20.59 MB, SHA-256 + MD5 verified; 45-item asset gallery | [manifest.json](../assets/manifest.json), [LICENSES.md](../assets/LICENSES.md), [gallery](../assets/gallery/index.html), [ASSET_SELECTION_REPORT.md](ASSET_SELECTION_REPORT.md) |
| Hand | Mechanical audit, 20-hinge topology, corrected tip sites, 25-primitive collision proxy, 24 web GLBs with PBR materials, 7 pose presets, 20/20 tests | [ROBOT_HAND_MECHANICAL_DESIGN.md](ROBOT_HAND_MECHANICAL_DESIGN.md), [HAND_COLLISION_PROXY.md](HAND_COLLISION_PROXY.md), [hand_structure.json](../assets/hand/hand_structure.json) |
| Gears | Parametric involute 17T / 31T, m=2, α=20°, a=48.000 mm; 96 convex collision STLs; phase + geometry audit; 21/21 tests; geometry verification plate | [GEAR_GEOMETRY_AUDIT.md](GEAR_GEOMETRY_AUDIT.md), [GEAR_COLLISION_DESIGN.md](GEAR_COLLISION_DESIGN.md), [gear_spec.json](../assets/gears/gear_spec.json) |
| Meshing | 11 s fixed-centre transmission test, angle-slope ratio **−0.54838874** vs **−0.54838710** (0.0003 % error), opposite sign, 0 warnings; 0.5/1/2 ms contrast all stable within 0.005 % | [P0_PHYSICS_REPORT.md](P0_PHYSICS_REPORT.md), [latest_meshing.json](../runs/latest_meshing.json), [timestep_study.json](../experiments/timestep_study.json) |
| Hand test | 8 s contact grasp + arbor-guided lift: peak **8.55 mm**, hold mean **6.91 mm**, 100 % contact during hold, final seat offset **0.141 mm**; **partial** because pin remains engaged | [latest_dexterity.json](../runs/latest_dexterity.json), [analysis_summary.json](../runs/analysis_summary.json) |
| Planner / recovery | 11-stage V1.1 contract with physics-state guards; controller-gain fault (kp 0.1) → real lift failure → planner detects timeout at `lift` → nominal-gain retry recovers 7.62 mm peak / 6.83 mm mean, 100 % hold contact | [CONTROL_ARCHITECTURE.md](CONTROL_ARCHITECTURE.md), [recovery_study.json](../experiments/recovery_study.json) |
| Experimental studies | 147-candidate free-lift search (0 clear pin); load 10/25/40 mN·m sweep; gear mass 20–150 g; friction 0.3–1.7; initial offset ±1.5 mm; all hand cases remain partial | [experimental_study.json](../experiments/experimental_study.json), [free_lift_attempt.json](../experiments/free_lift_attempt.json) |
| **P1.5 fixture** | Retractable 30 g locating pin on a Z slide joint: 12 mm travel, top 28 → 16 mm, annular guide bore 1.2 mm radial clearance, low-friction contact; gear mass/inertia/friction unchanged | [P1_5_REPORT.md](P1_5_REPORT.md), [p15_geometry.json](../experiments/p15_geometry.json) |
| **P1.5 free lift & transport** | VERIFY_GRASP → pin retract (12.015 mm, up force ≤0.048 N, gear rise 0.00 mm) → hand-only lift **14.83 mm** → free transport **13.4 mm** → fixed target hold 1.0 s, 100 % contact, target error ≤3.16 mm, 0 nest/pin/table contacts | [latest_p15.json](../runs/latest_p15.json), [p15_geometry.json](../experiments/p15_geometry.json) |
| **P1.5 repeatability & faults** | **20/20** formal trials (identical parameters/controller; all trajectories identical); **5/5** injected faults detected and end in SAFE_ABORT; no false success | [p15_formal_20.json](../experiments/p15_formal_20.json), [p15_failures.json](../experiments/p15_failures.json) |
| UI | Three.js + Vite lab showcase: articulated CRAFT hand, three PBR gear instances, workcell, Poly Haven decor/HDRI, **three modes** (incl. moving retractable pin + target zone), stage rail, synchronized telemetry/charts, timeline, camera presets, evidence modal, credits, keyboard control | `web/`, screenshots in `docs/media/` |
| Reproducibility | Local FastAPI server, deterministic runner, timestep study, **59 automated tests** (52 P0/P1 + 7 P1.5), run logs, JSON/CSV export, setup/run scripts | [README](../README.md), [DATA_CONTRACT.md](DATA_CONTRACT.md), [test results](#5-automated-tests) |

### 2.2 Not delivered / not achieved

- **P1.5 scope limit:** free lift and free transport are achieved with the new retractable pin, but the gear is carried only **13.4 mm** to a fixed **held transfer zone**; it is not released, placed on a receiver/shaft, or inserted. The earlier fixed-pin run remains a historical arbor-guided lift; no free lift was achieved without the fixture change.
- No controlled in-hand reorientation stage. The measured 6.46° yaw excursion in the historical run is incidental; P1.5 carries the gear to a transfer zone without a controlled yaw target.
- No transport of a gear to an assembly shaft; no shaft, bore-to-shaft alignment error measurement, placement/release, compliant insertion, or insertion-depth telemetry.
- No hand assembly of the second gear; no centre-distance or phase adjustment by the hand.
- No mechanical locking or retention feature.
- No hand-driven final transmission. The passing gear pair is a **fixed-centre test rig** with a drive servo.
- No 20/20 full-assembly repeatability study, no real-task (insertion/lock) failure-recovery validation, no full-assembly demonstration video. P1.5 has **20/20** repeatability for fixture recovery/free lift/free transport hold and 5 detected fault cases; the historical controller-gain recovery and P1.5 grip-loss abort do not recover an assembly failure.
- No physical CRAFT hardware experiments. All mechanics are MuJoCo model evidence, with documented proxy and parameter assumptions.
- No **full-assembly** experimental sweep. Sensitivity sweeps exist for mesh load, hand mass/friction/offset, the free-lift gait search and P1.5 fault injection; the timestep study covers the gear rig only.

### 2.3 Why the assembly was not completed

These are engineering observations from the executed work, not a substitute for the missing stages:

1. **Fixed hand, no wrist/arm translation — partially resolved by P1.5.** The CRAFT hand’s base is fixed; only finger joints move. Without fixture change, an under-rim gait raised the gear on the locating arbor but could not translate it to a shaft; a 147-gait search and pin-free lug/recess nest probes failed to produce clean free lift ([free_lift_attempt.json](../experiments/free_lift_attempt.json), [nest_variant_attempt.json](../experiments/nest_variant_attempt.json)). **P1.5 resolved this** with the authorized retractable pin + thumb-back opposing grasp: free lift 14.83 mm and a 13.4 mm free transport hold. The remaining reach limit is that the hand carries the gear only to the fixed transfer zone; it cannot yet place/release it on a shaft or bring a second gear in for meshing.
2. **Underactuated, compliant hand.** Five distal joints are coupled, the model is tendon/soft-joint-inspired, and there is no tactile sensing or force control. Force-closure during a fixed-base lift is marginal without the locating pin.
3. **Tight-tolerance insertion needs alignment hardware or closed-loop perception.** A 5.0 mm shaft in a 5.2 mm bore (0.1 mm radial clearance) cannot be reliably inserted from open-loop finger joint targets, especially with no wrist. A chamfered peg and compliant funnel were planned but not built because the preceding free-lift/transport stage was not achieved.
4. **Time and scope were prioritised toward verified, reproducible evidence.** The effort was spent on real assets, the mechanical/collision foundation and honest verification rather than fabricating a scripted “assembly” that would violate the brief’s anti-teleport and anti-fixed-constraint rules.

---

## 3. V1.1 §16 acceptance matrix

| # | Requirement | Status | Evidence / reason |
|---:|---|---|---|
| 1 | Professional 3D asset quality | **PASS** | CRAFT 21-mesh hand with full mechanism detail; 6 high-quality Poly Haven industrial models, HDRI, PBR maps; procedural gears with involute flanks, hubs, lightening windows, chamfers. Gallery shows actual assets. |
| 2 | License compliance | **PASS** | CRAFT MIT (LICENSE preserved); Poly Haven CC0 with per-file provenance and SHA-256; gear assets generated in-house. Candidate licence claims corrected (LEAP CC BY-NC, Shadow mixed). |
| 3 | Bionic hand mechanical-structure authenticity | **PASS (model)** | Real CRAFT Hand five-finger, 15 active + 5 coupled passive DOF, thumb opposition, independent phalanges; no hardware test. |
| 4 | Joint motion capability | **PASS (model)** | 20/20 structure tests; forward/dynamic coupling checks; all 15 actuators exercised in grasp and pose presets. |
| 5 | Multi-finger stable grasp | **PASS (P1.5)** / PARTIAL (historical) | Historical P0/P1 grasp relied on the arbor. P1.5 thumb-back opposing grasp carries the free gear: 100 % contact in 1.0 s hold, min hand force 12.94 N, 0 fixture contacts, 20/20. |
| 6 | In-hand pose adjustment | **FAIL (reorientation)** / PASS (translation, P1.5) | Controlled yaw reorientation not implemented (historical 6.46° incidental). P1.5 translates the held gear 13.4 mm to the transfer zone with ring/thumb motion. |
| 7 | Precision shaft–bore alignment | **FAIL** | No shaft insertion stage; no alignment error measurement. |
| 8 | Controlled insertion | **FAIL** | Not implemented; no depth or jamming/recovery telemetry. |
| 9 | Two-gear true meshing | **PASS (test rig)** | 96 convex tooth/ring pieces; real tooth contact; fixed 48.000 mm centres. Not assembled by the hand. |
| 10 | Gear transmission verification | **PASS** | Ratio −0.54838874 vs −0.54838710; negative sign; no scripted driven motion. |
| 11 | Physical numerical stability | **PASS (limited scope)** | Fixed-centre rig stable at 0.5/1/2 ms; hand lift stable at 1 ms; 0 solver warnings. Insertion stability untested. |
| 12 | Demo repeatability | **FAIL (full assembly) / PASS (P1.5 & rigs)** | P1.5 **20/20** formal trials with identical inputs/controller; all trajectories identical (deterministic). No 20/20 full assembly; no multi-seed study. |
| 13 | Automated test results | **PASS** | **59 tests**: 21 gear geometry + 20 hand structure + 6 simulation + 5 API + 7 P1.5. |
| 14 | Complete run instructions | **PASS** | [README](../README.md), setup/run scripts, data contract. |
| 15 | Experimental report and demo video | **PASS for delivered scope** | This report, [P1_5_REPORT.md](P1_5_REPORT.md), [P0_PHYSICS_REPORT.md](P0_PHYSICS_REPORT.md), experiment CSV/JSON, the P1.5 demo video and the 46.8 s [P0/P1 demo video](media/bionic-hand-lab-demo.mp4). Neither video is a full assembly. |

**Overall: FAIL** because items 6, 7, 8, 12 (assembly) and the hand-driven form of 9/10 are core V1.1 goals and were not achieved.

### 3.1 P1.5 fixture-recovery acceptance (separate scope)

| P1.5 criterion | Status | Evidence |
|---|---|---|
| One fixed five-finger hand; no arm/wrist/second hand | **PASS** | 15 hand actuators; mount unchanged; 0 added DOF |
| Real physical pin release | **PASS** | 30 g slide-joint pin; 12.015 mm travel; top 27.98 → 15.985 mm |
| No pin lift / upward-driven gear motion | **PASS** | max upward pin force 0.048 N (24 % weight); gear rise 0.00 mm; drops 1.36 mm; 0.12 N / 0.5 mm guard |
| Real finger contact grasp, pin gated by verification | **PASS** | 100 % contact, mean 3.01 N at 3.5–3.85 s; VERIFY_GRASP 3.85 s; first pin motion 3.92 s |
| Hand-only lift, fully clear of pin and tray | **PASS** | peak 14.83 mm; verify min 11.58 mm; pin clearance min 13.59 mm; 24/24 frames free of nest/pin/table |
| Free transport, no fixture assistance | **PASS** | 13.4 mm horizontal shift; 0 nest/pin/table contacts; 100 % free hold; target error ≤3.16 mm |
| Stable hold after transport | **PASS** | 1.0 s; 100 % contact; min hand force 12.94 N; max gear speed 0.0009 m/s |
| Pose from MuJoCo, no cheating | **PASS** | free 6-DOF gear; no object qpos/qvel writes; 0 solver warnings; 12/68 retract contact frames analysed |
| Failure handling | **PASS** | 5/5 injected faults detected; all end in SAFE_ABORT (three via RECOVERY); no false success |
| 20/20 formal trials | **PASS** | 20/20 same parameters/controller; all trajectories byte-identical |
| P0/P1 regression | **PASS** | 59/59 tests; old runs and media preserved |
| Insertion / second gear / lock / hand-driven meshing | **NOT VERIFIED / NOT CLAIMED** | outside P1.5; full V1.1 remains FAIL |

**P1.5 verdict: PASS** for fixture-geometry recovery, hand-only free lift and free transport hold. Limitations are recorded in [P1_5_REPORT.md §8](P1_5_REPORT.md#8-limits-scope-and-what-is-not-verified): held transfer zone (no release/placement), 13.4 mm transport range, low-friction pin interface, deterministic 20/20, no hardware.

---

## 4. Evidence integrity

1. **No object teleportation, no fixed grasp constraint, no animated object pose.** In the dexterity run, the handling gear is a free 6-DOF body; no code writes its qpos/qvel after initialisation. All lifts originate from contact forces. The gear-cad smoke and production rig use hinge joints at fixed centres, which is the specified “fixed two gear centres” meshing test, not an assembly claim.
2. **No forced driven-gear motion.** Gear 2 has no actuator commanding its angle/speed; its hinge is passive with a resistive load. The ratio is computed from recorded qpos.
3. **Drive motor is a test-rig component, not a second hand or arm.** It is a velocity servo on gear 1, labelled as such in the UI.
4. **Failures are visible.** The locating-pin clearance is published as −1.45 mm; free lift and transport are `not_achieved` checks; the UI top-level acceptance is FAIL; the dexterity headline says “free transport not achieved.” No check was edited to obtain PASS.
5. **Run records retained.** `runs/<run-id>/` contains `trajectory.json`, `metrics.json`, `run.log`; `runs/index.json` lists runs. Old exploratory runs with the earlier rig position (where the thumb grazed the 31T gear) are **not** part of the final evidence; only the final runs are kept in the delivered tree. The regression is captured in `tests/test_simulation.py::test_rig_is_clear_of_hand_at_park_pose`.
6. **Unexecuted stages cannot pass.** V1.1 planner guards fail closed on missing data. Fed the measured hand run, the planner passes approach + grasp and stops at `lift` (pin clearance −1.45 mm < 2 mm guard); reorient/align/insert/mesh/lock/verify remain pending. A synthetic passing path in the tests checks transition logic only and is explicitly not physical evidence.
7. **Failure/recovery scope is limited and labelled.** The kp 0.1 fault produces a real physics failure; recovery restores nominal gains and re-grasps the same free gear. This is controller-level recovery for the grasp/lift test only; full-assembly recovery is absent and marked not achieved.
8. **P1.5 pin is physical, not deleted.** The locating pin is a 30 g body on a Z slide joint; its recorded pose travels 12.015 mm from top 28.0 to 15.985 mm. It is not removed or teleported. The annular pedestal is a real 16-box guide bore. The handling gear remains a free 6-DOF body; no code writes its qpos/qvel after initialisation. No fixed grasp constraint, force compensation or target-pose animation is used. Upward pin force during retraction is measured from MuJoCo contacts (max 0.0481 N; abort threshold 0.12 N).
9. **P1.5 target hold is not insertion.** The fixed target zone is an unactuated marked region (8 mm radius at 0.021, 0.070 m); the run ends holding the gear free 12.3 mm above its seat. No release/placement, shaft, second gear, lock or hand-driven transmission is claimed. The historical P0/P1 acceptance and runs remain separate from P1.5.

### 4.1 Important corrections made during the work

- The original CRAFT tip sites are defective (all near the wrist origin; ring/pinky missing). Derived sites are used for all measurements; the original XML is preserved untouched.
- The CRAFT source `ctrlrange` numbers are degree-like metadata stored in radians (non-binding); the derived model normalises them. All `data.ctrl` values are radians.
- Our initial rig placement (−0.120 / −0.072 m) allowed the parked thumb to contact the 31T rig gear. This corrupted the first transmission run (ratio still matched, but contact forces were not pure gear contact). The rig was moved 60 mm left, the regression test was added, and all published final numbers come from the clear rig.
- Gear mass was initially approximated as aluminium and then verified from STL volume (7.48 cm³ / 16.89 cm³). The final model uses 20.2 g / 45.6 g with solid-disc inertia and documents the assumption.

---

## 5. Automated tests

Run: `.\.venv\Scripts\python.exe -m pytest tests -q`

| Suite | Tests | Result |
|---|---:|---|
| `tests/test_gear_geometry.py` | 21 | pass |
| `tests/test_hand_structure.py` | 20 | pass |
| `tests/test_simulation.py` | 6 | pass |
| `tests/test_api.py` | 5 | pass |
| `tests/test_p15.py` (new) | 7 | pass |
| **Total** | **59** | **59 passed** |

Representative checks: tooth counts/radii/phase/contact ratio; deterministic CAD regeneration; convex hull vs decomposed collision gaps; 20-hinge hand structure and coupling; proxy containment; rig clear of hand at park; transmission ratio < 0.05 %; historical dexterity honesty; planner stopping at `lift`; timestep study; robustness/free-lift/recovery artifacts; P1.5 physical pin joint/body, grasp gating, pin-force/free-lift pass, 20/20 formal file, 5 failure cases, geometry; API contract; asset serving; no false full-assembly claim.

---

## 6. How to inspect and reproduce

```powershell
cd Bionic-Hand-Lab
.\scripts\setup.ps1      # only if .venv / web dependencies are missing
.\scripts\run_all.ps1    # rerun physics + study + tests, then serve
# open http://127.0.0.1:8765
```

Key evidence files:

- [P0_PHYSICS_REPORT.md](P0_PHYSICS_REPORT.md) — methods, numbers, caveats.
- [P1_5_REPORT.md](P1_5_REPORT.md) — P1.5 geometry, pin forces, state machine, 20/20, failures, limits.
- [runs/latest_meshing.json](../runs/latest_meshing.json), [runs/latest_dexterity.json](../runs/latest_dexterity.json), [runs/latest_p15.json](../runs/latest_p15.json) — 60 Hz trajectories.
- [experiments/timestep_study.json](../experiments/timestep_study.json) and `.csv`.
- [runs/analysis_summary.json](../runs/analysis_summary.json) — force percentiles, hold statistics, incidental yaw.
- [docs/CONTROL_ARCHITECTURE.md](CONTROL_ARCHITECTURE.md) — 11-stage planner, guards, free-lift limit, controller-fault recovery, sweeps.
- [experiments/experimental_study.json](../experiments/experimental_study.json), [recovery_study.json](../experiments/recovery_study.json), [free_lift_attempt.json](../experiments/free_lift_attempt.json) — round-2 studies.
- [experiments/p15_geometry.json](../experiments/p15_geometry.json), [p15_formal_20.json](../experiments/p15_formal_20.json), [p15_failures.json](../experiments/p15_failures.json) — P1.5 geometry, 20 trials, fault handling.
- [docs/media/](media/) — UI screenshots and demo video.
- [assets/gallery/index.html](../assets/gallery/index.html) — asset review.

### 6.1 Demo video and screen evidence

**P1.5 demo:** `docs/media/p15-demo.mp4` (with title/outro cards) shows the initial pin-extended state, verified thumb-back grasp, pin retraction, hand-only free lift, transport to the fixed transfer zone and stable hold, plus the P1.5 PASS / 20-of-20 evidence panel. It is a recorded-state capture from the shipped UI and is **not** an insertion or full-assembly video. P1.5 stills: `docs/media/p15-*.png`, poster `docs/media/p15-poster.jpg`.

The 46.8 s film was captured from the shipped UI against the live backend (`LIVE · RECORDED`) and is included as [`docs/media/bionic-hand-lab-demo.mp4`](media/bionic-hand-lab-demo.mp4). It contains: a 3.6 s title card → meshing overview / Gear Mesh / overview (0–12.5 s body) → hand dexterity approach, grasp close-up, Front Detail, lower/release and overview → Evidence & Acceptance modal (top and scrolled) → meshing audit overview → a 5.2 s evidence outro card. It shows the explicit **FAIL / NOT ACHIEVED** modal and the dexterity **PARTIAL** labels without cuts or masking; it is **not** a full-assembly video.

Stills (all captured from the frozen 13:56:12 build, 1440×900 except the two 1280×720 responsive checks): [Gear Mesh](media/ui-meshing-1440.png), [meshing overview](media/ui-meshing-overview-1440.png), [Grasp Close-up](media/ui-dexterity-1440.png), [Front Detail](media/ui-dexterity-front-1440.png), [dexterity overview](media/ui-dexterity-overview-1440.png), [Evidence panel](media/ui-evidence-1440.png), [1280 mesh](media/ui-meshing-1280.png), [1280 dexterity](media/ui-dexterity-1280.png), plus [poster](media/poster.jpg).

### 6.2 What a PASS_WITH_RESERVATIONS would require next

1. **Free lift and free transport hold are now achieved in P1.5** with the authorized retractable pin (peak 14.83 mm, 13.4 mm transfer, 20/20). Remaining: place/release the gear onto a receiver or shaft, with a target fixture and release sequence; the current target is a held transfer zone.
2. A hand placement/release trajectory and a chamfered target shaft, with measured XY/yaw alignment error and a compliant insertion sequence including jam detection, unload, retract and re-align.
3. Second-gear transport/insertion with phase alignment; real meshing at 48.000 mm centres and documented backlash.
4. A physical lock/retention mechanism; hand-driven drive (or an explicitly justified fixture drive) and post-lock transmission verification.
5. Full-assembly experimental sweep (initial offsets, friction, control gains, dt), real insertion/lock failure-recovery scenarios, and a complete end-to-end video with honest pass rates. Initial P0/P1 sweeps and a controller-gain recovery now exist, but do not cover assembly.
6. Hardware validation if any hardware-performance claims are to be made.
