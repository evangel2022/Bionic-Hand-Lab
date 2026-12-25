# P3-ANIMATION — Final Acceptance Report

**Project:** Bionic Hand Lab · **Sub-project:** P3-ANIMATION (independent preset assembly animation product)  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai) · **Platform:** Windows · DSH only  
**Product version:** `1.0.0-p3-animation`

## 1. Verdict

> ## **P3-ANIMATION product: DELIVERED — PASS for the visual-demonstration scope, with disclosed limitations**
>
> **This is NOT a P3 physics pass.** The real-physics record is unchanged and explicitly preserved:
> **P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3 NOT EXECUTED · P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.**
>
> The animation at `/animation/` is a **preset, choreographed visual demonstration** built from the real CRAFT hand, real 17T/31T gear geometry and local licensed assets. It does not claim that MuJoCo validated the grasp, pin release, lift, attitude change, transport, insertion or transmission.

## 2. What was delivered

### 2.1 Complete interactive product

- **URL:** `http://127.0.0.1:8765/animation/` (served by the existing FastAPI app from `animation/dist/`; additive route, four legacy modes untouched).
- **Independent source:** `animation/` (Three.js r170 + Vite 5; reuses existing `web/node_modules`, no duplicate install).
- **12-stage / 72.0 s full assembly animation:** workcell initialize → hand approach → finger closure → locating pin retraction → gear lift → attitude adjust → transport to B → phase alignment → lower & mesh → release & withdraw → transmission demo → final product.
- **8 camera stations:** Workcell overview, Grasp close-up, Locating pin, Attitude adjust, Transport, Phase align, Mesh & seat, Final product; Auto camera follows the stage; user override.
- **Timeline controls:** play/pause, reset, stage jump, timeline drag, 0.5×/1×/2×, loop, prev/next stage; keyboard shortcuts; deterministic seek and repeat.
- **Technical telemetry:** 15 hand joint targets with bars, 17T/31T poses/yaw/tilt, pin travel, insertion depth, phase error/lock, ω17/ω31, fixed 48.000 mm centre distance and −17/31 theoretical ratio — all clearly branded **PRESET**.
- **Bilingual UI (EN / 中文):** all stage names/descriptions, controls, telemetry labels, About/honest-limits modal; responsive at 1280/1024/768/390 widths.
- **About / honest limits modal:** explains what is real (meshes, topology, ranges, geometry, phase check), what is staged/unverified, structural limits (31T solid collision disc r=3.13–28.5 mm; only tooth-rim band; no wrist/arm/second hand), controls and links to evidence.

### 2.2 Video & screenshots

- **Full demo video:** `reports/p3_animation/video/p3-animation-demo.mp4`
  - 1440×900, 15 fps, H.264 High / yuv420p, **79.0 s** total (3 s intro card + 72.0 s animation + 4 s outro card), **20,115,682 bytes (19.18 MiB)**.
  - SHA-256 `477b67192c85f9568fe2327cd5ed105db73cebc402217a891ce19742aa1fc7b4`.
  - Built from 1,080 deterministic frames captured from the live running animation (hardware GPU, 0 console errors) + project-made cards; no prerendered fake success, no third-party music/voice.
  - Copy: `docs/media/p3-animation-demo.mp4` (new; P2 video untouched).
- **18 screenshots** at 1440×900 & responsive breakpoints under `reports/p3_animation/screenshots/`: 01 initialize, 02 approach, 03 grasp, 04 pin retract, 05 lift, 06 attitude, 07 transport, 08 phase align, 09 lower/mesh, 10 release, 11 transmission, 12 final product, About (zh), 1280×800, 1024×768, 768×900, 390×844, plus lower-mesh final.

### 2.3 Documentation & evidence

