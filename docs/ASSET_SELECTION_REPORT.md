# Asset Selection Report — Bionic Hand Lab

**Task:** task-1 (P0 asset curation) · **Owner:** asset-scout · **Download date:** 2026-12-25 (Asia/Shanghai) · **Status:** complete
**Deliverables:** [`assets/manifest.json`](../assets/manifest.json) · [`assets/LICENSES.md`](../assets/LICENSES.md) · [`assets/gallery/index.html`](../assets/gallery/index.html) · this report
**Payload:** [`assets/polyhaven/`](../assets/polyhaven/) (36 files, 20,588,480 bytes) · **Research snapshot:** `_research/`

---

## 0. TL;DR

| Decision | Outcome |
|---|---|
| **Poly Haven models** | 6 downloaded as 1k glTF packages: `metal_tool_chest` (anchor), `bench_vice_01`, `flathead_screwdriver`, `adjustable_wrench`, `plastic_crate_03`, and optional `metal_toolbox`. 5 further candidates rejected on footprint, palette or duplication; **no rejected payload was downloaded**. |
| **HDRI** | `aerodynamics_workshop` 1k `.hdr` selected from 10 inspected candidates — the brightest, cleanest "modern working lab" (wind-tunnel rig, warm windows, white walls, red epoxy floor). `machine_shop_02` was runner-up. |
| **PBR texture** | `metal_plate` 1k set — diffuse, OpenGL normal, roughness, metalness, AO (worn dark diamond-plate steel). **Limitation:** Poly Haven has no clean brushed-metal set; this is worn diamond plate, suitable for background surfaces, not precision parts. |
| **Hand** | **CRAFT Hand selected** — five fingers, 20 finger joints (15 position actuators + 5 equality-coupled distal joints), MIT-licensed MJCF + meshes + API, ready for MuJoCo. LEAP Hand, Pollen AmazingHand, HRI Hand and Shadow Hand rejected. |
| **Gears** | **No ready-made, openly licensed 17T/31T module-2 precision involute pair found** → parametric CAD generation selected (owned by gear-cad, task-2). Web-search evidence is recorded in §3.5. |
| **Integrity** | 36/36 files matched Poly Haven's API MD5; SHA-256 recorded for all 36; 6/6 glTF validated (all buffer/image URIs resolve); total 20.59 MB (17 % of the ~120 MB budget). |
| **Visual evidence** | Gallery shows 32 local preview images, 5 contact sheets, a tone-map decoded from the actual `.hdr`, a map sheet decoded from the actual texture JPGs, and **6 renders produced by a software rasterizer from the actual downloaded glTF geometry + textures** (45 gallery items, 15.89 MB). |

**Two brief claims did not survive verification and are corrected here** (details in §3.4 and §5):

1. **LEAP Hand is not cleanly MIT.** Its README says "Code: MIT / CAD: CC BY-NC-SA", but the repository root `LICENSE` is **CC BY-NC 4.0**. Non-commercial terms and an internal inconsistency → rejected also on licence, not only on 4 fingers.
2. **Shadow Hand's simulation model is not blanket "license restricted".** The MuJoCo Menagerie `shadow_hand` MJCF is **Apache-2.0** and `shadow-robot/sr_common` is **BSD-3-Clause**; the restrictive parts are the proprietary commercial hardware, the GPL-2.0 ROS driver stack and the non-open mechanical design. It was still rejected, on openness/scope.

---

## 1. Brief, constraints and scope

The lab is a new, empty project (no commits allowed). Its workcell is a precision gear-and-hand bench rendered/validated in simulation and web. Asset scouting had to supply a coherent, legally clean visual kit while respecting a slow network (~60 KB/s guidance) and a ~120 MB payload cap.

**In scope for this task (owned):** `assets/polyhaven/`, `assets/manifest.json`, `assets/LICENSES.md`, `assets/gallery/` (except `hand/` and `gears/` subfolders), `docs/ASSET_SELECTION_REPORT.md`.
**Deliberately untouched:** `simulation/`, `tools/`, `assets/gears/` (gear-cad), `assets/hand/` beyond the pre-existing CRAFT clone (hand task), `web/`.

**Constraints applied to selection**

- 1k only for models/HDRI/texture; everything downloaded in one pass and kept well under budget (final payload 20.59 MB).
- Every asset must be openly licensed for redistribution + modification; attribution terms recorded.
- Workcell must read as a **modern precision lab**, not a generic garage: limited palette (red / graphite / steel / orange accents), believable real-world scale, enough geometry to dress a bench, low enough triangle count to keep web/simulation light.
- Hand must be **five-fingered**, articulated, and simulation-ready (MJCF/URDF) under a clean open licence.
- Gears must match an exact engineering spec (17T/31T, m=2, 20°, 48.0 mm centre distance, specific bores/backlash/collision outputs); licence and downstream redistribution matter as much as geometry.

**Out of scope:** mechanical audit of CRAFT (hand task → `docs/ROBOT_HAND_MECHANICAL_DESIGN.md`), gear generation/geometry audit (gear-cad task → `tools/generate_gears.py`, `docs/GEAR_GEOMETRY_AUDIT.md`), simulation and web integration.

---

## 2. Method

### 2.1 Discovery & preview-first triage

1. Queried Poly Haven's public API: `https://api.polyhaven.com/files/{id}` and `https://api.polyhaven.com/info/{id}`; full texture and HDRI catalogues via `https://api.polyhaven.com/assets?t=textures|hdris`.
2. Downloaded only **small preview thumbnails** (`https://cdn.polyhaven.com/asset_img/thumbs/{id}.png?width=640&height=400`, ~0.2–0.4 MB each) for 11 model candidates, 10 HDRIs and 3 metal textures, and inspected them locally (contact sheet `_research/preview_sheet.png` during work; final comparison sheets in the gallery).
3. Downloaded payloads **only for the final selection**; rejected candidates have no `.gltf`, `.bin`, texture, HDRI or CAD files in the repository.

### 2.2 Download procedure (1k, path-preserving)

A Python downloader (recorded in `_research/download_assets.py`; log in `assets/polyhaven/provenance/download_log.json`) read each `files_{id}.json`:

- **Models:** `gltf["1k"]["gltf"]` plus every entry in its `include` map (`.bin` + `textures/*.jpg`) → saved under `assets/polyhaven/models/<id>/` preserving relative paths and filenames so glTF URIs resolve untouched.
- **HDRI:** `hdri["1k"]["hdr"]` → `assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr`.
- **Texture:** 1k JPG for `Diffuse`, `nor_gl`, `Rough`, `Metal`, `AO` → `assets/polyhaven/textures/metal_plate/`.
- 4 retry attempts per file; every response checked against the API-declared byte size and MD5. **All 36 files matched on first pass.**

### 2.3 Verification

- **MD5 vs API:** 36/36 equal (`assets/polyhaven/provenance/download_log.json`).
- **SHA-256:** computed locally for all 36 files; recorded per file in `assets/manifest.json` and appendix A.
- **glTF structural validation:** JSON parse + every `buffers[].uri` / `images[].uri` exists relative to the `.gltf`; triangle counts from index accessors (`assets/polyhaven/provenance/gltf_validation.json`) → **6/6 valid, 0 missing URIs**.
- **World bounds:** loaded each glTF with trimesh; bounds/extents recorded (`assets/polyhaven/provenance/model_bounds.json`) and shown on cards.
- **API snapshots:** raw `info_*.json` + `files_*.json` archived under `assets/polyhaven/provenance/api/` (selected 8) and `assets/polyhaven/provenance/candidates/` (32 snapshots: reviewed candidate info/files, extra HDRI probes, and the full `assets_textures.json` / `assets_hdris.json` catalogues used to search for brushed metal).

### 2.4 Visual evidence produced from the downloads

