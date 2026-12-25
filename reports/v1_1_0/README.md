# Bionic Hand Lab v1.1.0 — Delivery & Evidence Index

**Release:** `Bionic-Hand-Lab-v1.1.0` · **Product version:** `1.1.0`  
**Author / maintainer:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Previous version:** `1.0.0-p3-animation` (preserved) · **Physics baseline:** P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL

> **Preset showcase — not a physics pass.** v1.1.0 is the final polish/delivery of the user-directed 17T/31T assembly demonstration. Real-physics verdicts are unchanged.

## Deliverables (consumer)

- **Consumer release directory:** `release/Bionic-Hand-Lab-v1.1.0/` · **Archive:** `release/Bionic-Hand-Lab-v1.1.0.zip`
- **Archive SHA-256 / size:** `release/Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt`; `release_manifest.json`; `V1_1_0_SHA256_MANIFEST.txt`; final delivery response.
- **Formal film:** `docs/media/p3-animation-v1.1.0.mp4` — 1920×1080, 30 fps, H.264 High/yuv420p, 79.0 s, 45,030,190 bytes, SHA-256 `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a`; silent + optional EN/ZH SRT & script.
- **Interactive showcase:** `http://127.0.0.1:8765/animation/` (source `animation/`; prebuilt `animation/dist/`).
- **Docs:** `docs/V1_1_0_ACCEPTANCE_REPORT.md`, `V1_1_0_CHANGELOG.md`, `V1_1_0_INSTALL_AND_USER_GUIDE.md`, `V1_1_0_TECHNICAL_NOTES.md`, `V1_1_0_TEST_REPORT.md`, `V1_1_0_LICENSE_AUDIT.md`, `V1_1_0_VIDEO_SCRIPT.md`; promotional `README.md` / `README.zh-CN.md`.
- **Screenshots:** 19 × 1920×1080 in `screenshots/` (12 product stages + about + 6 cinema), 1440×900/responsive in `ui/screenshots/`, curated in `docs/media/`.

## Evidence in this folder

| Path | Content |
|---|---|
| `baseline/hashes.json`, `baseline/git_status.txt`, `baseline/git_log.txt` | pre-v1.1 baseline (v1.0 zip/video, P2/P3 zips, P2 artifacts, legacy UI) |
| `screenshots/` | 19 high-res 1920×1080 product/cinema screenshots + `screenshot_manifest.json` |
| `ui/ui_regression.json`, `ui/ui_run.log`, `ui/screenshots/` | 60/60 Playwright UI checks + 1440/responsive/promo screenshots |
| `video/p3-animation-v1.1.0.mp4`, `video_manifest.json`, `body_capture.json`, `body_capture.log`, `verify_*.jpg`, `verify_contact.jpg` | final 1080p30 film, capture metadata (2,160 frames, 193 s, 0 errors), verification frames |
| `release_manifest.json`, `release_smoke.json`, `V1_1_0_SHA256_MANIFEST.txt` | consumer package build metadata, standalone extraction smoke test, full SHA manifest |
| `V1_1_0_*.md` | copies of v1.1.0 docs |
| `../animation/evidence/` | updated collision diagnostic (hand–31T 2.85 mm, hand–17T 0), tooth clearance, 30 fps samples |
| `../p3_animation/` | preserved v1.0.0 evidence/release/video/screenshots (untouched) |

## Quick facts

- Visual: calibrated PBR/HDRI, ACES + restrained bloom, etched A/B/48.000 mm plate legends, per-stage camera push-in/orbit, closer hero.
- Motion: phase easing widened, carry/phase hand pulses removed → **hand–17T overlap 0.55→0.00 mm**; hand–31T ≤2.85 mm remains disclosed; 12 stages/72 s; 48.000 mm; −17/31 exact.
- UI: cinema mode, boot %, fatal+Retry, WebGL context-loss, GPU dispose, refresh/re-entry, long-run memory stable (221/36 unchanged); 1920→390 responsive.
- Tests: **20 Node** · **60 Playwright UI** · **76 pytest** · audit OK (130/130 required, 0 broken links, 81/81 assets) · P2 frame-hash regression pass.
- Preserved: P2 zip `f1c63054…`, P3-R2 `ab5732ec…`, P3-R4 `be73ba13…`, v1.0 zip `b623ef7f…`, v1.0 video `477b6719…`; no git commit/tag/push/Release.

## Honest boundary

P3 real grasp/assembly remains **BLOCKED**. Grasp = settled static MuJoCo contact snapshot; pin retract/lift/attitude/carry/insertion/release/drive are preset choreography; transmission is a kinematic 17T drive; residual hand–31T soft overlap 2.85 mm; not force closure/dynamic validation; not a P3 physics pass.

## Public release (2026-12-25/26) — `PUBLIC_RELEASED`

- **Public repo:** https://github.com/evangel2022/Bionic-Hand-Lab — public, default branch `main`.
- **Release commit:** `7b28bbf4bdb5c23cdbcaa8e0ec254b66373ec11d`; annotated tag `v1.1.0` (`5b1469f5…` → commit `7b28bbf4…`).
- **GitHub Release:** https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0 — `Bionic Hand Lab v1.1.0`, 6 assets initially + post-release verification report.
- **Release ZIP:** 230,005,504 bytes; SHA-256 `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697`; downloaded from Release in 110 verified 2 MiB ranges (555 s), SHA matches local & GitHub asset digest; extracted 541 files, inner 540/540 checksums OK; runtime from downloaded extract on port 8793 passed (`post_release_verification.json`, `post_release_server.log`).
- **Public docs:** `docs/V1_1_0_PUBLIC_RELEASE_AUDIT.md`, `docs/V1_1_0_SENSITIVE_SCAN_REPORT.md`, `docs/V1_1_0_CONSUMER_INSTALL_TEST.md`, `docs/V1_1_0_PUBLIC_RELEASE_NOTES.md`, `docs/V1_1_0_PUBLIC_RELEASE_VERIFICATION.md`; raw `security_audit.json`, `public_release_audit.json`, `post_release_web.json`.
- **Post-release docs commit:** this README + verification reports (docs-only) on top of the release commit; tag and Release remain at `7b28bbf4…`.
- **Final state:** `PUBLIC_RELEASED`; old archives preserved locally; real-physics verdict unchanged.
