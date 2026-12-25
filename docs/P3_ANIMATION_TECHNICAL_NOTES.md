# P3-ANIMATION — Technical Notes

**Project:** Bionic Hand Lab · independent preset assembly animation product  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Engine:** DeepSeek Harness (DSH) only · Three.js r170 · Vite 5 · Node 26 · Python 3.14 / FastAPI

> **Read this first.** P3-ANIMATION is a **preset visual demonstration**, not a MuJoCo experiment. The real-physics record is unchanged: **P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3 NOT EXECUTED · P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL**. Nothing in this animation changes those verdicts or proves mechanical feasibility.

---

## 1. What was built

An independent, additively-routed 3D animation product at **`/animation/`** (served by the existing FastAPI app from `animation/dist/`), reusing the project's real CRAFT hand rig, real 17T/31T gear GLBs, workcell conventions and local Poly Haven HDRI/decor.

| Layer | File(s) | Role |
|---|---|---|
| Presentation | `animation/index.html`, `src/styles.css`, `src/main.js` | Bilingual EN/中文 UI, stage list, timeline/scrub, speed/loop, 8 cameras, telemetry, labels, About/honest-limits modal, keyboard shortcuts, `window.__ANIM__` hook |
| Three.js stage | `animation/src/stage.js` | Renderer, PBR materials, HDRI, shadows, table/workcell, A/B shafts & seats, elevated N2 + retracting pin rail, gantry, hand, gears, phase ring, contact glow, camera controller |
| Choreography | `animation/src/choreography.js` | Pure deterministic data/functions: 12 stages / 72.0 s, hand target poses, gear trajectories, tilt/yaw/phase, insertion, transmission, telemetry, derived events |
| Build | `animation/vite.config.js`, `package.json` | Vite build to `animation/dist`; aliases Three.js from existing `web/node_modules` (no duplicate dependency) |
| Evidence | `animation/evidence/`, `reports/p3_animation/` | Mesh-clearance check, collision diagnostic, static grasp/snapshot records, grip solver, UI test results, video capture metadata, screenshots, video |
| Tests | `animation/tests/choreography.test.mjs` (13), `ui-regression.mjs` (46), `tests/test_p3_animation.py` (4) | Timeline/ratio/range/determinism, browser UI flows, delivery guards |

No existing P1.5/P2 UI mode, API, run, report, experiment or release zip was rewritten. The only server change is an additive `/animation` static mount before the SPA fallback (`simulation/server.py`), guarded by directory existence.

## 2. Asset reuse and geometry

| Asset | Source | Use in animation |
|---|---|---|
| CRAFT hand rig | `assets/hand/web/hand_rig.glb` + `hand_visual_manifest.json` | 20 revolute joints, 15 driven DOF (4th joint coupled to 3rd by equality in MuJoCo). Node quaternions are set from **the real manifest axes and ranges**; no skeleton/finger-length changes; no wrist/arm/second hand |
| 17T gear | `assets/gears/gear_z17.glb` | Real GLB; radius 19 mm tip, 14.5 mm root; seated at A |
| 31T gear | `assets/gears/gear_z31.glb` | Real GLB; radius 33 mm tip, 45.6 g, Ø6.2 mm bore; handled at elevated N2 then B |
| Workshop | `assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr` + `models/*` (chest, vice, crate, wrench, screwdriver) | Local CC0 environment/decor; darkened/lit for presentation |
| Fixtures | Built parametrically in `stage.js` | Tooling plate, raised A/B stations (seat top z=20 mm, shaft top z=28.5 mm, 48 mm apart), 31T nest N2=(36,90) mm with ring top z=43 mm, Ø5.8 mm pin with 12 mm travel rail, fixed overhead hand gantry. **The hand base is fixed; the gantry is a static mount, not a robot arm** |

Workcell (Z-up, metres, truncated): `A=(0.0121,0.0681,0.027)`, `B=(0.0601,0.0681,0.027)` → **48.000 mm**; `N2=(0.036,0.090,0.050)`. 17T sits at A throughout; 31T starts on N2, is lifted, moved to B and lowered onto shaft B.

## 3. Choreography

12 contiguous stages, 72.0 s, 15 fps-friendly but rendered at 60 Hz / seekable at any time:

