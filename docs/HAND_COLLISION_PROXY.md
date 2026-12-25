# Hand Collision Proxy Design & Validation

**Deliverables:** [`assets/hand/hand_collision_proxies.json`](../assets/hand/hand_collision_proxies.json),
[`assets/hand/craft_hand_sim.xml`](../assets/hand/craft_hand_sim.xml),
`tools/build_hand_assets.py` (fit + validation), `tests/test_hand_structure.py`.
**Source geometry:** CRAFT Hand (MIT, © 2026 Leo Lin) — unmodified upstream files.
**Frame:** CRAFT base-relative rest frame (all body frames coincide at rest); metres.

---

## 1. Goals and constraints

The source CRAFT model uses the raw STL meshes for both visuals and collision
(`type="mesh"`): 21 parts, **438,494 triangles**, of which the base alone is 88,637
vertices / 177,966 triangles (8.9 MB STL). That is unacceptable for a real-time
MuJoCo workcell with gear contact, and the base mesh includes the wrist shaft, mounting
flange and knuckle bosses that should not collide with the table, gears or arm.

The proxy set must:

1. Work in the original **base-relative frames**: every body frame coincides with the
   base frame at rest (`body_pos = 0`, `body_quat = identity`), and each hinge pivots at
   `joint.pos`. A proxy's `fromto` / `pos` in the body frame is therefore directly its
   base-frame rest coordinate; it follows its body rigidly.
2. Approximate the real silhouette closely enough for credible contact with 38–66 mm
   gears, with **soft fingertip pads** as the primary contact element.
3. Be **practical**: small geom count, positive finger-to-finger clearance at rest,
   no raw meshes, base excluded (optional compact palm box).
4. Be **validated against the real mesh bounds**: capsule/pad AABB vs mesh AABB,
   vertex coverage, pad tangency, rest clearance, and pose-level contact behaviour.

Design target mount (lead): base pos `(0, -0.03, 0.17)`, quat `R_x(+90°)` =
`[0.7071068, 0.7071068, 0, 0]`; fingers point world **+Y**, palm faces down (-Z); table
z = 0; gears lie at z ≈ 0.010–0.020 m. All proxies were fitted in the base frame and
then exercised in this mounted frame.

The raw STL → base-frame mapping is `p_base = (x, -z_raw, y_raw) × 10⁻³` for mm STL
(MuJoCo `xyaxes="1 0 0 0 0 1"`, z = x × y = (0,-1,0)). This was verified against
`d.geom_xpos + d.geom_xmat @ mesh_vert` at rest for every part (max abs error < 1e-8 m).
Note `z` is **not** negated.

---

## 2. Proxy inventory and naming

| Layer | Body | MuJoCo geoms | Count |
|---|---|---|---:|
| Base | `base` | **none** in sim XML (excluded); optional `col_base_palm` box in JSON | 0 |
| Fingers | `index1..4`, `middle1..4`, `ring1..4`, `pinky1..4` | `col_<body>_cap` each; distal `col_<body>_pad` | 16 + 4 |
| Thumb | `thumbmcp`, `thumb2`, `thumb3`, `thumb4` | `col_thumbmcp_cap`, `col_thumb2_cap`, `col_thumb3_cap`, `col_thumb4_cap`, `col_thumb4_pad` | 4 + 1 |
| **Total** | 20 link bodies | **25 geoms** (`20 capsules + 5 spheres`) | 25 |

- All proxies are **attached to the same-named body** as the visual part, so they move
  identically under FK.
- `contype="1" conaffinity="1"`, `condim="4"`, group 3 (hidden by default in MuJoCo
  Renderer; `opt.geomgroup[3]=1` shows them).
- `base` has no collision geom in `craft_hand_sim.xml`. The optional palm box is
  documented under `base.optional_palm_box`:
  `col_base_palm`, type box, centre `(0.0225, -0.08095, -0.0281)`, half-size
  `(0.0400, 0.01605, 0.0581)` — covers only the palm/finger-mount block
  (x −17.5…62.5, y −97.0…−64.9, z −86.2…30.0 mm). It is **not** in the XML; add
  `<geom name="col_base_palm" type="box" pos="0.0225 -0.08095 -0.0281" size="0.04 0.01605 0.0581"/>`
  to body `base` only if palm contact is wanted. The wrist shaft/flange and knuckle
  bosses are always omitted.
