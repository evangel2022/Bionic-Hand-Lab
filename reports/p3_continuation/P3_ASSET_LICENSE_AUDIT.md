# P3 Asset & Licence Audit

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25

## 1. New assets introduced by P3 continuation

All P3-R1/R2 additions are **project-owned original work** generated in this session: Python scripts, JSON/CSV/NPY evidence, PIL figures, Markdown reports, and the experimental P3 scene geoms (shaft B, nest2, pin2, stage B, guide wall) generated parametrically in `simulation/scene.py`. No third-party model, texture, mesh, font file or dataset was downloaded or copied.

No new fonts or images were bundled: figures use Windows system fonts at render time only (rendered PNGs are project-owned outputs).

## 2. Existing third-party assets (unchanged)

| Component | Location | Licence | Notice / source |
|---|---|---|---|
| CRAFT Hand MJCF + meshes | `assets/hand/CRAFT-hand-MJCF/` | **MIT**, © 2026 Leo Lin | original `LICENSE` preserved in that directory |
| Poly Haven models, workshop HDRI, metal PBR set | `assets/polyhaven/` | **CC0 1.0** | authors/URLs/SHA-256 in `assets/manifest.json`; audit `assets/LICENSES.md` |
| Poly Haven preview/candidate images | `assets/gallery/previews/`, candidate folders | Not CC0 — site content, curation use only | `assets/LICENSES.md` §3; not relicensed |
| In-house 17T/31T gears, workcell, P2 stage/fixture, P3 experimental fixtures, UI, docs | `assets/gears/`, `simulation/`, `web/`, `docs/`, `reports/` | Apache-2.0 (code) / CC BY 4.0 (docs) | © 2026 Lei Meng |

Third-party assets remain under their original licences; they are **not** relicensed as Apache-2.0. See `NOTICE`, `docs/THIRD_PARTY_LICENSES.md`, `assets/LICENSES.md`, `LICENSE`, `docs/LICENSE`.

## 3. Verification

- `assets/manifest.json`: 81 hashes verified, 0 invalid (unchanged).
- No new third-party downloads; no asset licence changed.
- P3 figures: 5 PNGs under `reports/p3_continuation/figures/` — project-owned data visualisations.
- P2/P1.5/P0/P1 media, run files, experiment artifacts and reports are preserved; none were overwritten by this continuation. P2 original release zip `release/Bionic-Hand-Lab-v0.3.0-p2.zip` is untouched (`f1c63054…`).
- Release candidate for this continuation contains all project-owned P3 reports/evidence plus the preserved third-party asset tree and licence files; it excludes `.venv/`, `web/node_modules/`, and the previous P2 release archive (which remains separately preserved).

## 4. Attribution

> CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven assets (CC0) · parametric gears, workcell, P2 fixture and P3 experimental fixtures by **Lei Meng** · MuJoCo 3.8.1 · Three.js

Contact: **Lei Meng · evangel2022@163.com**
