# -*- coding: utf-8 -*-
"""Builds assets/gallery/index.html from assets/manifest.json and the CSS/body templates."""
import json, html

m = json.load(open("assets/manifest.json", encoding="utf-8"))
A = {a["id"]: a for a in m["assets"]}
models = [A[i] for i in ["metal_tool_chest", "bench_vice_01", "flathead_screwdriver", "adjustable_wrench", "plastic_crate_03", "metal_toolbox"]]


def esc(s):
    return html.escape(str(s), quote=True)


def mb(n):
    return f"{n/1e6:.2f} MB"


def model_card(a, i):
    mid = a["id"]
    d = a["dimensions_m"]
    st = a["stats"]
    dims = f"{d['x']:.3f} \u00d7 {d['y']:.3f} \u00d7 {d['z']:.3f} m"
    opt = '<span class="badge badge-opt">Optional</span>' if mid == "metal_toolbox" else ''
    cap = f"{esc(a['name'])} \u2014 actual glTF render (1000 \u00d7 720), software-rasterized from the downloaded 1k glTF."
    pcap = f"{esc(a['name'])} \u2014 official Poly Haven preview thumbnail (local copy, 900 \u00d7 560)."
    return f'''
      <article class="card model-card" id="asset-{mid}">
        <div class="shot-wrap">
          <button class="shot" type="button" data-zoom="renders/{mid}_gltf.png" data-caption="{cap}" aria-label="Enlarge render of {esc(a['name'])}">
            <img src="renders/{mid}_gltf.png" alt="Actual glTF render of {esc(a['name'])}" loading="lazy" width="1000" height="720">
            <span class="badge badge-render"><i></i>Actual glTF render</span>
            {opt}
            <span class="zoom-hint">Enlarge \u2922</span>
          </button>
        </div>
        <div class="card-body">
          <div class="card-kicker"><span class="idx">M{i+1:02d}</span><span class="chip">CC0-1.0</span><span class="chip chip-ghost">{a['file_count']} files \u00b7 {mb(a['total_bytes'])}</span></div>
          <h3>{esc(a['name'])}</h3>
          <p class="role">{esc(a['role'])}</p>
          <dl class="specs">
            <div><dt>World bounds</dt><dd>{dims}</dd></div>
            <div><dt>Geometry</dt><dd>{st['triangles']:,} tris \u00b7 {st['meshes']} mesh{'es' if st['meshes'] != 1 else ''}</dd></div>
            <div><dt>Package</dt><dd>glTF 2.0 \u00b7 1k JPG \u00d73</dd></div>
          </dl>
          <p class="credit"><span class="dot"></span>{esc(a['author'])} \u00b7 Poly Haven \u00b7 {a['published_date']}</p>
          <div class="card-links">
            <a href="{a['source_page']}" target="_blank" rel="noopener">Source page \u2197</a>
            <button type="button" data-zoom="previews/{mid}.png" data-caption="{pcap}">Official preview</button>
            <button type="button" data-zoom="renders/{mid}_gltf.png" data-caption="{cap}">Render 1000\u00d7720</button>
          </div>
        </div>
      </article>'''


cards = "\n".join(model_card(a, i) for i, a in enumerate(models))

# ---- candidate table ----
cand_reasons = {r["id"]: r for r in m["candidate_pool"]["rejected"]}
cand_order = ["metal_tool_chest", "bench_vice_01", "flathead_screwdriver", "adjustable_wrench", "plastic_crate_03", "metal_toolbox",
              "drill_press_01", "industrial_pastic_container", "industrial_storage_cart", "portable_welding_cart", "tool_cart"]
