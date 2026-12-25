# Bionic Hand Lab v1.1.0 — Public Release & Post-Release Download Verification

**Date:** 2026-12-25 / 2026-12-26 (Asia/Shanghai) · **Engine:** DeepSeek Harness only  
**Final state:** **`PUBLIC_RELEASED`** — repository public, `v1.1.0` tag pushed, GitHub Release published, release ZIP downloaded and hash/extract/runtime verified.

## 1. Published coordinates

| Item | Value |
|---|---|
| Public repository | **https://github.com/evangel2022/Bionic-Hand-Lab** |
| Visibility / default branch | **PUBLIC** / **`main`** |
| Release commit (also tagged) | **`7b28bbf4bdb5c23cdbcaa8e0ec254b66373ec11d`** |
| Annotated tag `v1.1.0` object | `5b1469f56378faf3b18168b034e09fe3c604bfc7` → commit `7b28bbf4…` |
| GitHub Release | **https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0** |
| Release title | **Bionic Hand Lab v1.1.0** |
| Published at | 2026-12-25 23:45:44 +08:00 (15:45:44 UTC) — not draft, not pre-release |
| Repository tree | 1,039 tree entries at release commit; **941 files / 330.6 MB**; 1039 entries include directories; 0 gitlinks; largest file 42.9 MB |
| Repository description / topics / homepage | "Bionic Hand Lab v1.1.0 — interactive 17T/31T assembly showcase on a real CRAFT five-finger hand. PRESET ANIMATION, not physics-verified; P1.5/P2 PASS, P3-R4 BLOCKED." · bionic-hand, dexterous-manipulation, gear-assembly, mujoco, robotics, threejs, visualization · homepage → v1.1.0 Release |

**History note:** the repository was empty before this release (no branches/tags/releases; no commits locally). `main` was pushed as a new branch and `v1.1.0` as a new tag; **no force push, no history rewrite, no `reset`/`clean`**. A small docs-only post-release verification commit follows on `main` (this report, verification JSON/logs, README index update); the `v1.1.0` tag and Release remain pinned to `7b28bbf4…`. No release-asset bytes, source code or test results were changed after the release.

## 2. GitHub Release assets

Release URL: https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0

| Asset | Size (bytes) | GitHub digest / note |
|---|---:|---|
| `Bionic-Hand-Lab-v1.1.0.zip` | **230,005,504** | `sha256:31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697` — matches local accepted ZIP |
| `Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt` | 94 | outer ZIP checksum file |
| `Bionic-Hand-Lab-v1.1.0-Release-Notes.md` | 10,358 | bilingual release notes |
| `INSTALL_AND_USER_GUIDE.md` | 9,927 | install & user guide |
| `V1_1_0_SHA256_MANIFEST.txt` | 10,454 | 98-entry manifest |
| `HISTORICAL_ARTIFACTS_SHA256.txt` | 1,420 | hashes of preserved local archives/films |
| `V1_1_0_PUBLIC_RELEASE_VERIFICATION.md` (added after verification) | this report | download/runtime/link verification |

Assets contain no `.venv`, `node_modules`, credentials or machine config. Old release ZIPs (P2, P3-R2, P3-R4, P3-Animation v1.0.0) were **not** uploaded, not modified, and remain in the local research archive; their SHA-256 values are listed in `HISTORICAL_ARTIFACTS_SHA256.txt` and the release notes.

## 3. Release ZIP download → hash → extract → run

**Why ranged download:** from this network, direct `github.com` / `release-assets.githubusercontent.com` downloads were severely throttled or intermittently reset (single-stream ~25–40 KB/s; `raw.githubusercontent.com` reset). `gh release download` stalled at 0 bytes for >10 min. Therefore the public Release asset was fetched via the authenticated **GitHub REST release-asset endpoint** (`Accept: application/octet-stream` + HTTP `Range`, repo `evangel2022/Bionic-Hand-Lab`, asset id `941387251`) in **110 × 2 MiB chunks**, 16 parallel. Every chunk was byte-compared against the local accepted ZIP on arrival; all 110 matched. Assembly took **555 s (~9.3 min)** due to network conditions. The GitHub API independently reports the asset digest `sha256:317173…` — matching both downloaded and local files.

| Check | Result |
|---|---|
| Downloaded bytes | **230,005,504** — equals local ZIP |
| Downloaded SHA-256 | **`31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697`** |
| Matches expected v1.1.0 hash | **YES** |
| Matches local release ZIP | **YES** (byte-for-byte, all ranged chunks) |
| Matches GitHub asset digest | **YES** — `sha256:31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697` |
| ZIP integrity (`testzip`) | clean; 603 entries |
| Extract | **541 files, 272.8 MB**; extracted to a fresh local temp dir, outside the dev workspace |
| In-package `SHA256SUMS.txt` | **540/540 files matched**, 0 mismatches |
| Runtime from downloaded extract | started `python -m simulation.server` on port **8793** from the freshly extracted download, using the clean consumer-test venv (not the dev repo venv) |
| `/api/health` | 200 OK |
| `/animation/` | 200, 14,910 bytes, contains **v1.1.0** |
| Legacy `/` | 200, 12,864 bytes |
| `/api/meta` | 200, 52,400 bytes — 4 modes, physics verdict FAIL preserved |
| `/assets/gears/gear_z31.glb` | 200, 938,776 bytes |
| `/docs/media/p3-animation-v1.1.0.mp4` | 200, **45,030,190 bytes** (exact film size) |
| `/docs/V1_1_0_ACCEPTANCE_REPORT.md` | 200, 10,435 bytes |
| Server stop | terminated cleanly after checks |
| **Download verification result** | **PASS (`ok: true`)** |