- `docs/P3_ANIMATION_TECHNICAL_NOTES.md` — architecture, assets, mapping, kinematics, collision diagnostic, determinism, limits, commands.
- `docs/P3_ANIMATION_TEST_REPORT.md` — 13 Node + 46 UI + 4 Python guards, mesh/collision checks, P1.5/P2 regression.
- `docs/P3_ANIMATION_LICENSE_AUDIT.md` — provenance & licences (CRAFT MIT, Poly Haven CC0, project Apache-2.0 / docs CC BY 4.0; no new third-party assets).
- `animation/README.md` — bilingual user/developer guide (controls, run/build/test, architecture, limitations).
- `reports/p3_animation/` — screenshots, video, evidence copies, telemetry CSV, baseline hashes, manifests, release candidate.
- `reports/p3_animation/P3_ANIMATION_SHA256_MANIFEST.txt`; release candidate `reports/p3_animation/release/Bionic-Hand-Lab-P3-Animation-v1.0.0.zip` (+ its own `SHA256SUMS.txt`, `README.md`).

### 2.4 Tests & audit

| Check | Result |
|---|---|
| Node choreography (13 tests: ranges, timeline, continuity, phase, ratio, mesh, events, determinism) | **13/13 pass** |
| Playwright UI regression (46 checks: boot, play/pause, speed, scrub, stages, cameras, language, modal, determinism, telemetry, responsive, console errors) | **46/46 pass**, 0 console errors |
| Full pytest (`pytest tests -q`) | **71 passed** (67 legacy + 4 animation guards) |
| Real tooth-profile check (collision STLs, 48.000 mm) | correct phase min clearance **0.0759–0.0769 mm**; half-pitch error **−2.8753 mm** overlap |
| MuJoCo collision diagnostic (preset poses, throw-away data — not physics run) | max hand–31T overlap **2.85 mm**, max hand–17T **0.55 mm**; **0** hand–gear contacts after release; no hand–17T contact during approach/grasp |
| P2 regression | `p2.run_p2(write=False)` pass; frame hash `acee4ddc…` matches formal 20/20 |
| P1.5 | unchanged; tests pass within 71 |
| Delivery audit `tools/audit_project.py` | **OK** — 130/130 required files, **0 broken Markdown links**, 81/81 asset hashes valid |
| Video capture | 1,080 body frames captured with hardware GPU (ANGLE/D3D11), 0 console errors; 79.0 s H.264/yuv420p |

## 3. Real vs preset vs unverified — explicit separation

| Category | Content |
|---|---|
| **Real, preserved physical results** | P1.5 PASS (free lift/transport, 20/20, 5/5); P2 PASS (single-gear insertion 20/20, 5/5, 8.50 mm, offA 0.07 mm, tilt 0.00°); P3-R1/R2/R4 BLOCKED; P3-R3/P4 not executed; full V1.1 FAIL/PARTIAL. **Not modified by this task.** |
| **Real assets / geometry used by animation** | CRAFT hand rig & 20-DOF topology/axes/ranges from manifest; 17T/31T GLBs; 48.000 mm A–B; 31T Ø66 mm / 45.6 g / Ø6.2 mm bore; pin Ø5.8 mm / 12 mm travel; seat top 20.0 mm / shaft top 28.5 mm; real 31T collision solid disc r=3.13–28.5 mm (z±7) and tooth band r=28.5–33; real tooth-profile phase check; local HDRI/decor. |
| **Preset animation (not physics-validated)** | All motion timing & trajectories: finger approach/closure, pin retract under grip, lift off nest, in-hand tilt/roll/yaw, carry, phase rotation, lowering, insertion, release, 17T drive transmission. **GRASP** is a settled static MuJoCo contact pose (axis tilt 0.5°, 13 hand–31T contacts, 0 hand–17T); subsequent poses are informed, collision-fitted extrapolations. |
| **Not achieved / not claimed** | A physically validated 31T grasp/release/lift, in-hand reorientation, transport, hand-driven insertion/seating, independent retention or meshing; P3 20/20; P3 5/5; P3 production UI mode in the legacy app; mechanical feasibility proof; force-closure / friction margin / dynamic stability. |

