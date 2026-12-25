# P3 Continuation Delivery — R1/R2 Feasibility & Fixture Study

**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Task:** P3-R1 feasibility → P3-R2 grasp + passive fixture optimisation → P3-R3 second-gear assembly (only if R2 READY)

## Final result

> **P3: BLOCKED**  
> **P3-R1: `INFEASIBLE_WITH_CURRENT_HARDWARE`**  
> **P3-R2: `INFEASIBLE_WITH_CURRENT_HARDWARE` / `NOT_READY`**  
> **P3-R3: NOT EXECUTED**  
> P1.5 PASS · P2 PASS (preserved) · P4 NOT EXECUTED · full V1.1 **FAIL** · project **PARTIAL**

No stable, transportable 31T grasp was found with the fixed CRAFT hand at the 48 mm two-shaft layout. R3 formal assembly, P3 20/20, P3 5/5 fault study, P3 UI mode and P3 video were **not** executed/generated. No success was fabricated.

## What was done

1. **15000-configuration workspace map** for 31T rim (z=45/50 mm) and hub grasps; 96–107 rim centres and 334 hub centres met the kinematic coverage thresholds (pad-centre proxies, not grasps).
2. **13 compatible (N2, B) layouts** (A–B = 48.000 mm, N2 elevated for 17T clearance, ring/stage-B clearances) and **71 IK-ranked candidates** dynamically screened in MuJoCo: settle → open home → close → pin2 retract → curl lift. Thresholds frozen in `experiments/r1_thresholds.json`.
3. **Result:** 12 free lifts (nest=0, hand≥3), only **1** with lift tilt ≤20° — at (22.58,53.86,70.29) mm, **50.8 mm from B**, 19.04° tilt. **0 usable** for 48 mm assembly. Flat grasps tilt 30–90° on pin2 retract.
4. **R2 passive fixtures** at the best flat-grasp candidate (layout 2 c0, N2=(48,88), B=(60.1,68.1), 0°): 7-post cage and C-shaped anti-tilt wall. Controlled comparison: none → gear pushed out (60.7° tilt); posts → gear rides out (30.2°/36.6°, hand force 0.68 N); C-wall → gear wedges/supported (5 guide contacts, 37.5°, z unchanged 57.2 mm). No free flat guide-contact-free lift.
5. **P2/P1.5 baseline protection:** P2 formal frame hash matches (`acee4ddc…`); P2 original release zip untouched (`f1c63054…`); P1.5 tests 7/7; 67/67 tests pass.

## Directory map

```
reports/p3_continuation/
├─ P3_R1_GRASP_FEASIBILITY_REPORT.md
├─ P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md
├─ P3_R3_ASSEMBLY_REPORT.md                 (NOT EXECUTED)
├─ P3_FINAL_ACCEPTANCE_REPORT.md
├─ P3_TEST_MATRIX.md
├─ P3_FAILURE_ANALYSIS.md
├─ P3_ASSET_LICENSE_AUDIT.md
├─ P3_SHA256_MANIFEST.txt
├─ experiments/        workspace maps, multi-layout screen (71), fixture comparison, lift searches, thresholds, prior-round evidence
├─ telemetry/          dynamic_screen_71.csv (+ JSON in experiments)
├─ figures/            5 data visualisations (workspace maps, dynamic screen, fixture comparison)
├─ screenshots/        copies of figures
├─ videos/README.md    no P3 video produced (R3 not executed)
├─ baseline/           P2 baseline hashes, git state
└─ release/            Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip + README + SHA256SUMS
```

Canonical reports are also in `docs/P3_*.md`. The original P2 release (`release/Bionic-Hand-Lab-v0.3.0-p2.zip`) is preserved unchanged.

## What would be needed to continue

- Fixed hardware: a fundamentally different 31T handling concept (e.g., slotted passive sleeve with dedicated finger channels, a different gear feature/trajectory) — not exhausted; or
- Relaxed hardware: larger-aperture/stronger hand, wrist/arm, second hand, or an actively retractable guide (extra actuator, currently outside scope); or
- Accept the current milestone: P2 PASS as delivered, P3 BLOCKED, P4 NOT EXECUTED, full V1.1 FAIL/PARTIAL.

No git commit, tag, push or GitHub Release was performed.