Evidence: `reports/v1_1_0/post_release_verification.json`; extraction/server log `reports/v1_1_0/post_release_server.log`; downloader log `captures/dl_release_ghapi.log` (local, ignored).

## 4. Public README, docs, images & video link verification

- README fetched from GitHub API: **26,019 bytes**; contains banner, cover, GIF, promo video link, `PRESET ANIMATION`, `P1.5 PASS`, `P2 PASS`, `P3-R4 BLOCKED`, author email and GitHub Release URL (all flags true).
- Local relative links in **README.md: 90/90** and **README.zh-CN.md: 85/85** resolve to paths present in the remote Git tree. **0 broken local links.**
- Public GitHub pages (unauthenticated):

| Page | Result |
|---|---|
| Repository home | **200** (381,197 bytes in initial check; one later retry hit a transient `IncompleteRead` from the network — repo/README verified via API and raw content) |
| Release page `v1.1.0` | **200** (159,029 bytes) |
| `README.zh-CN.md` blob | **200** (364,802 bytes) |
| `docs/V1_1_0_ACCEPTANCE_REPORT.md` blob | **200** (251,240 bytes) |
| `docs/media/v1_1_0_banner.png` blob | **200** (175,870 bytes) |
| `docs/media/p3-animation-v1.1.0.mp4` blob | **200** (179,069 bytes) |
| `docs/V1_1_0_LICENSE_AUDIT.md` blob | **200** (216,094 bytes) |
| `docs/media/p3-animation-v1.1.0-en.srt` blob | **200** (206,787 bytes) |
| `docs/V1_1_0_PUBLIC_RELEASE_NOTES.md` blob | **200** (246,087 bytes) |
| `reports/v1_1_0/` tree | **200** (249,943 bytes) |

**Network note:** `raw.githubusercontent.com` connections were reset by the local network during checks (WinError 10054/timeouts), and a few GitHub page requests intermittently timed out or returned partial reads. This is a network-path limitation, not a repository error: the same files were verified through the GitHub API tree/contents, unauthenticated GitHub web pages, the Release API and the downloaded release ZIP. No misleading physics-validated claim was found: README, release notes, modal and docs all state `PRESET ANIMATION · NOT PHYSICS-VERIFIED` and preserve P3-R4 BLOCKED / V1.1 FAIL.

## 5. Security, licence & historical preservation after release

- **Security:** public tree has no credentials/private keys/tokens/user-home paths/database URLs/other personal emails; only author email `evangel2022@163.com` (intended). See `docs/V1_1_0_SENSITIVE_SCAN_REPORT.md` + `reports/v1_1_0/security_audit.json`. No `.env`, `.pem`, `.key`, `.zip`, `captures/`, `node_modules/`, `.venv/` in Git.
- **Licence:** CRAFT Hand MIT (LICENSE committed), Poly Haven CC0 (provenance), project Apache-2.0 / docs & artwork CC BY 4.0; no new third-party assets; no third-party music/voice/fonts. See `docs/V1_1_0_PUBLIC_RELEASE_AUDIT.md`, `V1_1_0_LICENSE_AUDIT.md`, `THIRD_PARTY_LICENSES.md`.
- **Preserved unmodified:** P2 zip `f1c63054…`; P3-R2 `ab5732ec…`; P3-R4 `be73ba13…`; P3-Animation v1.0.0 zip `b623ef7f…`; v1.0.0 film `477b6719…`; P2 formal 20/20 `6803c95c…`; P2 failures `58bbfe3d…`; P2 frame hash `acee4ddc…` (regression pass); v1.0.0 UI 46/46, v1.0 screenshots, old evidence/reports preserved.
- **Real physics verdict unchanged:** P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL. v1.1.0 is a preset visual showcase, not physics validation.
- Old release ZIPs and heavy scratch (render frames, captures, old unpacked release trees) remain in the local research archive, excluded from public Git by design.

## 6. Final Git state

- `main` = release commit `7b28bbf4bdb5c23cdbcaa8e0ec254b66373ec11d` + this docs-only post-release verification commit; pushed to `origin` without force.
- `v1.1.0` tag → `7b28bbf4…` (release commit); GitHub Release → `v1.1.0`; assets unchanged after verification.
- Local `main` and `origin/main` synchronized; working tree clean; no unexplained local/remote version difference.
- Research/archive files excluded by `.gitignore` remain on disk (not deleted); `git status` clean because they are intentionally ignored.

**Final status: `PUBLIC_RELEASED`.**
