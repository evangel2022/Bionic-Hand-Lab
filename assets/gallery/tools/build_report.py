# -*- coding: utf-8 -*-
import json, hashlib, os, shutil, glob

# --- archive candidate API snapshots + update manifest provenance ---
os.makedirs("assets/polyhaven/provenance/candidates", exist_ok=True)
selected = {"metal_tool_chest", "bench_vice_01", "flathead_screwdriver", "adjustable_wrench", "plastic_crate_03", "metal_toolbox", "aerodynamics_workshop", "metal_plate"}
cand_count = 0
for p in sorted(glob.glob("_research/ph_api/*.json")):
    name = os.path.basename(p)
    aid = name.split("_", 1)[1].rsplit(".json", 1)[0]
    if aid in selected:
        continue
    shutil.copyfile(p, os.path.join("assets/polyhaven/provenance/candidates", name))
    cand_count += 1
print("candidate API snapshots:", cand_count)

m = json.load(open("assets/manifest.json", encoding="utf-8"))
m["provenance"]["candidate_api_snapshots"] = f"assets/polyhaven/provenance/candidates/ ({cand_count} info/files snapshots for reviewed candidates)"
json.dump(m, open("assets/manifest.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
m = json.load(open("assets/manifest.json", encoding="utf-8"))
A = {a["id"]: a for a in m["assets"]}


def esc(s):
    return str(s).replace("|", "\\|")


def link(url, text):
    return f"[{esc(text)}]({url})"


# ---------- MODEL MATRIX ----------
cand_rej = {r["id"]: r for r in m["candidate_pool"]["rejected"]}
selected_why = {
    "metal_tool_chest": "Selected — anchor prop; open-lid storage story, red paint ties to HDRI floor + crate; 13,360 tris, 7 meshes.",
    "bench_vice_01": "Selected — low-poly bench fixture (2,864 tris), clear clamping silhouette, authentic worn steel; mounts on bench edge.",
    "flathead_screwdriver": "Selected — compact grasp target, 2,300 tris, real 0.261 m scale; wood handle + corroded steel gives material contrast.",
    "adjustable_wrench": "Selected — second grasp target; 5,390 tris; classic industrial silhouette; real 0.254 m scale.",
    "plastic_crate_03": "Selected — parts bin; red accent repeats tool chest; real lattice geometry (21,740 tris) — use collision proxy.",
    "metal_toolbox": "Optional inclusion — 14,228 tris, 2.75 MB; olive-green counterpoint; can be dropped without breaking composition.",
}
order = ["metal_tool_chest", "bench_vice_01", "flathead_screwdriver", "adjustable_wrench", "plastic_crate_03", "metal_toolbox", "drill_press_01", "industrial_pastic_container", "industrial_storage_cart", "portable_welding_cart", "tool_cart"]
rows = []
for cid in order:
    if cid in A:
        a = A[cid]
        rows.append(f"| **{link(a['source_page'], a['name'])}** (`{cid}`) | {esc(a['author'])} | {'Optional' if cid == 'metal_toolbox' else 'Selected'} | {esc(selected_why[cid])} |")
    else:
        r = cand_rej[cid]
        rows.append(f"| **{link('https://polyhaven.com/a/' + cid, r['name'])}** (`{cid}`) | {esc(r['author'])} | Rejected | {esc(r['reason'])} |")
MODEL_MATRIX = "| Prop (Poly Haven page) | Author | Verdict | Rationale |\n|---|---|---|---|\n" + "\n".join(rows)

# ---------- HDRI MATRIX ----------
hd = [
    ("aerodynamics_workshop", "Selected", "Bright wind-tunnel lab: warm windows, white walls, curved steel ceiling + fluorescent fill, red epoxy floor. Working-lab identity; best palette and light direction."),
    ("machine_shop_02", "Runner-up", "Spacious, clean machine hall, green floor; good fallback but less 'precision lab' and less warm/cool separation."),
    ("empty_workshop", "Rejected", "Bare sunlit brick/wood shed — rustic, not a modern lab."),
    ("machine_shop_01", "Rejected", "Warm timber-roofed machine hall — heavy industrial, darker."),
    ("machine_shop_03", "Rejected", "Wood-roofed machine hall, brown/dim — heavy industrial."),
    ("university_workshop", "Rejected", "Carpentry / woodworking shop — wood-dominated, not precision lab."),
    ("industrial_workshop_foundry", "Rejected", "Foundry with yellow gantries and green floor — too heavy/industrial."),
    ("studio_small_08", "Rejected", "Clean white studio — no lab context; reflections are generic."),
    ("vintage_measuring_lab", "Rejected", "Period green laboratory — historic, not modern."),
    ("white_studio_01", "Rejected", "White infinity cove — no workshop identity."),
]
rows = []
for cid, verdict, note in hd:
    info = json.load(open(f"_research/ph_api/info_{cid}.json", encoding="utf-8"))
    auth = "; ".join(f"{k}" for k in info["authors"])
    v = f"**{verdict}**" if verdict in ("Selected", "Runner-up") else verdict
    rows.append(f"| {link('https://polyhaven.com/a/' + cid, info['name'])} (`{cid}`) | {esc(auth)} | {v} | {esc(note)} |")
HDRI_MATRIX = "| Candidate | Author | Verdict | Notes |\n|---|---|---|---|\n" + "\n".join(rows) + "\n\n*Only `aerodynamics_workshop` was downloaded. Candidate info snapshots: `assets/polyhaven/provenance/candidates/`; previews: `assets/gallery/candidates_hdri/`.*"

# ---------- TEXTURE MATRIX ----------
txlist = [
    ("metal_plate", "Selected", "Dark worn diamond-plate steel; oily dark highlights, chipped green paint, rust. Best 'dark metal' read; documented as worn, not brushed."),
    ("metal_plate_02", "Rejected", "Rusted / corroded dark sheet — heavier rust and pitting; reads abandoned rather than precision lab."),
    ("blue_metal_plate", "Rejected", "Scratched painted blue steel — painted, not a dark metal; blue is off-palette."),
]
rows = []
for cid, verdict, note in txlist:
    info = json.load(open(f"_research/ph_api/info_{cid}.json", encoding="utf-8"))
    auth = "; ".join(info["authors"].keys())
    rows.append(f"| {link('https://polyhaven.com/a/' + cid, info['name'])} (`{cid}`) | {esc(auth)} | **{verdict}** | {esc(note)} |")
TEXTURE_MATRIX = "| Candidate | Author | Verdict | Notes |\n|---|---|---|---|\n" + "\n".join(rows) + "\n\n*Only `metal_plate` was downloaded. Preview spheres: `assets/gallery/candidates_textures/`.*"

# ---------- HAND MATRIX ----------
hand_rows = [
    ("CRAFT Hand", "https://github.com/craft-hand/CRAFT-hand-MJCF", "**5 fingers** · 20 joints (15 active + 5 coupled)", "**MIT — verified.** MJCF LICENSE MIT © 2026 Leo Lin; API LICENSE MIT. Pinned `473ea3ef6158` / `ae6e05583af8` (2026-06-04).", "**Selected.** Anthropomorphic five-finger, 15 active DoF, soft TPU joints, MJCF + 20 STL meshes ready for MuJoCo; aligns with dexterity, open-source and safety story."),
    ("LEAP Hand", "https://github.com/leap-hand/LEAP_Hand_API", "4 fingers · 16 DoF", "**Conflict / non-commercial.** README: code MIT, CAD CC BY-NC-SA; root `LICENSE`: **CC BY-NC 4.0** (© 2023 Kenny Shaw, Deepak Pathak). Pinned `b0d00c881d01`.", "**Rejected.** Only four fingers; licence conflict + non-commercial restriction (brief said MIT — corrected)."),
    ("Pollen Robotics AmazingHand", "https://github.com/pollen-robotics/AmazingHand", "4 fingers · 8 DoF (2 phalanges/finger)", "**Open, attribution.** Repository LICENSE Apache-2.0; README: mechanical design CC BY 4.0. Pinned `3e8241074df3`.", "**Rejected.** Four fingers/8 DoF, two phalanges — expressive low-cost hand, not five-finger dexterous morphology."),
    ("HRI Hand", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9041201/", "5 fingers · 15 DoF · **6 linear motors** (underactuated)", "**MIT.** HardwareX 2020 paper + OSF `sfpb2` + GitHub `hj26-park/HRI-hand-firmware` (`4ea5d10365b5`) & `HRI-Hand-ROS` (`e041324df122`).", "**Rejected.** Underactuated four-bar coupling (6 motors for 15 DoF), URDF/ROS only (no MuJoCo model), 570 g, lower dexterity."),
    ("Shadow Dexterous Hand", "https://github.com/google-deepmind/mujoco_menagerie/tree/main/shadow_hand", "5 fingers · 24 joints (Menagerie E3M5)", "**Mixed / proprietary hardware.** Menagerie MJCF **Apache-2.0**; `sr_common` URDF **BSD-3-Clause**; ROS drivers **GPL-2.0**; commercial hardware. `sr_common` pinned `172c3d9c3715`.", "**Rejected.** Not an open hardware design; multi-licence stack; 24-joint/commercial scope. (Brief said 'license restrictions' — MJCF itself is permissive; corrected.)"),
]
rows = []
for name, url, dof, lic, fit in hand_rows:
    rows.append(f"| **{link(url, name)}** | {dof} | {lic} | {fit} |")
HAND_MATRIX = "| Candidate | Fingers · DoF | Licence verification (2026-12-25) | Fit & verdict |\n|---|---|---|---|\n" + "\n".join(rows)

# ---------- GEAR SEARCH ----------
gear_rows = [
    "| **Open-pair web searches** — `module 2 spur gear 17 teeth 31 teeth 17T 31T 20 degree involute pair CAD download`; `GrabCAD 17 tooth 31 tooth module 2 gear pair` | No exact openly licensed pair; stock catalog pages, parametric generators, unrelated parts. | Not usable as a ready pair. | [GrabCAD parametric generator](https://account.grabcad.com/library/parametric-spur-gear-generator-step-customizable-cnc-3d-printing-1) |",
    "| **KHK stock spur gears** — SS2-17 / SS2-31 | SS2-17 is a real catalog part: module 2, 17T, 20°, S45C, JIS N8. SS2-31 catalog URL returned **HTTP 410** (not confirmed). CAD via PARTcommunity; terms prohibit copies / passing data to third parties (ToS §8). | Commercial stock parts, not redistributable CAD; no hub/spoke/backlash/collision outputs. | [SS2-17](https://catalog.khkgears.us/printitem/spur-gears/spur-gears-ss/ss2-17) · [KHK CAD](https://www.khkgears.co.jp/khk_products/stock_gears_cad_download/) · [PARTcommunity ToS](https://www.cadenas.de/terms-of-use-3d-cad-models) |",
    "| **Parametric generator prior art** — FreeCAD `InvoluteGearFeature`, iplayfast/GearWorkBench, GrabCAD generator | FreeCAD built-in and GearWorkBench are LGPL-2.1 **parametric tools**; GrabCAD generator is account-gated with no clear open licence in the page. None is a fixed pair. | Reviewed for approach only — **no code copied**. | [FreeCAD InvoluteGearFeature](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/InvoluteGearFeature.py) · [GearWorkBench](https://github.com/iplayfast/GearWorkBench) |",
    "| **Project parametric generator (selected)** — `tools/generate_gears.py` → `assets/gears/` (gear-cad, task-2) | Own involute generation for 17T/31T m=2, 20°, 48.0 mm centre distance, 10 mm face, 5.2/6.2 mm bores, ~0.04 mm/flank backlash, phase control, per-tooth convex collision pieces. | Deterministic, auditable, licence-clean, exactly to spec. | `tools/generate_gears.py` · `docs/GEAR_GEOMETRY_AUDIT.md` · `docs/GEAR_COLLISION_DESIGN.md` |",
]
GEAR_SEARCH = "| Avenue | What surfaced | Assessment | Evidence |\n|---|---|---|---|\n" + "\n".join(gear_rows)

# ---------- SELECTED TABLE ----------
order_sel = ["metal_tool_chest", "bench_vice_01", "flathead_screwdriver", "adjustable_wrench", "plastic_crate_03", "metal_toolbox", "aerodynamics_workshop", "metal_plate"]
rows = []
for aid in order_sel:
    a = A[aid]
    fmt = {"model": "glTF 2.0 · bin · 3×JPG 1k", "hdri": "Radiance .hdr · 1024×512", "texture": "5×JPG 1k · diff/nor_gl/rough/metal/ao"}[a["category"]]
    rows.append(f"| **{a['name']}** (`{aid}`) | {a['category']} | {esc(a['author'])} | {a['published_date']} | {link(a['source_page'], 'Poly Haven')} | {a['file_count']} | {a['total_bytes']:,} | {fmt} |")
SELECTED_TABLE = "| Asset | Category | Author(s) | Published | Source | Files | Bytes | Format |\n|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n*All eight assets: license CC0-1.0 · download date 2026-12-25 · source site https://polyhaven.com. Exact download URLs and SHA-256 per file: Appendix A and `assets/manifest.json`.*"

# ---------- APPENDIX A ----------
rows = []
i = 0
for a in m["assets"]:
    for f in a["files"]:
        i += 1
        rows.append(f"| {i} | {a['id']} | `{esc(f['relative_path'])}` | {esc(f['role'])} | {f['bytes']:,} | `{f['sha256']}` | {'✓' if f['md5_matches_polyhaven_api'] else '✗'} | {f['download_url']} |")
APPENDIX_A = "| # | Asset | Local file (under `assets/polyhaven/`) | Role | Bytes | SHA-256 | MD5 ✓ | Source download URL |\n|---|---|---|---|---|---|---|---|\n" + "\n".join(rows)

# ---------- aggregate facts ----------
files = sorted((f["path"], f["sha256"], f["bytes"], f["md5_matches_polyhaven_api"]) for a in m["assets"] for f in a["files"])
tree = hashlib.sha256("".join(f"{p}\t{s}\n" for p, s, _, _ in files).encode()).hexdigest()
manifest_bytes = os.path.getsize("assets/manifest.json")
manifest_sha = hashlib.sha256(open("assets/manifest.json", "rb").read()).hexdigest()
index_bytes = os.path.getsize("assets/gallery/index.html")
assert len(files) == 36 and sum(x[2] for x in files) == 20588480 and all(x[3] for x in files)

tpl = open("_research/report_template.md", encoding="utf-8").read()
rep = (tpl.replace("{{MODEL_MATRIX}}", MODEL_MATRIX).replace("{{HDRI_MATRIX}}", HDRI_MATRIX)
          .replace("{{TEXTURE_MATRIX}}", TEXTURE_MATRIX).replace("{{HAND_MATRIX}}", HAND_MATRIX)
          .replace("{{GEAR_SEARCH}}", GEAR_SEARCH).replace("{{SELECTED_TABLE}}", SELECTED_TABLE)
          .replace("{{APPENDIX_A}}", APPENDIX_A)
          .replace("{{MANIFEST_SHA256}}", manifest_sha).replace("{{MANIFEST_BYTES}}", f"{manifest_bytes:,}")
          .replace("{{PAYLOAD_TREE_SHA256}}", tree).replace("{{INDEX_BYTES}}", f"{index_bytes:,}")
          .replace("{{GALLERY_COUNT}}", str(len(m["gallery"]["items"]))).replace("{{GALLERY_MB}}", f"{sum(x['bytes'] for x in m['gallery']['items'])/1e6:.2f}"))
assert "{{" not in rep
open("docs/ASSET_SELECTION_REPORT.md", "w", encoding="utf-8").write(rep)
print("wrote docs/ASSET_SELECTION_REPORT.md", len(rep), "chars; manifest", manifest_bytes, manifest_sha[:16], "tree", tree[:16], "index", index_bytes)
