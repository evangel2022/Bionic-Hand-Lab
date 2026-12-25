# Gear Collision Design — Convex Decomposition for MuJoCo

**Task:** task-2 · **Owner:** gear-cad · **Status:** final; 96 convex STLs + per-piece spec + 2D study + MuJoCo smoke test delivered
**Date:** 2026-12-25 · **Generator:** `tools/generate_gears.py` v1.0.0
**Companion document:** [GEAR_GEOMETRY_AUDIT.md](GEAR_GEOMETRY_AUDIT.md) · **Machine-readable data:** `assets/gears/gear_spec.json → collision`, `assets/gears/collision_study.json`

---

## 0. Recommendation in one paragraph

MuJoCo collides convex shapes only, so the gears are delivered as **analytical convex prisms**: **one root-trimmed convex tooth prism per tooth** (17 / 31) plus **24 convex annular-sector prisms** per gear for the central body with an open bore (hub + web + rim envelope). Total **96 individual STLs** (17+24 = 41 for `gear_z17`; 31+24 = 55 for `gear_z31`), each watertight, strictly convex, and tiled/positioned exactly in the gear frame. Per-piece gear-frame position, convex-hull vertex set (local + gear frame), collision group, STL path and SHA-256 are in `gear_spec.json → collision.gear_z{17,31}.pieces[]`. The 2D study shows the decomposition preserves the half-backlash gap (**min SAT gap +0.0756 mm, 0 penetrations in 360 steps**), whereas a naive full-root convex tooth hull penetrates by **−0.3319 mm at every step** and a single convex hull per gear overlaps by **4.00 mm**. A minimal MuJoCo 3.8.1 hinge-pair smoke test with all 96 mesh geoms meshes at the correct ratio (**−0.5485 / −0.5494 vs target −0.548387**) and reproduces the expected backlash lag (**0.150–0.151° vs 0.1479°**). Keep this decomposition; the only fidelity gap is the relieved root-corner wedge (§5), which is benign at nominal centre distance and can be closed with optional root-split prisms for high-load cases.

---

## 1. Why MuJoCo needs a decomposition

Relevant MuJoCo rules (verified with the installed **MuJoCo 3.8.1**):

1. A `type="mesh"` geom collides as the **convex hull** of its mesh. Concavities (tooth gaps, bores, root fillets, lightening windows) are not represented.
2. Two geoms in the **same body** do not generate contacts with each other. This is what lets us put 41 / 55 overlapping convex pieces into one rigid gear body without self-collision; it also means you must not weld the two gears into one body.
3. **Parent–child** bodies do not collide either. Put `gear_z17` and `gear_z31` as **sibling bodies** under `<worldbody>`.
4. Contacts are generated between geoms of different bodies when `(contype1 & conaffinity2) != 0` or vice versa. Defaults (1/1) work for gear-vs-gear; use explicit masks if hand contacts should be excluded.
5. MuJoCo 3.8.1 also exposes `mjGEOM_SDF` through the SDF plugin (`sdf_plugin.dll` in the installed package; see §8.4) — SDF collision is therefore *available* in this stack, but it is a plugin path with asset generation and per-pair cost, and it is not needed here.

### 1.1 Single convex hull per gear — unusable

Convex hull of the whole gear = tip-circle envelope (all gaps filled). At a = 48 mm:

```
R1 + R2 − a = 19.000 + 33.000 − 48.000 = 4.000 mm overlap
```

Measured: analytical overlap 4.000 mm; SAT signed gap −3.90…−3.77 mm (mean −3.83 mm) at all sampled rotations; all tooth gaps are filled, so the pair cannot mesh or rotate. **Never use the visual STL as a MuJoCo collision mesh.**

### 1.2 One convex hull per tooth with the full root corner — also fails

A gear tooth is convex along the active involute (the flank bulges outward), but the **root fillet is concave**: the tooth widens rapidly toward the root corner (Z17 root corner at ±10.02° vs the base-circle flank at ±6.01°). The convex hull of the complete tooth therefore bridges the concave fillet with a chord that lies **in the tooth space**:

- at r = 15.02 mm (Z17): true gap half-angle 3.81°, naive full-root hull gap half-angle **1.72°** → the gap is narrowed by 2.09° per flank (0.55 mm); the mating Z31 tip corner reaches 2.66° from the gap centre at that radius → **false interference**.
- symmetric effect on the other gear: at r = 29.017 mm (Z31) the true gap half-angle is 1.90° but the full-root hull gives only **0.87°**; the Z17 tip corner sits at 1.24° from the gap centre → false interference by 0.37° (0.19 mm) per flank.
- The 360-step 2D SAT sweep gives **−0.3319 mm minimum (worst), −0.2382 mm maximum, 360/360 steps penetrating** for the full-root hulls (`full_root_convex_hulls` in `collision_study.json`).
- A MuJoCo trial with full-root hulls (β = ψ_root) showed the effect: ratio error ~0.2 %, lag 0.121° instead of 0.148°, rattle and solver linesearch warnings under load. The same mechanism is what makes "just use CoACD/V-HACD" risky here (§8).

The fix is to trim the convex root stem so the hull is **inscribed** in the true tooth above the region reached by the mating tip: root stem half-angle **β = 6.0° (Z17)** and **β = 4.0° (Z31)** instead of the actual root corners 10.0196° / 5.4946° (see §4, §5).

---

## 2. Analytical decomposition at a glance

