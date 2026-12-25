# Bionic Hand Lab v1.1.0 — Technical Notes (Showcase Polish)

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Baseline:** `1.0.0-p3-animation` technical notes: [P3_ANIMATION_TECHNICAL_NOTES.md](P3_ANIMATION_TECHNICAL_NOTES.md). This document records the **v1.1.0 increment** and final state.

## 1. Version & verification boundaries

- Product version: `1.1.0` (`C.PRODUCT_VERSION`, UI badges, `window.__ANIM__.version`).
- Real-physics record unchanged: P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.
- The showcase is a **preset visual product**, not a MuJoCo experiment. `physicsVerified=false`, `input='preset-animation'` in every state. UI badge and telemetry are always labelled.
- v1.0.0 source snapshot remains in `reports/p3_animation/release/Bionic-Hand-Lab-P3-Animation-v1.0.0.zip` and `docs/media/p3-animation-demo.mp4` (untouched).

## 2. Visual pipeline (v1.1.0 changes)

| Area | v1.0.0 | v1.1.0 |
|---|---|---|
| Background | flat dark colour | 1024×512 petrol gradient canvas texture with cyan/amber halos; fog density 0.30 |
| Exposure / lights | 1.02; key 2.65, rim 2.60, env 0.58 | 0.98; key 2.65, rim 2.60, fill 0.62, env 0.60; calibrated after bloom test |
| Finishing | direct render | EffectComposer: MSAA HalfFloat target, RenderPass → UnrealBloom (0.085, 0.40, 0.92) → OutputPass; `?fx=0` fallback |
| Materials | plate 0x252c35; steel/bronze | richer plate 0x2b333d roughness 0.46; brighter steel; warmer bronze; gear 17T 0xbcc9d6 rough 0.25 / 31T 0xd5a063 rough 0.28, env 1.25; hand env 1.0 |
| Plate detail | dimension bar, bolts | + etched legends `A`, `B`, `48.000 mm` (CanvasTexture planes, tone-mapped off) on the sub-plate |
| Decor | crate tint 0.7 | crate moved back, scale 0.40, tint 0.42; vice/chest unchanged dimmed; hero framing tightened |
| Camera | fixed presets + slow drift | per-stage push-in (overview −2%, hand −7%, pin −5.5%, attitude −6%, transport −4%, phase −5%, mesh −5.5%, hero −2%) + deterministic orbit (attitude, transport, mesh) + hero arc; still 8 stations, FOV 25–30° |
| Hero | wide 0.300/−0.420/0.375 | closer 0.235/−0.315/0.285, target (32,78,44) mm, fov 29 → assembled pair prominent at 16:9 |

Bloom was first tried at 0.18/0.88 and caused highlight blow-out on the gold gear/palm; calibrated to 0.085/0.92 with exposure 0.98. All promo screenshots in this release use the calibrated setting.

## 3. Choreography changes & evidence

- Unchanged: 12 stages, 72.0 s, stage order/durations, 8 cameras, 48.000 mm, 174.193548° target, 17T +180° / 31T −98.71°, 8.50 mm insertion, grasp pose (settled static c3 contact snapshot), lift hold point C=(48,64,60) mm, carry Pc=(60,60,68), phase Pb=(60,70,52).
- Removed hand-pose pulses during `TRANSPORT` and `PHASE_ALIGN`. Result: **hand–17T overlap 0.55 mm → 0.00 mm** across the 289-sample collision diagnostic; hand–31T maximum remains **2.85 mm** (soft-contact overlap at ≈17.25 s during lift). No fabricated zeros; diagnostic is disclosed as static.
- PHASE_ALIGN yaw easing widened from `(u−0.25)/0.55` to `(u−0.20)/0.65`; max frame-to-frame yaw at 30 fps **3.024° → 2.563°**; phase target reached at ≈40.0 s; lock displayed at 41.0 s as before.
- Frozen 30 fps timeline digest (2,160 states, poses/yaws/tilts/insertion/pin/hand targets): `995f4b7200bc3cec4cfaf8a1d6fa69ee986fdfdfd97f19f0f9025a9c3d7f4c6f` (pinned in `animation/tests/v1_1.test.mjs`).
- Hand manifest signature (body, parent, joint, qpos_adr, axis, range_deg): `b7bfebddba04bce06023de89096b92e752ebc397803f8b80267d02e418633802`; 20 joints, 15 actuators, 5 coupled 4th-joint equalities, real axes & ranges unchanged. No wrist/arm/second hand.
- Gear evidence: 17/31 real collision teeth; min tooth clearance 0.0759–0.0769 mm across animation mesh samples; wrong half-pitch −2.8753 mm. `animation/tools/check_gear_mesh.py`.
- Collision diagnostic (static teleport in throw-away MjData, real P3 collision geoms, 0.25 s samples): max hand–31T **2.85 mm**, max hand–17T **0.00 mm**, 0 hand contacts before approach / after release; see `animation/evidence/penetration_diagnostic.json`. **Not** a physics run or force-closure proof.