- Contact exclusions are the same 20 adjacent-body pairs as the source (`base↔*1`,
  `*1↔*2`, `*2↔*3`, `*3↔*4`, base↔thumbmcp, thumb chain). No other pair is excluded:
  fingers collide with each other, the thumb with the fingers, and links with the gear.

---

## 3. Fitting method

Everything is computed from the real mesh vertex clouds (not hand-tuned coordinates):

### 3.1 Finger links `*1..*3`

- Axis = vertical `-Z` (fingers hang straight down from the palm in the base frame);
  capsule centre `(x, y)` = midpoint of the mesh bbox in x/y.
- Radius = mean of the two lateral half-extents:
  `r = ((x_max-x_min) + (y_max-y_min)) / 4`.
- Endpoints are inset by `r` along z so the capsule axial extent equals the mesh
  z-extent: `p0 = (cx, cy, z_min + r)`, `p1 = (cx, cy, z_max - r)` (note `p0` is the
  distal end because the capsule is symmetric).
- This gives a capsule whose AABB matches the mesh AABB to within ~1 mm in x/y and
  exactly in z (see §5).

Resulting radii: `*1` 9.72 mm, `*2` 9.81 mm, `*3` 8.41 mm (identical across the four
fingers because the four links are identical up to X translation).

### 3.2 Fingers distal `*4` — short capsule + tip pad sphere

The distal phalanx ends in a flat ~17 mm rubber tip. It is represented by:

- A **short proximal capsule** of radius 8.50 mm, centred at the mesh bbox centre in
  x/y, axial extent from the proximal mesh end to the distal extreme (z −153.1 to
  −176.1 mm for index/ring); and
- A **tip-pad sphere** of radius **8.0 mm**, centre at `(cx, cy, z_min + 8.0 mm)`,
  i.e. exactly one pad radius behind the distal extreme, tangent to the tip. The sphere
  sits inside the lateral silhouette (x half-width 8.5 mm, y half-width 9.3 mm).

### 3.3 Thumb links

- Each link's axis is its bone direction (proximal joint anchor → next joint anchor;
  for `thumb4`, anchor → tip extreme). For `thumbmcp/2/3` the capsule axis line passes
  through the mesh bbox centre in the plane perpendicular to the bone direction; radius
  is the mean lateral half-extent: **10.0 / 10.5 / 9.5 mm** for `thumbmcp/2/3`.
- `thumb4`: a short proximal capsule of radius 9.0 mm + a **9.2 mm tip-pad sphere**.
  The capsule is deliberately stopped 7 mm short of the pad tangent (`p1 = t_max − 7 mm
  − r`) so that the soft pad, not the capsule, is the primary gear contact and the
  chunky distal link stays clear of the 66 mm gear rim (measured graze: 0.09 mm).
- Thumb radii were deliberately kept slimmer than the full mesh envelope: `thumbmcp`
  is a wide knuckle housing with 25–28 mm yokes; a full-envelope capsule (r ≈ 13.2 mm)
  would collide with the index at rest and look like a sausage. At r = 10.0 mm the
  capsule covers 67.1 % of its vertices (the yoke bosses are hidden inside the palm /
  knuckle), while `thumb2` is covered at 90.0 %.

### 3.4 Sizing rationale

The bbox-inscribed construction is the tightest symmetric capsule that matches the
lateral envelope. It keeps the **index–middle centre spacing of only 21 mm** collision
free at rest (capsules r ≈ 9.8 mm leave 1.2–1.7 mm gaps), and avoids inflating the
fingers to the full 17×22 mm rectangular corner envelope, which a minimum-enclosing
capsule would need (r ≈ 13–17 mm — tested and rejected). The trade-off is 10–20 % of
corner vertices outside the capsule; see §6.

---

## 4. JSON schema

`assets/hand/hand_collision_proxies.json`:

