"""Build the local Bionic Hand Lab v0.3.0-p2 release candidate + SHA-256 manifests.

No upload, git commit, tag or GitHub Release is performed.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "release"
PKG = "Bionic-Hand-Lab-v0.3.0-p2"
PKG_DIR = RELEASE / PKG
ZIP = RELEASE / (PKG + ".zip")
TZ = timezone(timedelta(hours=8))

EXCLUDE_TOP = {".git", ".venv", "captures", "release", ".pytest_cache", "__pycache__", "node_modules", "tmp_p2"}
EXCLUDE_SUB = {"node_modules", "__pycache__", ".pytest_cache", "screenshots", "tmp_p2"}


def ignore_dir(src: str, names: list[str]):
    p = Path(src).resolve()
    out = set()
    for n in names:
        if n in {".git", "__pycache__", ".pytest_cache", ".DS_Store"} or n.endswith(".pyc"):
            out.add(n)
        if p == ROOT:
            if n in EXCLUDE_TOP:
                out.add(n)
        elif p == ROOT / "web":
            if n in {"node_modules", "screenshots", "tmp_p2"} or n.startswith("tmp_"):
                out.add(n)
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    t0 = time.time()
    RELEASE.mkdir(exist_ok=True)
    # safety: resolved target must be exactly release/PKG
    assert PKG_DIR.resolve() == (ROOT / "release" / PKG).resolve()
    if PKG_DIR.exists():
        def _on_rm_error(func, path, exc):
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(PKG_DIR, onexc=_on_rm_error)
    if ZIP.exists():
        ZIP.unlink()
    shutil.copytree(ROOT, PKG_DIR, ignore=ignore_dir)
    # manifest for package contents
    files = sorted(p for p in PKG_DIR.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    lines = []
    for p in files:
        rel = p.relative_to(PKG_DIR).as_posix()
        lines.append(f"{sha256(p)}  {rel}")
    (PKG_DIR / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # root copy for in-repo verification (paths relative to repo root, including package prefix)
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # zip
    shutil.make_archive(str(RELEASE / PKG), "zip", root_dir=str(RELEASE), base_dir=PKG)
    zip_hash = sha256(ZIP)
    zip_size = ZIP.stat().st_size
    (RELEASE / "SHA256SUMS.txt").write_text(f"{zip_hash}  {ZIP.name}\n", encoding="utf-8")
    # release README
    readme = f"""# Release — Bionic Hand Lab v0.3.0-p2

**Author:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Status:** local release candidate. **No git commit, tag, push, GitHub Release or public upload was performed.**

## Package

- `{ZIP.name}` — {zip_size/1024/1024:.1f} MiB, SHA-256 `{zip_hash}`
- Unpacked tree: `{PKG}/` (same contents; includes its own `SHA256SUMS.txt` for every file)
- `SHA256SUMS.txt` — hash of the archive
- Per-file manifest for the in-repo working tree: `../SHA256SUMS.txt` (paths relative to the repository root, excluding `.venv/`, `node_modules/`, `captures/`, `release/`).

## Verdict

**PARTIAL** — P1.5 PASS (preserved) · **P2 PASS (single gear, 20/20, 5/5 faults)** · P3 NOT ACHIEVED · P4 NOT EXECUTED · full V1.1 **FAIL**.

See inside the package: `README.md`, `README.zh-CN.md`, `docs/V1_1_FINAL_ACCEPTANCE.md`, `docs/P2_REPORT.md`, `docs/P3_REPORT.md`, `docs/P4_REPORT.md`, `docs/RELEASE_NOTES_v0.3.0-p2.md`.

## Quick start

Extract, then from the `{PKG}` directory:

```powershell
.\\scripts\\setup.ps1
.\\scripts\\serve.ps1
```

Open http://127.0.0.1:8765 — four recorded modes: `?mode=meshing` (PASS), `?mode=dexterity` (PARTIAL historical), `?mode=p15` (PASS), `?mode=p2` (PASS). P3/P4/V1.1 modes do not exist.

`.venv/` and `web/node_modules/` are not included; `setup.ps1` installs them. `captures/` working files are not included; final media are in `docs/media/`.

## Verify

```powershell
# from the unpacked package root
Get-Content SHA256SUMS.txt | ForEach-Object {{
  $h, $p = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() -ne $h) {{ Write-Host "MISMATCH $p" }}
}}
python -m pytest tests -q   # 64 passed (after setup)
```

## Licences

Project code Apache-2.0; docs CC BY 4.0; CRAFT Hand MIT (© 2026 Leo Lin); Poly Haven CC0. See `LICENSE`, `NOTICE`, `docs/THIRD_PARTY_LICENSES.md`, `assets/LICENSES.md`.

## Honest limitations

P2 is one 17T gear on one shaft, using a disclosed 80 g horizontal stage that positions the shaft/seat and is contact-free during deployment. No second gear, 48 mm two-shaft assembly, phase alignment, lock or hand-driven meshing exists. P3 reach probe is analysis only. No hardware validation.

**Contact:** Lei Meng · evangel2022@163.com
"""
    (RELEASE / "README.md").write_text(readme, encoding="utf-8")
    print(json.dumps({"package": PKG, "files": len(files) + 1, "zip": str(ZIP), "zip_bytes": zip_size,
                      "zip_sha256": zip_hash, "wall_seconds": round(time.time() - t0, 1),
                      "created_at": datetime.now(TZ).isoformat(timespec="seconds")}, indent=2))


if __name__ == "__main__":
    main()
