import json, os, hashlib, datetime, glob

ROOT="."
base="assets/polyhaven"
log=json.load(open("assets/polyhaven/provenance/download_log.json",encoding="utf-8"))
bounds=json.load(open("assets/polyhaven/provenance/model_bounds.json",encoding="utf-8"))
DATE="2026-12-25"
now=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def sha(p):
    h=hashlib.sha256(); h.update(open(p,"rb").read()); return h.hexdigest()
def info(aid):
    return json.load(open(f"assets/polyhaven/provenance/api/info_{aid}.json",encoding="utf-8"))
def author_str(d):
    return "; ".join(f"{k} ({v})" for k,v in d["authors"].items())

def role_of(rel, kind):
    low=rel.lower()
    if low.endswith(".gltf"): return "gltf"
    if low.endswith(".bin"): return "binary buffer (geometry)"
    if low.endswith(".hdr"): return "hdri (Radiance RGBE, equirectangular)"
    if "_diff_" in low: return "baseColor / diffuse (sRGB)"
    if "_nor_gl_" in low: return "normal map (OpenGL +Y, tangent space)"
    if "_arm_" in low: return "ORM packed: R=AO, G=roughness, B=metalness"
    if "_rough_" in low: return "roughness (linear)"
    if "_metal_" in low: return "metalness (linear)"
    if "_ao_" in low: return "ambient occlusion (linear)"
    return "supporting file"

LICENSE={
 "id":"CC0-1.0",
 "spdx":"CC0-1.0",
 "name":"CC0 1.0 Universal (Public Domain Dedication)",
 "url":"https://creativecommons.org/publicdomain/zero/1.0/",
 "source_terms":"https://polyhaven.com/license",
 "summary":"Poly Haven assets are all licensed CC0: use, modify, redistribute and commercial use permitted; attribution not required (appreciated).",
 "attribution":"Poly Haven — https://polyhaven.com (courtesy credit; not required by CC0)"
}

MODEL_META={
 "metal_tool_chest":{
   "role":"Hero workshop prop — red steel tool chest; workshop anchor / storage landmark",
   "runtime_notes":"glTF 2.0 + external .bin + 3 JPEG textures. Real-world metres, Y-up; bounding box 0.685 x 0.652 x 0.407 m. Rigged lid/drawers are separate nodes; static rest pose is sufficient for MuJoCo (animation not needed). ~13.4k tris, 1 PBR material (diffuse + ARM + normal). Keep .bin and textures/ beside the .gltf; do not flatten or rename URIs. For MuJoCo, load the visual mesh as a static/kinematic prop or build a simple convex hull for collision.",
   "selection":"Selected — anchor piece; opens lid gives storage story; red paint matches lab accent palette."},
 "bench_vice_01":{
   "role":"Bench fixture / clamp reference on the workbench",
   "runtime_notes":"glTF 2.0 + .bin + 3 JPEG textures. Real-world metres, Y-up; 0.200 x 0.285 x 0.396 m. 16 nodes / 4 meshes (body, jaw, bar, handle); 1 material. Rigged jaw is separate; static rest pose fine. ~2.9k tris. Convex-hull collision proxy recommended if dynamic.",
   "selection":"Selected — small, low-poly, clear workshop fixture; can be mounted on the bench as a task fixture without dominating the scene."},
 "flathead_screwdriver":{
   "role":"Hand-tool prop — grasp / manipulation candidate",
   "runtime_notes":"glTF 2.0 + .bin + 3 JPEG textures. Real-world metres, Y-up; 0.030 x 0.261 x 0.030 m, ~2.3k tris, single mesh/material. Very thin; use capsule/convex proxy if it must be grasped; 1k textures are more than enough at this size.",
   "selection":"Selected — compact, instantly readable hand tool; low triangle count; long thin shape makes it a useful grasp test target."},
 "adjustable_wrench":{
   "role":"Hand-tool prop — grasp / manipulation candidate",
   "runtime_notes":"glTF 2.0 + .bin + 3 JPEG textures. Real-world metres, Y-up; 0.068 x 0.254 x 0.031 m, ~5.4k tris, 3 meshes / 1 material. Model lies along +Y; rotate/pose for tray or bench placement. Convex proxy recommended for dynamic use.",
   "selection":"Selected — classic industrial hand tool; adds visual variety and a second tool geometry for grasping tasks."},
 "plastic_crate_03":{
   "role":"Parts bin / container — holds workpieces in the workcell",
   "runtime_notes":"glTF 2.0 + .bin + 3 JPEG textures. Real-world metres, Y-up; 0.481 x 0.266 x 0.265 m, 21.7k tris (highest of the set), single mesh/material. Lattice walls are real geometry (no alpha cutout). For collision use a simplified open-box / convex decomposition, not the 21.7k-tri visual mesh.",
   "selection":"Selected — red crate ties to tool chest accent and gives the lab a clear parts-staging element; the lattice is genuine geometry."},
 "metal_toolbox":{
   "role":"Optional secondary container — toolbox / storage beside bench",
   "runtime_notes":"glTF 2.0 + .bin + 3 JPEG textures. Real-world metres, Y-up; 0.400 x 0.305 x 0.271 m, 14.2k tris, 6 meshes (lid/handle/latches etc.) / 1 material. Optional extra; can be omitted to keep the scene lean.",
   "selection":"Optional inclusion — permissive license and small footprint (2.75 MB); olive-green gives a quieter counterpoint to the red chest."},
}

