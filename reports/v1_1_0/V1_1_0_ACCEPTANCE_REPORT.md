# Bionic Hand Lab v1.1.0 — Final Acceptance Report

**Release:** `Bionic-Hand-Lab-v1.1.0` · **Product version:** `1.1.0`  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai) · **Engine:** DeepSeek Harness only  
**Previous:** `1.0.0-p3-animation` (preserved) · **Physics baseline:** P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL — **unchanged**

## 1. Final verdict

> ## **v1.1.0 showcase: DELIVERED — PASS for the visual-demonstration product scope, with disclosed limitations**
>
> **This is not a P3 physics pass or a change to the research verdict.** The release is a polished, independently runnable Three.js presentation product built on real CRAFT hand and gear assets. Every staged motion, static contact snapshot and residual overlap is disclosed; the P3 real grasp/assembly record stays **BLOCKED**.

## 2. What v1.1.0 delivers

| # | Deliverable | Location / status |
|---:|---|---|
| 1 | Complete interactive animation product | `/animation/` (served from `animation/dist`; source `animation/`), v1.1.0 |
| 2 | Optimised scene | petrol gradient, calibrated PBR metals/HDRI, ACES + restrained bloom, etched A/B/48.000 mm legends, darker/cleaner decor, improved hero; yes |
| 3 | Optimised 12-stage animation | re-timed lift/attitude/phase, slower peak yaw, per-stage push-in/orbit; 72.0 s; all stages execute |
| 4 | Multi-camera system | 8 stations, auto + manual, improved deterministic motion; yes |
| 5 | Timeline & interaction | play/pause, reset, scrub, stage jump, prev/next, 0.5/1/2×, loop, cinema mode; deterministic seek; yes |
| 6 | Bilingual EN/中文 UI | all stage text, controls, telemetry, About/limits, responsive 1920→390; yes |
| 7 | Formal promo film | **1920×1080 · 30 fps · H.264 High / yuv420p · 79.0 s** · 45,030,190 bytes · SHA-256 `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a`; silent with SRT + script; `docs/media/p3-animation-v1.1.0.mp4` |
| 8 | Key stage screenshots | 19 × 1920×1080 product/cinema/about screenshots (`reports/v1_1_0/screenshots/`), curated 8 in `docs/media/`, 12+ UI at 1440/responsive in `reports/v1_1_0/ui/screenshots/`; yes |
| 9 | Chinese README | root `README.zh-CN.md` (promotional + install/controls/specs/honesty/licence); copied to consumer release |
| 10 | English README | root `README.md`; copied to consumer release |
| 11 | Install & user guide | `docs/V1_1_0_INSTALL_AND_USER_GUIDE.md` + `scripts/quickstart.ps1/.bat` |
| 12 | Technical notes | `docs/V1_1_0_TECHNICAL_NOTES.md` (+ v1.0 baseline notes) |
| 13 | Licence audit | `docs/V1_1_0_LICENSE_AUDIT.md`; no new third-party assets |
| 14 | Test report | `docs/V1_1_0_TEST_REPORT.md`; 20 Node, 60 UI, pytest 76, audit OK |
| 15 | Regression report | within test report: P1.5/P2/P3/v1.0/release zips & hashes preserved, P2 frame hash pass |
| 16 | Release package | `release/Bionic-Hand-Lab-v1.1.0/` + `release/Bionic-Hand-Lab-v1.1.0.zip`; clean consumer allowlist |
| 17 | SHA-256 manifest | `release/Bionic-Hand-Lab-v1.1.0/SHA256SUMS.txt` (inside), `release/Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt` (outer), `reports/v1_1_0/V1_1_0_SHA256_MANIFEST.txt` (archive SHA/size recorded there and in final response) |
| 18 | v1.1.0 changelog | `docs/V1_1_0_CHANGELOG.md` |
| 19 | Final acceptance | this document |

Also: `docs/V1_1_0_VIDEO_SCRIPT.md` + EN/ZH SRT; `reports/v1_1_0/` evidence (baseline, screenshots, video, UI log/JSON, screenshot/video manifests, release smoke test, manifest); `animation/evidence/` updated diagnostics.

## 3. Visual quality review (v1.1.0)

**Reviewed** at 1920×1080 (product + cinema) and 1440×900, plus 1280/1024/768/390 and 7 video verification frames:

- **Exposure/bloom calibrated:** first pass (bloom 0.18 / exposure 1.06) washed out the gold gear and palm; final 0.085 / 0.92 with exposure 0.98 retains tooth detail and metal gradients while keeping subtle emissive accents. No clipped white gear faces in final frames.
- **Materials & light:** steel 17T vs warm bronze 31T separation clear; brushed plate reads; palm highlights controlled; background gradient/halos add depth without competing; chest/vice/crate darkened and repositioned so the assembly is the hero.
- **Gear close-ups:** mesh view shows 17T/31T teeth interlocking, phase ring, 48.000 mm legend, chamber and hand above; no obvious tooth interpenetration in final frames (checked geometry separately: 0.0759–0.0769 mm clearance).
- **Hero:** closer 16:9 framing makes the meshed pair dominant; labels A / 17T and 31T legible; title overlay clean.
- **Contact:** grasp/close-up reads as fingers around the tooth rim; thumb/orange pad visible; no gross clipping in reviewed frames; diagnostic max hand–31T overlap 2.85 mm (soft contact during lift), hand–17T 0.00 mm. Residual disclosed; not claimed zero.
- **Film:** intro/outro cards crisp at 1080p; chapter titles readable; no missing glyphs; no console errors in 2,160-frame capture; verification contact sheet shows intro → grasp → attitude → lower/mesh → transmission → final → outro; H.264 30 fps yuv420p.
- **UI:** panels/dock fit at 1920×1080 and 1440×900; no horizontal scroll at tested widths; labels tone-matched; cinema mode clean; dark/amber/cyan palette consistent.

