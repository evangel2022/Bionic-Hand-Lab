# Gallery — Bionic Hand Lab asset curation

Visual gallery for the task-1 asset curation. Open **`index.html`** directly in a browser (`file://` works) or serve the repo root with any static server and navigate to `/assets/gallery/`.

## What is here

| Path | Contents |
|---|---|
| `index.html` | Self-contained dark gallery: selected assets, candidate comparisons, hand matrix, gear sourcing outcome, provenance + checksum explorer. No external network dependencies; lightbox, scroll-reveal, scroll-spy. |
| `renders/<id>_gltf.png` | 6 actual glTF renders (1000×720) made by `tools/render_gltf.py` from the downloaded files (geometry, UVs, vertex normals, diffuse textures; simple key/fill shading; no normal/ARM/IBL). |
| `previews/` | Official Poly Haven preview thumbnails for the 8 selected assets (curation reference only — not CC0). |
| `renders/` / `hdri_aerodynamics_workshop_equirect.png` | Tone-map decoded from the actual downloaded 1k `.hdr` (OpenCV, exposure 0.5, filmic curve). |
| `texture_metal_plate_maps.png` | The 5 downloaded PBR maps decoded from the actual JPGs. |
| `models_candidates_contact.png` | 11 model candidates reviewed, 6 selected highlighted. |
| `models_gltf_renders_contact.png` | Contact sheet of the 6 actual glTF renders with bounds/tri counts. |
| `hdri_candidates_contact.png` | 10 HDRI candidates, selected highlighted. |
| `texture_candidates_contact.png` | 3 metal texture candidates, selected highlighted. |
| `candidates_polyhaven_contact.png`, `candidates_polyhaven/` | Pre-existing raw model candidate sheet + 11 thumbnails (reused unchanged). |
| `candidates_hdri/`, `candidates_textures/` | Local copies of candidate preview thumbnails used by the sheets. |
| `tools/` | Reproducible builders: `render_gltf.py` (software rasterizer), `render_all_models.py`, `build_gallery_images.py`, `build_candidate_sheet.py`, `build_gallery_html.py` + CSS/body templates, `build_manifest.py`, `build_report.py` + template. Scripts assume the workspace root as CWD. |

## Rebuild

From the workspace root (`Bionic-Hand-Lab`):

```powershell
python _research\render_all.py            # 6 glTF renders -> assets/gallery/renders/
python _research\make_gallery_images.py   # HDRI tone-map, PBR map sheet, comparison/contact sheets
python assets\gallery\tools\build_candidate_sheet.py   # labelled model candidate sheet
python _research\build_gallery_html.py    # assets/gallery/index.html (reads assets/manifest.json)
```

The image builders read the downloaded payload under `assets/polyhaven/` and local preview originals/copies; the HTML builder reads `assets/manifest.json` for cards, candidate table and checksum explorer, so the page stays consistent with the manifest.

## Rights

- Poly Haven payload (models, HDRI, texture maps) is **CC0-1.0** — see [`../LICENSES.md`](../LICENSES.md).
- Renders, tone-map, map sheet, contact sheets and gallery code are project-owned work produced from the CC0 payload or local previews.
- Poly Haven CDN preview thumbnails are website content used **for identification/curation only**, not CC0; do not redistribute them standalone. See [`../LICENSES.md`](../LICENSES.md) §3.
- CRAFT Hand MIT licence: `assets/hand/CRAFT-hand-MJCF/LICENSE`.