models_order=["metal_tool_chest","bench_vice_01","flathead_screwdriver","adjustable_wrench","plastic_crate_03","metal_toolbox"]
assets=[]

def files_for(asset_id, prefix, all_log):
    out=[]
    for e in all_log:
        loc=e["local"]
        if not loc.startswith(prefix): continue
        out.append({
            "path":loc.replace("\\","/"),
            "relative_path":loc.replace("\\","/").split("assets/polyhaven/",1)[1],
            "role":role_of(loc,e.get("kind","")),
            "bytes":e["bytes"],
            "sha256":e["sha256"],
            "md5":e["md5"],
            "md5_matches_polyhaven_api":bool(e.get("md5_ok")),
            "download_url":e["url"],
        })
    out.sort(key=lambda x:({"gltf":0,"binary buffer (geometry)":1}.get(x["role"],2), x["path"]))
    return out

for mid in models_order:
    d=info(mid); mf=files_for(mid,f"{base}/models/{mid}/",log)
    g=json.load(open(f"{base}/models/{mid}/{mid}_1k.gltf",encoding="utf-8"))
    tris=sum(g["accessors"][p["indices"]]["count"]//3 for m in g["meshes"] for p in m["primitives"] if "indices" in p)
    matnames=[m.get("name","?") for m in g.get("materials",[])]
    assets.append({
        "id":mid,"name":d["name"],"category":"model","category_label":"3D model · workcell prop",
        "role":MODEL_META[mid]["role"],"selection":MODEL_META[mid]["selection"],"status":"selected" if mid!="metal_toolbox" else "selected (optional)",
        "author":author_str(d),"authors":d["authors"],
        "source_page":f"https://polyhaven.com/a/{mid}",
        "api_url":f"https://api.polyhaven.com/files/{mid}",
        "license":LICENSE,"download_date":DATE,"resolution":"1k",
        "format":"glTF 2.0 (.gltf + external .bin + 3 JPEG textures; diffuse, ARM/ORM, normal)",
        "files":mf,"file_count":len(mf),"total_bytes":sum(x["bytes"] for x in mf),
        "preview":{"path":f"assets/gallery/previews/{mid}.png","origin":"Poly Haven CDN thumbnail (900x560) — local copy for curation/gallery"},
        "actual_render":{"path":f"assets/gallery/renders/{mid}_gltf.png","size":[1000,720],"renderer":"assets/gallery/tools/render_gltf.py (NumPy software rasterizer; glTF geometry + UVs + vertex normals + diffuse textures)"},
        "dimensions_m":{"x":bounds[mid]["extents_xyz_m"][0],"y":bounds[mid]["extents_xyz_m"][1],"z":bounds[mid]["extents_xyz_m"][2]},
        "stats":{"nodes":len(g.get("nodes",[])),"meshes":len(g.get("meshes",[])),"materials":len(g.get("materials",[])),"material_names":matnames,"images":len(g.get("images",[])),"triangles":tris},
        "runtime_notes":MODEL_META[mid]["runtime_notes"],
        "published_date":{"metal_tool_chest":"2023-05-01","bench_vice_01":"2022-12-21","flathead_screwdriver":"2023-02-15","adjustable_wrench":"2026-06-30","plastic_crate_03":"2026-07-03","metal_toolbox":"2026-04-16"}[mid],
        "polyhaven_categories":d.get("categories",[]),
        "polyhaven_description":d.get("description","")
    })

# HDRI
hid="aerodynamics_workshop"; d=info(hid); hf=files_for(hid,f"{base}/hdris/",log)
assets.append({
 "id":hid,"name":d["name"],"category":"hdri","category_label":"HDRI · environment lighting",
 "role":"Environment lighting / IBL for the precision-lab workcell; also a visual reference for the lab look",
 "selection":"Selected — brightest, cleanest 'modern working lab' of the 10 inspected: wind-tunnel machinery, white walls, large windows, red epoxy floor and workbenches; warm key + cool fill, medium contrast. Stronger lab identity than a generic white studio and cleaner than the heavy machine halls.",
 "status":"selected","author":author_str(d),"authors":d["authors"],
 "source_page":f"https://polyhaven.com/a/{hid}","api_url":f"https://api.polyhaven.com/files/{hid}",
 "license":LICENSE,"download_date":DATE,"resolution":"1k (1024 x 512 equirectangular)",
 "format":"Radiance RGBE .hdr (equirectangular, 32-bit float per channel)",
 "files":hf,"file_count":len(hf),"total_bytes":sum(x["bytes"] for x in hf),
 "preview":{"path":"assets/gallery/hdri_aerodynamics_workshop_equirect.png","origin":"Tone-mapped from the actual downloaded .hdr with OpenCV (exposure 0.5, ACES-style filmic curve, sRGB gamma) — proof of downloaded content, not the CDN thumbnail"},
 "candidate_contact_sheet":"assets/gallery/hdri_candidates_contact.png",
 "runtime_notes":"Equirectangular 1024x512 .hdr intended as an environment/IBL light probe for the workcell. MuJoCo's built-in renderer does not consume .hdr directly: use it as a reference for light direction/colour (warm windows camera-right/front, cool ceiling fluorescent fill, red floor bounce), or render in three.js/PBR engine with an HDR environment loader. 1k is soft for hero reflections/backplate; fetch 2k/4k from Poly Haven if needed (not downloaded to respect bandwidth budget). Medium contrast; exposure around 0.5–0.7 with filmic tonemap reads well.",
 "published_date":"2018-11-19",
 "polyhaven_categories":d.get("categories",[]),
 "polyhaven_description":d.get("description","")
})

# Texture
tid="metal_plate"; d=info(tid); tf=files_for(tid,f"{base}/textures/metal_plate/",log)
assets.append({
 "id":tid,"name":d["name"],"category":"texture","category_label":"PBR texture · dark industrial metal",
 "role":"PBR material for workbench top / lab floor / platform base and dark metal panels",
 "selection":"Selected — darkest and most 'industrial metal' of the three metal texture candidates. LIMITATION: it is worn diamond-plate steel with chipped green paint/rust, NOT a clean brushed finish; Poly Haven's metal category contains no clean brushed-metal set (searched the full 878-texture catalogue for metal/brushed/steel/aluminium/machined). Chosen as the closest 'dark metal' set; for precision machine parts use the procedural satin-titanium / graphite materials authored for the hand and gears instead.",
 "status":"selected","author":author_str(d),"authors":d["authors"],
 "source_page":f"https://polyhaven.com/a/{tid}","api_url":f"https://api.polyhaven.com/files/{tid}",
 "license":LICENSE,"download_date":DATE,"resolution":"1k (1024 x 1024 per map)",
 "format":"5 x JPEG 1k PBR maps: diffuse (sRGB), nor_gl (tangent-space OpenGL +Y), roughness, metalness, AO",
 "files":tf,"file_count":len(tf),"total_bytes":sum(x["bytes"] for x in tf),
 "preview":{"path":"assets/gallery/previews/metal_plate.png","origin":"Poly Haven CDN thumbnail (900x560) — local copy for curation/gallery"},
 "map_sheet":"assets/gallery/texture_metal_plate_maps.png",
 "candidate_contact_sheet":"assets/gallery/texture_candidates_contact.png",
 "runtime_notes":"Tileable 1k steel diamond-plate. Import diffuse as sRGB base color; nor_gl is OpenGL (+Y) tangent-space — flip G for DirectX conventions. roughness/metal/AO are linear data (do not sRGB-decode). There is no ARM packed map downloaded; combine AO×diffuse, roughness→roughness, metal→metalness. Tile ~4–8x across the bench/floor. 1k is adequate for background sets; step up to 2k for close-up hero surfaces. Because of paint chips/rust, reserve it for background lab surfaces rather than machined precision parts.",
 "published_date":"2018-06-20",
 "polyhaven_categories":d.get("categories",[]),
 "polyhaven_description":d.get("description","")
})

# gallery listing
def gitem(path, caption, kind):
    return {"path":path.replace("\\","/"),"caption":caption,"kind":kind,"bytes":os.path.getsize(path),"sha256":sha(path)}
gallery=[
 gitem("assets/gallery/candidates_polyhaven_contact.png","Candidate pool — 12 Poly Haven props reviewed before final selection (pre-existing contact sheet)","candidate_contact_sheet"),
 gitem("assets/gallery/models_gltf_renders_contact.png","Selected models — 6 actual glTF renders, with dimensions and triangle counts","actual_render_contact_sheet"),
 gitem("assets/gallery/hdri_candidates_contact.png","HDRI candidates — 10 evaluated, aerodynamics_workshop selected","candidate_comparison_sheet"),
 gitem("assets/gallery/texture_candidates_contact.png","Texture candidates — 3 dark/industrial metal previews, metal_plate selected","candidate_comparison_sheet"),
 gitem("assets/gallery/texture_metal_plate_maps.png","metal_plate PBR maps — decoded from the 5 downloaded JPG files","actual_texture_maps_sheet"),
 gitem("assets/gallery/hdri_aerodynamics_workshop_equirect.png","aerodynamics_workshop — tone-mapped directly from the downloaded 1k .hdr","actual_hdri_tonemap"),
]
for mid in models_order:
    gallery.append(gitem(f"assets/gallery/renders/{mid}_gltf.png",f"Actual glTF render — {info(mid)['name']}","actual_render"))
    gallery.append(gitem(f"assets/gallery/previews/{mid}.png",f"Poly Haven preview — {info(mid)['name']}","reference_preview"))
gallery.append(gitem("assets/gallery/previews/aerodynamics_workshop.png","Poly Haven preview — Aerodynamics Workshop HDRI","reference_preview"))
gallery.append(gitem("assets/gallery/previews/metal_plate.png","Poly Haven preview — Metal Plate texture","reference_preview"))
for p in sorted(glob.glob("assets/gallery/candidates_hdri/*.png"))+sorted(glob.glob("assets/gallery/candidates_textures/*.png"))+sorted(glob.glob("assets/gallery/candidates_polyhaven/*.png")):
    gallery.append(gitem(p,f"Candidate preview — {os.path.basename(p).replace('.png','')}","candidate_preview"))

total_files=sum(a["file_count"] for a in assets); total_bytes=sum(a["total_bytes"] for a in assets)
manifest={
 "schema":"bionic-hand-lab/assets-manifest/v1",
 "project":"Bionic Hand Lab — open-source precision workcell with CRAFT Hand and parametric involute gear drive",
 "generated_at":now,
 "download_date":DATE,
 "locale":"Asia/Shanghai",
 "prepared_by":"asset-scout (task-1)",
 "asset_root":"assets/polyhaven",
 "license_summary":"All 8 downloaded Poly Haven assets are CC0-1.0 (public domain dedication). CRAFT Hand MIT license is preserved separately under assets/hand/CRAFT-hand-MJCF/. Third-party preview images retain Poly Haven website terms; see assets/LICENSES.md.",
 "source_site":"https://polyhaven.com",
 "source_license_page":"https://polyhaven.com/license",
 "download_method":"Poly Haven public API (api.polyhaven.com/files/{id}) + dl.polyhaven.org file URLs; 1k variants only. Every file's MD5 was checked against the API manifest and SHA256 was computed locally; all 36/36 matched.",
 "summary":{"asset_count":len(assets),"file_count":total_files,"total_bytes":total_bytes,"total_megabytes":round(total_bytes/1e6,2),"models":6,"hdris":1,"textures":1,"md5_matches_api":sum(1 for a in assets for f in a["files"] if f["md5_matches_polyhaven_api"]),"sha256_recorded":sum(1 for a in assets for f in a["files"])},
 "categories":{
   "model":{"label":"Workcell 3D models (glTF 2.0, 1k)","description":"Selected workshop props — hero tool chest, bench vice, two hand tools, parts crate and optional toolbox. Real-world metres, Y-up; .gltf references external .bin and textures/ by relative URI.","ids":[a["id"] for a in assets if a["category"]=="model"]},
   "hdri":{"label":"Environment HDRI (Radiance .hdr, 1k)","description":"Bright modern industrial wind-tunnel lab used as lighting/look reference.","ids":[a["id"] for a in assets if a["category"]=="hdri"]},
   "texture":{"label":"Dark metal PBR material set (1k JPG)","description":"Worn diamond-plate steel: diffuse, nor_gl, roughness, metalness, AO.","ids":[a["id"] for a in assets if a["category"]=="texture"]}
 },
 "assets":assets,
 "gallery":{"index":"assets/gallery/index.html","items":gallery,"preview_rights_note":"Poly Haven CDN thumbnails/previews are used locally for asset identification and curation documentation only; the CC0 dedication covers the assets (models/HDRIs/textures), not Poly Haven site marks/example renders. See assets/LICENSES.md."},
 "runtime_notes":{
   "gltf_layout":"Keep each model directory intact: <id>_1k.gltf, <id>.bin, textures/*.jpg with relative URIs as shipped. All six models were validated: every buffer/image URI resolves locally and each has 1 material + 3 images (diffuse, ARM, normal).",
   "units":"Meters, Y-up (glTF 2.0 convention); dimensions in each model entry come from world-space bounds of the loaded glTF (trimesh).",
   "mujoco":"MuJoCo cannot read .gltf directly. Convert visuals to OBJ/STL/GLB/MJCF meshes, or use the raw glTF only for web/three.js. For the web front-end use GLTFLoader with the directory served intact. Collision: use simplified convex hulls/capsules; never the 21.7k-tri crate lattice or the tool chest visual mesh.",
   "threejs":"Serve assets/polyhaven/models/<id>/ as static files; load <id>_1k.gltf. Textures are JPG 1k sRGB diffuse + ARM + normal. Use RGBELoader + PMREMGenerator for the 1k .hdr environment; set renderer tone mapping ACESFilmic and exposure ~0.6–0.9.",
   "hdri_lighting":"aerodynamics_workshop: warm daylight from camera-right/front windows, cool fluorescent fill from curved ceiling, red epoxy floor bounce. Strong, clean reflections on metal; medium contrast.",
   "texture_usage":"metal_plate maps: diffuse sRGB, nor_gl OpenGL +Y, roughness/metalness/AO linear. No packed ARM downloaded for this texture; combine channels in the shader/material."
 },
 "sourcing_decisions":{
   "hand":{
     "selected":"CRAFT Hand (craft-hand/CRAFT-hand-MJCF + craft-hand/CRAFT-Hand_API) — five-finger anthropomorphic tendon-driven hand; 20 finger joints in the MJCF, 15 position actuators + 5 coupled distal joints; MIT-licensed repos (MIT © 2026 Leo Lin).",
     "local":"assets/hand/CRAFT-hand-MJCF/ (owned by hand task; MIT LICENSE preserved)",
     "checked_on":DATE,
     "commit_pins":{"CRAFT-hand-MJCF":"473ea3ef6158ef94359f8f4b15a258fe43516328","CRAFT-Hand_API":"ae6e05583af8"},
     "rejected":[
       {"name":"LEAP Hand (CMU)","fingers":4,"dof":"16","license_check":"README says code MIT / CAD CC BY-NC-SA; root LICENSE is CC BY-NC 4.0 — unresolved; non-commercial terms.","reason":"4 fingers; licence conflict/non-commercial restriction."},
       {"name":"Pollen AmazingHand","fingers":4,"dof":"8","license_check":"Software Apache-2.0; mechanical design CC BY 4.0.","reason":"4 fingers, 2 phalanges per finger, 8 DoF — not a five-finger dexterous hand; less manipulation capability for the lab."},
       {"name":"HRI Hand","fingers":5,"dof":"15 DoF / 6 linear actuators","license_check":"MIT (HardwareX 2020; OSF DOI 10.17605/OSF.IO/SFPB2; GitHub MIT).","reason":"Underactuated four-bar finger coupling, 6 motors for 15 DoF; URDF/ROS only (no MuJoCo model); 570 g; lower dexterity."},
       {"name":"Shadow Dexterous Hand","fingers":5,"dof":"24 joints (Menagerie E3M5)","license_check":"Commercial hardware/design; MuJoCo Menagerie shadow_hand MJCF Apache-2.0; sr_common URDF BSD-3-Clause; ROS drivers GPL-2.0 — mixed licences.","reason":"Not an open hardware design; proprietary commercial product; multi-licence stack; 20+ actuators out of scope. Simulation MJCF itself is permissively licensed — 'license restrictions' applies to hardware/parts of the stack, not a blanket ban."}
     ],
     "evidence_files":["_research/research_raw/craft_api_LICENSE","_research/research_raw/leap_LICENSE","_research/research_raw/leap_readme.md","_research/research_raw/amazing_README.md","_research/research_raw/sr_common_LICENSE","_research/research_raw/menagerie_shadow_hand_LICENSE","_research/research_raw/menagerie_README.md"],
     "sources":["https://github.com/craft-hand/CRAFT-hand-MJCF","https://github.com/craft-hand/CRAFT-Hand_API","https://github.com/leap-hand/LEAP_Hand_API","https://github.com/pollen-robotics/AmazingHand","https://doi.org/10.17605/OSF.IO/SFPB2","https://pmc.ncbi.nlm.nih.gov/articles/PMC9041201/","https://github.com/google-deepmind/mujoco_menagerie/tree/main/shadow_hand","https://github.com/shadow-robot/sr_common","https://ics.uci.edu/2026/09/21/uc-irvine-researchers-develop-open-source-3d-printed-robotic-hand-with-human-like-dexterity/"]
   },
   "gears":{
     "outcome":"No ready-made, openly licensed 17T/31T module-2 precision involute pair matching the lab spec was found → parametric CAD generation selected (tools/generate_gears.py, owned by gear-cad task).",
     "checked_on":DATE,
     "searched_for":"17T + 31T, module 2.0 mm, 20° pressure angle, 10 mm face width, 5.2/6.2 mm bores, hub/bevel/lightening holes, ~0.04 mm backlash per flank, convex collision decomposition, redistributable licence.",
     "findings":[
       "KHK SS2-17 is a real stock spur gear (module 2, 17T, 20°, S45C, JIS N8) — commercial catalog part, not an open-licensed CAD pair; exact 31T page could not be confirmed (catalog URL returned HTTP 410).",
       "KHK CAD models are distributed via PARTcommunity, whose Terms of Use §8 prohibit copies / passing on to third parties — incompatible with an open repo redistribution.",
       "FreeCAD's built-in InvoluteGearFeature (LGPL-2.1) and iplayfast/GearWorkBench (LGPL-2.1) are parametric generators, not a ready pair; GrabCAD's parametric generator is account-gated and not an openly licensed fixed asset.",
       "No CC0/MIT/BSD exact 17T/31T m=2 pair with the required bore/hub/backlash/collision outputs surfaced in web searches; results were stock parts, parametric generators or unrelated items."
     ],
     "evidence_links":["https://catalog.khkgears.us/printitem/spur-gears/spur-gears-ss/ss2-17","https://www.khkgears.co.jp/khk_products/stock_gears_cad_download/","https://www.cadenas.de/terms-of-use-3d-cad-models","https://github.com/iplayfast/GearWorkBench","https://account.grabcad.com/library/parametric-spur-gear-generator-step-customizable-cnc-3d-printing-1","https://raw.githubusercontent.com/FreeCAD/FreeCAD/9a941fb843fbd700812fb8c03875b6d0aaf3e232/src/Mod/PartDesign/InvoluteGearFeature.py"],
     "limitation":"Web search evidence, not an exhaustive CAD-library audit."
   }
 },
 "licenses_file":"assets/LICENSES.md",
 "selection_report":"docs/ASSET_SELECTION_REPORT.md"
}
json.dump(manifest,open("assets/manifest.json","w",encoding="utf-8"),indent=2,ensure_ascii=False)
print("wrote manifest: assets",len(assets),"files",total_files,"bytes",total_bytes, round(total_bytes/1e6,2),"MB")
print("gallery items",len(gallery))