| # | Stage | Time | Camera | Content |
|---:|---|---|---|---|
| 1 | Workcell Initialize | 0–4.0 | overview | 17T at A, 31T on N2, pin extended, hand home |
| 2 | Hand Approach | 4.0–8.5 | hand | fingers straight/open approach N2 (designed to avoid sweeping through 17T at A) |
| 3 | Finger Closure | 8.5–12.5 | hand | closure to the settled grasp pose |
| 4 | Locating Pin Retract | 12.5–16.5 | pin | pin rail/pointer moves 12.0 mm down; gear remains held |
| 5 | Gear Lift | 16.5–22.0 | hand | gear clears nest/pin; moves to lifted hold point C=(48,64,60) mm |
| 6 | Attitude Adjust | 22.0–28.5 | attitude | tilt ramps to ≈13.4° (12°+6° components), yaw 0→30°, returns level |
| 7 | Transport to B | 28.5–34.5 | transport | swings above the assembly area to Pc=(60,60,68) mm |
| 8 | Phase Alignment | 34.5–41.0 | phase | moves to Pb=(60,70,52) mm above B; yaw 65°→174.193548°; lock at 41.0 s |
| 9 | Lower & Mesh | 41.0–48.0 | mesh | lowers onto B; tooth contact at ≈44.0 s, shaft entry ≈44.3 s, seat at 47.3 s, depth 8.50 mm |
| 10 | Release & Withdraw | 48.0–54.5 | overview | fingers open; hand returns home; gear stays seated |
| 11 | Transmission Demo | 54.5–64.5 | mesh | 17T rotates +180° (eased); 31T rotates −98.71°; ω31/ω17 = −17/31 |
| 12 | Final Product | 64.5–72.0 | hero | assembled pair on the fixed twin shafts; slow hero drift |

Stage texts in `choreography.js`/UI explicitly describe the grasp, release, attitude and insertion as preset; the top badge always says `PRESET ANIMATION · NOT PHYSICS-VERIFIED`; telemetry is labelled `PRESET`.

## 4. Hand articulation

- The manifest defines 20 joint angles (`qpos_adr 0..19`); animation targets are 15 values, expanded by the same coupling as the MuJoCo model: `[spread,a,b,b]` per finger and `[mcp,t2,t3,t3]` for thumb.
- `qposFromManifest()` clamps every joint to `range_deg` from `hand_visual_manifest.json`; a dense 0.05 s sweep in tests finds **zero violations**.
- **GRASP** uses a **real settled MuJoCo collision configuration** (layout0 candidate c3): 31T at N2, pin present, axis tilt ≈0.5°, 13 hand–31T contacts, 0 hand–17T contacts (`evidence/static_grasp_search.json`, `c3_physical_snapshots.json`).
- **PRE** (approach) keeps fingers straight/open to avoid sweeping through the 17T at A. In a diagnostic with the real collision geoms, approach/grasp shows **0 hand–17T contacts** and no hand–31T contact before 4 s.
- **LIFT / ATT / CARRY / PHASE / LOWER** are informed extrapolations of the grasp pose. They are **preset, not physics-validated**. The hold points were fitted to these hand poses with a collision-aware search (`evidence/grip_solver.json`, `solve_grip_positions.py`, `solve_grip2.py`).

## 5. Gear kinematics and mesh validity

- **Centre distance** is exactly 48.000 mm at all times; final 31T pose equals B; 17T stays at A.
- **Mesh phase:** 31T final yaw = `174.193548°` = π − π/31. During transmission `yaw31 = 174.193548° − (17/31)·yaw17`; at 17T=180°, 31T=75.4839°. Direction is opposite; ratio is exactly −17/31 at every drive sample; angular velocity is zero at both ends.
- **Real tooth-profile clearance check** (`tools/check_gear_mesh.py`, real collision tooth STLs, 2D convex hull SAT): sampled animation states (tooth contact → final) have **min clearance 0.0759–0.0769 mm**; correct static phase gives 0.0769 mm; a **half-pitch error** (y31=5.806°) gives **−2.8753 mm overlap**. Correct phase at 17T=0 is 0.0769 mm.
- **Transmission** is a kinematic gear-train demo (17T is the prescribed drive); it is **not** a measured hand-driven experiment. The hand is parked during the drive.
- **Insertion:** shaft B top z=28.5 mm, seat top z=20.0 mm; 31T hub bottom = centre z − 7 mm. Depth = clamp(28.5 − (z₃₁ − 7), 0, 8.5) mm → 0 before shaft entry, **8.50 mm** seated. Mesh contact begins when 31T tooth bottom (z−5) meets the 17T top at z=37.5 mm centre height; shaft entry at 35.5 mm.

## 6. Collision / penetration diagnostic (honest limits)

`tools/check_hand_gear_clearance.py` teleports the preset 31T pose into a throw-away `MjData` with the **real P3 collision model** (no guides/collar), applies the preset hand joint angles, runs `mj_forward`, and measures hand–gear contact overlap. **This is diagnostic only — not a simulation run or a physics claim.** Full data: `animation/evidence/penetration_diagnostic.json` (0.25 s sampling, 289 samples).

| Interval | max hand–31T overlap | max hand–17T overlap | Note |
|---|---:|---:|---|
| 0–4 s | 0 mm | 0 mm | no contact before approach |
| 4–8.5 s approach | 0 mm | 0 mm | straight/open approach avoids 17T |
| 8.5–16.5 s closure/pin | 1.96 mm | 0 mm | settled contact configuration |
| 16.5–22 s lift | **2.85 mm** | 0 mm | soft-contact overlap during lift transition |
| 22–28.5 s attitude | ≤ ~1.2 mm | 0 mm | holds at C while tilting |
| 28.5–41 s transport/phase | ≤ ~1.2 mm | **≤0.55 mm** | close passes near 17T; no gross penetration |
| 41–48 s lower/mesh | ≤0.11 mm | ≤0.11 mm | gears mesh; hand releases from rim |
| 48–72 s release/transmission/final | **0 mm** | **0 mm** | hand clear; only gear–gear mesh contact |

