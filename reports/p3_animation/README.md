# P3-ANIMATION Delivery — Preset 17T/31T Assembly Animation Product

**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai) · **Product:** `1.0.0-p3-animation`  
**Live product:** `http://127.0.0.1:8765/animation/` (source `animation/`, built `animation/dist/`)

> **PRESET ANIMATION — NOT A PHYSICS-VERIFIED RESULT.**  
> Real-physics status unchanged: **P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL**.

## What is here

| Item | Location |
|---|---|
| Complete demo video (79.0 s, 1440×900, 15 fps, H.264/yuv420p, 19.18 MiB) | `video/p3-animation-demo.mp4` (+ copy `docs/media/p3-animation-demo.mp4`) |
| Video capture metadata | `video_capture.json`; verification frames `video/verify_t*.jpg`, `video/verify_contact.jpg` |
| 18 UI screenshots (12 stages, About-zh, 4 responsive breakpoints, lower-mesh) | `screenshots/` |
| Reports (copies of docs) | `P3_ANIMATION_ACCEPTANCE_REPORT.md`, `P3_ANIMATION_TECHNICAL_NOTES.md`, `P3_ANIMATION_TEST_REPORT.md`, `P3_ANIMATION_LICENSE_AUDIT.md`, `ANIMATION_README.md` |
| UI regression (46/46, 0 console errors) | `ui_regression.json` |
| Stage/event telemetry (preset) | `telemetry/stage_timing.csv`, `telemetry/events.csv` |
| Geometry evidence | `evidence/gear_mesh_check.json`, `evidence/penetration_diagnostic.json`, `evidence/static_grasp_search.json`, `evidence/c3_physical_snapshots.json`, `evidence/grip_solver.json`, `evidence/animation_samples_0p25.json` |
| Scripts copies | `tools/` (mesh check, collision diagnostic, grasp/snapshot recording, grip solver, capture, cards, packing) |
| Baseline hashes & git state | `baseline/hashes.json`, `baseline/git_status.txt`, `baseline/git_log.txt` |
| SHA-256 manifest | `P3_ANIMATION_SHA256_MANIFEST.txt` |
| Independent release candidate | `release/Bionic-Hand-Lab-P3-Animation-v1.0.0.zip` (+ `release/SHA256SUMS.txt`, `release/README.md`) |

## Quick facts

- 12 stages · **72.0 s** animation · 3 s intro + 4 s outro → **79.0 s** video · **8 cameras** · bilingual **EN / 中文** · timeline/scrub/speed/loop/stage jump · deterministic seek.
- Real CRAFT hand rig (20 joints / 15 actuators, real ranges; no wrist/arm/second hand); real 17T/31T GLBs; **48.000 mm** A–B; phase 174.193548°; transmission **ω31/ω17 = −17/31** (17T +180°, 31T −98.71°).
- GRASP uses a settled static MuJoCo contact configuration (axis tilt 0.5°, 13 hand–31T contacts, 0 hand–17T). Everything after is preset, collision-fitted choreography — **not a physics validation**.
- Real tooth clearance: 0.0759–0.0769 mm at animation mesh phase; wrong half-pitch −2.8753 mm. Collision diagnostic: max hand–31T overlap 2.85 mm (soft contact during lift); max hand–17T 0.55 mm; 0 hand–gear contact after release.
- Tests: **13/13 Node** + **46/46 Playwright UI** + **4 Python guards**; full pytest **71 passed**.
- Old releases untouched: P2 `f1c63054…`; P3-R2 `ab5732ec…`; P3-R4 `be73ba13…`. No git commit/tag/push/Release.

## Honest limits

This is a visual demonstration product, not a P3 physics pass. Grasp release/lift/attitude/transport/insertion/release/transmission are staged; R4-B in-hand reorientation was not achieved; transmission is a kinematic 17T-drive display; contact overlap residuals and proxy approximations are disclosed in Technical Notes §6. The P3-R1–R4 BLOCKED verdict and full V1.1 FAIL/PARTIAL remain.

Full details: [P3_ANIMATION_ACCEPTANCE_REPORT.md](P3_ANIMATION_ACCEPTANCE_REPORT.md), [P3_ANIMATION_TECHNICAL_NOTES.md](P3_ANIMATION_TECHNICAL_NOTES.md), [P3_ANIMATION_TEST_REPORT.md](P3_ANIMATION_TEST_REPORT.md), [P3_ANIMATION_LICENSE_AUDIT.md](P3_ANIMATION_LICENSE_AUDIT.md).
