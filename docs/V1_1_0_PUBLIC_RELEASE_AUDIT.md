# Bionic Hand Lab v1.1.0 — Public Release Pre-flight Audit

**Date:** 2026-12-25 (Asia/Shanghai) · **Author:** Lei Meng · evangel2022@163.com  
**Target:** `https://github.com/evangel2022/Bionic-Hand-Lab` · **Version:** v1.1.0

## 1. Baseline snapshot (before public release)

| Item | State |
|---|---|
| Local Git | branch `master`, **no commits**, no remote configured, no tags |
| Target GitHub repo | `evangel2022/Bionic-Hand-Lab` existed as **PRIVATE**, **empty** (no branches, tags, releases) |
| Local release artifacts | P2 zip `f1c63054…`; P3-R2 `ab5732ec…`; P3-R4 `be73ba13…`; P3-Animation v1.0.0 `b623ef7f…`; v1.1.0 consumer `31717303…` |
| Research verdict | P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL |
| GitHub CLI | `gh` authenticated as `evangel2022` via keyring; scopes include `repo`; no token copied into files |
| Local branch naming | `master` (no commits) → will rename to `main` for the public repository; no remote history to overwrite |

No force push, no history rewrite, no `reset`/`clean` will be used. Because both local and remote histories are empty, the public release starts with a single clean initial commit on `main` plus annotated tag `v1.1.0`.

## 2. Content & size audit

- Staged public files: **928** (after adding public-release docs; exact staged count/total in `reports/v1_1_0/public_release_audit.json`), ~329 MB.
- Largest file: `docs/media/p3-animation-v1.1.0.mp4` — **42.9 MB** (< GitHub 100 MB limit). No file >100 MB.
- Included: source (`simulation/`, `animation/`, `web/`, `tests/`, `tools/`, `scripts/`), real assets (`assets/`, incl. CRAFT MIT & Poly Haven CC0 with licences/provenance), prebuilt apps (`animation/dist`, `web/dist`), docs & media, P1.5/P2/P3 research evidence (JSON/CSV/logs/reports/figures/screenshots; old ZIPs & duplicate video copies excluded), `runs/`, `experiments/`, READMEs, LICENSE, NOTICE, VERSION, requirements, quickstart/setup scripts.
- Excluded from Git: `.venv`, `node_modules`, caches, `captures/` (including P2 video frames & backups), `web/screenshots`, `release/*/` unpacked trees, `*.zip`, old `reports/**/release/` trees, duplicate `reports/**/video/*.mp4`, render scratch (`video_frames`, `_bench`), logs/PIDs, nested CRAFT `.git` metadata (moved to local ignored archive).
- Delivered outside Git: consumer ZIP + SHA via **GitHub Release v1.1.0**; old release ZIPs and removed heavy scratch remain in the local research archive (not deleted).
- README covers: banner, cover, problem, features, real hand, gear specs, video, GIF, screenshots, install/quickstart, controls, architecture, P1.5/P2 PASS, P3 limit, preset-vs-physics table, licence, author contact.
- README local links: **90/90 (EN)** and **85/85 (ZH)** valid before push; release link pointed to GitHub Release; absolute project paths removed.

## 3. Security / sensitive data

Full results: [V1_1_0_SENSITIVE_SCAN_REPORT.md](V1_1_0_SENSITIVE_SCAN_REPORT.md); raw `reports/v1_1_0/public_release_audit.json`.

- 0 GitHub tokens, 0 AWS keys, 0 private-key blocks, 0 secret/password assignments, 0 user-home paths, 0 DB URLs, 0 SSH keys.
- Only email: `evangel2022@163.com` (author, approved for publication).
- 8 project-absolute path occurrences (`<project-workspace>`) sanitized to `Bionic-Hand-Lab`; re-scan 0.
- No `.env`, `.pem`, `.key`, `.ppk`, `id_rsa`, `.sqlite`, `.db`, `captures/`, `node_modules/`, `.venv/`, `*.zip`, release trees or test/temp artifacts staged.
- Nested third-party `.git` metadata moved out of the committed tree (preserved locally); CRAFT files now committed as regular files with its MIT LICENSE.
- Authentication: `gh` keyring session; no credential material in repo or release assets.
- `.gitignore` verified with `git check-ignore` for all sensitive/large paths (all ignored).