**Interpretation:** with the real soft-contact collision proxies, hand–31T overlap peaks at **2.85 mm** during lift and hand–17T at **0.55 mm** near phase alignment; these are contact-compliance overlaps, not fingers passing through the gear. The previous C2 ctrl pose had >10 mm overlap and collided with 17T (10.35 mm); using the settled grasp + open approach + collision-fitted hold points eliminated all gross interpenetration. **Not claimed:** zero contact force/penetration at every sub-frame, physical force closure, friction margin, or dynamic stability. The animation is a visual product; P3 physics remains BLOCKED.

## 7. Determinism, state and controls

- `stateAt(t)` is a pure function of time; no randomness, no wall-clock inside the data model. Same `t` → identical hand targets, gear poses, telemetry. Tests seek out of order and compare full state JSON.
- Playback uses wall-clock delta (capped at 1.0 s) so slow/software GPUs skip frames instead of slowing the timeline. For video/product capture, frames are generated by deterministic `seek(t)` (no dropped frames).
- Controls: play/pause, reset, prev/next stage, stage click, timeline drag, 0.5×/1×/2×, loop, 8 camera stations + Auto, language EN/中文, About modal. Keyboard: `Space`, `R`, `←/→` (±1 s), `Shift+←/→` (stage), `1–8` cameras, `A` auto camera, `L` language, `?`/`I` info, `Esc` close.
- Capture/QA hook: `window.__ANIM__` with `seek`, `play`, `pause`, `reset`, `jumpStage`, `setCamera`, `setAutoCam`, `setLang`, `getState`, `getSnapshot`, `getDiagnostics`, etc. URL params: `?paused=1&t=25&camera=mesh&lang=zh&loop=1&speed=2&info=1`.
- Telemetry: stage/progress, 15 joint targets with bars, 17T/31T pose & yaw, tilt, pin travel, insertion depth, phase error/lock, ω17/ω31, fixed 48.000 mm and −17/31. All derived from the preset timeline, never from MuJoCo.

## 8. Run / build / test

```powershell
# project server (already serves /animation after restart)
.\.venv\Scripts\python.exe -m simulation.server
# open http://127.0.0.1:8765/animation/

# rebuild front-end (uses existing web/node_modules)
node web/node_modules/vite/bin/vite.js build --config animation/vite.config.js

# pure choreography tests (13)
node --test animation/tests/choreography.test.mjs
# browser UI regression (46; needs server + Chrome)
node animation/tests/ui-regression.mjs
# product guards / full suite (71)
.\.venv\Scripts\python.exe -m pytest tests -q
# geometry / evidence regeneration
.\.venv\Scripts\python.exe animation/tools/check_gear_mesh.py
.\.venv\Scripts\python.exe animation/tools/check_hand_gear_clearance.py
```

Dev server: `cd animation && node ../web/node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5177` (proxies `/assets` and `/docs` to 8765).

## 9. Known limitations & unverified assumptions

1. **Grasp is staged.** The GRASP pose is a settled MuJoCo static configuration, but pin retraction/lift/attitude/carry/lower/release are not validated as a physical sequence; P3-R4 concluded the fixed hand cannot meet Gates 1–4. Do not cite this animation as physical feasibility evidence.
2. **Attitude “in-hand reorientation”** is preset joint/gear trajectories; R4-B was NOT achieved.
3. **Transmission** is a kinematic display with a prescribed 17T drive; it is not a measured hand-driven meshing experiment and has no torque/load model.
4. **Contact approximation:** MuJoCo collision diagnostic shows up to 2.85 mm soft overlap during lift and 0.55 mm hand–17T near phase alignment; no dynamic contact/friction validation. Visual GLB vs collision proxy differences exist.
5. **Pose extrapolation:** LIFT/ATT/CARRY/PHASE/LOWER hand targets are informed extrapolations (preset); only GRASP was settled in MuJoCo. No in-hand grasp-force closure guarantee.
6. **Garment of presentation:** the gantry is a static mounting structure; no wrist, arm or second hand was added. The camera views and labels are presentation choices; the 17T at A starts seated (unlike P2, which inserted it).
7. **Not a product certification:** no real hardware, no dynamics acceptance, no P3 20/20 or 5/5, no P3 UI mode in the legacy four-mode app. The animation lives at `/animation/` and is clearly separated.

## 10. Files

Key evidence under `animation/evidence/`: `gear_mesh_check.json`, `penetration_diagnostic.json`, `static_grasp_search.json`, `c3_physical_snapshots.json`, `c2_physical_snapshots.json`, `c0_physical_snapshots.json`, `grip_solver.json`, `mesh_samples.json`, `animation_samples_0p25.json`.

Delivery/release index: `reports/p3_animation/README.md`. Test report: `docs/P3_ANIMATION_TEST_REPORT.md`. Acceptance: `docs/P3_ANIMATION_ACCEPTANCE_REPORT.md`.
