# Third-Party Licenses & Dependencies

**Author / maintainer:** Lei Meng · evangel2022@163.com · 2026-12-25

This file summarizes third-party components used by Bionic Hand Lab. It does not replace the full license texts shipped with those components. Asset-level provenance and license audit are in [assets/LICENSES.md](../assets/LICENSES.md) and [assets/manifest.json](../assets/manifest.json).

## 1. Redistributed assets and models

| Component | Location | License | Notice / source |
|---|---|---|---|
| CRAFT Hand MJCF + meshes | `assets/hand/CRAFT-hand-MJCF/` | **MIT** | Copyright © 2026 Leo Lin; full text at `assets/hand/CRAFT-hand-MJCF/LICENSE` |
| Poly Haven models, workshop HDRI, metal PBR set | `assets/polyhaven/` | **CC0 1.0** | Public domain dedication; per-asset authors/URLs in `assets/manifest.json`; courtesy credit to Poly Haven contributors |
| Poly Haven previews / candidate images | `assets/gallery/previews/`, candidate folders | **Not CC0** — website content, curation use | See `assets/LICENSES.md` §3; do not redistribute standalone |
| Project parametric gears, workcell, P2 stage/shaft, hand proxies | `assets/gears/`, `simulation/scene.py`, `simulation/p2.py` | **Apache-2.0** (project original) | © 2026 Lei Meng |
| Project Three.js UI, docs, screenshots, videos | `web/`, `docs/` | Apache-2.0 (code) / CC BY 4.0 (docs) | © 2026 Lei Meng; see `LICENSE`, `docs/LICENSE` |

Third-party assets are **not** relicensed under Apache-2.0.

## 2. Runtime / build dependencies (not vendored in the release package)

The release package excludes `.venv/` and `web/node_modules/`. Install with `scripts/setup.ps1` / `pip install -r requirements.txt`; they remain under their own licenses.

| Dependency | Use | License (upstream) |
|---|---|---|
| MuJoCo 3.8.1 (`mujoco`) | physics | Apache-2.0 |
| NumPy, SciPy | numerics | BSD-3-Clause |
| trimesh | mesh processing | MIT |
| FastAPI, Starlette, Uvicorn, Pydantic | local API/server | MIT / BSD-3-Clause |
| pytest, httpx | tests | MIT / BSD-3-Clause |
| Pillow, imageio-ffmpeg | media | HPND / BSD-3-Clause (FFmpeg binary under its own LGPL/GPL terms) |
| Three.js | WebGL rendering | MIT |
| Vite | UI build | MIT |
| Node.js / Chrome / Edge | runtime / capture | respective upstream licenses |

## 3. NPM packages in `web/`

`web/package.json` pins Three.js, Vite and playwright-core (dev). Their license files are in each package under `web/node_modules/<pkg>/LICENSE*` when installed. No package is modified.

## 4. Python environment

Python 3.14.4 and packages are installed in `.venv/` for local reproduction only and are **not** part of the release archive. `requirements.txt` and `requirements-video.txt` list versions.

## 5. Attribution line

> CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven assets (CC0) · parametric gears, workcell and P2 fixture by Lei Meng · MuJoCo 3.8.1 · Three.js

## 6. Corrections / contact

If you believe an asset is misattributed or its license is incorrect, contact **Lei Meng · evangel2022@163.com** before redistribution. This is a research/simulation project, not a certified hardware or safety design.