Residual visual limitations: contact is not physically simulated; brief soft overlap possible at lift; stylised gear motif on cards (not simulation mesh); no motion blur/DOF post effect; silent film.

## 4. Tests & regression

- **Node 20/20** (13 choreography + 7 v1.1 invariants).
- **Playwright UI 60/60**, 0 console/page errors (hardware GPU); includes cinema, long-run, dispose, refresh, blocked-asset fatal + retry, 1920 layout, responsive.
- **pytest 76 passed** (67 legacy + 4 v1.0 + 5 v1.1/release).
- **audit_project:** 130/130 required, 0 broken links, 81/81 asset hashes.
- **P2 regression:** pass; frame hash `acee4ddc…` matches formal 20/20.
- **Preserved:** P2 zip `f1c63054…`; P3-R2 `ab5732ec…`; P3-R4 `be73ba13…`; P3-Animation v1.0.0 zip `b623ef7f…`; v1.0.0 film `477b6719…`; P2 formal/failures JSON hashes unchanged; legacy four-mode UI & API untouched.
- **Release:** inside `SHA256SUMS.txt` all files pass; zip `testzip()` clean; forbidden dirs absent; standalone extraction smoke test (server on separate port) — see test report §6 / `reports/v1_1_0/release_smoke.json`.

## 5. Video parameters

| Property | Value |
|---|---|
| File | `docs/media/p3-animation-v1.1.0.mp4` (+ copy `reports/v1_1_0/video/`) |
| Resolution / aspect | **1920×1080 (16:9)** — target achieved |
| Frame rate | **30 fps** — target achieved |
| Codec / pixel format | H.264 High, yuv420p (tv, bt470bg), progressive; ~4.56 Mb/s |
| Duration | **79.0 s** = 3.0 s intro + 72.0 s body + 4.0 s outro |
| Size / SHA-256 | 45,030,190 bytes (42.94 MiB) · `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a` |
| Audio | none — silent; optional EN/ZH SRT + narration script supplied; no unlicensed audio |
| Capture | 2,160 deterministic 30 fps body frames from cinema mode; hardware GPU ANGLE/D3D11 RTX 5050; 193 s; 0 console errors; 2,370 total frames |
| Previous film | v1.0.0 `docs/media/p3-animation-demo.mp4` preserved untouched (1440×900/15 fps, `477b6719…`) |

## 6. Honest boundary (must accompany presentation)

1. **P3 remains BLOCKED.** This is the final polish/delivery of the user-directed showcase, not a new physics campaign and not evidence that P3 grasp/assembly is feasible.
2. **Preset choreography:** pin retract, lift, in-hand attitude, carry, lowering, insertion, release and transmission are staged. Grasp uses a settled static MuJoCo contact snapshot (0.5° axis tilt, 13 hand–31T contacts, 0 hand–17T) — not a dynamic grasp validation. R4-B reorientation not achieved.
3. **Contact disclosure:** hand–31T max soft-contact overlap 2.85 mm during lift; hand–17T 0.00 mm; 0 hand–gear contacts after release. Static collision diagnostic, not force closure/friction/dynamic stability. Visual GLB vs collision proxies differ.
4. **Transmission:** kinematic 17T drive; hand parked; exact −17/31; not a measured hand-driven meshing experiment, no torque/load.
5. **17T initially seated at A** (P2 insertion not re-run); static gantry, no added wrist/arm/second hand; 31T collision ring solid disc r=3.13–28.5 mm remains a structural limitation.
6. **Not delivered:** P3 20/20, P3 5/5, P3 production state machine, legacy P3 mode, P4, physical feasibility proof; narration/music; Safari/Firefox certification.
7. P1.5/P2 historical results, P3-R1–R4 BLOCKED evidence, v1.0.0 artifacts and old release packages are preserved. No git commit/tag/push/Release; no remote change; no destructive git command.

## 7. Release package

- **Directory:** `release/Bionic-Hand-Lab-v1.1.0/` · **Archive:** `release/Bionic-Hand-Lab-v1.1.0.zip`
- **Size & SHA-256:** published in `release/Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt`, `reports/v1_1_0/V1_1_0_SHA256_MANIFEST.txt`, and the final delivery response (computed after packaging).
- **Contents:** consumer allowlist — bilingual READMEs, licence/NOTICE/third-party notices, requirements, quickstart/serve/setup scripts, prebuilt `/animation` showcase, prebuilt legacy 4-mode viewer, local server, real assets, P1.5/P2 runs for legacy viewer, v1.1 + essential docs, media (new film, poster, P2/P1.5 media, v1.0 archive film), curated screenshots, checksums.
- **Excluded:** `.venv`, `node_modules`, caches, render frames, logs/temp, `.git`, credentials/local config, research `reports/`/raw evidence, `tests/`, source/tooling, old `.zip` archives.
- Research archive remains in the repository (`reports/`, `docs/P3_*`, `animation/`, `tests/`).

## 8. Recommendation

- **Use v1.1.0 as the presentation/demo release** — interactive `/animation/`, formal 1080p30 film, bilingual README, clean consumer package.
- **Do not present it as P3 physics acceptance.** For real P3 progress, re-scope around a new handling/fixture concept or relaxed hardware (new R1); P3-R4 evidence remains the reference.
- Publication (git commit/tag/push/GitHub Release) still requires explicit user action/authorization; none was performed.

**Final: v1.1.0 showcase DELIVERED (preset visual product, disclosed limits) · P1.5 PASS · P2 PASS · P3-R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.**