## 4. Cinema / promo mode & film

- `?promo=1` or CINEMA sets `ui.promo`, adds `body.promo`, hides topbar/panels/dock/labels, forces auto stage camera, shows chapter overlay (`#promo`): chapter number, EN/ZH stage title & description, fact strip, progress bar/time, preset badge, EXIT. `Esc` exits. URL state `&t=45&paused=1` works.
- Body capture: `animation/tools/capture_promo_v11.mjs` — 1920×1080 viewport, hardware GPU (ANGLE/D3D11, RTX 5050), 30 fps × 72 s = 2,160 deterministic `seek` frames, one rAF settle, CDP JPEG q94; 0 console/page errors. Log: `reports/v1_1_0/video/body_capture.log`; metadata `body_capture.json`.
- Cards: `animation/tools/make_cards_v11.py` — 1920×1080 PIL artwork at 2× supersampling; 90 intro frames (3.0 s) + 120 outro frames (4.0 s), fades; project-owned; system fonts rendered only, not bundled. No Chinese text in cards (avoids missing-glyph risk).
- Assembly & encode: 2,370 frames → H.264 High, yuv420p (tv/bt470bg), CRF 18, preset slow, 30 fps, fast-start. Output `docs/media/p3-animation-v1.1.0.mp4` (79.0 s). Silent; optional SRT/script in `docs/V1_1_0_VIDEO_SCRIPT.md`.
- v1.0.0 film `docs/media/p3-animation-demo.mp4` (1440×900/15 fps) and its release zip are untouched.

## 5. Product hardening / lifecycle

- **Load:** boot overlay shows percentage + step label; fatal overlay with explicit message + Retry on any essential asset failure; non-fatal decor/HDRI errors show a toast and are recorded in diagnostics.
- **Context loss:** `webglcontextlost` → preventDefault + fatal message; skipped during intentional dispose.
- **Dispose:** `stage.dispose()` cancels render, disposes composer, background, geometries, materials and maps, renderer + forceContextLoss; `window.__ANIM__.dispose()` also cancels RAF, removes listeners and sets disposed flags; `pagehide` (non-persisted) triggers cleanup. Test: geometries 221→1, textures 35→14; fatal remains hidden.
- **Playback:** wall-clock delta (≤1 s) keeps real pace on slow GPUs; deterministic seek bypasses wall clock; errors inside update are caught → fatal.
- **Stability:** long-run 2 full 0..72 s passes at 0.25 s; geometry/texture counts unchanged; 5 repeated state passes deterministic; UI refresh/re-entry verified.
- **Responsive:** 1920×1080, 1440×900, 1280×800, 1024×768, 768×900, 390×844; no horizontal scroll, dock in viewport, side panels collapse below 860/680 px. `prefers-reduced-motion` respected.
- **API additions:** `enterPromo`, `exitPromo`, `dispose`, `getRendererInfo`, `promo`/`disposed` in `getSnapshot`, `disposed`/`info` in `getDiagnostics`; `version='1.1.0'`. Existing API/URL params preserved.

## 6. Tests / audit

| Suite | Result |
|---|---|
| Node (choreography 13 + v1.1 invariants 7) | **20/20** |
| Playwright UI (hardware GPU) | **60/60**, 0 console/page errors |
| pytest (legacy + animation + v1.1/release guards) | see [V1_1_0_TEST_REPORT.md](V1_1_0_TEST_REPORT.md) |
| audit_project | 130/130 required, 0 broken links, 81/81 asset hashes |
| P2 production regression | pass; frames hash `acee4ddc…` matches formal 20/20 |

Details in the test report; raw `ui_regression.json` under `reports/v1_1_0/ui/`.

## 7. Remaining limitations (unchanged honesty)

1. P3 real grasp/assembly remains BLOCKED; the showcase is not evidence of feasibility.
2. Grasp pose is a static settled MuJoCo contact configuration; pin retract, lift, attitude, carry, lower, insertion, release and transmission are preset, not dynamically validated. R4-B in-hand reorientation was not achieved.
3. Residual hand–31T soft-contact overlap ≤2.85 mm during lift; no zero-overlap, force-closure, friction-margin or dynamic-stability claim.
4. Transmission is a kinematic 17T drive; hand is parked. No torque/load measurement.
5. 17T is initially seated at A; P2 insertion is not re-run. Static gantry, no added wrist/arm/hand.
6. Cards use stylised 17T/31T motif art (not the simulation mesh) and state so implicitly by context; the body film uses the real meshes. No music/voice; no third-party fonts/audio bundled.
7. No P3 20/20, P3 5/5, P3 production state machine or legacy P3 mode; `/animation/` is independent.