| Evidence | How it was made | Local file |
|---|---|---|
| Actual glTF renders ×6 | `assets/gallery/tools/render_gltf.py`: NumPy software rasterizer using trimesh to load the downloaded glTF; world-space transform, vertex normals, UVs, diffuse texture sampling, key/fill directional shading, z-buffer; 1000×720 PNG | `assets/gallery/renders/<id>_gltf.png` |
| Models contact sheet | Pillow layout of the 6 actual renders with bounds/tris | `assets/gallery/models_gltf_renders_contact.png` |
| HDRI tone-map | OpenCV reads the actual `.hdr` as float32; exposure 0.5 + ACES-style filmic curve + sRGB gamma → 1024×512 PNG | `assets/gallery/hdri_aerodynamics_workshop_equirect.png` |
| PBR map sheet | 5 downloaded JPGs decoded and labelled | `assets/gallery/texture_metal_plate_maps.png` |
| Candidate sheets | Pillow layouts of local preview thumbnails, selected items highlighted | `assets/gallery/models_candidates_contact.png`, `hdri_candidates_contact.png`, `texture_candidates_contact.png` |

Scripts are kept under `assets/gallery/tools/` for reproducibility. **No Poly Haven example render, stock photo or remote image is used for the actual renders / tone-map / map sheet**, and the HTML gallery loads only local files (verified: 0 missing local references).

### 2.5 Research method (hand & gears)

- **Hand:** GitHub REST API for repository metadata, default-branch HEAD commit SHA, and README/LICENSE contents via the contents API (base64) — snapshots saved to `_research/research_raw/`; primary paper via PMC (HardwareX, DOI 10.1016/j.ohx.2020.e00100) and OSF DOI 10.17605/OSF.IO/SFPB2; UCI/UIUC announcement pages; local MJCF parsed with `xml.etree` for the joint/actuator/equality counts. Every claim quoted in §3.4 is traceable to these files or URLs.
- **Gears:** web searches for ready-made pairs and stock/catalog CAD, plus KHK, PARTcommunity terms, FreeCAD and GearWorkBench pages. Explicitly a **search-based finding, not an exhaustive CAD-library audit**.

---

## 3. Selection matrix

### 3.1 Workcell models — 11 reviewed, 6 downloaded

All authors and metadata verified from the Poly Haven `info` API; preview thumbnails inspected locally.