| | gear_z17 | gear_z31 |
|---|---|---|
| Tooth prisms (`gear_z{N}_tooth_00…`) | 17 | 31 |
| Ring sectors (`gear_z{N}_ring_00…23`) | 24 | 24 |
| Total convex STL pieces | **41** | **55** |
| Tooth prism z range | −5.0 … +5.0 mm | −5.0 … +5.0 mm |
| Ring sector z range | −7.0 … +7.0 mm | −7.0 … +7.0 mm |
| Tooth footprint outer / inner radius | ra = 19.0 / rf = 14.5 mm | ra = 33.0 / rf = 28.5 mm |
| Tooth root trim β | 6.0° | 4.0° |
| Tooth hull vertices | 30 (×2 z = 60) | 30 (×2 z = 60) |
| Ring sector vertices | 14 (7-gon ×2 z) | 14 |
| Ring inner face (bore) | inradius 2.6 mm; across flats 5.2 mm; corners 2.6224 mm | inradius 3.1 mm; across flats 6.2 mm; corners 3.1268 mm |
| Ring outer radius | 14.5 mm (= root radius) | 28.5 mm (= root radius) |
| Collision groups | `gear_z17_teeth`, `gear_z17_body` | `gear_z31_teeth`, `gear_z31_body` |
| All watertight / all convex | True / True | True / True |

Every piece is also listed with `position_in_gear_frame_m`, `convex_hull_vertices_local_m`, `convex_hull_vertices_gear_m`, `stl_path`, `stl_sha256`, `stl_size_bytes`, `z_extent_gear_m`, `footprint_area_mm2`, `volume_mm3`, `is_watertight`, `is_convex_prism`.

### 2.1 Piece-local frame vs gear frame

- Each STL is exported with its vertices **centred** at the footprint vertex centroid: origin = (mean x, mean y) of the convex footprint, z = 0 at mid-thickness. Axes are parallel to the gear frame.
- `position_in_gear_frame_m` = that centroid in the gear-local frame, in **metres** (z = 0). Therefore:

```
p_gear_frame = p_stl + position_in_gear_frame_m
p_gear_frame = convex_hull_vertices_gear_m        (same data, provided for convenience)
```

- These are exactly the quantities needed for MuJoCo: `geom pos="position_in_gear_frame_m"` and a mesh file whose vertices are the piece-local hull. The generated `mujoco_smoke/gear_pair*.xml` does this for all 96 pieces.
- In world/scene coordinates: `p_world = Rz(q + yaw) · p_gear_frame + [x0, y0, 0]`.

Example record (first tooth of `gear_z17`):

```json
{
  "id": "gear_z17_tooth_00",
  "kind": "tooth", "index": 0,
  "collision_group": "gear_z17_teeth",
  "stl_path": "assets/gears/collision/gear_z17_tooth_00.stl",
  "position_in_gear_frame_m": [0.017645591, -5.181e-20, 0.0],
  "z_extent_gear_m": [-0.005, 0.005],
  "convex_hull_vertices_local_m": [[...], ...],
  "convex_hull_vertices_gear_m": [[...], ...],
  "vertex_count": 60,
  "is_watertight": true, "is_convex_prism": true,
  "stl_sha256": "...", "stl_size_bytes": 5884
}
```

(Values above are illustrative for field names; the authoritative numbers are in `gear_spec.json`.)

---

## 3. Ring sectors (central body, open bore)

The body of each gear (hub + web + rim below the root circle) is a single **annular sector prism family**: `RING_SECTORS = 24` equal pieces, each spanning 15°.

### 3.1 Construction (convex by design)

For sector i, θ0 = 2πi/24, θ1 = 2π(i+1)/24, β = 7.5°:

- **Inner face:** the straight chord joining the two points `(rb / cos β) · (cos θ0, sin θ0)` and `(rb / cos β) · (cos θ1, sin θ1)`. This chord is **tangent to the nominal bore circle** at θ = (θ0+θ1)/2, so the chord inradius is exactly rb. The 24 chords form a regular 24-gon **circumscribed** about the bore circle → the union has an open bore with across-flats = 2rb = **5.200 / 6.200 mm** exactly; its corners are at r = rb/cos 7.5° = 2.6224 / 3.1268 mm. The nominal shaft (5.0 / 6.0 mm) passes with 0.10 mm radial clearance; the 24-gon corners only add 0.022 / 0.027 mm of relief.
- **Outer face:** the root circle sampled with 5 points per sector (θ0, θ0+Δ/4, …, θ1) at r = rf. All outer vertices lie on the root circle, chords lie inside it, so the union never exceeds root radius.
- **Side faces:** radial planes θ = θ0, θ1. Adjacent sectors share the inner corner point, the outer arc endpoint and the radial edge → **exact tiling** (measured max mismatch 0.0 mm, < 1e-12).
- **Extrusion:** z ∈ [−7.0, +7.0] mm = the hub envelope; tooth prisms cover z ∈ [−5, +5].

Each 7-gon (inner0, outer×5, inner1) is convex CCW: the inner chord is the leftmost edge with the two inner corners at ±β; all outer points lie on the convex arc to the right; the radial side edges from inner corner to outer endpoint lie inside the convex hull. Checked for all 48 ring pieces (`_polygon_is_convex_ccw`, SCIPY `ConvexHull` volume == mesh volume, and SAT).

### 3.2 Why 24 sectors?