```jsonc
{
  "schema": "bionic-hand-lab/hand-collision-proxies/v1",
  "frame": {
    "name": "base_rest", "units": "m",
    "body_frames": "all body frames coincide with the base frame at rest ...",
    "joint_pivots": "joints pivot about joint.pos ...",
    "mount": {"pos_m": [0,-0.03,0.17], "quat_wxyz": [0.7071068,0.7071068,0,0],
              "formula": "p_world = R_x(+90 deg) @ p_base + pos"}
  },
  "contact_design": { "gear_models": {...}, "muJoCo_hints": {...} },
  "base": { "included": false, "reason": "...", "optional_palm_box": { ... } },
  "bodies": {
    "<body>": {
      "body": "<body>", "parent": "<parent>", "material_category": "...",
      "capsules": [{
        "geom_name": "col_<body>_cap", "type": "capsule",
        "fromto": [x0,y0,z0,x1,y1,z1], "radius": 0.00981, "length": 0.03808,
        "axis": [..], "frame": "body (= base rest frame)"
      }],
      "tip_pad": null | {
        "geom_name": "col_<body>_pad", "type": "sphere",
        "center": [x,y,z], "radius": 0.008,
        "tangent_point": [x,y,z], "frame": "body (= base rest frame)",
        "role": "soft fingertip pad / primary contact element"
      },
      "validation": { "mesh_vertices": 11163, "capsule_coverage_pct": 92.47, ... }
    }
  },
  "summary": {...}, "validation_method": {...}
}
```

Direct MuJoCo mapping (body frame = base frame at rest):

```xml
<!-- capsule --> <geom name="col_index2_cap" type="capsule"
                       fromto="-0.009106 -0.082138 -0.123078 -0.009106 -0.082138 -0.084998"
                       size="0.00981" contype="1" conaffinity="1" condim="4" group="3"/>
<!-- pad -->     <geom name="col_index4_pad" type="sphere"
                       pos="-0.009001 -0.083412 -0.171059" size="0.008"
                       contype="1" conaffinity="1" condim="4" group="3"/>
```

The centroid of a capsule is `(fromto[0:3] + fromto[3:6]) / 2`; `fromto` order does not
matter physically (segment is symmetric) but is kept proximal→distal for readability
except finger link4 where it is distal→proximal in the source mesh z order; the segment
is identical.

---

## 5. Proxy table (base frame, metres)

`r` = capsule radius. `pad` = tip-pad sphere (centre, radius). Finger links 1–3 share
identical coordinates up to the X offset (index −9.0, middle +12.1, ring +32.9, pinky
+53.9 mm; pinky z is +10 mm relative to the others for links 1–2 and +16 mm for links
3–4). Full-precision values are in the JSON.

| Body | Capsule fromto | r (mm) | Tip pad |
|---|---|---|---|
| `index1` | (-0.009107, -0.082012, -0.086467) → (-0.009107, -0.082012, -0.068907) | 9.72 | — |
| `index2` | (-0.009106, -0.082138, -0.123078) → (-0.009106, -0.082138, -0.084998) | 9.81 | — |
| `index3` | (-0.008977, -0.082563, -0.146327) → (-0.008977, -0.082563, -0.139648) | 8.41 | — |
| `index4` | (-0.009001, -0.083412, -0.167559) → (-0.009001, -0.083412, -0.161588) | 8.50 | (-0.009001, -0.083412, -0.171059), 8.00 |
| `middle1` | (0.012093, -0.082012, -0.096467) → (0.012093, -0.082012, -0.078907) | 9.72 | — |
| `middle2` | (0.012094, -0.082138, -0.133078) → (0.012094, -0.082138, -0.094998) | 9.81 | — |
| `middle3` | (0.012223, -0.082563, -0.156327) → (0.012223, -0.082563, -0.149648) | 8.41 | — |
| `middle4` | (0.012199, -0.083412, -0.177559) → (0.012199, -0.083412, -0.171588) | 8.50 | (0.012199, -0.083412, -0.181059), 8.00 |
| `ring1` | (0.032893, -0.082012, -0.086467) → (0.032893, -0.082012, -0.068907) | 9.72 | — |
| `ring2` | (0.032894, -0.082138, -0.123078) → (0.032894, -0.082138, -0.084998) | 9.81 | — |
| `ring3` | (0.033023, -0.082563, -0.146327) → (0.033023, -0.082563, -0.139648) | 8.41 | — |
| `ring4` | (0.032999, -0.083412, -0.167559) → (0.032999, -0.083412, -0.161588) | 8.50 | (0.032999, -0.083412, -0.171059), 8.00 |
| `pinky1` | (0.053893, -0.082012, -0.076467) → (0.053893, -0.082012, -0.058907) | 9.72 | — |
| `pinky2` | (0.053894, -0.082138, -0.113078) → (0.053894, -0.082138, -0.074998) | 9.81 | — |
| `pinky3` | (0.054023, -0.082563, -0.136327) → (0.054023, -0.082563, -0.129648) | 8.41 | — |
| `pinky4` | (0.053999, -0.083412, -0.157559) → (0.053999, -0.083412, -0.151588) | 8.50 | (0.053999, -0.083412, -0.161059), 8.00 |
| `thumbmcp` | (0.003299, -0.088624, -0.032257) → (-0.011605, -0.094899, -0.026766) | 10.00 | — |
| `thumb2` | (-0.011779, -0.094244, -0.022157) → (-0.028990, -0.092605, -0.055760) | 10.50 | — |
| `thumb3` | (-0.040074, -0.092137, -0.068677) → (-0.042815, -0.091715, -0.072474) | 9.50 | — |
| `thumb4` | (-0.052883, -0.093137, -0.084389) → (-0.055389, -0.090760, -0.087600) | 9.00 | (-0.056772, -0.086732, -0.093525), 9.20 |

