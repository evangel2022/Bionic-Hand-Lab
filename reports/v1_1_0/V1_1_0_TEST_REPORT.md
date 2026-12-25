# Bionic Hand Lab v1.1.0 — Test & Regression Report

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Scope:** showcase product tests, regression of the P1.5/P2/P3 research record, release checks. **Not a physics validation.**

## 1. Summary

| Suite | Command / evidence | Result |
|---|---|---|
| Node choreography (13) | `node --test animation/tests/choreography.test.mjs` | **13 / 13 pass** |
| Node v1.1 invariants (7) | `animation/tests/v1_1.test.mjs` | **7 / 7 pass** (total **20 / 20**) |
| Playwright UI (60, hardware GPU) | `node animation/tests/ui-regression.mjs` → `reports/v1_1_0/ui/ui_regression.json` | **60 / 60 pass**, 0 console/page errors |
| Python product + v1.1/release guards (5) | `pytest tests/test_v1_1_0.py` | **5 / 5 pass** |
| Full pytest | `pytest tests -q` | **76 passed** (67 legacy P0–P3/R4 + 4 v1.0 animation + 5 v1.1) |
| Delivery audit | `tools/audit_project.py` | **OK** — 130/130 required files, 0 broken links, 81/81 asset hashes |
| P2 production regression | `p2.run_p2(write=False)` | **pass**; frame hash `acee4ddc…` matches formal 20/20 |
| Tooth clearance | `animation/tools/check_gear_mesh.py` | 0.0759–0.0769 mm; half-pitch error −2.8753 mm |
| Collision diagnostic | `animation/tools/check_hand_gear_clearance.py` | hand–31T **2.85 mm** max; hand–17T **0.00 mm** (improved from 0.55); 0 after release |
| Consumer release | `release/Bionic-Hand-Lab-v1.1.0.zip` | see outer SHA file; content/forbidden-path checks in pytest; standalone smoke test below |

Exact per-check results: `reports/v1_1_0/ui/ui_regression.json`; Node stdout captured in the delivery log; evidence under `animation/evidence/`.

## 2. Node tests (20)

**Choreography 13** (unchanged scope, v1.1 timeline): stage table & cameras; joint ranges (zero violations); boundary continuity; initial state; pin travel; gear path/lift/transport clearance; attitude (tilt 13.32°); centre distance 48.000; phase; lowering & seated 8.50 mm; transmission ratio/direction/continuity/final; event list; deterministic repeat.

**v1.1 invariants 7** (`v1_1.test.mjs`):
1. Mechanical topology — 20 hinge joints / 15 actuators / 5 coupled equalities; real bodies (incl. `thumbmcp`), no wrist/arm/second hand; manifest signature `b7bfebdd…` pinned; real ranges/axes unchanged.
2. Gears — real collision tooth counts 17/31; GLBs present; 48.000 mm; final yaw 17T=180°, 31T=75.4839°; insertion 8.50; seated.
3. All 12 stages reachable in order; 8 cameras / FOV 24–33.
4. 30 fps timeline signature frozen: `995f4b72…` over 2,160 states; reverse-order probe deterministic.
5. 30 fps phase continuity & transmission ratio; max yaw step 2.563°/frame; phase error 0 after lock.
6. Collision evidence guard — max hand–31T ≤2.86 mm; hand–17T ≤0.05 mm (all rows); no hand–gear contact after release; tooth clearance >0.05 mm; half-pitch < −1 mm.
7. Repeated playback (5 loops of key states) finite & identical; every state `input='preset-animation'`, `physicsVerified=false`.

## 3. Playwright UI regression — 60 checks

Run at 1440×900 default with **hardware GPU** (ANGLE/D3D11). Passed checks cover:

