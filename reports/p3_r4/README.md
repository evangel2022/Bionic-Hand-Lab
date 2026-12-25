# P3-R4 Delivery — Final 31T Grasp & Attitude Reorientation Campaign

**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Execution engine:** DeepSeek Harness only

## Final verdict

> ## **C. P3-R4 BLOCKED**
> - R4-A grasp geometry: **no qualified grasp** (Gate 1 FAIL)
> - R4-B in-hand reorientation: **not executable / not achieved** (Gate 2 fails by precondition)
> - R4-C passive release: **not ready** (collar invalid; pin sweep 0/5; guides fail)
> - R4-D joint path: **not executed**
> - P3-R3 **not executed**; P3 formal 20/20 **not run**; P3 formal 5/5 **not run**; P3 UI **not integrated**; P3 video **not produced**
> - P1.5 PASS · P2 PASS (preserved) · P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL

## Decisive finding

The actual 31T **collision** `ring_*` pieces form a **solid disc r=3.13–28.5 mm, z±7 mm** (24 pieces); teeth are r=28.5–33 mm, z±5 mm. There is **no open hub/web side**; only the 4.5 mm × 10 mm tooth-rim band and top/bottom faces are exposed. Therefore hub pinch and low collars are geometrically impossible (collar at r=18.6–20.4 mm: 32 geoms / **114 contact points at rest**). 17T has the same solid-disc construction (r 2.62–14.5, z±7).

## What was tested in R4

- **R4-A:** re-used 15k-config workspace map and 71-candidate R1 dynamic screen; new **diametric thumb-opposed rim-pinch** search: **75 candidates**, 0/75 free low-tilt lifts (flat grasps 0.5–4.5° become 25–90° tilt after pin2 release).
- **R4-B:** preliminary yaw test with pin2 absent; gear ejected during close to (60.97,62.96,32.86) mm, tilt 90.75°, hand0 — no held state for reorientation.
- **R4-C:** pin2 engagement sweep 2/4/6/8/10 mm: 0/5; low web/hub collar invalid by solid disc; post cage/C-wall fail as in R2.
- **R4-D:** not executed (Gate 1 not met).

## Directory map

```
reports/p3_r4/
├─ P3_R4A_GRASP_GEOMETRY_REPORT.md
├─ P3_R4B_ATTITUDE_REORIENTATION_REPORT.md
├─ P3_R4C_PASSIVE_RELEASE_REPORT.md
├─ P3_R4D_JOINT_PATH_REPORT.md
├─ P3_R4_FINAL_REPORT.md
├─ P3_R4_SHA256_MANIFEST.txt
├─ experiments/     gear_collision_extents.json, diametric_screen.json, pin_engagement_sweep.json, r4_collar_invalid.json, r4_collar_c0_lift.json, r4b_yaw_prelim.json, r4_summary.json, p3r4_*.py
├─ telemetry/       diametric_screen_75.csv (+ JSON)
├─ figures/         gear31_solid_disc_section.png
├─ screenshots/     copy of figure
├─ videos/README.md no P3 success video (R3/R4 not executed)
├─ baseline/        R4 baseline hashes, git status
└─ release/         Bionic-Hand-Lab-v0.3.0-p3r4-blocked.zip + README + SHA256SUMS
```

Prior P3-R1/R2 evidence remains in `reports/p3_continuation/` unchanged. P2 original release `release/Bionic-Hand-Lab-v0.3.0-p2.zip` remains untouched (`f1c63054…`).

## Unexplored directions

Fundamentally different 31T handling feature/trajectory; slotted passive sleeve with dedicated finger channels; relaxed hardware (larger hand, wrist/arm, second hand); actively retractable guide (extra actuator, currently outside scope); hardware experiments.

No git commit, tag, push or GitHub Release was performed.
