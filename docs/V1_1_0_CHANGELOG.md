# Bionic Hand Lab v1.1.0 — Changelog & Release Notes

**Release date:** 2026-12-25 (Asia/Shanghai)  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Previous version:** `1.0.0-p3-animation` (preserved; release archive untouched)  
**Physics baseline:** P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL — **unchanged**

> **Scope of v1.1.0:** final polish and product delivery of the **P3-ANIMATION showcase**. No new P3 physics campaign was run; the BLOCKED verdict is not altered.

## Highlights

1. **Visual upgrade** — petrol-gradient backdrop with restrained halos; calibrated PBR metals & lighting; ACES tone mapping + subtle bloom; etched A / B / 48.000 mm plate legends; improved gear/sheen/contrast; richer depth of field via composition and shadows.
2. **Direction & rhythm** — re-timed lift, attitude and phase alignment; per-stage camera push-in / orbit drift; retuned hero framing; slower camera transitions; phase alignment eased over a longer window (lower peak yaw speed).
3. **Formal promo film** — new **1920×1080 / 30 fps / H.264 High / yuv420p**, 79.0 s: 3 s high-quality intro card, complete 72.0 s cinema-mode film with chapter titles, 4 s outro card; silent (no unlicensed audio), replaceable subtitles + narration script supplied.
4. **Cinema mode** — one-click clean presentation view / `?promo=1`: hides product panels, shows chapter number/title/description, progress, preset badge, fact strip; `Esc` or EXIT returns to the interactive product.
5. **Contact improvement** — removed hand pulse in TRANSPORT/PHASE_ALIGN; hand–17T collision-diagnostic overlap **0.55 mm → 0.00 mm**; hand–31T maximum soft-contact overlap remains **2.85 mm** and stays disclosed. No collision data was hidden or zero-faked.
6. **Product hardening** — boot progress %, explicit fatal error + Retry for asset failure, WebGL context-loss handler, GPU resource `dispose()` (geometries 221→1, textures 35→14), `pagehide` cleanup, refresh/re-entry, repeated full-timeline stability (geometry/texture counts unchanged), responsive verification at 1920/1440/1280/1024/768/390.
7. **Tests** — Node **20** (13 choreography + 7 v1.1 invariants); Playwright UI **60** (was 46); pytest expanded with v1.1/release guards; malformed/missing asset and retry path tested; no assertions relaxed (collision threshold tightened for hand–17T from 0.6 → 0.05 mm).
8. **Docs & packaging** — promotional bilingual READMEs; install/user guide; technical notes; licence audit; video script/SRT; test & regression report; final acceptance; clean consumer release `Bionic-Hand-Lab-v1.1.0` with quickstart scripts and SHA-256 manifest.

## Detailed changes

### Visual / scene
- New canvas gradient background and softer exponential fog; pre-baked atmosphere halos; reduced grain/vignette conflict.
- Exposure 0.98; key 2.65 / rim 2.60 / fill 0.62; environment intensity 0.60; refined plate/plinth/metal/gear/bronze materials.
- EffectComposer with MSAA render target + UnrealBloom (0.085 strength, 0.40 radius, 0.92 threshold) + OutputPass; `?fx=0` fallback.
- Etched legends `A`, `B`, `48.000 mm` on the sub-plate; darker/cooler background decor; crate moved back/dimmed.
- Star/hero camera closer to the assembled pair (gear pair more prominent at 16:9); hand + gantry retained.

### Motion / contact
- GRASP remains a settled static MuJoCo contact configuration (axis tilt ≈0.5°, 13 hand–31T contacts, 0 hand–17T).
- TRANSPORT and PHASE_ALIGN hand pulses removed → hand–17T contact overlap 0.00 mm at all 289 diagnostic samples.
- PHASE yaw easing span extended `(u-0.20)/0.65`; peak frame-to-frame yaw at 30 fps 3.02° → 2.56°; lock at 41.0 s preserved.
- Final 17T yaw 180.0°, 31T yaw 75.4839°, centre distance 48.000 mm, insertion 8.50 mm; all unchanged.
- Camera per-stage push-in: overview −2%, hand −7%, pin −5.5%, attitude −6%, transport −4%, phase −5%, mesh −5.5%, hero −2%; additional deterministic orbit for attitude/transport/mesh; hero arc retained.

