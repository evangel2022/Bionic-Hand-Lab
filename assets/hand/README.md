# Bionic Hand Lab — CRAFT Hand Assets

Derived hand package for task-3 (hand-auditor). Upstream model is **unmodified** in
`CRAFT-hand-MJCF/` (CRAFT Hand, MIT, © 2026 Leo Lin,
<https://github.com/craft-hand/CRAFT-hand-MJCF.git> @ `473ea3e`).

## Start here

| Need | File |
|---|---|
| Physics/collision model for the workcell scene | `craft_hand_sim.xml` — **include-safe**, mounted at base `(0,-0.03,0.17)` / `R_x(+90°)`; 20 capsules + 5 pad spheres; corrected tip/pad sites; exact masses/inertias |
| Pretty MuJoCo render / viewer | `preview_scene.xml` (hand + floor + lights + gear stand-ins) or `craft_hand_visual.xml` (standalone hand) |
| Put the hand in Three.js | `web/hand_rest_mounted.glb` (static, already in workcell frame); `web/hand_rig.glb` (posable hierarchy); `web/parts/<body>.glb` (pivot-local) — see `hand_visual_manifest.json` |
| Pose presets + contact data | `hand_poses.json` — rest, open, pre_grasp_17T, grasp_17T, pre_grasp_31T, grasp_31T, pinch |
| Collision proxy data + validation | `hand_collision_proxies.json` |
| Full mechanical audit | `hand_structure.json` |
| Docs | `../../docs/ROBOT_HAND_MECHANICAL_DESIGN.md`, `../../docs/HAND_COLLISION_PROXY.md` |
| Rebuild | `.venv\Scripts\python.exe tools/build_hand_assets.py` |
| Tests | `.venv\Scripts\python.exe -m pytest tests/test_hand_structure.py -q` → 20 passed |

Quick start (MuJoCo):
```python
import mujoco, json, numpy as np
m = mujoco.MjModel.from_xml_path("assets/hand/craft_hand_sim.xml")   # or include it in your scene
d = mujoco.MjData(m)
poses = json.load(open("assets/hand/hand_poses.json"))
d.ctrl[:] = np.deg2rad(poses["poses"]["grasp_17T"]["ctrl_deg"])      # ctrl is RADIANS
# step with your scene's contact params; gear datum in hand_poses.json
```
Or from a scene at the workspace root:
```xml
<include file="assets/hand/craft_hand_sim.xml"/>
```
(compiler `angle="degree"`; no external assets are referenced by the sim XML.)

## Key facts / caveats

- 5 fingers, 20 hinge DOF, 15 position servos, 5 passive DIP joints slaved 1:1
  (`q_4 = q_3`); 15 independent DOF. Total mass 1.8154 kg (base 88 %).
- `hand_poses.json` gives `ctrl_deg` (15, actuator order) and `qpos_deg` (20).
  Send `data.ctrl = deg2rad(ctrl_deg)`. Followers `*_4` copy `*_3`.
- Grasp poses assume gear **rim top z = 0.020 m**, gear centre XY as listed in
  `hand_poses.json`; table z = 0. For another rim-top height, shift the mount z by
  `-(top_z - 0.020)`. Full thumb opposition (-170°) is used and required.
- Source tip sites were at the wrist origin; use the corrected `*_tip` / `*_pad` sites
  in the derived XML (or `hand_structure.json → tip_sites.derived`).
- Source `ctrlrange` numbers are degree-like but MuJoCo stores them verbatim in native
  radians; the derived XML normalises them to joint ranges (thumb_mcp `[-170,0]`,
  index_1 `[-10,45]`). MuJoCo clamps `data.ctrl` to `ctrlrange` — send radians.
- Base collision is excluded; optional compact palm box is documented in
  `hand_collision_proxies.json → base.optional_palm_box`.
- Do not use the raw STLs as MuJoCo collision geoms (438k triangles; base alone 178k).

## File map

```
craft_hand_sim.xml           include-safe collision-only hand (mounted)
craft_hand_visual.xml        standalone visual+physics model (original STLs + materials)
preview_scene.xml            visual model + floor/lights/gears for viewer/render
hand_structure.json          full audit (bodies/joints/actuators/mesh/tips/workspace/grip)
hand_collision_proxies.json  proxies + validation + schema
hand_poses.json              7 presets + contact data + datum assumptions
hand_visual_manifest.json    GLB/material/pivot/axis mapping + Three.js usage
hand_preview.png             hero render (mounted rest, both gear stand-ins)
hand_poses_preview.png       6-pose contact sheet
hand_collision_debug.png     proxy skeleton render
web/hand_rest.glb            combined rest hand, base frame (8.6 MB)
web/hand_rest_mounted.glb    combined rest hand, workcell frame (8.6 MB)
web/hand_rig.glb             hierarchical posable hand, base frame (8.6 MB)
web/parts/<body>.glb         21 pivot-local part GLBs (10.5 MB total)
CRAFT-hand-MJCF/             unmodified upstream model (MIT)
```
