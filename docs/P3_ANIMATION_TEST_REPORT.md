# P3-ANIMATION — Test & Regression Report

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25

## 1. Summary

| Suite | Result |
|---|---|
| Node choreography/unit tests (`animation/tests/choreography.test.mjs`) | **13 / 13 passed** |
| Playwright browser UI regression (`animation/tests/ui-regression.mjs`) | **46 / 46 passed**, 0 console/page errors |
| Python product & baseline guards (`tests/test_p3_animation.py`, in pytest) | **4 / 4 passed** |
| Full repository pytest (`pytest tests -q`) | **71 passed** (67 legacy P0–P3/R4 + 4 animation) |
| Delivery audit (`tools/audit_project.py`) | see final run below |
| Real tooth-profile mesh check | min clearance 0.0759–0.0769 mm; wrong half-pitch −2.8753 mm |
| MuJoCo collision diagnostic | max hand–31T overlap 2.85 mm; max hand–17T 0.55 mm; 0 after release (see Technical Notes §6) |
| P2 production regression | `p2.run_p2(write=False)` → pass; frames hash `acee4ddc…` matches formal |

Exact command logs/summaries: `reports/p3_animation/ui_regression.json`, `animation/evidence/gear_mesh_check.json`, `animation/evidence/penetration_diagnostic.json`.

## 2. Node choreography tests (13)

1. Stage table contiguous/deterministic/complete — 12 stages, 72.0 s, stage/camera mappings.
2. All hand target poses and dense 0.05 s timeline within real manifest joint ranges (20 joints, zero violations).
3. Hand target continuity across stage boundaries (<1.2° per 10 ms; boundary <0.25°).
4. Initial state: 17T at A, 31T on N2, pin extended (0 mm / top 53.0 mm), hand home, physicsVerified=false.
5. Pin travel: 0→12.0 mm monotonic in PIN_RETRACT, clear top 41 mm, remains 12 mm; gear not lifted during retract.
6. Gear path continuity (max step <1.5 mm/10 ms), lift ≥9 mm, clearance above 17T during transport.
7. Attitude: tilt peaks 13.32° at 25.0 s, yaw advances, returns level; end yaw 30°.
8. Centre distance exactly 48.000 mm throughout; final 31T at B and 17T at A.
9. Phase: error falls to <0.05°, lock at 41.0 s, target 174.193548°; not aligned during transport.
10. Lowering: tooth contact before shaft entry; 8.50 mm depth and seated at 48.0 s.
11. Transmission: opposite direction, analytic ω ratio exactly −17/31 at all drive samples, phase error <1e-9, no angular jump >2°/5 ms, final 17T=180° / 31T=75.4839°, velocities 0 at ends.
12. Events sorted, in-range, all required types present.
13. Deterministic repeat/seek: same t → identical JSON across 20 shuffled orders and 4,321-frame double pass.

## 3. Playwright UI regression (46 checks)

Run against `http://127.0.0.1:8765/animation/?paused=1&t=0` at 1440×900 (Chrome, Playwright-core). The final 46/46 run used headless software SwiftShader; the deterministic 1,080-frame video capture used the hardware GPU (NVIDIA RTX 5050 via ANGLE/D3D11) and reported 0 console errors:

- **Boot/assets:** real dynamic hand joints, 2 gear GLBs, HDRI, 5 decor assets; no console/page errors; 12 stages, 8 cameras; honest badges + `physicsVerified=false`; initial telemetry 48.000 mm / −17/31 / pin 0.0 / depth 0.00.
- **Playback:** Play advances; pause stops and reflects icon; 2× reaches >1.35 s in ≤1 real-time second; active speed state.
- **Timeline/stages:** slider drag to 25.0 s → ATTITUDE, tilt 13.32°; stage click → LOWER_MESH; next/prev buttons; 15 joint cells with non-zero values; 0.5×/1×/2×, loop wrap at 72 s; reset pauses at 0.
- **Cameras:** auto camera follows GRASP→hand; manual `mesh` selection disables auto and updates label; Auto re-enables hand; keyboard `3` pin, `A` auto.
- **Language/modal:** EN→中文→EN; Chinese stage text & preset disclaimer; About modal opens in Chinese; Esc closes; screenshot `12_about_zh.png`.
- **Determinism/key data:** out-of-order seeks across 9 times identical; LOCKED 0.00° at 41.0 s; seated 8.50 mm at 48.0 s; gear at B=(60.10,68.10,27.00); mid-transmission ω17=31.65°/s, ω31=−17.36°/s, ratio −17/31; final 17T=180°, 31T=75.48°, hand home.
- **Responsive:** 1280×800, 1024×768, 768×900, 390×844 — no horizontal scroll, dock in viewport, 12 stages & 8 cameras present; side panels collapse appropriately; screenshots saved.
- **Keyboard:** Space, R, 3, A tested; modal Esc tested.
- **Screenshots:** 12 key stage captures + responsive + modal; saved in `reports/p3_animation/screenshots/`.

## 4. Python guards (4, part of pytest 71)

1. Build/source present: `animation/dist/index.html` references `/animation/app/`; index/three bundles exist; source choreography says NOT A PHYSICS EXPERIMENT / preset-animation.
2. Node choreography subprocess returns `pass 13 / fail 0` (UTF-8 decoded).
3. Geometry/penetration/baseline evidence: mesh clearance all >0 and >0.05 mm; wrong phase <−1 mm; 289 collision samples; max hand31 ≤3.0 mm and hand17 ≤0.6 mm; no hand–gear contacts before 4 s; no hand–17T during 8.75–12.5 s; no hand–31T/17T after 48 s; **P2 zip f1c630…, P3-R2 zip ab5732…, P3-R4 zip be73ba… unchanged**.
4. FastAPI route: `/animation/` returns P3-ANIMATION; `/` legacy UI returns; `/api/meta` still 4 modes and verdict FAIL; UI regression JSON 46/46 with zero console errors.

## 5. Real mesh & collision checks

- **Tooth clearance** (`check_gear_mesh.py`): 31T/17T real collision tooth STLs at 48.000 mm; correct phase min gap 0.0769 mm; animation samples 0.0759–0.0769 mm; wrong half-pitch −2.8753 mm. This validates the phase relation, not dynamics.
- **Hand/gear collision** (`check_hand_gear_clearance.py`): diagnostic only; 0.25 s samples; results as Technical Notes §6. Gross interpenetration removed; residual is contact-to-soft-proxy overlap. Hand–17T collision during approach/grasp eliminated by straight/open PRE and settled GRASP. **Not** a force-closure or stability test.

## 6. P1.5 / P2 preservation

- P2 regression `p2.run_p2(write=False)` → pass; frames hash `acee4ddc8204396f9c0a2df9465596df6ffb2400bcbd771e26c7297e8bef44bf` matches `experiments/p2_formal_20.json` (20/20, 5/5 unchanged).
- P2 original release zip unchanged: `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a`.
- P3-R2 release zip `ab5732ec…` and P3-R4 release zip `be73ba13…` unchanged.
- P1.5 tests included in 71; four-mode legacy UI/API untouched; only additive `/animation` mount in `simulation/server.py`.
- Git: no commits (checked after delivery); no commit/tag/push/Release; no destructive git commands.

## 7. Limitation of this test report

Tests prove **product behaviour** (timeline, controls, cameras, UI, deterministic state, declared geometry constraints) and preservation of prior artifacts. They do **not** prove that the staged grasp/transport/insertion is physically feasible; P3-R1–R4 remain BLOCKED. The video and screenshots are real captures of the running preset animation, not prerendered fake success claims.
