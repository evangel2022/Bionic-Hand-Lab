# Licenses & Attribution — Bionic Hand Lab assets

**Last updated:** 2026-12-25 (Asia/Shanghai)
**Scope:** the Poly Haven payload under `assets/polyhaven/`, the CRAFT Hand under `assets/hand/`, generated gear geometry under `assets/gears/`, and the visual gallery under `assets/gallery/`. This file is informational; it does not replace the original license texts, which are linked and/or preserved verbatim where required.

## 1. Summary table

| Asset group | Location | Author / owner | License | Attribution required? | Redistribution |
|---|---|---|---|---|---|
| Poly Haven models, HDRI, texture (8 assets, 36 files, 20,588,480 bytes) | `assets/polyhaven/` | Poly Haven contributors (credited below) | **CC0 1.0 Universal** — public domain dedication | No (courtesy credit given) | Yes, including commercial |
| Poly Haven preview thumbnails / candidate previews | `assets/gallery/previews/`, `candidates_hdri/`, `candidates_textures/`, `candidates_polyhaven/`, contact sheets | Poly Haven / original artists | **Not CC0** — Poly Haven website content; curation use only | n/a — see §3 | Do not redistribute standalone |
| CRAFT Hand MJCF + meshes | `assets/hand/CRAFT-hand-MJCF/` | Leo Lin / CRAFT Hand project (UC Irvine + UIUC collaboration) | **MIT** (repository `LICENSE`; © 2026 Leo Lin) | Yes — keep copyright + permission notice | Yes, with notice |
| CRAFT Hand Python API | not vendored (upstream reference only) | CRAFT Hand project | **MIT** — `craft-hand/CRAFT-Hand_API/LICENSE` | Yes | Yes, with notice |
| Hand candidates reviewed but not included (LEAP, AmazingHand, HRI, Shadow) | none downloaded | respective authors | see §5 | n/a | not distributed |
| Parametric gears, hand materials, lab render assets authored in-repo | `assets/gears/`, `assets/hand/` (beyond CRAFT), `tools/` | Bionic Hand Lab project | Project-owned original work; no third-party geometry copied | n/a | per project terms |
| Gallery HTML/CSS + contact sheets + glTF renders | `assets/gallery/` | Bionic Hand Lab project; renders made from CC0 assets | Project-owned original work; underlying CC0 assets remain CC0 | n/a | yes |
| Research notes / API snapshots | `assets/polyhaven/provenance/`, `_research/` | Bionic Hand Lab; API JSON from Poly Haven | API JSON: Poly Haven public API terms; notes: project-owned | n/a | see API terms |

---

## 2. Poly Haven — CC0 1.0 Universal (public domain)