Tip-pad centres in the mounted world frame (= base → world `(x, -0.03-z, 0.17+y)`):
index (-0.0090, 0.1411, 0.0866), middle (0.0122, 0.1511, 0.0866), ring (0.0330, 0.1411,
0.0866), pinky (0.0540, 0.1311, 0.0866), thumb (-0.0568, 0.0635, 0.0833).

---

## 6. Validation vs. real mesh geometry

For each body the mesh vertex cloud `V` (STL mapped to base frame) is compared with the
proxy union (capsule ∪ pad for distal links). `overhang = proxy AABB − mesh AABB`;
`uncovered = mesh AABB − proxy AABB`; positive values are millimetres.

| Body | Capsule cov. | Union cov. | Tip-slab proj. cov. | Pad / face radius | AABB overhang | AABB uncovered |
|---|---:|---:|---:|---:|---:|---:|
| index1 / middle1 / ring1 / pinky1 | 81.1 % | 81.1 % | — | — | 0.27 mm | 0.27 mm |
| index2 / middle2 / ring2 / pinky2 | 92.5 % | 92.5 % | — | — | 1.18 mm | 1.18 mm |
| index3 / middle3 / ring3 / pinky3 | 80.9 % | 80.9 % | — | — | 0.08 mm | 0.08 mm |
| index4 / middle4 / ring4 / pinky4 | 50.9 % | **61.6 %** | 50.4 % | 77.5 % | 0.00 mm | 0.00 mm |
| thumbmcp | 67.1 % | 67.1 % | — | — | 1.57 mm | 1.70 mm |
| thumb2 | 90.0 % | 90.0 % | — | — | 0.42 mm | 0.26 mm |
| thumb3 | 87.4 % | 87.4 % | — | — | 0.00 mm | 0.00 mm |
| thumb4 | 51.5 % | **78.6 %** | 100 % | 100 % | 0.00 mm | 1.12 mm |

Notes:
- **Coverage** = fraction of the part's mesh vertices inside the proxy union. Links 1–3
  are 80.9–92.5 %; `thumbmcp` is the deliberate exception (67.1 %; wide knuckle yoke).
- **Distal links**: the flat 17 mm fingertip face cannot be covered by a small tangent
  sphere. The finger pad (8.0 mm) covers 77.5 % of the tip-face corner radius (10.3 mm)
  and 50.4 % of the distal 3 mm slab when projected; the thumb pad (9.2 mm) covers 100 %
  of its distal slab. The capsule handles the proximal part of link4, so the union
  coverage is 61.6 % (fingers) / 78.6 % (thumb4). This is intentional: contacts are
  governed by the pad sphere, and the proxy is never fatter than the rubber tip.
- **AABB agreement**: every proxy AABB overhang ≤ 1.57 mm (thumbmcp; finger links
  ≤ 1.18 mm); uncovered ≤ 1.70 mm (thumbmcp; all others ≤ 1.18 mm). All 20 bodies pass
  the thresholds overhang ≤ 2.0 mm, uncovered ≤ 3.0 mm.
- **Pad tangency**: the pad centre is exactly one pad radius behind the distal extreme
  along the outward axis for all five distal links: tangency error **0.000 mm**
  (finger pads tangent to the plane of the distal tip; thumb pad tangent at its extreme).
  The pad centre lies inside the mesh bbox and the sphere is contained in the lateral
  silhouette (finger pad radius 8.0 vs half-widths 8.5/9.3 mm; thumb 9.2 mm).
- **Rest self-clearance** among non-excluded proxy pairs (capsule+pad unions): smallest
  gap **1.18 mm** (`middle2 ↔ ring2`), then 1.27–1.56 mm for adjacent finger link
  pairs; next smallest 3.3 mm (`index1 ↔ middle2`), 4.4 mm before thumb radius
  reduction. No non-excluded pair overlaps at rest. Rest pose has 0 contacts in MuJoCo.