**Security gate: PASS.**

## 4. Licence audit

- CRAFT Hand: **MIT**, © 2026 Leo Lin, commit 473ea3e; `assets/hand/CRAFT-hand-MJCF/LICENSE` committed; attribution in README/NOTICE/THIRD_PARTY_LICENSES.
- Poly Haven HDRI/models: **CC0 1.0**; provenance & hashes in `assets/polyhaven/provenance/`, `assets/manifest.json`; `assets/LICENSES.md` and `docs/THIRD_PARTY_LICENSES.md` retained. Gallery preview candidates (non-CC0 site content) are not used in the product and have clear licence notes.
- Project code: **Apache-2.0** (`LICENSE`); docs & original artwork/videos: **CC BY 4.0** (`NOTICE`, `docs/LICENSE`).
- v1.1.0 new media: promo film (live product capture + project cards), banner/cover/GIF, screenshots — project-owned; no third-party footage/music/voice/font files added; system fonts rendered only.
- Third-party licences remain their own; not relicensed.
- Asset integrity: `assets/manifest.json` 81/81 hashes valid (audit_project).

**Licence gate: PASS.**

## 5. Release artifact integrity

| Artifact | SHA-256 | Status |
|---|---|---|
| v1.1.0 consumer ZIP | `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697` | **not modified**; 230,005,504 bytes; 540 files; standalone smoke test passed; to upload to GitHub Release |
| v1.1.0 promo film | `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a` | 45,030,190 bytes; 1920×1080/30 fps/79.0 s; included in repo `docs/media/` and consumer package |
| P3-Animation v1.0.0 ZIP | `b623ef7f…` | untouched, local archive |
| P2 / P3-R2 / P3-R4 ZIPs | `f1c63054…` / `ab5732ec…` / `be73ba13…` | untouched, local archive |

The consumer ZIP was built before the public-release docs/banner/GIF/README link fixes; it remains the accepted v1.1.0 artifact and is **not** overwritten. The extra public-only assets/docs (banner, cover, GIF, release audit docs) live in the Git repository and GitHub Release attachments; the original ZIP's README links remain functional inside the package except the pre-existing `release/…` checksum link, for which the root `SHA256SUMS.txt` is the in-package equivalent (documented in Release Notes).

## 6. Consumer independent install test

See [V1_1_0_CONSUMER_INSTALL_TEST.md](V1_1_0_CONSUMER_INSTALL_TEST.md): extracted original ZIP into a clean temp directory, actual `quickstart.ps1` install + start, 10/10 UI checks, full real-time playback **72.7 s**, Chinese UI, video/asset/legacy checks, stop/restart. Observed: default PyPI was slow; mirror used; an interrupted install leaves a partial `.venv` requiring deletion before retry (documented). **Pass.**

## 7. Publication plan & gates

1. Rename local branch to `main`; configure origin `https://github.com/evangel2022/Bionic-Hand-Lab.git`; local git identity Lei Meng / evangel2022@163.com.
2. Create initial commit + annotated tag `v1.1.0`; push `main` and tag (no force).
3. Set repository Public; set description/topics; verify default branch `main`.
4. Create GitHub Release `Bionic Hand Lab v1.1.0` with consumer ZIP + SHA file + release notes + install guide + manifest + historical checksums.
5. Download release asset, verify SHA-256, extract and smoke-test; verify README/media/doc links and visibility; write post-release verification report.
6. Ensure no unexplained local/remote difference; no force push; final state `PUBLIC_RELEASED`.

**Pre-flight decision: PASS — proceed to public commit/push/release.**
