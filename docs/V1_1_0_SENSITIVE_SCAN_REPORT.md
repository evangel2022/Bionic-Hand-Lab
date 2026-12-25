# Bionic Hand Lab v1.1.0 — Sensitive Information & Credential Scan Report

**Scan date:** 2026-12-25 (Asia/Shanghai) · **Scope:** all files staged for the public `v1.1.0` Git commit (initial public history)  
**Tooling:** `tools/scan_v110_sensitive.py`, `tools/public_release_audit.py` (DSH-authored); output `reports/v1_1_0/public_release_audit.json`  
**Result:** **PASS — no credentials, private keys, personal data, machine-user paths or database URLs found in public files.**

## 1. What was scanned

- **925 staged files / 328.7 MB** at audit time (925 includes source, docs, media, runs/experiments, research evidence; final count after adding public-release docs is recorded in the final audit run).
- Text-like files: Python, JS/MJS, JSON, Markdown, TXT, HTML, CSS, PowerShell/BAT, XML, SRT, CSV, logs, licence files; **>1,000 text files** scanned by the dedicated pattern scan (see audit JSON for exact count).
- Binary/large media: not string-scanned; provenance is known project-generated or documented third-party (CRAFT MIT / Poly Haven CC0); no `.exe`, `.dll`, `.so`, `.pem`, `.key`, `.env`, database or credential stores are staged.
- The scanner's own regex definitions (`tools/*audit*.py`, `scan_v110_sensitive.py`) self-match the SSH-key pattern words and are explicitly excluded/annotated as pattern definitions, not keys.

## 2. Patterns & results

| Pattern class | Hits in scanned public files |
|---|---:|
| GitHub tokens (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`) | **0** |
| AWS access key IDs (`AKIA…`) | **0** |
| Private-key blocks (`BEGIN … PRIVATE KEY`) | **0** |
| Secret/token/password assignments (`api_key=`, `password=`, `secret=`, `token=`) | **0** |
| User home paths (user-home directory patterns (Windows / Linux / macOS)) | **0** |
| Project absolute paths (`<project-workspace>`, `/mnt/...`) | **0** after fix |
| SSH key material (SSH public-key / certificate blocks and OpenSSH private keys) | **0** (only scanner pattern names) |
| Database connection URLs (PostgreSQL / MySQL / MongoDB / Redis connection URL schemes) | **0** |
| Email addresses | **only `evangel2022@163.com`** (project author, intentionally public; 100 occurrences) |
| Other personal/customer emails or data | **0** |

**Findings & fixes**

1. **Project absolute path** `<project-workspace>` appeared in 8 places (READMEs, historical physical reports, gallery README, command examples). **Fixed** by replacing with the neutral repository name `Bionic-Hand-Lab` / `cd Bionic-Hand-Lab`; re-scan shows 0 occurrences. No experiment conclusion or number changed.
2. **Nested third-party `.git` metadata** (`assets/hand/CRAFT-hand-MJCF/.git`) caused Git to stage the CRAFT-hand directory as a gitlink (embedded repo) and would have omitted its files. **Fixed** by moving that metadata to the local ignored archive `captures/third_party_git_metadata/CRAFT-hand-MJCF.git`; CRAFT source (25 files incl. LICENSE, XML, meshes) is now committed as regular files.
3. **Unpacked historical P2 release directory** `release/Bionic-Hand-Lab-v0.3.0-p2/` (~162.7 MB) was accidentally staged before ignore rules were tightened. **Fixed** by ignoring `release/*/` and unstaging it (working copy untouched); only small `release/README.md`, `release/SHA256SUMS.txt`, `release/Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt` remain versioned.
4. **Large files:** largest staged file **42.9 MB** (`docs/media/p3-animation-v1.1.0.mp4`), well under GitHub's 100 MB per-file limit; no file >100 MB staged. Consumer ZIP (219 MB) and all old release ZIPs are excluded from Git history and delivered via GitHub Release / local research archive.

## 3. Content excluded from public Git (stays local / release asset)

- `.venv/`, `node_modules/` (including `web/node_modules`), Python/pytest/Vite caches.
- `captures/` (140 MB: P2 video frames, temp captures, server logs, backups, third-party git metadata archive).
- `web/screenshots/` (49.5 MB dev screenshot scratch; curated evidence is in `docs/media/` / `reports/`).
- `release/*/` unpacked release trees and all `*.zip`; `reports/*/release/` old release trees/ZIPs.
- Duplicate copies of films under `reports/**/video/*.mp4` (canonical copies live in `docs/media/`).
- `reports/**/video_frames/` and `_bench/` render scratch.
- No credentials/config files exist; defensive `.gitignore` rules cover `.env*`, `*.pem`, `*.key`, `*.ppk`, `id_rsa`, `id_ed25519`.

All excluded items remain on the author's machine as the research archive; **nothing was deleted**.

## 4. Residual considerations

- The author's name and email (`Lei Meng`, `evangel2022@163.com`) are intentionally published per the task.
- Project-local release/checksum files reference archive ZIPs that are not stored in Git; GitHub Release provides the consumer ZIP. This is documented in README/release notes and is not sensitive.
- No Git credentials/tokens are stored in tracked files; GitHub authentication uses the Windows keyring via `gh`.
- Git history is a fresh initial commit — no earlier commits with secrets exist locally or remotely.
- License audit: CRAFT Hand MIT, Poly Haven CC0, project code Apache-2.0, docs/artwork CC BY 4.0; no new third-party assets, fonts, music, or voice were added. See [V1_1_0_PUBLIC_RELEASE_AUDIT.md](V1_1_0_PUBLIC_RELEASE_AUDIT.md) and [V1_1_0_LICENSE_AUDIT.md](V1_1_0_LICENSE_AUDIT.md).

**Gate decision: PASS — public push may proceed.** No unresolved credential, personal-data or licence risk identified.