- **Joint anchor coverage**: every capsule's midpoint lies within the mesh AABB +12 mm;
  each proxy is attached to its original body and follows the same `joint.pos` pivot.

### 6.1 Pose-level contact validation (MuJoCo 3.8.1)

Temporary scenes: z = 0 table plane + a 10 mm thick cylinder of the gear rim radius at
the pose's gear centre (z 0.010–0.020), plus the include of `craft_hand_sim.xml`.

| Pose | Self contacts | Table | Gear contacts | Result |
|---|---:|---:|---|---|
| rest | 0 | 0 | — | clean |
| open | 0 | 0 | — | clean |
| pre_grasp_17T | 0 | 0 | none | clean; pad clearances 18.1 / 22.0 / 22.0 mm |
| grasp_17T | 0 | 0 | `col_thumb4_pad ↔ gear` −0.06 mm | tangent tripod; index/middle pads 0.05 / 0.09 mm above tangent |
| pre_grasp_31T | 0 | 0 | none | clean; clearances 20.0 / 23.7 / 23.7 mm |
| grasp_31T | 0 | 0 | `col_thumb4_pad ↔ gear` −0.00 mm; `col_thumb4_cap ↔ gear` −0.09 mm | tangent tripod + 0.09 mm capsule graze |
| pinch | 0 | 0 | — | clean; thumb–index pad gap 0.93 mm |

- All 7 presets: **zero self-contacts** among the 25 proxy geoms (`test_pose_self_contacts_zero`).
- Gear contact is confined to the intended pads (and the 0.09 mm thumb4 capsule graze on
  31T); no index/middle link or ring/pinky/table contacts.
- Only the intended pad contacts appear; index/middle on 17T sit 0.05–0.09 mm short of
  the rim (sub-0.1 mm), so they will close under gravity/servo error. The contact geometry
  is tangent within 0.1 mm by construction.

### 6.2 Validation criteria (encoded in JSON `validation_method.criteria` and tests)

| Criterion | Threshold | Result |
|---|---|---|
| AABB overhang | ≤ 2.0 mm every direction | max 1.57 mm (thumbmcp) |
| AABB uncovered | ≤ 3.0 mm every direction | max 1.70 mm (thumbmcp) |
| Capsule coverage links 1–3 | ≥ 80 % (thumbmcp ≥ 65 %) | 80.9–92.5 %; thumbmcp 67.1 %; thumb2 90.0 %, thumb3 87.4 % |
| Distal union coverage | ≥ 60 % fingers, ≥ 75 % thumb4 | 61.6 % / 78.6 % |
| Tip-slab projected coverage | ≥ 50 % fingers, ≥ 95 % thumb4 | 50.4 % / 100 % |
| Pad tangency error | ≤ 0.01 mm | 0.000 mm |
| Rest self-clearance (non-excluded) | > 0 mm | min 1.18 mm |
| Self-contacts at all presets | 0 | 0 |
| Raw mesh / base used for collision | no | 25 analytic geoms; base excluded |

### 6.3 Contact parameter recommendations

Proxy geoms in `craft_hand_sim.xml` use MuJoCo defaults (no `friction`/`solref` set on
them). For rubber-on-metal gear contact in the workcell scene we recommend:

```xml
<option timestep="0.002" .../>
<!-- scene-level defaults or per-gear/per-pad overrides -->
friction="1.0 0.02 0.001"   <!-- sliding, torsional, rolling -->
solref="0.01 0.7"           <!-- stiff contact, critically damped-ish -->
solimp="0.9 0.95 0.001"
condim="4"
```

These are starting points, not validated dynamics tuning: the gear mass/inertia and the
servo gains (DIP kp = 0.1 weak) dominate grasp stability. Because the fingers are
underactuated and back-drivable, a light gear may be pushed by the closing fingers instead
of being firmly held; if so, reduce closing speed/over-travel or increase DIP kp. The
capsules are deliberately smooth (no tooth-level geometry) — contact with the gear's rim
cylinder is stable and forgiving, which is what we want for a coarse pick/place preset.

---

## 7. Known trade-offs

