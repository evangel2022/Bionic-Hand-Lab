# Release — Bionic Hand Lab v0.3.0-p2

**Author:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Status:** local release candidate. **No git commit, tag, push, GitHub Release or public upload was performed.**

## Package

- `Bionic-Hand-Lab-v0.3.0-p2.zip` — 109.1 MiB, SHA-256 `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a`
- Unpacked tree: `Bionic-Hand-Lab-v0.3.0-p2/` (same contents; includes its own `SHA256SUMS.txt` for every file)
- `SHA256SUMS.txt` — hash of the archive
- Per-file manifest for the in-repo working tree: `../SHA256SUMS.txt` (paths relative to the repository root, excluding `.venv/`, `node_modules/`, `captures/`, `release/`).

## Verdict

**PARTIAL** — P1.5 PASS (preserved) · **P2 PASS (single gear, 20/20, 5/5 faults)** · P3 NOT ACHIEVED · P4 NOT EXECUTED · full V1.1 **FAIL**.

See inside the package: `README.md`, `README.zh-CN.md`, `docs/V1_1_FINAL_ACCEPTANCE.md`, `docs/P2_REPORT.md`, `docs/P3_REPORT.md`, `docs/P4_REPORT.md`, `docs/RELEASE_NOTES_v0.3.0-p2.md`.

## Quick start

Extract, then from the `Bionic-Hand-Lab-v0.3.0-p2` directory:

```powershell
.\scripts\setup.ps1
.\scripts\serve.ps1
```

Open http://127.0.0.1:8765 — four recorded modes: `?mode=meshing` (PASS), `?mode=dexterity` (PARTIAL historical), `?mode=p15` (PASS), `?mode=p2` (PASS). P3/P4/V1.1 modes do not exist.

`.venv/` and `web/node_modules/` are not included; `setup.ps1` installs them. `captures/` working files are not included; final media are in `docs/media/`.

## Verify

```powershell
# from the unpacked package root
Get-Content SHA256SUMS.txt | ForEach-Object {
  $h, $p = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() -ne $h) { Write-Host "MISMATCH $p" }
}
python -m pytest tests -q   # 64 passed (after setup)
```

## Licences

Project code Apache-2.0; docs CC BY 4.0; CRAFT Hand MIT (© 2026 Leo Lin); Poly Haven CC0. See `LICENSE`, `NOTICE`, `docs/THIRD_PARTY_LICENSES.md`, `assets/LICENSES.md`.

## Honest limitations

P2 is one 17T gear on one shaft, using a disclosed 80 g horizontal stage that positions the shaft/seat and is contact-free during deployment. No second gear, 48 mm two-shaft assembly, phase alignment, lock or hand-driven meshing exists. P3 reach probe is analysis only. No hardware validation.

**Contact:** Lei Meng · evangel2022@163.com