All HDRIs, textures and 3D models published on [polyhaven.com](https://polyhaven.com) are licensed **CC0 1.0 Universal** (SPDX: `CC0-1.0`). Poly Haven's [Asset License page](https://polyhaven.com/license) (fetched 2026-12-25) states:

> "Our assets are all licensed as CC0, which is effectively Public Domain even in jurisdictions that do not support the Public Domain." … "You can use our assets for any purpose, including commercial work. You do not need to give credit or attribution when using them (although it is appreciated). You can redistribute them, share them around, include them when sharing your own work, or even in a product you sell."

- License deed: <https://creativecommons.org/publicdomain/zero/1.0/>
- Full legal code: <https://creativecommons.org/publicdomain/zero/1.0/legalcode>
- Poly Haven license page: <https://polyhaven.com/license>
- Download date for every asset below: **2026-12-25**
- Download method: Poly Haven public API (`https://api.polyhaven.com/files/{id}`) pointing at `https://dl.polyhaven.org/...`; 1k variants only. Every file's MD5 matched the API manifest (36/36) and SHA256 is recorded in `assets/manifest.json` and `assets/polyhaven/provenance/download_log.json`.
- API snapshots: `assets/polyhaven/provenance/api/`.

### Selected assets and courtesy credits (CC0 — attribution not required)

| Asset | Type | Author(s) | Source page | Published | Included |
|---|---|---|---|---|---|
| **Metal Tool Chest** (`metal_tool_chest`) | 3D model, glTF 1k | Yann Kervran (Rigging), John Hutcheson (Modeling & Texturing) | <https://polyhaven.com/a/metal_tool_chest> | 2023-05-01 | 5 files / 2,359,343 B |
| **Bench Vice 01** (`bench_vice_01`) | 3D model, glTF 1k | Yann Kervran (Rigging), Antanas Kep (Modeling & Texturing) | <https://polyhaven.com/a/bench_vice_01> | 2022-12-21 | 5 files / 2,439,636 B |
| **Flathead Screwdriver** (`flathead_screwdriver`) | 3D model, glTF 1k | Dylan Detwiller (All) | <https://polyhaven.com/a/flathead_screwdriver> | 2023-02-15 | 5 files / 1,882,828 B |
| **Adjustable Wrench** (`adjustable_wrench`) | 3D model, glTF 1k | Mateusz Sadek (All) | <https://polyhaven.com/a/adjustable_wrench> | 2026-06-30 | 5 files / 2,642,182 B |
| **Plastic Crate 03** (`plastic_crate_03`) | 3D model, glTF 1k | Pacific Penguin (All) | <https://polyhaven.com/a/plastic_crate_03> | 2026-07-03 | 5 files / 3,340,367 B |
| **Metal Toolbox** (`metal_toolbox`, optional) | 3D model, glTF 1k (optional) | Mateusz Sadek (All) | <https://polyhaven.com/a/metal_toolbox> | 2026-04-16 | 5 files / 2,746,835 B |
| **Aerodynamics Workshop** (`aerodynamics_workshop`) | HDRI, 1k `.hdr` | Oliksiy Yakovlyev (All) | <https://polyhaven.com/a/aerodynamics_workshop> | 2018-11-19 | 1 file / 1,488,808 B |
| **Metal Plate** (`metal_plate`) | PBR texture set, 1k JPG ×5 | Rob Tuytel (All) | <https://polyhaven.com/a/metal_plate> | 2018-06-20 | 5 files / 3,688,481 B |

Exact per-file URLs, bytes, SHA256 and MD5 are in `assets/manifest.json` (see `assets[*].files`) and in the generated appendix of `docs/ASSET_SELECTION_REPORT.md`.

**Courtesy credit line (not required):**
> Workshop assets, HDRI and metal texture © Poly Haven contributors (John Hutcheson, Yann Kervran, Antanas Kep, Dylan Detwiller, Mateusz Sadek, Pacific Penguin, Oliksiy Yakovlyev, Rob Tuytel), <https://polyhaven.com>, CC0 1.0.

### Notes on the selected content

- **Aerodynamics Workshop** — API description: "Unclipped, free 17K HDRI: industrial workshop with warm morning sunlight through large windows, cool fluorescent fill, medium contrast and industrial reflections." Downloaded 1k `.hdr` only.
- **Metal Plate** — "worn diamond-plate steel with chipped green paint, rust, pitting and dark oily highlights." It is **not** a clean brushed-metal finish; see the limitation note in `docs/ASSET_SELECTION_REPORT.md`.
- All 6 glTF models reference external `.bin` and `textures/*.jpg` by relative URI; keep each model directory intact. Validation log: `assets/polyhaven/provenance/gltf_validation.json`.

---

## 3. Poly Haven preview thumbnails, candidate sheets and site terms (not CC0)

For the visual gallery, preview thumbnails were fetched from `https://cdn.polyhaven.com/asset_img/thumbs/{id}.png` and stored locally under `assets/gallery/`:

- `assets/gallery/previews/` — 8 selected-asset previews (models, HDRI, texture);
- `assets/gallery/candidates_hdri/` — 10 HDRI candidate previews (including the selected one);
- `assets/gallery/candidates_textures/` — 3 texture candidate previews;
- `assets/gallery/candidates_polyhaven/` + `candidates_polyhaven_contact.png` — pre-existing 11-model candidate pool (prepared during scouting; reused unchanged);
- contact sheets rendered by `assets/gallery/tools/build_gallery_images.py` from those previews.

Poly Haven's [license page](https://polyhaven.com/license) distinguishes the **CC0 assets** from site content: "All content on this website, excluding the CC0 assets themselves, is protected by intellectual property laws", listing "Asset example renders" among the examples. Accordingly, these preview images are treated as **curation/identification references only, not as CC0 assets**, and are not redistributed separately from this project's documentation/gallery. The 3D downloads, HDRI, texture maps, and our renders/tone-maps produced from them are the redistributable payload.

Our own renders (`assets/gallery/renders/*_gltf.png`) and the HDRI tone-map (`assets/gallery/hdri_aerodynamics_workshop_equirect.png`) were produced locally from the actual downloaded CC0 files; no third-party renderer output or Poly Haven example render was used for those.

The gallery's candidate contact sheet (`candidates_polyhaven_contact.png`) and candidate thumbs were created earlier in this project from Poly Haven thumbnails and are reused here as-is.

---

## 4. CRAFT Hand — MIT License (preserved)

The CRAFT Hand MJCF and meshes are vendored at `assets/hand/CRAFT-hand-MJCF/` by the hand task. The repository `LICENSE` is preserved verbatim there; the same MIT license text also exists as `LICENSE.txt`, and the upstream Python API carries its own MIT license (`craft-hand/CRAFT-Hand_API/LICENSE`).

- Upstream repositories (pinned commits checked 2026-12-25):
  - <https://github.com/craft-hand/CRAFT-hand-MJCF> @ `473ea3ef6158ef94359f8f4b15a258fe43516328`
  - <https://github.com/craft-hand/CRAFT-Hand_API> @ `ae6e05583af8`
- Local commit of the vendored copy: `473ea3ef6158ef94359f8f4b15a258fe43516328` ("license", 2026-06-04).
- Project context: five-finger anthropomorphic tendon-driven hand from a UC Irvine + University of Illinois Urbana-Champaign collaboration; [UC Irvine news](https://ics.uci.edu/2026/09/21/uc-irvine-researchers-develop-open-source-3d-printed-robotic-hand-with-human-like-dexterity/), [UCI Office of Research](https://research.uci.edu/a-more-human-touch/).
- The Python API (`CRAFT-Hand_API`) is adapted from the LEAP Hand API; its README retains the acknowledgement and MIT license. It is **not** vendored into this repo — only referenced.
- Scope note: the MIT license applies to what is in these repositories (MJCF, meshes, Python API). It does not automatically extend to any hardware/CAD/electronics files not present here.

Full MIT license text (as preserved in `assets/hand/CRAFT-hand-MJCF/LICENSE`):

```
MIT License

Copyright (c) 2026 Leo Lin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The CRAFT designs, names and any third-party dependency (e.g. DYNAMIXEL SDK, motor firmware) remain under their own terms; none of those dependencies are redistributed here.

---

## 5. Candidate hands reviewed, NOT included in the repository

No code, meshes or CAD from these projects were downloaded or vendored. Their license details are recorded for auditability (snapshots in `_research/research_raw/`):

| Candidate | Fingers / DoF | License findings (checked 2026-12-25) | Included? |
|---|---|---|---|
| **LEAP Hand** (CMU) — <https://github.com/leap-hand/LEAP_Hand_API> @ `b0d00c881d01` | 4 fingers, 16 DoF | README: "Code: MIT License; CAD: CC BY-NC-SA (non-commercial use with attribution)". **Root `LICENSE` is CC BY-NC 4.0** — inconsistent with README; non-commercial restriction. | No |
| **Pollen Robotics AmazingHand** — <https://github.com/pollen-robotics/AmazingHand> @ `3e8241074df3` | 4 fingers, 8 DoF | Repository `LICENSE` Apache-2.0 (code); README: mechanical design CC BY 4.0. | No |
| **HRI Hand** (HardwareX 2020) — <https://doi.org/10.17605/OSF.IO/SFPB2> | 5 fingers, 15 DoF, 6 linear actuators (underactuated) | MIT (paper + OSF + GitHub `hj26-park/HRI-hand-firmware`, `hj26-park/HRI-Hand-ROS`). | No |
| **Shadow Dexterous Hand** (Shadow Robot Company) | 5 fingers, 24 joints per Menagerie E3M5 table | Commercial hardware; MuJoCo Menagerie `shadow_hand` MJCF **Apache-2.0**; `shadow-robot/sr_common` (URDF) **BSD-3-Clause**; ROS drivers **GPL-2.0**. Mixed licences; hardware not open. | No |

---

## 6. Gears — no third-party geometry

No third-party gear CAD, STEP or mesh files were downloaded or incorporated. The 17T/31T module-2 involute pair is generated by the project's own `tools/generate_gears.py` (owned by the gear-cad task). The search for ready-made open-licensed pairs is documented in `docs/ASSET_SELECTION_REPORT.md` and `assets/manifest.json` → `sourcing_decisions.gears`. FreeCAD's `InvoluteGearFeature` (LGPL-2.1) and `iplayfast/GearWorkBench` (LGPL-2.1) were reviewed only as parametric-generator prior art; no code was copied from them, so their LGPL obligations do not attach to this repo's generator. KHK / PARTcommunity CAD (whose terms prohibit passing data to third parties) was not downloaded.

## 7. Tooling used (not redistributed)

Contact sheets and renders were generated with Python 3.14, Pillow 12.2.0, NumPy, trimesh, and OpenCV (installed locally). Text in raster images is rendered with Windows system fonts (Segoe UI, Consolas); no font files are redistributed. Their licenses do not affect the produced images.

## 8. Verification & contact

- License page snapshot evidence: `_research/research_raw/` and the URLs above; fetched 2026-12-25.
- Per-file checksum verification: `assets/polyhaven/provenance/download_log.json` (MD5 vs Poly Haven API 36/36; SHA256 recorded), `assets/polyhaven/provenance/gltf_validation.json` (6/6 glTFs with all referenced URIs present).
- For questions about this repository, open an issue in the project repository. For Poly Haven asset licensing, see <https://polyhaven.com/license>.