1. **Capsules are round; parts are not.** 10–20 % of link corner vertices lie outside
   the capsule (max corner distance ~12–15 mm at knuckles). A full-envelope capsule
   would need r ≈ 13–17 mm and would make neighbouring fingers overlap at rest (21 mm
   spacing). We chose the tightest capsule matching the lateral bbox. Contact normals are
   approximate; the real mesh corners can visually interpenetrate a gear by a few mm
   before the capsule stops it. This is acceptable for hidden collision but should be
   understood when comparing renders to physics.
2. **Finger pads do not cover flat tip corners** (77.5 % of tip-face corner radius).
   The pad sphere is tangent at the centre of the tip face; the visual rubber corners are
   ~2.5 mm outside the sphere. Never fatter than the rubber.
3. **Thumbmcp is a slim knuckle proxy** (67.1 % coverage): its yokes extend to r ≈ 17 mm;
   most protrusions are inside the palm/knuckle silhouette. This keeps thumb/index rest
   clearance positive.
4. **Thumb4 capsule intentionally shorter than the mesh**: stopped 7 mm short of the pad
   tangent so the pad is the gear contact. Union coverage 78.6 %; the rest is the flat
   pad face handled by the sphere.
5. **Base/wrist excluded.** The raw 177,966-triangle base includes wrist mechanics far
   from the gear contact zone; excluding collision avoids spurious arm/table/wrist
   contacts when the hand is mounted. Optional palm box is provided; it is not validated
   for collision against the gear and has no collision exclusions.
6. **Thumb–finger clearance**: the smallest non-adjacent rest gap is 1.18 mm between
   adjacent finger links (middle2–ring2). The thumb-to-index rest gap is > 5 mm. During
   flexion/opposition the proxies can contact each other (e.g. thumb vs index at large
   opposition with a straight index); that is physically plausible and is why the presets
   flex the index/middle and splay the ring/pinky.
7. **Gear model is a cylinder** in the validation scene; real teeth/hub can contact
   earlier. Validation asserts tangency to the rim circle at z = 0.020; see
   `ROBOT_HAND_MECHANICAL_DESIGN.md` §3.3 for the datum-shift rule.
8. **No CCD/continuous collision, no friction cones, no soft-deformable pads.** Pads are
   rigid spheres; "soft" refers to the rubber material assignment, not a deformable model.

---

## 8. Reproduction and integration checklist

Rebuild proxies, structure, poses, XML, GLBs, previews:
```powershell
.venv\Scripts\python.exe tools/build_hand_assets.py
.venv\Scripts\python.exe -m pytest tests/test_hand_structure.py -q   # 20 passed
```
- Fit/validation implementation: `tools/build_hand_assets.py` →
  `fit_capsule()`, `build_proxies()` (coverage, AABB, tangency, rest gaps),
  `build_poses()` (gear clearance), `_write` helpers.
- Useful JSON queries: `bodies["index2"].validation.aabb_overhang_mm`;
  `summary.geom_names`; `summary.smallest_rest_gaps_mm`;
  `validation_method.criteria`.

Integration checklist for the workcell scene:
1. `<include file="assets/hand/craft_hand_sim.xml"/>` (main MJCF at workspace root,
   compiler angle = degree). The hand is already mounted at `(0,-0.03,0.17)`,
   `R_x(+90°)`. If you need a different mount, bake it into the base body pos/quat or
   wrap the include in your own base (proxies are base-frame so they follow).
2. Do **not** add raw STL collision geoms. If you need visuals in MuJoCo, use
   `craft_hand_visual.xml`/`preview_scene.xml` (or copy the `vis_*` mesh geoms + materials
   with `xyaxes="1 0 0 0 0 1"`).
3. Place the gear at the datum in `hand_poses.json` (`17T`: (0.012, 0.098), `31T`:
   (0.012, 0.092), rim top z = 0.020) or shift the mount z by `-(top_z − 0.020)`.
4. Send `data.ctrl` in **radians** (`deg2rad(ctrl_deg)`); do not clamp to 45° for the
   thumb — full opposition is needed and allowed (derived ctrlrange [-170, 0]).
5. Set contact friction/solref/solimp in the scene (see §6.3). Base is collision-free;
   add `col_base_palm` only if you want palm contact.
6. Toggle proxy visibility in MuJoCo viewer: `geomgroup[3]=1`, `geomgroup[2]=0`
   (`hand_collision_debug.png` shows the proxy skeleton).
7. Optional: `col_base_palm` must be given `contype="1" conaffinity="1" condim="4"` and a
   material if added; it is not mass-bearing only if you also keep the explicit
   `<inertial>` in body `base` (it is there — mass stays 1.5988 kg).