### UI / product
- Version badges `v1.1.0`; new CINEMA button; promo overlay; boot percent; toast; fatal Retry; WebGL context-loss message; About modal updated for v1.1 evidence and docs links.
- New `window.__ANIM__` APIs: `enterPromo`, `exitPromo`, `dispose`, `getRendererInfo`; `getDiagnostics` now reports `disposed` + renderer info; version `1.1.0`.
- `dispose()` releases geometries/materials/textures/composer/renderer and stops RAF; `pagehide` triggers cleanup; reload rebuilds cleanly.
- Long-run stability: 2 full 0..72 s passes at 0.25 s resolution; GPU memory 221 geometries / 36 textures before and after (no growth).
- Error path: blocked `/assets/gears/gear_z31.glb` → explicit fatal + visible Retry; after restore & retry, demo loads with 2 gear GLBs.

### Video / media
- New promo film: `docs/media/p3-animation-v1.1.0.mp4`; 1920×1080, 30 fps, H.264 High, yuv420p (tv), 79.0 s; intro 3.0 s + body 72.0 s + outro 4.0 s.
- New intro/outro cards (1920×1080) and 1920×1080 product/promo screenshots; 18 curated screenshots under `reports/v1_1_0/screenshots/`.
- v1.0.0 film remains untouched at `docs/media/p3-animation-demo.mp4` and `reports/p3_animation/video/p3-animation-demo.mp4`.
- Silent video; optional EN/ZH SRT + narration script in `docs/V1_1_0_VIDEO_SCRIPT.md` and `docs/media/`.

### Tests
- New `animation/tests/v1_1.test.mjs` (7): topology/range/axis signature, real tooth counts & final pose, all 12 stages, frozen 30 fps timeline digest, phase continuity/ratio, collision evidence guard, repeated playback.
- UI regression extended to **60** checks (added version, cinema entry/exit, promo URL, long-run, 1920×1080 layout, lifecycle hooks, dispose, refresh, fatal+retry).
- pytest adds v1.1/release guards; old P1.5/P2/P3 evidence checks retained.
- Full results: see [V1_1_0_TEST_REPORT.md](V1_1_0_TEST_REPORT.md).

### Documentation & release
- Bilingual promotional READMEs (root, and copied into consumer release); v1.1.0 acceptance, technical notes, install/user guide, test report, licence audit, video script, changelog, SHA-256 manifest.
- New consumer release `Bionic-Hand-Lab-v1.1.0/` + zip: prebuilt showcase & legacy apps, assets, required runtime, docs/media, quickstart scripts, licence files, checksums. **No `.venv`, `node_modules`, caches, render frames, dev logs or credentials.**
- Research archive (P3-R1–R4 evidence, reports, old releases) stays in the repository, not duplicated into the consumer package.

## Preserved / not changed
- P1.5 PASS artifacts, P2 PASS 20/20 & 5/5 & hashes (frame `acee4ddc…`), P3-R1/R2/R4 evidence and reports, v1.0.0 animation source/video/screenshots/release zip `b623ef7f…`, P2 release zip `f1c63054…`, P3-R2 zip `ab5732ec…`, P3-R4 zip `be73ba13…`.
- Real-physics verdicts: P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.
- No git commit/tag/push/Release; no remote change; no destructive git commands.

## Still not done / not claimed
- No physical P3 grasp/assembly success; no P3 20/20, P3 5/5, hand-driven meshing or P4.
- The staged grasp/lift/attitude/carry/insertion/release/transmission are not MuJoCo-validated; residual hand–31T 2.85 mm soft-contact overlap is disclosed; 17T drive in the transmission is kinematic.
- No audio narration/music; no third-party music/fonts/voice assets.
