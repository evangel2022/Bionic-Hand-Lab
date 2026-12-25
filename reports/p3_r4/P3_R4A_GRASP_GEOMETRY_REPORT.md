# P3-R4A — 31T Grasp Geometry Re-examination

**Project:** Bionic Hand Lab · P3-R4 final grasp/attitude campaign  
**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25 (Asia/Shanghai)  
**Scope:** R4-A geometry/strategy study only. R4-B/C/D depend on Gate 1 and are reported separately.

## 1. Main new finding: the 31T collision body is a solid disc, not a narrow hub

Earlier P3 work assumed a hub/web region around r≈10–20 mm was open for a hub pinch or a low collar. Direct inspection of the **actual compiled collision pieces** (not the visual mesh) shows this is false.

`reports/p3_r4/experiments/gear_collision_extents.json` (computed from each STL vertex plus its `position_in_gear_frame_m` offset):

| 31T collision part | Count | Global radial span | Global z span |
|---|---:|---|---|
| `ring_*` pieces | 24 | **r = 3.13–28.5 mm** | **z = −7…+7 mm** |
| `tooth_*` pieces | 31 | r = 28.5–33.0 mm | z = −5…+5 mm |

The ring pieces cover the entire area from the bore to the tooth root at full hub thickness. There is **no open spoke/web gap**. The 17T collision body has the same construction (ring r 2.62–14.5, z ±7; teeth r 14.5–19, z ±5).

![31T collision cross-section](../reports/p3_r4/figures/gear31_solid_disc_section.png)

### Consequences (geometric, independent of control)

- **Hub pinch is impossible** in the physical model: there is no exposed Ø19 mm hub side; pads approaching r≈14–23 mm collide with the solid disc at z ±7 mm.
- **Low hub/ web collar is impossible**: an 18.6–20.4 mm radius collar intended to clear the hub intersected the solid disc — 32 collar geoms / **114 contact points** at rest, gear pushed to (48.0, 87.41, 49.99) mm (see §4).
- **Side grasp is confined to the tooth rim**: a **4.5 mm radial band** (r 28.5–33.0) and **10 mm height** (z 45–55 mm at rest, centre z 50 mm). Pads of radius 8–9.2 mm contact only small tooth-tip/flank patches on a Ø66 mm disc.
- **Top/bottom faces** (z 57/43 mm) are exposed, but a top-face contact normal points down and cannot provide an upward support force; while the gear rests on a nest, the bottom face is not accessible.
- The visual hub Ø19 mm exists only in the visual mesh; **visual and collision geometry differ**, and all grasp feasibility must use the collision geometry above.

This explains earlier anomalies: "hub IK" candidates gave no usable grip; a collar at r≈10 mm was compressed by all 20 collar boxes; a 7-post cage let the gear escape because it can only touch the outer rim.

## 2. Workspace and candidate generation

Reused R1 evidence (`reports/p3_continuation/experiments/`): 15,000 random hand configurations, pad-centre positions, z-centre 45/50 mm. 96–107 rim centres met coverage ≥0.55; hub "candidates" are now known to be invalid because of the solid disc.

Two candidate families were considered for R4-A:

1. **Three/four-pad rim cage (previous R1 screen, 71 candidates, 13 layouts)** — all failed; only one free lift with tilt ≤20° ended 50.8 mm from B at 19.0°.
2. **Diametric thumb-opposed rim pinch (new):** at least one thumb pad plus one non-thumb pad in the 36–46 mm annulus, |Δz|≤6 mm, angular separation ≥135°, z-centre 45 or 50 mm. This targets a force-closed 2-pad pinch with minimal tilt moment, rather than coverage count alone.

## 3. Diametric pinch search and dynamic results

`tools/p3r4_diametric_search.py` → `reports/p3_r4/experiments/diametric_screen.json`:

- **75 candidates** across the same 13 (N2, B) layouts, z = 45/50 mm, thumb + opposing pad(s), separation 135–180°;
- each candidate: settle → open HOME → close 1.0 s → hold 0.5 s → retract pin2 12 mm in 0.8 s → hold 0.5 s → curl lift (+6° a, +5° b, +4° t3) 0.8 s → hold 0.8 s;
- no guide walls/cage/collar (R4 default), no object-pose writes.

**Result: 0 / 75 passed** the frozen loose criteria (free lift: nest=0, hand≥3, z≥56 mm, tilt≤20°) — and none met the stricter tilt≤15° / transportability target.

Observed patterns:

- Flat grasps on the nest were common: e.g. c44 (N2=(28,96), B=38°) grasp tilt 2.38°, hand20; c69 (N2=(26,92), B=35°) grasp 1.36°, hand14; c61 (N2=(40,80), B=0°) grasp 2.73°, hand19; c66 (N2=(32,84), B=12°) grasp 0.54°, hand6.
- After pin2 retraction, 2-pad candidates were underconstrained: e.g. c44 → (42.19,70.59,32.42) mm, 64.04°, hand0; c41 → (40.16,73.91,45.21) mm, 36.51°, hand3; c61 → (50.52,32.93,14.27) mm, 29.32°, hand0.
- Candidates that stayed near the nest usually did so with only 2–4 hand contacts and nest contact remaining (e.g. c66: after retract (31.82,77.05,50.02) mm, 1.84°, hand2, nest24) — not a grasp.
- Three-pad diametric variants (e.g. c39, c43, c49) did not improve the outcome: c43 grasp 4.01°, hand15 → after retract 23.32°, hand20, nest4 → lift 14.91°, hand16, **nest5** (still supported/guided by nest); c39 → after retract 25.48°, hand19, nest5 → lift 52.62°, hand0.

Thus a diametric thumb-opposed pinch does not solve the pin2-release moment problem. The 4.5 mm radial tooth band gives pads only small, shallow contact patches; a 2-pad pinch leaves little resistance to the pitch/roll moment when the bore constraint is removed.

## 4. Passive collar geometry test (R4-C input, geometry only)

With collar at r 18.6–20.4 mm, z 42.5–55 mm, pin2 retracted from start, layout 2 c0 grip:

- rest: **114 collar contact points across all 32 collar boxes**, gear centre (48.0, 87.41, 49.99) mm, tilt 0.93°;
- closing the grip: 19 hand contacts, still all collar boxes in contact; lift targets leave z≈49.97 mm and all collar contacts (gear cannot lift out).

This is a geometric impossibility, not a tuning failure: the 31T ring collision reaches r=28.5 mm at z ±7 mm. `reports/p3_r4/experiments/r4_collar_invalid.json`.

## 5. R4-A conclusion

**No qualified 31T grasp.** The fixed CRAFT hand's physical reachable contacts are limited to the outer tooth rim (r 28.5–33 mm, 10 mm high) and top face; all hub/web/collar strategies are invalid under the actual collision model. Both 3–4 pad rim cages (prior R1) and diametric 2–3 pad rim pinches (75 candidates, R4) fail Gate 1: after pin removal the gear tilts 25–90°, loses contact, or remains nest-supported.

Gate 1 fails → R4-B/C/D cannot be completed as specified; R4-C preliminary results and R4-B preliminary test are reported separately. R4 overall **BLOCKED**.

### Files

`reports/p3_r4/experiments/gear_collision_extents.json`, `diametric_screen.json`, `r4_collar_invalid.json`, `r4_collar_c0_lift.json`; figure `gear31_solid_disc_section.png`; script `tools/p3r4_diametric_search.py`, `p3r4_collar_test1.py`, `p3r4_figure.py`.