- **Boot/assets/honesty (7):** dynamic hand, 2 gear GLBs, HDRI, 5 decor; 0 errors; 12 stages, 8 cameras; preset badge; `physicsVerified=false`; `v1.1.0` identity; initial telemetry; no console errors.
- **Playback & speed (5):** play advances; pause halts; pause icon; 2× faster; active speed state.
- **Timeline/stages (8):** scrub to 25 s → ATTITUDE/tilt 13.32°; 15 joint cells; stage click; next/prev; loop wrap; reset; final 12/12; telemetry.
- **Cameras & language/modal (11):** auto hand; manual mesh + label; auto re-enable; EN→ZH→EN; Chinese preset notice; About modal; Esc; key data.
- **Determinism/key state (8):** out-of-order seeks identical; lock at 41.0 s; seated 8.50 mm at 48.0 s; gear at B; ratio at 60 s; final yaws/home; etc.
- **Keyboard & responsive (10):** Space, R, 3, A; 1280/1024/768/390 no horizontal scroll, dock in view, 12 stages & 8 cameras, side panels collapse.
- **v1.1 cinema/hardening (13):** CINEMA enters overlay; panels hidden; stage camera/chapter 03; exit restores; long-run 2 full passes finite; GPU memory stable 221/36 → 221/36; 1920×1080 layout; lifecycle hooks; dispose (geometries 221→1, textures 35→14, disposed, no fatal); refresh/re-enter; direct `?promo=1&t=45`; blocked gear asset → fatal + Retry; retry recovers.
- **Screenshots:** 12 stage shots + About at 1440×900; responsive 1280/1024/768/390; 1920×1080 lower-mesh; promo 09; all in `reports/v1_1_0/ui/screenshots/`.

## 4. Python tests (pytest 76)

- **67 legacy:** P0/P1, hand structure, gear geometry, simulation, API, P1.5 (7), P2 (5), P3 evidence (3).
- **4 v1.0 animation guards** (`test_p3_animation.py`) — build/source, Node 13, geometry/penetration/baseline, route & legacy modes.
- **5 v1.1/release guards** (`test_v1_1_0.py`) — docs/media/video manifest & preserved zips (P2, P3-R2, P3-R4, v1.0 zip & video); Node 20; UI 60 & required check names; collision improvement + P2 experiment hashes; consumer release contents/forbidden paths/service routes.

## 5. Regression of preserved baselines

| Artifact | Expected SHA-256 | Result |
|---|---|---|
| P2 release zip | `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a` | unchanged |
| P3-R2 zip | `ab5732ec08bfbc29087a3c6048b38b33176b783ae0e1d3ce57299e717a63c19a` | unchanged |
| P3-R4 zip | `be73ba1391cf20044ecaa8f1f347fd04ff8be95531e40a368ecdc961e8ad9786` | unchanged |
| P3-Animation v1.0.0 zip | `b623ef7fe40281e5b52e5988f7dc9c0633867b63bb9f61b6376533aefb38a340` | unchanged |
| v1.0.0 film | `477b67192c85f9568fe2327cd5ed105db73cebc402217a891ce19742aa1fc7b4` | unchanged |
| P2 formal 20/20 JSON | `6803c95cef6e6b41f785baf62c48d506a525776bb35777de90ebd3f182b79d68` | unchanged |
| P2 failures JSON | `58bbfe3db63f00fecf260b9921399de01179aaca3810b26d8ef809754957b4ef` | unchanged |
| P2 frame hash | `acee4ddc8204396f9c0a2df9465596df6ffb2400bcbd771e26c7297e8bef44bf` | regression pass |
| Legacy four-mode UI | `web/dist/index.html` `d8652779…` | untouched; `/api/meta` 4 modes + verdict FAIL |
| P1.5 / P2 tests | in pytest 76 | pass |

## 6. Consumer release verification

- Built by `tools/build_v110_release.py` from an explicit allowlist; excludes `.venv`, `node_modules`, caches, render frames, logs, `.git`, `tests/`, `reports/`, `.zip` archives and research evidence.
- `SHA256SUMS.txt` every-file verification (inside package) — 0 mismatches.
- `test_v1_1_0.py` opens the zip, checks testzip, required files and forbidden paths.
- Standalone smoke test: extract `release/Bionic-Hand-Lab-v1.1.0.zip` to a temp directory; start `python -m simulation.server` there on a separate port; verify `/api/health`, `/animation/` (v1.1.0), `/` legacy UI, `/assets/gears/gear_z31.glb` and video route return 200; stop server. See `reports/v1_1_0/release_smoke.json`.

## 7. What tests do NOT prove

Tests prove product behaviour, deterministic preset motion, declared kinematic/geometry invariants, UI robustness and preservation of prior artifacts. They do **not** make the staged grasp, release, lift, attitude, carry, insertion, release or transmission physically validated; P3-R1/R2/R4 remain **BLOCKED**, and residual hand–31T soft-contact overlap (≤2.85 mm) stays disclosed. No test was deleted or loosened to pass; the hand–17T threshold was tightened from 0.6 mm to 0.05 mm after the measured improvement to 0.