| Prop (Poly Haven page) | Author | Verdict | Rationale |
|---|---|---|---|
| **[Metal Tool Chest](https://polyhaven.com/a/metal_tool_chest)** (`metal_tool_chest`) | Yann Kervran (Rigging); John Hutcheson (Modeling & Texturing) | Selected | Selected — anchor prop; open-lid storage story, red paint ties to HDRI floor + crate; 13,360 tris, 7 meshes. |
| **[Bench Vice 01](https://polyhaven.com/a/bench_vice_01)** (`bench_vice_01`) | Yann Kervran (Rigging); Antanas Kep (Modeling & Texturing) | Selected | Selected — low-poly bench fixture (2,864 tris), clear clamping silhouette, authentic worn steel; mounts on bench edge. |
| **[Flathead Screwdriver](https://polyhaven.com/a/flathead_screwdriver)** (`flathead_screwdriver`) | Dylan Detwiller (All) | Selected | Selected — compact grasp target, 2,300 tris, real 0.261 m scale; wood handle + corroded steel gives material contrast. |
| **[Adjustable Wrench](https://polyhaven.com/a/adjustable_wrench)** (`adjustable_wrench`) | Mateusz Sadek (All) | Selected | Selected — second grasp target; 5,390 tris; classic industrial silhouette; real 0.254 m scale. |
| **[Plastic Crate 03](https://polyhaven.com/a/plastic_crate_03)** (`plastic_crate_03`) | Pacific Penguin (All) | Selected | Selected — parts bin; red accent repeats tool chest; real lattice geometry (21,740 tris) — use collision proxy. |
| **[Metal Toolbox](https://polyhaven.com/a/metal_toolbox)** (`metal_toolbox`) | Mateusz Sadek (All) | Optional | Optional inclusion — 14,228 tris, 2.75 MB; olive-green counterpoint; can be dropped without breaking composition. |
| **[Drill Press 01](https://polyhaven.com/a/drill_press_01)** (`drill_press_01`) | Viktor | Rejected | Tall floor-standing machine; large visual footprint would dominate the compact bench scene; adds little to the gear-drive/hand story. No payload downloaded. |
| **[Industrial Plastic Container](https://polyhaven.com/a/industrial_pastic_container)** (`industrial_pastic_container`) | Galo Benivegna | Rejected | Large saturated-blue bin (note Poly Haven's asset id is spelled 'pastic'); blue clashes with the red/graphite/orange palette; plastic_crate_03 chosen instead. No payload downloaded. |
| **[Industrial Storage Cart](https://polyhaven.com/a/industrial_storage_cart)** (`industrial_storage_cart`) | Jule Bielitz | Rejected | Large green cabinet cart; duplicates the storage role of the tool chest + optional toolbox. No payload downloaded. |
| **[Portable Welding Cart](https://polyhaven.com/a/portable_welding_cart)** (`portable_welding_cart`) | Georgii Gorbunov | Rejected | Gas cylinders / welding cart — off-theme for a precision electronics/mechanical lab. No payload downloaded. |
| **[Tool Cart](https://polyhaven.com/a/tool_cart)** (`tool_cart`) | Savva Zakharov | Rejected | Green rolling cart; duplicates bench/storage function; could substitute if a mobile bench were needed. No payload downloaded. |

**Portfolio reasoning.** Rather than filling the bench with every attractive prop, the six downloads form a deliberate composition: a red **anchor** (`metal_tool_chest`, open lid), a low **fixture** (`bench_vice_01`), two **grasp targets** at real tool scale (`adjustable_wrench`, `flathead_screwdriver`), a red **parts bin** (`plastic_crate_03`) that repeats the accent, and an optional olive **secondary container** (`metal_toolbox`). Rejected: a tall drill press (would dominate the compact scene), a saturated-blue bin (palette clash), two green carts (duplicate storage / bench function), and a welding cart (off-theme gas cylinders). No rejected prop was downloaded, so all rejection has zero payload cost.

### 3.2 HDRI — 10 reviewed, 1 downloaded

| Candidate | Author | Verdict | Notes |
|---|---|---|---|
| [Aerodynamics Workshop](https://polyhaven.com/a/aerodynamics_workshop) (`aerodynamics_workshop`) | Oliksiy Yakovlyev | **Selected** | Bright wind-tunnel lab: warm windows, white walls, curved steel ceiling + fluorescent fill, red epoxy floor. Working-lab identity; best palette and light direction. |
| [Machine Shop 02](https://polyhaven.com/a/machine_shop_02) (`machine_shop_02`) | Sergej Majboroda | **Runner-up** | Spacious, clean machine hall, green floor; good fallback but less 'precision lab' and less warm/cool separation. |
| [Empty Workshop](https://polyhaven.com/a/empty_workshop) (`empty_workshop`) | Sergej Majboroda | Rejected | Bare sunlit brick/wood shed — rustic, not a modern lab. |
| [Machine Shop 01](https://polyhaven.com/a/machine_shop_01) (`machine_shop_01`) | Sergej Majboroda | Rejected | Warm timber-roofed machine hall — heavy industrial, darker. |
| [Machine Shop 03](https://polyhaven.com/a/machine_shop_03) (`machine_shop_03`) | Oliksiy Yakovlyev | Rejected | Wood-roofed machine hall, brown/dim — heavy industrial. |
| [University Workshop](https://polyhaven.com/a/university_workshop) (`university_workshop`) | Savva Zakharov | Rejected | Carpentry / woodworking shop — wood-dominated, not precision lab. |
| [Industrial Workshop Foundry](https://polyhaven.com/a/industrial_workshop_foundry) (`industrial_workshop_foundry`) | Dimitrios Savva; Jarod Guest | Rejected | Foundry with yellow gantries and green floor — too heavy/industrial. |
| [Studio Small 08](https://polyhaven.com/a/studio_small_08) (`studio_small_08`) | Sergej Majboroda | Rejected | Clean white studio — no lab context; reflections are generic. |
| [Vintage Measuring Lab](https://polyhaven.com/a/vintage_measuring_lab) (`vintage_measuring_lab`) | Oliksiy Yakovlyev | Rejected | Period green laboratory — historic, not modern. |
| [White Studio 01](https://polyhaven.com/a/white_studio_01) (`white_studio_01`) | Grzegorz Wronkowski | Rejected | White infinity cove — no workshop identity. |

*Only `aerodynamics_workshop` was downloaded. Candidate info snapshots: `assets/polyhaven/provenance/candidates/`; previews: `assets/gallery/candidates_hdri/`.*

**Why `aerodynamics_workshop`.** It is not merely "industrial": it is a **working laboratory** whose visual language already matches the brief — white walls and steel roof, a wind-tunnel test rig, workbenches, warm windows, cool ceiling fluorescent strip fill, and a red epoxy floor. The red floor bounce harmonises with the red tool chest/crate; the neutral whites/steel support satin titanium and graphite; the yellow equipment gives a third accent that sits beside orange. Its lighting is medium-contrast with two distinct sources (warm daylight key + cool fill), giving readable speculars and a clear light direction. 1k `hdr` = 1,488,808 B. The runner-up `machine_shop_02` is spacious and clean but reads as a large machine hall rather than a precision lab; `empty_workshop` is a bare brick/wood shed; the foundry is too heavy/dark; the white studios have no lab identity; `vintage_measuring_lab` is period green rather than modern.

### 3.3 PBR texture — 3 reviewed, 1 downloaded

| Candidate | Author | Verdict | Notes |
|---|---|---|---|
| [Metal Plate](https://polyhaven.com/a/metal_plate) (`metal_plate`) | Rob Tuytel | **Selected** | Dark worn diamond-plate steel; oily dark highlights, chipped green paint, rust. Best 'dark metal' read; documented as worn, not brushed. |
| [Metal Plate 02](https://polyhaven.com/a/metal_plate_02) (`metal_plate_02`) | Rob Tuytel | **Rejected** | Rusted / corroded dark sheet — heavier rust and pitting; reads abandoned rather than precision lab. |
| [Blue Metal Plate](https://polyhaven.com/a/blue_metal_plate) (`blue_metal_plate`) | Rob Tuytel | **Rejected** | Scratched painted blue steel — painted, not a dark metal; blue is off-palette. |

*Only `metal_plate` was downloaded. Preview spheres: `assets/gallery/candidates_textures/`.*

**Search for a clean brushed metal (limitation).** The texture catalogue was filtered for `metal`, `steel`, `brushed`, `aluminium`, `titanium`, `machined`, etc.: Poly Haven's metal-category textures are all worn/rusty/painted/corrugated surfaces. There is **no clean brushed or machined metal set**. `metal_plate` is the best "dark metal" option (dark oily diamond-plate steel with wear), explicitly chosen with that limitation documented. It is intended for the bench top / platform base / floor inlay in the background; the hand's satin titanium and the gears' graphite/steel should be procedural materials, not this texture. If a true brushed finish becomes a requirement, it must be sourced elsewhere (with a licence review) or authored procedurally — out of scope here.

### 3.4 Hand — 5 reviewed, CRAFT selected

| Candidate | Fingers · DoF | Licence verification (2026-12-25) | Fit & verdict |
|---|---|---|---|
| **[CRAFT Hand](https://github.com/craft-hand/CRAFT-hand-MJCF)** | **5 fingers** · 20 joints (15 active + 5 coupled) | **MIT — verified.** MJCF LICENSE MIT © 2026 Leo Lin; API LICENSE MIT. Pinned `473ea3ef6158` / `ae6e05583af8` (2026-06-04). | **Selected.** Anthropomorphic five-finger, 15 active DoF, soft TPU joints, MJCF + 20 STL meshes ready for MuJoCo; aligns with dexterity, open-source and safety story. |
| **[LEAP Hand](https://github.com/leap-hand/LEAP_Hand_API)** | 4 fingers · 16 DoF | **Conflict / non-commercial.** README: code MIT, CAD CC BY-NC-SA; root `LICENSE`: **CC BY-NC 4.0** (© 2023 Kenny Shaw, Deepak Pathak). Pinned `b0d00c881d01`. | **Rejected.** Only four fingers; licence conflict + non-commercial restriction (brief said MIT — corrected). |
| **[Pollen Robotics AmazingHand](https://github.com/pollen-robotics/AmazingHand)** | 4 fingers · 8 DoF (2 phalanges/finger) | **Open, attribution.** Repository LICENSE Apache-2.0; README: mechanical design CC BY 4.0. Pinned `3e8241074df3`. | **Rejected.** Four fingers/8 DoF, two phalanges — expressive low-cost hand, not five-finger dexterous morphology. |
| **[HRI Hand](https://pmc.ncbi.nlm.nih.gov/articles/PMC9041201/)** | 5 fingers · 15 DoF · **6 linear motors** (underactuated) | **MIT.** HardwareX 2020 paper + OSF `sfpb2` + GitHub `hj26-park/HRI-hand-firmware` (`4ea5d10365b5`) & `HRI-Hand-ROS` (`e041324df122`). | **Rejected.** Underactuated four-bar coupling (6 motors for 15 DoF), URDF/ROS only (no MuJoCo model), 570 g, lower dexterity. |
| **[Shadow Dexterous Hand](https://github.com/google-deepmind/mujoco_menagerie/tree/main/shadow_hand)** | 5 fingers · 24 joints (Menagerie E3M5) | **Mixed / proprietary hardware.** Menagerie MJCF **Apache-2.0**; `sr_common` URDF **BSD-3-Clause**; ROS drivers **GPL-2.0**; commercial hardware. `sr_common` pinned `172c3d9c3715`. | **Rejected.** Not an open hardware design; multi-licence stack; 24-joint/commercial scope. (Brief said 'license restrictions' — MJCF itself is permissive; corrected.) |

**Evidence and claim checks (checked 2026-12-25):**

- **CRAFT Hand — five fingers, MIT, MuJoCo-ready.** Local `assets/hand/CRAFT-hand-MJCF/craft_hand.xml` has **20 named finger joints** (index/middle/ring/pinky ×4, thumb ×4), **15 position actuators** (index/middle/ring/pinky ×3 + thumb ×3), and **5 `<equality>` joint constraints** (`index_3=index_4`, `middle_3=middle_4`, `ring_3=ring_4`, `pinky_3=pinky_4`, `thumb_3=thumb_4`), i.e. 15 active + 5 coupled passive DoF. The repository `LICENSE` is MIT © 2026 Leo Lin, and GitHub's licence metadata for both `craft-hand/CRAFT-hand-MJCF` (HEAD `473ea3ef6158ef94359f8f4b15a258fe43516328`, 2026-06-04) and `craft-hand/CRAFT-Hand_API` (HEAD `ae6e05583af8`, 2026-06-04) reports **MIT**. The API README acknowledges adaptation from the LEAP Hand API and retains MIT. Project background: UC Irvine + UIUC collaboration, five-fingered, tendon-driven, rigid PLA + soft TPU joints ([UC Irvine](https://ics.uci.edu/2026/09/21/uc-irvine-researchers-develop-open-source-3d-printed-robotic-hand-with-human-like-dexterity/), [UCI Office of Research](https://research.uci.edu/a-more-human-touch/)).
  - *Scope note:* MIT covers the repos' MJCF, meshes and Python API. Hardware/CAD/electronics beyond these are not vendored and may have their own terms; CRAFT is not a full open-hardware BOM like HRI/AmazingHand. This is the accepted trade-off for a ready, five-finger MuJoCo model.
- **LEAP Hand — 4 fingers, licence corrected.** [leap-hand/LEAP_Hand_API](https://github.com/leap-hand/LEAP_Hand_API) @ `b0d00c881d01` (2025-10-20). README: "**Code:** MIT License; **CAD:** CC BY‑NC‑SA (non‑commercial use with attribution)". But the repository root `LICENSE` file is **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**, © 2023 Kenny Shaw, Deepak Pathak. Root licence and README conflict; the non-commercial term is disqualifying for a freely redistributable lab project. Independent of licence, it also has only **four fingers**, 16 DoF.
- **Pollen Robotics AmazingHand — 4 fingers, 8 DoF.** [pollen-robotics/AmazingHand](https://github.com/pollen-robotics/AmazingHand) @ `3e8241074df3` (2026-04-03). README: "8 dofs humanoid hand with **4 fingers** · 2 phalanxes per finger · 3D printable · 400 g · <200 €". Repository `LICENSE`: Apache-2.0; README: mechanical design CC BY 4.0. Licences are workable (with attribution) — rejection is on morphology and DoF (4 fingers, 8 DoF, 2 phalanges) relative to the five-finger dexterity goal.
- **HRI Hand — 5 fingers, 15 DoF, only 6 actuators.** [HardwareX 2020, PMC9041201](https://pmc.ncbi.nlm.nih.gov/articles/PMC9041201/), DOI [10.1016/j.ohx.2020.e00100](https://doi.org/10.1016/j.ohx.2020.e00100); OSF [https://osf.io/sfpb2/](https://osf.io/sfpb2/) (DOI 10.17605/OSF.IO/SFPB2). Paper Table 1: "5 fingers, 6 linear motors", "Degrees of freedom (DoF) 15", weight 570 g. Each finger is a two-four-bar underactuated module (MCP driven, PIP/DIP coupled). MIT across paper, OSF files and GitHub `hj26-park/HRI-hand-firmware` + `hj26-park/HRI-Hand-ROS` (both MIT, HEAD `4ea5d10365b5` / `e041324df122`, 2020-03-04). Rejected: underactuated 6-motor design, URDF/ROS only (no MuJoCo model), 570 g, and lower dexterity than a 15-actuator hand.
- **Shadow Dexterous Hand — 5 fingers, 24 joints, commercial.** [MuJoCo Menagerie `shadow_hand`](https://github.com/google-deepmind/mujoco_menagerie/tree/main/shadow_hand) (E3M5; Menagerie table lists 24) carries an **Apache-2.0** LICENSE and README: "original URDF and assets were provided directly by Shadow Robot Company under the Apache 2.0 License". `shadow-robot/sr_common` carries **BSD-3-Clause** © 2022 Shadow Robot Company Ltd. The ROS driver/meta packages (`sr-ros-interface`, `shadow_dexterous_hand`, `sr_hand_config`) are **GPL-2.0**. The robot itself is a proprietary commercial product (~20 actuators class). Rejected: not an open hardware design, multi-licence stack, 24-joint scope, commercial dependency. **Correction to the brief:** the restriction is not that the Shadow MJCF is non-free; it is the hardware/GPL/design stack around it.

**Trade-off accepted.** CRAFT is the only candidate combining five fingers, independent actuation of every finger (15 actuators), an MJCF that loads in MuJoCo, and a clean MIT grant. Its one open question is licence scope beyond the repositories (hardware/CAD/electronics) and the fact that the hand is a research prototype — both are acceptable for a simulation + web lab, and both are recorded rather than hidden.

### 3.5 Gears — no ready-made open pair; parametric CAD selected

**Spec sought:** 17T drive / 31T driven, module 2.0 mm, pressure angle 20°, standard full-depth, face width 10 mm, centre distance 48.0 mm, bores 5.2 / 6.2 mm, hubs/bevels/lightening spokes/keyway or flat, ~0.04 mm backlash per flank, tooth phase controllable, plus convex per-tooth collision pieces for MuJoCo.

| Avenue | What surfaced | Assessment | Evidence |
|---|---|---|---|
| **Open-pair web searches** — `module 2 spur gear 17 teeth 31 teeth 17T 31T 20 degree involute pair CAD download`; `GrabCAD 17 tooth 31 tooth module 2 gear pair` | No exact openly licensed pair; stock catalog pages, parametric generators, unrelated parts. | Not usable as a ready pair. | [GrabCAD parametric generator](https://account.grabcad.com/library/parametric-spur-gear-generator-step-customizable-cnc-3d-printing-1) |
| **KHK stock spur gears** — SS2-17 / SS2-31 | SS2-17 is a real catalog part: module 2, 17T, 20°, S45C, JIS N8. SS2-31 catalog URL returned **HTTP 410** (not confirmed). CAD via PARTcommunity; terms prohibit copies / passing data to third parties (ToS §8). | Commercial stock parts, not redistributable CAD; no hub/spoke/backlash/collision outputs. | [SS2-17](https://catalog.khkgears.us/printitem/spur-gears/spur-gears-ss/ss2-17) · [KHK CAD](https://www.khkgears.co.jp/khk_products/stock_gears_cad_download/) · [PARTcommunity ToS](https://www.cadenas.de/terms-of-use-3d-cad-models) |
| **Parametric generator prior art** — FreeCAD `InvoluteGearFeature`, iplayfast/GearWorkBench, GrabCAD generator | FreeCAD built-in and GearWorkBench are LGPL-2.1 **parametric tools**; GrabCAD generator is account-gated with no clear open licence in the page. None is a fixed pair. | Reviewed for approach only — **no code copied**. | [FreeCAD InvoluteGearFeature](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/InvoluteGearFeature.py) · [GearWorkBench](https://github.com/iplayfast/GearWorkBench) |
| **Project parametric generator (selected)** — `tools/generate_gears.py` → `assets/gears/` (gear-cad, task-2) | Own involute generation for 17T/31T m=2, 20°, 48.0 mm centre distance, 10 mm face, 5.2/6.2 mm bores, ~0.04 mm/flank backlash, phase control, per-tooth convex collision pieces. | Deterministic, auditable, licence-clean, exactly to spec. | `tools/generate_gears.py` · `docs/GEAR_GEOMETRY_AUDIT.md` · `docs/GEAR_COLLISION_DESIGN.md` |

**Outcome.** None of the avenues yields an openly licensed, spec-exact pair with the required collision outputs. The project therefore uses its own **parametric CAD generator** (`tools/generate_gears.py`, owned by gear-cad / task-2; outputs under `assets/gears/`) so that geometry, phase, backlash and collision decomposition are deterministic, auditable and free of third-party CAD terms. No third-party gear geometry or code was incorporated. Evidence is search-based (2026-12-25) and not an exhaustive audit of every CAD library.

---

## 4. Selected assets — fit and runtime details

| Asset | Category | Author(s) | Published | Source | Files | Bytes | Format |
|---|---|---|---|---|---|---|---|
| **Metal Tool Chest** (`metal_tool_chest`) | model | Yann Kervran (Rigging); John Hutcheson (Modeling & Texturing) | 2023-05-01 | [Poly Haven](https://polyhaven.com/a/metal_tool_chest) | 5 | 2,359,343 | glTF 2.0 · bin · 3×JPG 1k |
| **Bench Vice 01** (`bench_vice_01`) | model | Yann Kervran (Rigging); Antanas Kep (Modeling & Texturing) | 2022-12-21 | [Poly Haven](https://polyhaven.com/a/bench_vice_01) | 5 | 2,439,636 | glTF 2.0 · bin · 3×JPG 1k |
| **Flathead Screwdriver** (`flathead_screwdriver`) | model | Dylan Detwiller (All) | 2023-02-15 | [Poly Haven](https://polyhaven.com/a/flathead_screwdriver) | 5 | 1,882,828 | glTF 2.0 · bin · 3×JPG 1k |
| **Adjustable Wrench** (`adjustable_wrench`) | model | Mateusz Sadek (All) | 2026-06-30 | [Poly Haven](https://polyhaven.com/a/adjustable_wrench) | 5 | 2,642,182 | glTF 2.0 · bin · 3×JPG 1k |
| **Plastic Crate 03** (`plastic_crate_03`) | model | Pacific Penguin (All) | 2026-07-03 | [Poly Haven](https://polyhaven.com/a/plastic_crate_03) | 5 | 3,340,367 | glTF 2.0 · bin · 3×JPG 1k |
| **Metal Toolbox** (`metal_toolbox`) | model | Mateusz Sadek (All) | 2026-04-16 | [Poly Haven](https://polyhaven.com/a/metal_toolbox) | 5 | 2,746,835 | glTF 2.0 · bin · 3×JPG 1k |
| **Aerodynamics Workshop** (`aerodynamics_workshop`) | hdri | Oliksiy Yakovlyev (All) | 2018-11-19 | [Poly Haven](https://polyhaven.com/a/aerodynamics_workshop) | 1 | 1,488,808 | Radiance .hdr · 1024×512 |
| **Metal Plate** (`metal_plate`) | texture | Rob Tuytel (All) | 2018-06-20 | [Poly Haven](https://polyhaven.com/a/metal_plate) | 5 | 3,688,481 | 5×JPG 1k · diff/nor_gl/rough/metal/ao |

*All eight assets: license CC0-1.0 · download date 2026-12-25 · source site https://polyhaven.com. Exact download URLs and SHA-256 per file: Appendix A and `assets/manifest.json`.*

### 4.1 Workcell composition & fit

- **Hero / anchor — `metal_tool_chest`** (0.685 × 0.652 × 0.407 m; 13,360 tris; 2.36 MB): the open lid reveals a storage interior and creates a silhouette that reads immediately; its red paint echoes the HDRI's red floor and the crate. Largest visual mass, positioned left/back of the bench.
- **Fixture — `bench_vice_01`** (0.200 × 0.285 × 0.396 m; 2,864 tris; 2.44 MB): low poly, strong clamping silhouette, authentic worn steel/rust; mounts at the bench edge as a task reference.
- **Grasp targets — `adjustable_wrench`** (0.068 × 0.254 × 0.031 m; 5,390 tris) and **`flathead_screwdriver`** (0.030 × 0.261 × 0.030 m; 2,300 tris): real-world hand-tool scale, long thin forms that challenge grasp planning, and complementary shapes (metal jaw + wood handle).
- **Parts bin — `plastic_crate_03`** (0.481 × 0.266 × 0.265 m; 21,740 tris; 3.34 MB): red lattice crate repeats the accent and gives the workcell a staging function. It is the heaviest mesh (real lattice geometry, no alpha cards) — collision must use a simplified proxy.
- **Optional secondary container — `metal_toolbox`** (0.400 × 0.305 × 0.271 m; 14,228 tris; 2.75 MB): included as optional per the brief, with a documented drop-in/drop-out decision; olive green is a quiet counterpoint to the red anchor.
- **Total models:** 6 assets, 30 files, 15,481,191 bytes (15.48 MB), 59,882 triangles. Real-world metre scale, Y-up, all with one material and 3 textures (diffuse, ARM, normal).
- **Aesthetic caveat:** Poly Haven's workshop props are deliberately *worn/weathered* (rust, chipped paint, scuffs). They supply industrial character and material realism, but the "modern precision lab" read comes from the bright clean lab HDRI, restrained palette, and the lab's own satin-titanium/graphite/orange hand + machined gears. If a sterile showroom look is required, these props are the wrong genre — that trade-off is explicit.

### 4.2 HDRI runtime notes

- `aerodynamics_workshop_1k.hdr`: 1024 × 512 equirectangular, Radiance RGBE, 1,488,808 B. Use as **environment/IBL light probe and look reference** in a PBR renderer (three.js `RGBELoader` + `PMREMGenerator`, tone mapping ACESFilmic, exposure ≈ 0.6–0.9). **MuJoCo's built-in renderer does not consume `.hdr` directly** — use it to guide light direction/colour (warm window key camera-right/front, cool overhead fluorescent fill, red floor bounce) or prefilter it for the web renderer.
- 1k is soft for hero reflections and not a backplate; 2k/4k variants exist upstream and are the first upgrade if the look needs more reflection detail. The local tone-map is for inspection/evidence, not a lighting asset.

### 4.3 Texture runtime notes

- `metal_plate`: 5 × 1024×1024 JPG (diff, nor_gl, rough, metal, ao; 3,688,481 B). `diff` is sRGB; `nor_gl` is OpenGL (+Y) tangent-space (flip green for DirectX); `rough`/`metal`/`ao` are linear data. No packed ARM was downloaded for this set — combine channels in the material.
- Tile 4–8× across the bench/floor; acceptable for background surfaces at 1k. It is **not** a clean brushed finish and includes chipped green paint/rust — do not use on the precision gear teeth or hand shells; use the procedural satin-titanium/graphite materials there.

### 4.4 Model runtime notes (summary)

- glTF 2.0 + external `.bin` + `textures/*.jpg`; **keep each `models/<id>/` directory intact** and serve it as static files (three.js `GLTFLoader`). All URIs are relative as shipped.
- **MuJoCo does not load `.gltf` directly.** Convert visual meshes to OBJ/STL/GLB/MJCF for MuJoCo, or keep the glTF for web only. For physics, use simplified convex hulls/capsules: never the 21.7k-tri crate lattice or decorative meshes. Rigged lids/jaws/drawers exist as separate nodes but static rest pose is sufficient; no animation was downloaded or needed.
- The `metal_toolbox` is optional; dropping it saves 2.75 MB and one bin without breaking the composition.

---

## 5. Licences & attribution (summary; authoritative detail in [`assets/LICENSES.md`](../assets/LICENSES.md))

**Poly Haven — CC0 1.0 Universal.** The [Poly Haven license page](https://polyhaven.com/license) (fetched 2026-12-25) states all HDRIs, textures and models are CC0: use, modify, redistribute and commercial use permitted; attribution not required (appreciated). All 8 selected assets are CC0-1.0. Courtesy credit:

> Workshop assets, HDRI and metal texture © Poly Haven contributors (John Hutcheson, Yann Kervran, Antanas Kep, Dylan Detwiller, Mateusz Sadek, Pacific Penguin, Oliksiy Yakovlyev, Rob Tuytel), https://polyhaven.com, CC0 1.0.

**Previews are not CC0.** Thumbnails fetched from `cdn.polyhaven.com` (selected previews, HDRI/texture candidate previews, and the pre-existing model candidate thumbnails) are Poly Haven website content: the license page excludes "asset example renders" from the CC0 grant. They are used locally **for identification/curation in this gallery only**, not redistributed as assets. Our actual renders, HDRI tone-map and PBR map sheet were produced locally from the CC0 payload and are freely usable. See LICENSES §3.

**CRAFT Hand — MIT.** `assets/hand/CRAFT-hand-MJCF/LICENSE` and `LICENSE.txt` are preserved verbatim (MIT © 2026 Leo Lin); the upstream API is also MIT. The upstream Python API is **not vendored** (referenced only); the local MJCF copy is at commit `473ea3ef6158...` with LICENSE intact. MIT requires retaining the copyright + permission notice — already satisfied. MIT covers repo contents; hardware/CAD/electronics not present are not covered.

**Candidate hands not included:** LEAP Hand (README code MIT / CAD CC BY-NC-SA; root LICENSE CC BY-NC 4.0 — conflict/non-commercial), Pollen Robotics AmazingHand (Apache-2.0 code; CC BY 4.0 mechanical; not included), HRI Hand (MIT; not included), Shadow Hand (commercial hardware; MJCF Apache-2.0; sr_common BSD-3; ROS GPL-2.0; not included).

**Gears:** project-owned generated geometry; no third-party CAD/code copied. FreeCAD/GearWorkBench reviewed as prior art only (LGPL-2.1, no code copied); KHK/PARTcommunity CAD not downloaded (terms prohibit passing data to third parties).

**Tools:** Python 3.14, Pillow 12.2.0, NumPy, trimesh, OpenCV, Windows system fonts — used locally, not redistributed; their licences do not attach to the produced images.

---

## 6. Provenance, integrity & actual downloaded evidence

### 6.1 Download receipt

| Check | Result |
|---|---|
| Download date | 2026-12-25 (Asia/Shanghai) |
| Source | Poly Haven public API `https://api.polyhaven.com/files/{id}` → `https://dl.polyhaven.org/...` |
| Assets / files | 8 assets / **36 files** |
| Total payload | **20,588,480 bytes = 20.59 MB** (6 models 15,481,191 B; HDRI 1,488,808 B; texture 3,688,481 B) |
| MD5 vs Poly Haven API | **36 / 36 match** |
| SHA-256 | **36 / 36 recorded** (manifest + appendix A) |
| glTF validation | **6 / 6 valid**; 0 missing URIs; 1 material + 3 images per model; 59,882 triangles total |
| Licence | CC0-1.0 (all 8 assets); CRAFT MIT preserved separately |
| Manifest | `assets/manifest.json` — 71,918 bytes, SHA-256 `d61a57923281e65f1f4c41a99aeaae6de269c9468e181fff18618fd6fbf04f4d` |
| Deterministic payload digest | SHA-256 over sorted `local_path<TAB>sha256` lines (36 files) = `9f5557e0a5c239016e1da7240a3a8821af9faa3ad2524a20d9f2137b7537f571` |
| Gallery | `assets/gallery/index.html` — 91,571 bytes, 45 gallery images/sheets/renders; 0 missing local refs; works from `file://` and static hosting |

### 6.2 What is actually on disk

- **Downloaded payload (36 files):** `assets/polyhaven/models/{metal_tool_chest,bench_vice_01,flathead_screwdriver,adjustable_wrench,plastic_crate_03,metal_toolbox}/` (glTF + bin + 3 JPG each = 30), `assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr` (1), `assets/polyhaven/textures/metal_plate/` (5 maps).
- **Provenance (not counted in the 36):** `assets/polyhaven/provenance/api/` (17 snapshots: info+files for selected 8 assets), `assets/polyhaven/provenance/candidates/` (32 snapshots: candidate info/files, extra HDRI probes, and the full textures + HDRIs catalogues), `download_log.json`, `gltf_validation.json`, `model_bounds.json`.
- **Gallery (45 items, 15.89 MB):** `index.html`; `previews/` (8 selected previews); `renders/` (6 actual glTF renders, 1000×720); `candidates_hdri/` (10), `candidates_textures/` (3), `candidates_polyhaven/` (11, pre-existing) ; contact sheets: `candidates_polyhaven_contact.png` (pre-existing), `models_candidates_contact.png`, `hdri_candidates_contact.png`, `texture_candidates_contact.png`, `models_gltf_renders_contact.png`; `texture_metal_plate_maps.png`; `hdri_aerodynamics_workshop_equirect.png`; `tools/` (renderer, sheet builders, gallery HTML builder, manifest builder, candidate sheet builder).
- **Research:** `_research/research_raw/` (LICENSE/README snapshots for CRAFT, LEAP, AmazingHand, Shadow; commit SHAs pinned), `_research/ph_api/` (candidate info), `_research/ph_previews/` (HDRI/texture preview originals), `_research/download_log.json`, scripts.
- **Not downloaded (explicitly):** all rejected models/HDRIs/textures, all candidate hands, all third-party gear CAD, any 2k/4k variant, any rig/animation variant.

### 6.3 Realism of the visual evidence

- The six model renders are real renders of the downloaded glTF data (geometry, UVs, vertex normals, diffuse textures) produced locally; they are **not** full PBR beauty renders: normal and ARM maps were not applied, there is no image-based lighting or path tracing, and shading is a simple key/fill model. Treat them as faithful geometry/texture previews, not final look-dev.
- The HDRI image in the gallery is the actual downloaded HDR data tone-mapped locally (not the CDN preview); the PBR map sheet is the actual downloaded JPGs.
- Candidate sheets use local copies of Poly Haven preview thumbnails; they show the official preview sphere/contact-sheet context, not our render.

### 6.4 Reproduction

From the workspace root:

1. `python _research/download_assets.py` — re-fetches the 36 selected files from the URLs in `_research/ph_api/files_*.json`, validates size + MD5, writes `_research/download_log.json`. (Already-downloaded files with matching size are reused; delete `assets/polyhaven/{models,hdris,textures}` first for a clean re-fetch.)
2. `python _research/validate_gltf.py` / `_research/model_bounds.py` — re-validate URIs and bounds.
3. `python _research/render_all.py` — regenerate the six actual glTF renders.
4. `python _research/make_gallery_images.py` — regenerate HDRI tone-map, map sheet and contact sheets.
5. `python _research/build_gallery_html.py` — rebuild `assets/gallery/index.html` from the manifest + templates.
6. `python _research/build_manifest.py` — rebuild `assets/manifest.json` from API snapshots + `download_log.json`; then `_research/patch_manifest.py` adds provenance / candidate pool / sourcing decisions. (Adjusted copies live in `assets/gallery/tools/`.)

---

## 7. Limitations, risks and next steps

**Limitations**

1. **Texture mismatch (accepted):** no clean brushed-metal PBR set exists on Poly Haven; `metal_plate` is worn dark diamond plate with paint chips/rust. It fits background lab surfaces, not precision machine parts. A clean brushed finish must come from procedural materials or another (licence-reviewed) source.
2. **Prop genre:** all six models are worn/vintage workshop props (rust, scuffs, chipped paint). The "modern precision lab" read relies on the bright clean HDRI, palette discipline and the lab's own modern hand/gears. These props are not sterile showroom assets.
3. **1k only:** HDRI and texture are 1k (1024×512 / 1024²); fine at workcell distance, soft for hero close-ups/backplates. Upgrade path: 2k/4k variants upstream.
4. **Preview fidelity:** model renders are diffuse-textured geometry previews without normal/ARM/IBL; real integration in three.js/MuJoCo will look different (and should use normal/ARM maps).
5. **Hand licence scope:** CRAFT MIT covers the MJCF/meshes/API we need; hardware/CAD/electronics beyond these are not included and were not licence-audited by this task. The hand is a research prototype (soft TPU joints); use in simulation only here.
6. **Shadow/LEAP corrections:** this report corrects the brief's shorthand for both. Shadow's MJCF is Apache-2.0, so any future use of the MJCF alone would be licence-possible; the rejection is on hardware openness, mixed GPL terms and scope. LEAP's root licence conflict should be re-checked upstream if ever reconsidered.
7. **Gear search is not exhaustive:** absence of a ready pair is a search-based finding (queries/links in §3.5), not proof across all CAD libraries. The parametric path removes the dependency anyway.
8. **Optional toolbox:** included as optional; if the scene is triangle/memory-constrained, drop it first.
9. **Preview copyright:** gallery previews are Poly Haven website content; used for curation only. See LICENSES §3.
10. **No commits:** per project rule nothing was committed/pushed; all evidence is in the working tree.

**Recommended next steps**

- **Web:** serve `assets/polyhaven/models/<id>/` statically, use `GLTFLoader` for models and `RGBELoader` for the HDRI; enable ACES tone mapping; use the PBR texture on a planar bench top; use the 6 actual renders as loading placeholders/fallbacks.
- **Simulation:** convert selected model visuals to MuJoCo-compatible meshes (or use proxies) and derive convex collision shapes; hand task already provides collision proxies in `assets/hand/`; gear task provides convex per-tooth pieces.
- **Optional upgrade:** fetch `aerodynamics_workshop` 2k `.hdr` and `metal_plate` 2k set if bandwidth allows; ~5–8 MB extra.
- **Hand task:** verify `craft_hand.xml` loading, 20-joint audit and renders under `assets/hand/`; preserve MIT.
- **Gear task:** ensure generated metadata matches the spec quoted in §3.5.

---

## 8. References

**Poly Haven:** [license](https://polyhaven.com/license) · [API docs](https://polyhaven.com/our-api) · [aerodynamics_workshop](https://polyhaven.com/a/aerodynamics_workshop) · [metal_tool_chest](https://polyhaven.com/a/metal_tool_chest) · [bench_vice_01](https://polyhaven.com/a/bench_vice_01) · [flathead_screwdriver](https://polyhaven.com/a/flathead_screwdriver) · [adjustable_wrench](https://polyhaven.com/a/adjustable_wrench) · [plastic_crate_03](https://polyhaven.com/a/plastic_crate_03) · [metal_toolbox](https://polyhaven.com/a/metal_toolbox) · [metal_plate](https://polyhaven.com/a/metal_plate) · candidate pages: [empty_workshop](https://polyhaven.com/a/empty_workshop), [machine_shop_01](https://polyhaven.com/a/machine_shop_01), [machine_shop_02](https://polyhaven.com/a/machine_shop_02), [machine_shop_03](https://polyhaven.com/a/machine_shop_03), [university_workshop](https://polyhaven.com/a/university_workshop), [industrial_workshop_foundry](https://polyhaven.com/a/industrial_workshop_foundry), [studio_small_08](https://polyhaven.com/a/studio_small_08), [vintage_measuring_lab](https://polyhaven.com/a/vintage_measuring_lab), [white_studio_01](https://polyhaven.com/a/white_studio_01), [metal_plate_02](https://polyhaven.com/a/metal_plate_02), [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate).

**Hands:** [CRAFT-hand-MJCF](https://github.com/craft-hand/CRAFT-hand-MJCF) · [CRAFT-Hand_API](https://github.com/craft-hand/CRAFT-Hand_API) · [UC Irvine announcement](https://ics.uci.edu/2026/09/21/uc-irvine-researchers-develop-open-source-3d-printed-robotic-hand-with-human-like-dexterity/) · [UCI Office of Research](https://research.uci.edu/a-more-human-touch/) · [LEAP_Hand_API](https://github.com/leap-hand/LEAP_Hand_API) · [AmazingHand](https://github.com/pollen-robotics/AmazingHand) · [HRI Hand paper (PMC9041201)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9041201/) · [HRI OSF](https://osf.io/sfpb2/) · [HRI-hand-firmware](https://github.com/hj26-park/HRI-hand-firmware) · [HRI-Hand-ROS](https://github.com/hj26-park/HRI-Hand-ROS) · [Shadow Hand (Menagerie)](https://github.com/google-deepmind/mujoco_menagerie/tree/main/shadow_hand) · [shadow-robot/sr_common](https://github.com/shadow-robot/sr_common).

**Gears:** [KHK SS2-17](https://catalog.khkgears.us/printitem/spur-gears/spur-gears-ss/ss2-17) · [KHK CAD data](https://www.khkgears.co.jp/khk_products/stock_gears_cad_download/) · [PARTcommunity terms](https://www.cadenas.de/terms-of-use-3d-cad-models) · [GearWorkBench](https://github.com/iplayfast/GearWorkBench) · [FreeCAD InvoluteGearFeature](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/InvoluteGearFeature.py) · [GrabCAD parametric spur gear generator](https://account.grabcad.com/library/parametric-spur-gear-generator-step-customizable-cnc-3d-printing-1).

**Local evidence:** [`assets/manifest.json`](../assets/manifest.json) · [`assets/LICENSES.md`](../assets/LICENSES.md) · [`assets/gallery/index.html`](../assets/gallery/index.html) · `assets/polyhaven/provenance/` · `_research/research_raw/`.

---

## Appendix A — Complete file inventory, SHA-256 and source URLs (36 files)

All paths relative to the workspace root. `MD5 ✓` means the locally computed MD5 equals the Poly Haven API manifest MD5. Source URLs are the exact download URLs used.

| # | Asset | Local file (under `assets/polyhaven/`) | Role | Bytes | SHA-256 | MD5 ✓ | Source download URL |
|---|---|---|---|---|---|---|---|
| 1 | metal_tool_chest | `models/metal_tool_chest/metal_tool_chest_1k.gltf` | gltf | 12,256 | `2f66fbb723cd52382f73daec184b68d9b36842a488ecaf120e5c3a6354e9dea4` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/metal_tool_chest/metal_tool_chest_1k.gltf |
| 2 | metal_tool_chest | `models/metal_tool_chest/metal_tool_chest.bin` | binary buffer (geometry) | 434,496 | `c2bde4e96af4aad171e57e00ff78f0aa9e3b603286a2c74cd6d7c2a20c487342` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/8k/metal_tool_chest/metal_tool_chest.bin |
| 3 | metal_tool_chest | `models/metal_tool_chest/textures/metal_tool_chest_arm_1k.jpg` | ORM packed: R=AO, G=roughness, B=metalness | 755,794 | `d5552ee63ac9bc53527ee1bf19bcbd31d8424bcc15fe9861f79bba917e857828` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/metal_tool_chest/metal_tool_chest_arm_1k.jpg |
| 4 | metal_tool_chest | `models/metal_tool_chest/textures/metal_tool_chest_diff_1k.jpg` | baseColor / diffuse (sRGB) | 552,016 | `da37ba2a8d064637c7206cb091597275986e788ce379bee58a96c949cce06511` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/metal_tool_chest/metal_tool_chest_diff_1k.jpg |
| 5 | metal_tool_chest | `models/metal_tool_chest/textures/metal_tool_chest_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 604,781 | `bc5a4009a544a9504849b951afd984d6ac7c5adb0d43c5a08c0a834f8e811a01` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/metal_tool_chest/metal_tool_chest_nor_gl_1k.jpg |
| 6 | bench_vice_01 | `models/bench_vice_01/bench_vice_01_1k.gltf` | gltf | 13,222 | `52e61b473f1a7840ddbdabf024cca8dd32e07f694bd247e3a74e8ef5d9a101e2` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/bench_vice_01/bench_vice_01_1k.gltf |
| 7 | bench_vice_01 | `models/bench_vice_01/bench_vice_01.bin` | binary buffer (geometry) | 131,404 | `47b80c649a7791a7f3ea95d3dca929506a8c2e89506d3982a1a3380dcd3333ee` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/4k/bench_vice_01/bench_vice_01.bin |
| 8 | bench_vice_01 | `models/bench_vice_01/textures/bench_vice_01_arm_1k.jpg` | ORM packed: R=AO, G=roughness, B=metalness | 704,241 | `49d396c052622c12864e3cbfa7dc982e0bb4117bc37fccc15703a97af1b9f24c` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/bench_vice_01/bench_vice_01_arm_1k.jpg |
| 9 | bench_vice_01 | `models/bench_vice_01/textures/bench_vice_01_diff_1k.jpg` | baseColor / diffuse (sRGB) | 724,482 | `e453c1bc7c283fb6a9c8da0638173809dfafb8310f5e81112705f5ecf88b5ab7` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/bench_vice_01/bench_vice_01_diff_1k.jpg |
| 10 | bench_vice_01 | `models/bench_vice_01/textures/bench_vice_01_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 866,287 | `691b3a3888e689785bdd792522769839cd662d841071e2ea11184b70c012a65e` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/bench_vice_01/bench_vice_01_nor_gl_1k.jpg |
| 11 | flathead_screwdriver | `models/flathead_screwdriver/flathead_screwdriver_1k.gltf` | gltf | 2,848 | `68518d28dcd55f26ba68fbdeec7b7a6b2b2fa688f96519f65fceac32b230d60a` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/flathead_screwdriver/flathead_screwdriver_1k.gltf |
| 12 | flathead_screwdriver | `models/flathead_screwdriver/flathead_screwdriver.bin` | binary buffer (geometry) | 63,656 | `d6cf744aa352c7ed92532c2aaa98e84baf2936361aa07025a6665a8d9ca0b9b0` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/4k/flathead_screwdriver/flathead_screwdriver.bin |
| 13 | flathead_screwdriver | `models/flathead_screwdriver/textures/flathead_screwdriver_arm_1k.jpg` | ORM packed: R=AO, G=roughness, B=metalness | 605,478 | `ce2bc32aa261c2992b4d05510aabddca53df17fe5ab28fabb2d762e0c1d584c5` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/flathead_screwdriver/flathead_screwdriver_arm_1k.jpg |
| 14 | flathead_screwdriver | `models/flathead_screwdriver/textures/flathead_screwdriver_diff_1k.jpg` | baseColor / diffuse (sRGB) | 547,614 | `6b281acc2d4a1a50758bca3230d4e1077fb12975798412d48734ee3ef5247864` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/flathead_screwdriver/flathead_screwdriver_diff_1k.jpg |
| 15 | flathead_screwdriver | `models/flathead_screwdriver/textures/flathead_screwdriver_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 663,232 | `fe4b098af6a384e104beed71bb4a08b0e5b476844a7c267fa8d4c88cdacdcc68` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/flathead_screwdriver/flathead_screwdriver_nor_gl_1k.jpg |
| 16 | adjustable_wrench | `models/adjustable_wrench/adjustable_wrench_1k.gltf` | gltf | 5,659 | `1fc7df249bd4aa5f8cad48eb0b23381bad305b17a3095d06758d76ac1605fea1` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/adjustable_wrench/adjustable_wrench_1k.gltf |
| 17 | adjustable_wrench | `models/adjustable_wrench/adjustable_wrench.bin` | binary buffer (geometry) | 189,556 | `6a61050c0eb32f4139c49168fe403f04d255e9ca9255bc293e4cd4f503bd5883` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/8k/adjustable_wrench/adjustable_wrench.bin |
| 18 | adjustable_wrench | `models/adjustable_wrench/textures/adjustable_wrench_arm_1k.jpg` | ORM packed: R=AO, G=roughness, B=metalness | 872,289 | `0fe9de7c2fce586621364cc02549d524e31b99831d93b330a51175b42e4a276a` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/adjustable_wrench/adjustable_wrench_arm_1k.jpg |
| 19 | adjustable_wrench | `models/adjustable_wrench/textures/adjustable_wrench_diff_1k.jpg` | baseColor / diffuse (sRGB) | 783,317 | `d4725eb3c741e337c28c0ed57712ecdfb5f3ee34f130907e34cea0b8e7809595` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/adjustable_wrench/adjustable_wrench_diff_1k.jpg |
| 20 | adjustable_wrench | `models/adjustable_wrench/textures/adjustable_wrench_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 791,361 | `68eb00858eefe4d80a75640c81dc4b202a3b946fd5800d7d2ea3cad29d8e0120` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/adjustable_wrench/adjustable_wrench_nor_gl_1k.jpg |
| 21 | plastic_crate_03 | `models/plastic_crate_03/plastic_crate_03_1k.gltf` | gltf | 2,817 | `cb4629a4ab7e6f7aa5d6ba9d3dcd6affe59553386acc7612cd5a8bb8f263f05f` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/plastic_crate_03/plastic_crate_03_1k.gltf |
| 22 | plastic_crate_03 | `models/plastic_crate_03/plastic_crate_03.bin` | binary buffer (geometry) | 897,608 | `bbe5394d543ab57819e926bd23158e8c00706b929273508d79e3b3230001b33e` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/8k/plastic_crate_03/plastic_crate_03.bin |
| 23 | plastic_crate_03 | `models/plastic_crate_03/textures/plastic_crate_03_arm_1k.jpg` | ORM packed: R=AO, G=roughness, B=metalness | 937,207 | `b102504f012af9f5b8d3e229a106f6cd74df485f3650558e03fad22b33147452` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/plastic_crate_03/plastic_crate_03_arm_1k.jpg |
| 24 | plastic_crate_03 | `models/plastic_crate_03/textures/plastic_crate_03_diff_1k.jpg` | baseColor / diffuse (sRGB) | 730,169 | `fb7f0b70da651e260aec7ee3506ecdc8aad62e65d2bf9341609e2a18749591bd` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/plastic_crate_03/plastic_crate_03_diff_1k.jpg |
| 25 | plastic_crate_03 | `models/plastic_crate_03/textures/plastic_crate_03_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 772,566 | `a7d01166ab720a51036e9390cb6aa2f8ef057b9d976062bf78205a089100e087` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/plastic_crate_03/plastic_crate_03_nor_gl_1k.jpg |
| 26 | metal_toolbox | `models/metal_toolbox/metal_toolbox_1k.gltf` | gltf | 10,717 | `9b8d240f1e41e83119771a063e4f4b4bb9ddfefd47f9f5baeda998107aa135c5` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/metal_toolbox/metal_toolbox_1k.gltf |
| 27 | metal_toolbox | `models/metal_toolbox/metal_toolbox.bin` | binary buffer (geometry) | 468,892 | `fe5551028e5b398c78c86911abf549010f83831c30b01593ca3eb3d8ba7ceae7` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/gltf/4k/metal_toolbox/metal_toolbox.bin |
| 28 | metal_toolbox | `models/metal_toolbox/textures/metal_toolbox_arm_1k.jpg` | ORM packed: R=AO, G=roughness, B=metalness | 1,033,149 | `97676b2324b105b710904b20bfdeb32bfce3c6b4ccaaf215827b37961fc22763` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/metal_toolbox/metal_toolbox_arm_1k.jpg |
| 29 | metal_toolbox | `models/metal_toolbox/textures/metal_toolbox_diff_1k.jpg` | baseColor / diffuse (sRGB) | 661,804 | `21e1d21880e49db3fde0457d53b78a70db61234a201da9f0181dd0880b110473` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/metal_toolbox/metal_toolbox_diff_1k.jpg |
| 30 | metal_toolbox | `models/metal_toolbox/textures/metal_toolbox_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 572,273 | `7ba19a233bcfff9c3d95b62c3a992c8e19cb2d6355c98d6e12bdc756a8af44cf` | ✓ | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/metal_toolbox/metal_toolbox_nor_gl_1k.jpg |
| 31 | aerodynamics_workshop | `hdris/aerodynamics_workshop_1k.hdr` | hdri (Radiance RGBE, equirectangular) | 1,488,808 | `a023beb0e6c4835c39fd5b6a6b0617abeac29c6cc7a9831037d79a5ee98dab92` | ✓ | https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/aerodynamics_workshop_1k.hdr |
| 32 | metal_plate | `textures/metal_plate/metal_plate_ao_1k.jpg` | ambient occlusion (linear) | 565,996 | `715f90d663af5366ff7839369161b6ad42786aed5f3fc1409ba20fa635aaeacd` | ✓ | https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/metal_plate/metal_plate_ao_1k.jpg |
| 33 | metal_plate | `textures/metal_plate/metal_plate_diff_1k.jpg` | baseColor / diffuse (sRGB) | 692,234 | `c6b6739eac2c75ccc898e753d7833df24eafbdb9aa92fb6eabfb92abd1a680a5` | ✓ | https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/metal_plate/metal_plate_diff_1k.jpg |
| 34 | metal_plate | `textures/metal_plate/metal_plate_metal_1k.jpg` | metalness (linear) | 884,738 | `ad13cd09b12dd7b14efd3796f17d9be969644497620d9351cb7cafb450979b19` | ✓ | https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/metal_plate/metal_plate_metal_1k.jpg |
| 35 | metal_plate | `textures/metal_plate/metal_plate_nor_gl_1k.jpg` | normal map (OpenGL +Y, tangent space) | 770,307 | `994f851a84d52b51e97906021a1b7070ee6eac9a789fef041132268de47d8e6b` | ✓ | https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/metal_plate/metal_plate_nor_gl_1k.jpg |
| 36 | metal_plate | `textures/metal_plate/metal_plate_rough_1k.jpg` | roughness (linear) | 775,206 | `756308485ce742a52831453c296452f48cf0adead7d85adfffd34c08dce23ec1` | ✓ | https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/metal_plate/metal_plate_rough_1k.jpg |

---

## Appendix B — Pinned research snapshots & commit SHAs

| Item | Pinned value / snapshot |
|---|---|
| CRAFT-hand-MJCF | HEAD `473ea3ef6158ef94359f8f4b15a258fe43516328` (2026-06-04) — equal to local vendored clone; `LICENSE` MIT © 2026 Leo Lin; snapshot `_research/research_raw/craft_mjcf_README.md`, `assets/hand/CRAFT-hand-MJCF/LICENSE` |
| CRAFT-Hand_API | HEAD `ae6e05583af8` (2026-06-04) — `LICENSE` MIT; snapshot `_research/research_raw/craft_api_LICENSE`, `craft_api_readme.md` |
| LEAP_Hand_API | HEAD `b0d00c881d01` (2025-10-20) — root `LICENSE` CC BY-NC 4.0; README code MIT / CAD CC BY-NC-SA; snapshots `leap_LICENSE`, `leap_readme.md` |
| pollen-robotics/AmazingHand | HEAD `3e8241074df3` (2026-04-03) — Apache-2.0 LICENSE; README 4 fingers / 8 DoF / CC BY 4.0 mechanics; snapshots `amazing_LICENSE`, `amazing_README.md` |
| HRI hand | Paper HardwareX 7:e00100 (2020), PMC9041201; OSF `sfpb2`; GitHub `hj26-park/HRI-hand-firmware` `4ea5d10365b5`, `HRI-Hand-ROS` `e041324df122` (2020-03-04), both MIT |
| Shadow Hand | Menagerie `shadow_hand` LICENSE Apache-2.0 + README snapshot (`menagerie_shadow_hand_LICENSE`, `menagerie_README.md`); `shadow-robot/sr_common` HEAD `172c3d9c3715` (2025-01-09), BSD-3-Clause snapshot `sr_common_LICENSE` |
| KHK SS2-17 | <https://catalog.khkgears.us/printitem/spur-gears/spur-gears-ss/ss2-17> — module 2, 17 teeth, 20°, S45C, JIS N8; SS2-31 page returned HTTP 410 (not confirmed) |
| Poly Haven API snapshots | `assets/polyhaven/provenance/api/` (selected 8: info + files), `assets/polyhaven/provenance/candidates/` (13 candidate info snapshots) |

*Report generated 2026-12-25 by asset-scout (task-1). No git commits or pushes were made.*