- 24 × 15° gives a good compromise: the circumscribed bore's corner overshoot is only 0.86 % of the radius (0.022 / 0.027 mm); the outer 120-gon deviates from the root circle by < 0.03 mm (max sagitta 0.026 mm on R28.5); the ring polygon area is **99.91 % / 99.92 %** of the nominal annulus.
- Each piece is a simple 7-gon prism (14 vertices, 24 triangles), cheap for MuJoCo's GJK/EPA.
- More sectors (e.g., 48) halve the chord error but double geom count; 16 would make the bore corner overshoot 0.075 mm and reveal facets on the bore. 24 was requested and is the right fit.
- Because the radial clearance between a ring outer radius and the mating gear tip is ≥ 0.5 mm at a = 48 mm (48 − 33 = 15 > 14.5; 48 − 19 = 29 > 28.5), **ring–tooth contacts do not occur at nominal centre distance**; the ring is the backup body / bore / hub envelope and is essential for the shaft bore, hub, and preventing teeth passing through the body under large loads.
- **Coverage:** the ring is a conservative envelope: the visual web is 3.6 mm thick (z ±1.8) and the visual rim is z ±5, while the collision ring spans z ±7 (hub envelope) from bore to root. It is solid where the visual part has lightening windows; that is intentional (open bore only) and harmless here because nothing is near the gear body except the mating teeth (which stay ≥ 0.5 mm away from the ring OD).

### 3.3 Measured ring validation (`collision_study.json → ring_sector_validation`)

| | gear_z17 | gear_z31 |
|---|---|---|
| sectors / angle | 24 / 15° | 24 / 15° |
| convex CCW all | True | True |
| max tiling mismatch | 0.0 mm | 0.0 mm |
| inner inradius = bore radius | 2.600 mm | 3.100 mm |
| across flats | 5.200 mm | 6.200 mm |
| inner corner radius | 2.6224 mm | 3.1268 mm |
| outer max radius = root radius | 14.500 mm | 28.500 mm |
| ring polygon area | 638.689 mm² | 2519.573 mm² |
| nominal annulus area | 639.283 mm² | 2521.568 mm² |
| area ratio | 0.999071 | 0.999209 |
| z range | −7 … +7 mm | −7 … +7 mm |
| volume | 8,941.65 mm³ | 35,274.02 mm³ |

---

## 4. Tooth prisms (root-trimmed convex hulls)

### 4.1 Footprint

For tooth k, take the exact profile points and form the convex hull:

1. **Active involute flank** from the fillet junction r_j to the tip: 12 points from `radius_of_involute_angle(ψ)` for ψ from ψ_a to ψ_j. For Z17 r_j = 15.97481 mm; for Z31 r_j = 29.51604 mm (the involute starts above the base circle; see audit §3.3).
2. **Tip arc** at ra: 6 points over ±ψ_a.
3. **Root stem:** 5 points on the root circle r = rf spanning ±β (β = 6.0° Z17, 4.0° Z31).
4. `scipy.spatial.ConvexHull` of these points; collinear vertices removed; CCW enforced → **30 vertices** per footprint (Z17 and Z31). Extruded z ∈ [−5, +5] → 60 vertices, 116 triangles per tooth prism.
5. Rotated by 2πk/Z; STL recentred on the footprint vertex centroid; position recorded.

The hull **contains the full exact involute** from r_j to ra and the tip arc (the involute is convex outward, so the hull boundary *is* the involute chords). The only approximation on the active flank is the 12-point polygon chord (sagitta ≈ 1–4 µm), which makes the hull infinitesimally **thinner** than the true tooth, i.e. it slightly *adds* clearance.

### 4.2 Why β = 6.0° / 4.0° — inscribed, not bridging

The convex hull cannot follow the concave root fillet. Extending the root stem to the true root corner (β = ψ_root) produces the false interference of §1.2. Reducing β moves the hull edge inward; at **β = 6.0° (Z17)** and **β = 4.0° (Z31)** the hull is **inscribed**: at every radius reached by the mating tip, the hull gap half-angle is ≥ the true gap half-angle (the hull is never wider than the true tooth). Measured gap comparison (`collision_study.json → tooth_gap_preservation.rows`, positive = gap loss; all values ≤ 0):

| gear_z17 r (mm) | true gap half-angle | hull gap half-angle | gap loss/flank |
|---|---|---|---|
| 15.000 | 3.754° | 4.583° | −0.830° (−0.217 mm) |
| 15.024 | 3.806° | 4.583° | −0.777° (−0.204 mm) |
| 15.300 | 4.244° | 4.581° | −0.337° (−0.090 mm) |
| 15.600 | 4.486° | 4.578° | −0.092° (−0.025 mm) |
| 16.000 | 4.578° | 4.592° | −0.013° (−0.004 mm) |
| 16.500 | 4.892° | 4.911° | −0.019° (−0.005 mm) |
| 17.000 | 5.429° | 5.435° | −0.006° (−0.002 mm) |
| 18.000 | 6.885° | 6.887° | −0.002° (−0.001 mm) |

| gear_z31 r (mm) | true gap half-angle | hull gap half-angle | gap loss/flank |
|---|---|---|---|
| 29.000 | 1.882° | 2.006° | −0.124° (−0.063 mm) |
| 29.017 | 1.900° | 2.013° | −0.113° (−0.057 mm) |
| 29.300 | 2.114° | 2.123° | −0.009° (−0.005 mm) |
| 29.600 | 2.233° | 2.240° | −0.007° (−0.003 mm) |
| 30.000 | 2.398° | 2.402° | −0.004° (−0.002 mm) |
| 31.000 | 2.977° | 2.980° | −0.003° (−0.002 mm) |
| 32.000 | 3.724° | 3.724° | −0.000° (0.000 mm) |