cand_rows = []
for cid in cand_order:
    if cid in A:
        a = A[cid]
        verdict = '<span class="v v-sel">Selected</span>' if cid != "metal_toolbox" else '<span class="v v-opt">Optional</span>'
        if cid == "metal_toolbox":
            reason = "Optional inclusion \u2014 permissive CC0, small footprint (2.75 MB), olive-green counterpoint; can be dropped to keep the scene lean."
        elif cid == "metal_tool_chest":
            reason = "Anchor piece: opens lid gives a storage story, and the red paint matches the lab accent palette."
        elif cid == "bench_vice_01":
            reason = "Small, low-poly, clear workshop fixture; mounts on the bench as a task fixture without dominating the scene."
        elif cid == "flathead_screwdriver":
            reason = "Compact, instantly readable hand tool; low triangle count; long thin shape makes a useful grasp test target."
        elif cid == "adjustable_wrench":
            reason = "Classic industrial hand tool; adds visual variety and a second tool geometry for grasping tasks."
        else:
            reason = "Parts bin: red crate ties to the tool chest accent; gives the lab a clear parts-staging element; lattice is genuine geometry."
        nm = esc(a["name"])
        au = esc(a["author"])
        link = f'<a href="{a["source_page"]}" target="_blank" rel="noopener">{nm} \u2197</a>'
    else:
        r = cand_reasons[cid]
        verdict = '<span class="v v-rej">Rejected</span>'
        reason = r["reason"]
        nm = esc(r["name"])
        au = esc(r["author"])
        link = f'<a href="https://polyhaven.com/a/{cid}" target="_blank" rel="noopener">{nm} \u2197</a>'
    cls = "is-sel" if cid in A else "is-rej"
    cand_rows.append(f'<tr class="{cls}"><td>{link}<div class="mono tiny">{cid}</div></td><td>{au}</td><td>{verdict}</td><td>{esc(reason)}</td></tr>')
cand_table = "\n".join(cand_rows)

# ---- checksum table ----
checksum_rows = []
for a in m["assets"]:
    for f in a["files"]:
        rel = f["relative_path"]
        checksum_rows.append(
            f'<tr><td><span class="mono tiny">{a["id"]}</span></td><td class="wrap"><span class="mono tiny">{esc(rel)}</span></td>'
            f'<td class="num">{f["bytes"]:,}</td><td class="wrap"><span class="mono tiny hash">{f["sha256"]}</span></td>'
            f'<td class="num">{"\u2713" if f["md5_matches_polyhaven_api"] else "\u2717"}</td></tr>'
        )
checksum_table = "\n".join(checksum_rows)

total_files = m["summary"]["file_count"]
total_bytes = m["summary"]["total_bytes"]

CSS = open("_research/gallery_css.css", encoding="utf-8").read()
body = open("_research/gallery_body.html", encoding="utf-8").read()
body = (body.replace("{{TOTAL_FILES}}", str(total_files))
            .replace("{{TOTAL_MB}}", f"{total_bytes/1e6:.2f}")
            .replace("{{MODEL_CARDS}}", cards)
            .replace("{{CANDIDATE_TABLE}}", cand_table)
            .replace("{{CHECKSUM_TABLE}}", checksum_table))

html_doc = ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>Bionic Hand Lab \u2014 Asset Curation Gallery</title>\n'
            '<meta name="description" content="Visual gallery and provenance for the Bionic Hand Lab asset curation: Poly Haven CC0 models, HDRI and PBR texture, plus CRAFT Hand and gear sourcing decisions.">\n'
            '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 32 32\'%3E%3Crect width=\'32\' height=\'32\' rx=\'7\' fill=\'%23ff7a2f\'/%3E%3Ctext x=\'16\' y=\'23\' font-family=\'Arial\' font-weight=\'800\' font-size=\'20\' text-anchor=\'middle\' fill=\'%23160d07\'%3EB%3C/text%3E%3C/svg%3E">\n'
            '<style>' + CSS + '</style>\n</head>\n<body>\n<script>document.documentElement.classList.add(\'js\');</script>\n' + body + '\n</body>\n</html>\n')
open("assets/gallery/index.html", "w", encoding="utf-8").write(html_doc)
print("wrote assets/gallery/index.html", len(html_doc), "chars")