## 4. Honest limitations (must accompany any use)

1. **P3 remains BLOCKED.** The animation is the user-directed separate visual product; it must not be cited as proving P3 mechanical feasibility or as a P3 PASS.
2. **Staged grasp & transport.** The fixed CRAFT hand's real collision geometry cannot satisfy P3-R4 Gates 1–4; this animation stages them by choreography. R4-B's in-hand reorientation is visual only.
3. **Contact approximation.** Real-collision diagnostic shows up to 2.85 mm hand–31T soft-contact overlap during lift and ≤0.55 mm hand–17T near phase alignment; no dynamic contact/friction validation. Visual meshes vs collision proxies differ.
4. **Transmission is a kinematic display.** 17T is the prescribed drive; ω31/ω17 = −17/31 exactly; hand is parked (not hand-driven); no torque/load/meshing efficiency measurement.
5. **17T is initially seated at A** in this demo (P2 inserted it from its own nest); the animation does not re-run P2. The gantry is a static hand mount, not a robot arm; no wrist/arm/second hand/wrist DOF added.
6. **P3 production items not delivered:** no P3 formal 20/20, no P3 formal 5/5 fault study, no P3 state machine, no P3 mode in legacy four-mode UI, no P3 physics acceptance. The animation's `/animation/` page is an independent presentation product.

## 5. Baseline protection

| Artifact | State |
|---|---|
| P2 original release zip | untouched — SHA-256 `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a` |
| P3-R2 release zip | untouched — `ab5732ec08bfbc29087a3c6048b38b33176b783ae0e1d3ce57299e717a63c19a` |
| P3-R4 release zip | untouched — `be73ba1391cf20044ecaa8f1f347fd04ff8be95531e40a368ecdc961e8ad9786` |
| P1.5/P2 experiments, runs, reports, media | untouched; P2 frame-hash regression verified |
| Legacy four-mode UI (`web/dist`) | untouched; `/` still serves it; API meta still 4 modes and FAIL verdict |
| `simulation/scene.py` P3 experimental constants | preserved (P3_R4 settings; default no guides/collar); P2/P1.5 paths unchanged |
| Git | **no commits**; no commit/tag/push/GitHub Release; no reset/clean; no remote change |

## 6. Release candidate

- Archive: `reports/p3_animation/release/Bionic-Hand-Lab-P3-Animation-v1.0.0.zip`
- Exact size/SHA-256: recorded in `reports/p3_animation/P3_ANIMATION_SHA256_MANIFEST.txt`, `reports/p3_animation/release/SHA256SUMS.txt` and the final chat response (after packaging).
- Contents: complete current project working tree (animation source/dist/video/screenshots/docs, real assets, tests, prior P3-R1–R4 evidence, runs, legacy UI) excluding `.venv`, `node_modules`, capture caches, video-frame scratch and **all old release archives** (P2/P3-R2/P3-R4 zips remain separately preserved, untouched). The animation runs from the included prebuilt `animation/dist/` via the included FastAPI server; no frontend install required to view.

## 7. Recommended next steps

1. **If the priority is the animation product:** present `/animation/` + video; use the provided evidence/manifest; optionally extend with an audio-free narrated version or additional cameras — not required for this delivery.
2. **If the priority is P3 physics:** do not treat the animation as a solution. Re-scope to a fundamentally different 31T handling/fixture concept (e.g. slotted passive sleeve with dedicated finger channels) or relax hardware (larger hand, wrist/arm, second hand, active retractable guide); a new R1 would be required.
3. **Before any public release:** user-controlled git commit/tag/push/GitHub Release is still unauthorized/unexecuted; final legal review of licences is recommended.

**Final:** P3-ANIMATION delivered (preset visual product) · **P1.5 PASS · P2 PASS** · **P3-R4 BLOCKED** · **P3-R3/P4 NOT EXECUTED** · **full V1.1 FAIL** · **project PARTIAL**.