On the active involute the hull matches the true profile to within chord sagitta (< 0.005 mm). At the root it gives **more** clearance than the true profile. Consequently the 2D minimum signed gap over the cycle is **+0.0756 mm** (the normal half-backlash), with **0 / 360 penetrating steps**; the true profiles give +0.0738 mm (half-backlash 0.0752 mm plus ~2 µm discretisation). The trimmed hulls do not create false contact; they are a slightly conservative (thinner) tooth.

### 4.3 Deepest tip/root clearance (hull vs true)

| Case | True clearance/flank | Hull clearance/flank | Radial clearance |
|---|---|---|---|
| Z31 tip corner in Z17 root (r = 15.0236 mm, 2.6617° from gap centre) | 0.2998 mm | **0.5038 mm** | 0.500 mm |
| Z17 tip corner in Z31 root (r = 29.0172 mm, 1.2426° from gap centre) | 0.3329 mm | **0.3901 mm** | 0.500 mm |

### 4.4 Root-corner relief — the one fidelity gap

Because the root stem is trimmed to β, the concave root-corner wedge of the **true** tooth is not represented by any collision piece. Measured uncovered region (from the trim angle to the true root corner, along the root circle and up the fillet):

| | Z17 | Z31 |
|---|---|---|
| root trim β | 6.0° | 4.0° |
| true root corner ψ_root | 10.0196° | 5.4946° |
| uncovered angular range (tooth half-angle) | 6.0° → 10.02° | 4.0° → 5.49° |
| radial height of the uncovered wedge at the trim angle (r(β) − rf) | **1.5375 mm** | **0.4346 mm** |

What this means in practice:

- At nominal centre distance the mating tip never enters that wedge: its minimum radius from the root centre is 15.0 mm (Z31 tip in Z17) / 29.0 mm (Z17 tip in Z31), and its corners stay ≥ 0.3 mm from the true fillet. With the hull there is **more** clearance, not less. No false contact, no missed contact on the active involute.
- If a load case pushes the teeth together beyond the nominal clearance — roughly > 0.5 mm of radial interpenetration at the root, or sustained contact deep in the dedendum — the mating tip could enter the uncovered wedge without a collision response until it reaches the ring sector at r = rf (0.5 mm below the tip's nominal deepest reach). That is the only situation where this proxy is under-conservative.
- For nominal gear-train simulation (the intended use) this is the right trade-off: it buys clean involute contact and exact ratio (verified in MuJoCo, §7). If the lead needs a high-torque / impact / jam test, ask gear-cad for the **root-split variant** (below) — it is a generator option, not a redesign.

### 4.5 Optional root-split improvement (not generated; available on request)

If overload fidelity is needed, replace the single root stem per tooth with 2–3 extra convex prisms that follow the fillet while remaining inscribed:

- **Angular-slice decomposition of the root wedge:** subdivide the region between β and ψ_root, r ∈ [rf, r(ψ_root-side)] into 3 thin angular slices per flank; each slice's convex hull (bounded by the root arc, a radial cut, the fillet and a chord) deviates from the fillet by < 15 µm and can be made strictly inscribed by shrinking the outer chord by the computed sagitta. Roughly 2 extra prisms per flank × 2 flanks × Z teeth = 68 (Z17) / 124 (Z31) extra prisms — or a leaner 1 extra prism per flank → 34 / 62.
- **Radial-band root strips:** 3 radial bands of the tooth root (r = rf → r_j), each convex-hulled from the actual fillet; similar count, simpler construction, better coverage near the fillet.
- **Trade-off:** more geoms (40–70 % more for the pair), but the same deterministic, convex, tiling approach. The current single-prism set stays the default because it already gives exact involute meshing and the root relief is below the mating-tip reach at nominal a.

This is the one item I would add if the final simulation shows root-region interpenetration or high impact loads. All other fidelity notes (tip chamfer, keyway, web) are conservative or irrelevant to gear meshing.

---

## 5. Collision groups, naming and integration

### 5.1 Groups

| Group | Body | Pieces | z range | Role |
|---|---|---|---|---|
| `gear_z17_teeth` | `gear_z17` | 17 | ±5 mm | root-trimmed convex tooth prisms; active involute contacts |
| `gear_z17_body` | `gear_z17` | 24 | ±7 mm | annular-sector ring: hub/web/rim envelope, open bore |
| `gear_z31_teeth` | `gear_z31` | 31 | ±5 mm | same |
| `gear_z31_body` | `gear_z31` | 24 | ±7 mm | same |

- Files: `assets/gears/collision/gear_z{17,31}_tooth_{00..Z-1}.stl`, `gear_z{17,31}_ring_{00..23}.stl`.
- In MuJoCo, put all pieces of one gear as geoms of one body. MuJoCo then ignores tooth↔ring and tooth↔tooth contacts in the same body automatically (this is essential: adjacent tooth prisms and the ring overlap by design at the root).
- Keep the two gears as **siblings** under `<worldbody>`; a welded single body or a parent–child arrangement would silently disable the gear mesh contacts.

### 5.2 Suggested MJCF skeleton

The generated `assets/gears/mujoco_smoke/gear_pair.xml` (unloaded) and `gear_pair_loaded.xml` (with 20 mN·m resisting torque on gear 2) are working templates:

```xml
<mujoco model="gear_pair_smoke">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.0002" gravity="0 0 0" integrator="implicitfast"
          cone="pyramidal" impratio="1" iterations="80" ls_iterations="40"/>
  <asset>
    <!-- mesh name="g17_tooth_00" file="../collision/gear_z17_tooth_00.stl" ... (96 meshes) -->
  </asset>
  <worldbody>
    <body name="gear1" pos="0 0 0">
      <joint name="q1" type="hinge" axis="0 0 1" damping="0.02" armature="0.01" frictionloss="0"/>
      <!-- 17 tooth + 24 ring mesh geoms; pos = position_in_gear_frame_m;
           density 7850; solref="0.004 1" solimp="0.9 0.95 0.001";
           friction="0.6 0.005 0.0001"; contype=1 conaffinity=1 condim=3 -->
    </body>
    <body name="gear2" pos="0.048 0 0" quat="0.050649168839 0 0 0.998716507171">
      <joint name="q2" type="hinge" axis="0 0 1" damping="0.02" armature="0.01" frictionloss="0"/>
      <!-- 31 tooth + 24 ring mesh geoms; density 8800 -->
    </body>
  </worldbody>
  <actuator>
    <velocity name="q1_vel" joint="q1" kv="2.0" ctrlrange="-1.5 1.5"/>
    <!-- loaded variant adds: <motor name="q2_load" joint="q2" gear="1" ctrlrange="-1 1"/> (ctrl=0.02) -->
  </actuator>
</mujoco>
```

Key values:
- gear2 body quat (w,x,y,z) = `[cos(yaw2/2), 0, 0, sin(yaw2/2)] = [0.050649168839, 0, 0, 0.998716507171]` with yaw2 = 30π/31 rad; body pos = `0.048 0 0`.
- gear1 at origin, identity quat; hinge axes `0 0 1`.
- geom `pos` = `position_in_gear_frame_m` from the spec; mesh file = `stl_path` relative to the XML (`../collision/...` from `mujoco_smoke/`).
- All gear geoms: `contype="1" conaffinity="1" condim="3"`; `group="1"` for teeth, `group="2"` for rings (for viewer toggling); `rgba` optional.
- Density: 7850 kg/m³ steel (gear 1), 8800 kg/m³ bronze (gear 2) if letting MuJoCo compute inertia. For the final rig, prefer explicit `<inertial>` matched to the hand CAD if shaft inertia dominates; add shaft/rotor inertia via `armature` on the hinge.

### 5.3 Contact parameter recommendation

Starting point (used in the smoke test and clean there):

| Parameter | Value | Notes |
|---|---|---|
| `friction` | `0.6 0.005 0.0001` | steel–bronze dry-ish; torsional/rolling terms small. Tune to the transmission requirement; friction mainly affects efficiency, not ratio. |
| `solref` | `0.004 1` | natural frequency ≈ 40 Hz; stiffer (`0.002`) gives sharper contact and smaller lag error but needs smaller dt; softer (`0.008`) is more forgiving at the cost of lag. |
| `solimp` | `0.9 0.95 0.001` | high impedance range; standard for rigid-ish contacts. |
| `condim` | `3` | normal + 2 tangential; add 4 for torsional friction only if you need it. |
| `margin` / `gap` | `0` / `0` | keep 0; the backlash gap is already modelled geometrically. |
| `cone` | `pyramidal` | elliptic gave less stable contact/rattle in early trials; final runs clean with pyramidal. |
| `integrator` | `implicitfast` | with `dt = 0.0002 s`; 0.4 rad/s → 0.08 mrad/step, for a 0.1479° (2.58 mrad) lag. `dt = 0.0001 s` if you stiffen `solref` or increase load. |
| `iterations` / `ls_iterations` | 80 / 40 | solver robustness; not expensive for 2 DOF. |
| hinge `damping` | 0.02 | light; add realistic bearing friction / driven load. |
| hinge `armature` | 0.01 | keeps the 2-DOF system well-conditioned; add real rotor/shaft inertia. |
| `gravity` | `0 0 0` for tests | physical `0 0 -9.81` is fine: gravity is along the hinge axis and does not drive rotation. |

Tuning guidance:
- The pair has **0.075 mm normal clearance per flank at the symmetric pose**; with a velocity-servo drive, the driven gear will initially coast inside the backlash (contact then becomes intermittent at zero load) and take up the lag. **This is expected.** Under a modest resisting torque (20 mN·m in the smoke test) contact fraction rises and the lag stays ~0.15°. For a continuous-load test, apply a torque on `q2` opposing rotation or a spring/damper load; do not expect continuous contact at zero load.
- The measured lag ≈ 0.150–0.151° exceeds the analytic 0.1479° by ~0.003° (contact compliance). If you need the analytic lag more exactly, increase contact stiffness (`solref` 0.002 1, dt 0.0001) and/or lower load.
- If the final scene needs gears on a shaft with `gear1` and `gear2` also coupled to other parts, keep them sibling bodies and couple via the hinge joints (equality/transmission if needed); do not attach the gear collision geoms to the shaft body. If the visual gear is attached to a rotating body, attach the collision geoms to the **same** body that carries the hinge (or a child body), never with a parent–child relation to the other gear.
- To exclude gear contacts with the hand or environment while keeping gear–gear contact: give gear geoms `contype="1" conaffinity="1"` and set the hand geoms to e.g. `contype="2" conaffinity="2"`; then gear–hand pairs are ignored (1&2 == 0) while gear–gear still collide. Conversely if hand–gear contact is wanted, leave defaults.
- Debug: use the geom `group` (1 teeth / 2 ring) to hide/show in the viewer; use `mj_contactForce` on the 0–4 contacts to inspect normal force; the ring pieces should never appear in gear–gear contact at nominal a.

### 5.4 Do / Don't

| Do | Don't |
|---|---|
| Use one body per gear with all its pieces; siblings under worldbody | Weld the two gears into one body, or make one a child of the other |
| Use `position_in_gear_frame_m` for geom pos | Re-centre or re-scale the STLs (they are already in metres, piece-local) |
| Apply gear2 body quat from `phase_contract` | Re-derive yaw or centre a tooth on the line of centres |
| Keep `contype=conaffinity=1` for all gear geoms | Give gear geoms different contype masks from each other (gear–gear contact must remain enabled) |
| Start with the listed contact params | Use the visual STL as a collision mesh, or a single hull |
| Use the ring sectors for the body/bore | Replace the ring by a single cylinder with a bore made of convex pieces that fill the bore |

---

## 6. Validation study — method and results

All data: `assets/gears/collision_study.json` (generated deterministically by `run_study`).

### 6.1 Method

- **Pose:** gear1 at origin, yaw 0; gear2 at (48, 0), yaw 174.193548°; both z = 0. Mesh cycle: θ1 ∈ [0, 2π/17) (21.1765°), θ2 = yaw2 − (17/31)θ1.
- **True profiles:** non-convex outlines (involute 30 pts/flank, fillet 22 pts, tip arc 12 pts) of each tooth at the actual size; polygon–polygon minimum distance (exact segment–segment distance + containment) over all close tooth pairs; 120 steps. Also a 720-step sweep was run during tuning (no collisions).
- **Convex proxies:** SAT signed gap between all close convex tooth-hull pairs (max projection gap over edge normals; positive = separated, negative = penetration depth); 360 steps. Ring pieces excluded from the sweep because radial clearance ≥ 0.5 mm and ring–tooth contact never occurs at nominal a (checked analytically).
- **Backlash:** gear1 fixed at the symmetric pose, gear2 rotated δ; min true-profile distance vs δ; first contact by 0.005° scan + 16-step bisection to a 0.0005 mm clearance threshold.
- **Tip/root clearance:** analytic corner radius/offset at the deepest engagement pose; actual gap from the fillet inverse; hull gap by circle–hull intersection.
- **Ring validation:** convexity, tiling, inradius (chord distance), area, volumes.

### 6.2 Results

| Model | Min signed gap over the cycle | Penetrating steps | Verdict |
|---|---|---|---|
| True profiles (reference) | +0.0738 mm (max 0.0761) | 0 | non-overlapping, half-backlash clearance |
| **Delivered: root-trimmed tooth prisms (β 6.0°/4.0°) + 24 ring sectors** | **+0.0756 mm** (max 0.0789) | **0 / 360** | **pass** — inscribed; active involute preserved; no false contact |
| Naive one hull per tooth, full root corner | −0.3319 mm (range −0.3319…−0.2382) | 360 / 360 | fail — hull bridges root fillet into the tooth space |
| One convex hull per whole gear | 4.000 mm analytical overlap (SAT mean −3.83 mm) | all | fail — gaps filled; cannot mesh |

Gap preservation at the deepest tip penetration (other flank clearance, from §4.3): hull ≥ true clearance in both directions. Root relief table in §4.4. Backlash: symmetric clearance 0.07542 mm vs 0.07518 expected; first contact 0.14705° vs 0.14786°; total play 0.29409° vs 0.29572°; gear-1 play 0.53925°.

### 6.3 MuJoCo smoke test (feasibility, not final physics)

Setup: MuJoCo 3.8.1; two sibling hinge bodies; **all 96 convex mesh STLs**; gear1 velocity servo 0.4 rad/s (`kv=2`), gear2 passive; hinge damping 0.02, armature 0.01; zero gravity; dt 0.2 ms; 1.2 s (6000 steps); pyramidal cone; `solref 0.004 1`, `solimp 0.9 0.95 0.001`, friction 0.6. Case A unloaded; Case B 20 mN·m resisting torque on gear 2. Files: `assets/gears/mujoco_smoke/gear_pair.xml`, `gear_pair_loaded.xml`, `smoke_result.json`.

| Metric | Target / expected | Unloaded | Loaded 20 mN·m |
|---|---|---|---|
| transmission ratio (mean ω2/ω1) | −17/31 = −0.548387 | **−0.548500** (err 0.000113) | **−0.549360** (err 0.000973) |
| q2 vs q1 linear slope | −0.548387 | −0.548320 | −0.548308 |
| backlash take-up lag | 0.14786° | **0.1505° ± 0.0024°** | **0.1512° ± 0.0018°** |
| final q1 / q2 | opposite rotation | +26.98° / −14.65° | +26.57° / −14.42° |
| ncon (min / max / mean) | > 0 | 0 / 4 / 0.203 | 0 / 4 / 0.608 |
| contact present (all steps) | — | 8.5 % | 27.8 % |
| finite / warnings | finite | yes / none | yes / none |
| status | pass | **pass** | **pass** |

Interpretation:
- The convex proxies transmit motion at the correct ratio through the active involute flanks in both cases; the driven gear rotates in the opposite sense; the lag matches the analytic backlash take-up to +0.003°.
- Contact is intermittent in the unloaded case because the driven gear coasts inside the 0.075 mm half-backlash gap (it is accelerated, then coasts, getting small corrective impulses); the ratio and lag are stable despite this. With 20 mN·m load, contact fraction rises to 27.8 % and the ratio error is 0.00097 (0.18 %). Under larger torque the ratio error grows (earlier full-root-hull tests also showed this; the trimmed hulls are the fix), so the lead should tune contact parameters/load against the real target. This is a kinematic smoke test, not a torque rating.
- No solver warnings or non-finite states in the final runs. (An earlier design with full-root hulls produced "Linesearch objective is not convex" warnings and poor ratio under load; trimming the root removed both.)

### 6.4 Reproducing the study

```powershell
.venv\Scripts\python.exe tools\generate_gears.py --only study     # study + render + smoke + spec
.venv\Scripts\python.exe tools\generate_gears.py --skip-mujoco --skip-render   # 2D study + spec only
.venv\Scripts\python.exe -m pytest tests/test_gear_geometry.py -q
```

---

## 7. Alternatives assessment: mjfit / CoACD / V-HACD / SDF

The task asked for an explicit assessment. Summary table first; details below.

| Approach | Fidelity to gear geometry | Pieces / cost | Determinism | Fit for this pair | Verdict |
|---|---|---|---|---|---|
| **Analytical convex decomposition (delivered)** | exact involute on active flanks; root fillet relieved by design; ring exact open bore | 41 / 55 pieces; 24-tri ring, 116-tri tooth; fast | fully deterministic by construction | excellent | **use this** |
| **mjfit** (procedural exact convex prisms) | same *principle*: tooth profiles swept from convex sections, circumscribed polygons for holes; benchmark reports CoACD/V-HACD/mesh SDF fill small clearances, mjfit keeps them | comparable piece count; general tool for assemblies | deterministic (procedural), if configured | good alternative/independent cross-check; not installed here; would need adopting its generated parts and verifying phase/backlash ourselves | worth a cross-check if you want a second generator; our tool already implements the same idea for this pair |
| **CoACD** (approximate convex decomposition) | arbitrary tetrahedral/hull cuts; may approximate involute with several hulls; **can fill 0.075–0.16 mm backlash/root gaps** unless clearance-constrained; noisy contact surfaces | typically tens–hundreds per gear; parameter/seed sensitive; expensive | stochastic cut sampling unless seed fixed | poor for precision meshing; could be used for visual/contact comparison only | not recommended |
| **V-HACD** | voxel-based approximate decomposition; resolution-dependent; fills narrow gaps/root fillet | many hulls; slow; coarse at 0.08 mm features | deterministic-ish for fixed voxel grid, but resolution-limited | poor | not recommended |
| **SDF collision** | exact non-convex geometry including root fillet, bore, keyway, lightening windows; smooth distance contact | SDF asset + plugin; per-pair SDF evaluation; benchmark reports slower than convex prisms at small clearance and misses/fills small clearances | asset-dependent | available in MuJoCo 3.8.1 via `mjGEOM_SDF`/SDF plugin, but unnecessary and riskier for 0.08 mm clearances | not used; potential future reference/validation |

### 7.1 mjfit

[mjfit](https://github.com/younghyopark/mjfit) (from "Blind Precise Assembly", [arXiv:2610.23849](https://arxiv.org/html/2610.23849v1)) is a procedural generator of exact convex collision geometry for MuJoCo assemblies — pegs/holes from planar outlines, threads, and **gears** built from convex prisms; holes become circumscribed polygons and every clearance is preserved by construction. Its benchmark reports that approximate methods (CoACD, V-HACD, mesh SDF) fill the small clearances they are supposed to preserve, while mjfit's convex prisms keep them and are an order of magnitude faster than mesh SDF at 20 µm radial clearance.

Our generator is an independent, task-specific implementation of the same principle: analytic tooth sections swept into convex prisms, an inscribed root stem so the hull never bridges the fillet, a circumscribed 24-gon bore, and exact tiling. We did not adopt mjfit as a dependency (not installed here, and we need the exact 17/31 involute phase, 0.04 mm/flank thinning and the root-trim/root-relief control), but it is the closest published approach and a good cross-check if the lead wants a second, independently generated decomposition. Note that even mjfit would need the same root-concavity treatment: a single convex prism per tooth cannot follow a concave fillet; its "swept from convex profiles" philosophy is what we do for the active flank plus an explicit inscribed root stem.

### 7.2 CoACD / V-HACD

Both are generic approximate convex decomposition tools. They would decompose the full visual gear (or its 2D silhouette) into convex hulls automatically. Reasons not to use them here:

1. **Small features vs clearance:** the pitch-circle backlash is 0.16 mm circumferential (0.075 mm normal per flank at the symmetric pose); the root gap is 0.29–0.31 mm at the root circle; the active-flank contact accuracy must be ~10–30 µm. Voxel/random-cut methods have resolution/approximation errors of the same order and tend to **fill** narrow slots and the tooth gaps; the mjfit benchmark reports exactly this failure for CoACD, V-HACD and mesh SDF.
2. **Contact quality:** arbitrary cuts replace the smooth involute with a patchwork of facets of varying orientation; this creates spurious edge contacts and a noisy force profile, whereas the active flank here is a clean series of small chords from the exact involute.
3. **Count and cost:** generic decomposition yields many more pieces per gear for worse fidelity; MuJoCo pair counts scale accordingly.
4. **Determinism/reproducibility:** CoACD is sampling-based (needs a fixed seed and tolerance), V-HACD is grid-sensitive; our analytical output is byte-identical across runs.
5. **Phase/backlash control:** we need the exact tooth thickness at pitch (3.06159 mm) and exact root trim; a generic decomposer has no notion of these.

Use them only as a visual comparison or if a future gear family (helical, non-standard profiles) became too complex for analytic prisms — and then always run the same clearance/penetration checks used here.

### 7.3 SDF collision in MuJoCo 3.8.1

The installed MuJoCo 3.8.1 exposes `mjGEOM_SDF` and `mjtSDFType` (SINGLE / INTERSECTION / MIDSURFACE / COLLISION) and ships `sdf_plugin.dll` under `mujoco/plugin`; the package tests use SDF plugins such as `mujoco.sdf.torus`. So **SDF collision is available in this stack**, unlike older MuJoCo versions. Assessment:

- **Pros:** exact non-convex geometry (root fillet, keyway, lightening windows, bore) in one geom; smooth distance-based contact; no decomposition or root-relief compromise; could validate the convex proxies against a higher-fidelity reference.
- **Cons:** it is a plugin path: an SDF asset must be generated/loaded (neither our deliverable nor the smoke test builds one); per-pair SDF evaluation at 0.08 mm clearances is more expensive than 96 tiny convex prisms; the published benchmark (mjfit) reports mesh SDF being slower than convex prisms and prone to missing/filling small clearances; contact tuning and determinism then depend on the SDF resolution/plugin version.
- **Verdict:** not used for the delivered collision; keep the convex prisms as the production proxy. If desired, build a one-off SDF gear pair from the visual STL (`gear_z17.glb`/STL) and compare contact forces/lag against `gear_pair*.xml` in the lead's final rig. A native SDF reference would also settle the root-relief question quantitatively.

### 7.4 Why not simpler analytic proxies?

- **Cylinder/box per tooth:** loses involute flank shape → wrong pressure angle, sliding, ratio error, impacts at tips; not acceptable for a "precision gear" hand demo.
- **Trapezoid per tooth (rack-like):** straight flanks, not involute; bad contact; no.
- **Cylinder ring + tooth boxes:** same problem plus gaps at the root.
- **Point clouds / capsules:** capsule teeth would be round, wrong profile; only useful for rough collision avoidance, not meshing.

The analytical involute-prism + ring-sector family is the minimal convex representation that preserves the true active flank geometry.

---

## 8. Known limitations / handoff checklist

- [x] 96 pieces, all convex & watertight, tiled ring, open bore, exact z ranges.
- [x] Per-piece gear-frame position + convex hull vertices + group + hashes in `gear_spec.json`.
- [x] 2D study: 0 penetrations / 360 steps, min gap +0.0756 mm; full-root hulls −0.3319 mm (fail); single hull 4.00 mm (fail).
- [x] Backlash verified analytically and in 2D (0.2941° vs 0.2957° total play).
- [x] MuJoCo smoke: ratio −0.5485 / −0.5494 vs −0.548387; lag 0.150–0.151° vs 0.1479°; both cases pass.
- [ ] **Root-corner relief:** z17 uncovered wedge 6.0°→10.02° (~1.54 mm radial at the trim angle), z31 4.0°→5.49° (~0.43 mm). Benign at nominal a; ask for root-split variant if the final rig needs > 0.5 mm root interpenetration or impact cases.
- [ ] **Tip chamfer not in collision:** tooth prisms use nominal ra (±5 mm) while the visual tooth is chamfered 0.45 mm at the faces → collision is conservative at the face edges (contact may happen up to 0.45 mm earlier at extreme edge cases). Keep load within z ±4.5 mm for exact visual/collision agreement; for high-torque use, chamfer is a relief anyway.
- [ ] **Ring envelope:** ring z ±7 and solid web/rim envelope; fine for gear–gear meshing; if a finger/obstacle needs to enter a lightening window, a separate visual-only collision or finer body decomposition would be needed.
- [ ] **No keyway, no hub chamfers in collision:** conservative for shaft fit (the 24-gon bore corner overshoot is +0.022/+0.027 mm).
- [ ] **No tilt/misalignment/axial offset** modelled; spur contact is full-width line contact at nominal alignment.
- [ ] **Smoke test scope:** kinematic feasibility at 0–20 mN·m, not a torque rating; contact intermittent at zero load by design (coasting in backlash). Tune contact params and apply a realistic load in the final rig.
- [ ] **Final physics ownership:** the lead owns the final mesh, transmission constraints, joint limits, sensor and contact tuning; the files here are the geometry + collision input for that.

---

## 9. References

- MuJoCo documentation: collision detection, mesh geoms, contact parameters, `mjGEOM_SDF` / SDF plugins (installed: MuJoCo 3.8.1).
- [younghyopark/mjfit](https://github.com/younghyopark/mjfit) — exact convex collision geometry for MuJoCo assemblies (pegs, threads, gears).
- "Blind Precise Assembly: Proprioceptive Sim-to-Real Peg-in-Hole for Diverse Parts" — [arXiv:2610.23849](https://arxiv.org/html/2610.23849v1); mjfit is the simulation-geometry contribution; benchmark compares mjfit convex prisms vs CoACD, V-HACD and mesh SDF.
- CoACD (approximate convex decomposition) and V-HACD: generic convex decomposition tools; not used; see §7.2.
- ISO 53 / DIN 867 basic rack (h_a* = 1.0, c* = 0.25, ρ = 0.38 m) — basis for the rack-generated trochoid fillet; ISO 21771 / DIN 3960 for involute gear geometry and backlash conventions.
- Internal: `assets/gears/gear_spec.json`, `assets/gears/collision_study.json`, `assets/gears/mujoco_smoke/smoke_result.json`, `docs/GEAR_GEOMETRY_AUDIT.md`.

---

*End of collision design.*
