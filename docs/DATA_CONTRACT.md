# Bionic Hand Lab — Web/Physics Data Contract (v1)

> **UPDATE 2026-12-25 20:20 (P2):** The contract is extended with `?mode=p2`, `meta.p2`, `/api/trajectory?mode=p2` (14.0 s, 841 frames, 60 Hz). Additional P2 frame fields: `stage{qpos_mm,deployed,force_n}`, `p2_ncon`, `p2_contact_force_n`, `p2_names[]`, `on_seat_contacts`, `on_shaft_contacts`, `offA_mm`, `axis_tilt_deg`, `yaw_deg`, `insertion_depth_mm`, `seated`, `hand_clear`. `p2.fixture` is the shaft record (`xy_m`, `radius_mm` 2.5, `top_z_mm` 28.5, `seat_z_mm` 20, `engagement_mm` 8.5, `bore_diameter_mm` 5.2, `radial_clearance_mm` 0.1); `p2.stage` is `{park_x_mm: 42.1, travel_mm: 30.0}`. P3/P4 modes do **not** exist. See [P2_REPORT.md](P2_REPORT.md), [V1_1_FINAL_ACCEPTANCE.md](V1_1_FINAL_ACCEPTANCE.md).

This document is the interface between the Python/MuJoCo backend (`simulation/`) and the Three.js UI (`web/`).
The backend is authoritative: every frame shown in the UI is a recorded MuJoCo state.

## Runtime

- Single server: FastAPI on `http://127.0.0.1:8765` (bind localhost only).
- `GET /` → `web/dist/index.html` (SPA).
- `GET /assets/*` → repository `assets/` directory (models, HDRI, hand/gear GLBs, gallery).
- `GET /docs/*` → repository `docs/` directory (reports as markdown/download; optional).
- `GET /api/meta` → JSON metadata (modes, acceptance summary, experiment table, links).
- `GET /api/trajectory?mode=meshing|dexterity` → latest recorded trajectory JSON (schema below).
- `GET /api/health` → `{ "ok": true, "mujoco": "3.8.1" }`.
- No authentication, no external network requests from the browser; all assets are local.
- Build with Vite; `web/dist` is served by FastAPI. Dev proxy: `/api` and `/assets` → `http://127.0.0.1:8765`.

## Modes

1. `meshing` — **Transmission Verification**: two gears on a fixed-centre MuJoCo test rig, 17T drive at `(-0.180, 0.085)` and 31T driven at `(-0.132, 0.085)`, centre distance 48.000 mm. A velocity-controlled drive servo spins the 17T gear; the 31T gear is free on its bearing with a small resistive torque. The CRAFT hand is parked in a safe observation pose over the handling nest. Recorded ~11 s.
2. `dexterity` — **Hand Dexterity Test**: CRAFT five-finger hand approaches a 17T gear on a raised locating nest, closes thumb + index + middle (+ ring assist) around the rim, lifts it, holds, lowers and releases. The rig is stationary. Recorded ~8 s. This is a real MuJoCo contact grasp/lift test, not a complete assembly.

**Scope honesty:** The V1.1 end-to-end hand-only gear assembly (in-hand transport, shaft insertion, second-gear assembly by hand, hand-driven meshing) is NOT claimed. The UI must show this explicitly in an Acceptance / Evidence panel. Do not label these runs as full assembly.

## Coordinate frame and static scene

- Units: metres, kilograms, seconds. Right-handed, **+Z up**, table top at **z = 0**.
- Table plate: x ∈ [-0.235, 0.130], y ∈ [-0.015, 0.195], top z = 0. (Visual slab thickness ~18 mm; dark machined/anodised tooling plate; optional small bolt grid.)
- CRAFT hand: mounted at base position `[0, -0.03, 0.17]`, quaternion wxyz `[0.7071068, 0.7071068, 0, 0]` (R_x(+90°)); fingers point +Y, palm faces down; x span about [-0.035, 0.081], y [0, 0.16] when flexed.
- Handling nest: centre `(0.012, 0.078)`; anodised pedestal cylinder r=0.0095, z=0..0.018; steel locating pin r=0.0024, z=0.018..0.028. 17T handling gear rests with hub bottom at z=0.018 → centre z=0.025.
- Transmission rig: machined fixture block spanning roughly x [-0.194, -0.118], y [0.048, 0.122], z 0..0.020, centred at `(-0.156, 0.085)`. Shaft A at `(-0.180, 0.085)` r=0.0025; shaft B at `(-0.132, 0.085)` r=0.0030; shafts z 0.020..0.043 with thrust washers z 0.020..0.023 (r≈0.0065/0.0085). Gears are centred at z=0.030. A compact drive servo (visual) sits left of shaft A at about `(-0.214, 0.085, 0.030)` with a coupling to the shaft. The rig was moved 60 mm left from the original draft layout so the parked thumb cannot graze the 31T gear.
- Gear yaws: rig drive gear (17T) yaw 0; rig driven gear (31T) yaw `174.193548387°`; when drive angle is θ1, driven angle = `yaw2 − (17/31)·θ1`. Handling gear initial yaw 0.
- Poly Haven decor (visual only, must not occlude the stations): red `metal_tool_chest` under the tooling plate as the pedestal/cabinet; `bench_vice_01` on the far-left/front edge; `plastic_crate_03` or `metal_toolbox` at far right/back; `adjustable_wrench` and `flathead_screwdriver` laid flat at front-left; optional `metal_toolbox` on lower shelf. Scale/position decor tastefully; keep the central stations clear.
- HDRI: `/assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr` (equirectangular, 1k). Use for environment lighting/reflections; darken/tint the background separately if needed for a focused lab look.

## Visual assets (all paths served at `/assets/...` by the backend)

- Hand articulated rig: `/assets/hand/web/hand_rig.glb` — 21 nodes, node names = bodies (`base`, `index1`..`index4`, `middle1`.., `ring1`.., `pinky1`.., `thumbmcp`, `thumb2`..`thumb4`). Root `base` must carry world mount: translation `[0,-0.03,0.17]` (in parent's frame) and quaternion from wxyz `[0.7071068,0.7071068,0,0]` (in Three.js xyzw `[0.7071068,0,0,0.7071068]`). For each body with a joint, set `node.quaternion.setFromAxisAngle(axis, q)` where `q = hand_qpos[qpos_adr]` (radians) and `axis`/`qpos_adr` come from `/assets/hand/hand_visual_manifest.json` (`parts[]`). Rest rotations identity; rotations compose down the hierarchy. PBR materials embedded.
  - Static fallback: `/assets/hand/web/hand_rest_mounted.glb` (already in workcell frame).
- Hand metadata: `/assets/hand/hand_visual_manifest.json`, `/assets/hand/hand_poses.json` (for optional pose gallery).
- Gears: `/assets/gears/gear_z17.glb`, `/assets/gears/gear_z31.glb` (units metres, bore along local +Z, centred at origin, PBR steel / phosphor bronze, named shell meshes). Apply `gears[name].p` and quaternion `gears[name].q` (wxyz) from each frame. For the rig gears, q is world orientation from MuJoCo (includes yaw). Three gear instances are visible: `rig_drive` (17T, steel), `rig_driven` (31T, bronze), `handling` (17T, steel).
- Gallery (optional link only): `/assets/gallery/index.html`; asset manifest `/assets/manifest.json`; credits `/assets/LICENSES.md`.

## Trajectory JSON

```json
{
  "schema": "bhl.trajectory.v1",
  "run_id": "meshing-20261225-...",
  "mode": "meshing",
  "title": "Transmission Verification · 17T → 31T",
  "subtitle": "Fixed-centre involute spur gear pair",
  "created_at": "2026-12-25T13:30:00+08:00",
  "duration_s": 11.0,
  "fps": 60,
  "physics": {
    "engine": "MuJoCo", "version": "3.8.1", "dt": 0.001, "integrator": "implicitfast",
    "solver": "Newton", "iterations": 80, "cone": "pyramidal", "sample_hz": 60
  },
  "stages": [
    {"id": "spin_up", "index": 1, "label": "Spin-up", "start_s": 0.0, "end_s": 2.5, "status": "pass", "detail": "Servo ramps to 0.80 rad/s with a controlled acceleration."},
    {"id": "engage", "index": 2, "label": "Tooth Engagement", "start_s": 2.5, "end_s": 4.5, "status": "pass", "detail": "..."},
    {"id": "steady", "index": 3, "label": "Steady Transmission", "start_s": 4.5, "end_s": 8.5, "status": "pass", "detail": "..."},
    {"id": "audit", "index": 4, "label": "Ratio Audit", "start_s": 8.5, "end_s": 11.0, "status": "pass", "detail": "..."}
  ],
  "events": [{"t": 2.1, "type": "engagement", "label": "First tooth contact"}],
  "camera_presets": [
    {"id": "overview", "label": "Workcell", "position": [-0.165, -0.39, 0.43], "target": [-0.065, 0.082, 0.038], "fov": 32},
    {"id": "mesh", "label": "Gear Mesh", "position": [-0.130, -0.115, 0.155], "target": [-0.156, 0.085, 0.033], "fov": 28},
    {"id": "rig", "label": "Test Rig", "position": [-0.085, -0.035, 0.19], "target": [-0.156, 0.085, 0.032], "fov": 30},
    {"id": "hand", "label": "Hand & Nest", "position": [0.20, -0.24, 0.28], "target": [0.012, 0.085, 0.045], "fov": 28}
  ],
  "frames": [
    {
      "t": 0.0,
      "stage": "spin_up",
      "hand_qpos": [0.0, "… 20 values (radians) …"],
      "gears": {
        "rig_drive": {"p": [-0.12, 0.085, 0.03], "q": [1.0, 0.0, 0.0, 0.0]},
        "rig_driven": {"p": [-0.072, 0.085, 0.03], "q": [0.05065, 0.0, 0.0, 0.99872]},
        "handling": {"p": [0.012, 0.078, 0.025], "q": [1.0, 0.0, 0.0, 0.0]}
      },
      "metrics": {
        "drive_angle_deg": 0.0, "driven_angle_deg": 0.0,
        "measured_ratio": null, "ratio_theoretical": -0.548387, "ratio_error_pct": null,
        "contact_force_n": 0.0, "ncon_gear": 0, "drive_speed_rad_s": 0.0, "driven_speed_rad_s": 0.0,
        "lift_mm": 0.0, "hand_contact_force_n": 0.0, "hand_ncon": 0, "slip_mm": 0.0, "grip_established": false
      }
    }
  ],
  "summary": {
    "verdict": "pass",
    "headline": "Measured transmission ratio −0.5485 vs −0.5484 theoretical",
    "metrics": {"ratio_measured": -0.5485, "ratio_theoretical": -0.548387, "ratio_error_pct": 0.02, "max_contact_force_n": 3.4, "mean_abs_penetration_mm": 0.0, "lift_mm": 0.0},
    "checks": [{"id": "ratio", "label": "Transmission ratio within 1%", "status": "pass", "value": "…"}]
  }
}
```

Notes:
- `q` is **wxyz** (MuJoCo order). Three.js `Quaternion.set(x,y,z,w)` needs reorder: `new THREE.Quaternion(q[1], q[2], q[3], q[0])`.
- `frames` are sampled at 60 Hz from the 1000 Hz physics trajectory. `metrics.measured_ratio` and `ratio_error_pct` may be `null` until the steady window; `lift_mm` and `hand_*` are meaningful in dexterity mode (in meshing mode, zeros).
- `hand_qpos` is always 20 values, ordered per `qpos_order` in `hand_poses.json` (index_1..index_4, middle_1..4, ring_1..4, pinky_1..4, thumb_mcp, thumb_2..4). Followers `*_4` mirror `*_3`.
- For dexterity mode, stages: `approach`, `pre_grasp`, `contact`, `lift`, `hold`, `release`, `retreat` (each with `id`, `index`, `label`, `start_s`, `end_s`, `status`, `detail`). `summary.verdict` may be `pass`, `partial`, or `fail`; the UI must render it literally. If the lift fails, show failure honestly.
- `events`: optional list; render ticks/markers on the timeline and brief toast callouts.
- `summary.checks[]`: rendered in the Evidence/Verification panel.
- Camera preset `id`s used by the UI: `overview`, `mesh`, `rig`, `hand` for meshing; `overview`, `hand`, `mesh` for dexterity. Also acceptable to add `hero`.

## `/api/meta` JSON

```json
{
  "app": {"name": "Bionic Hand Lab", "tagline": "Precision Dexterous Gear Assembly", "version": "0.2.0-p15", "engine": "MuJoCo 3.8.1"},
  "modes": [
    {"id": "meshing", "label": "Transmission Verification", "kicker": "Gear Meshing Test", "description": "..."},
    {"id": "dexterity", "label": "Hand Dexterity Test", "kicker": "Contact Grasp & Lift", "description": "..."}
  ],
  "acceptance": {
    "verdict": "FAIL",
    "scope": "Full V1.1 end-to-end assembly",
    "headline": "P0/P1 physics foundation verified; hand-only full assembly not achieved",
    "summary": "…",
    "passed": ["…"],
    "not_achieved": ["…"],
    "report_path": "/docs/ACCEPTANCE_REPORT.md"
  },
  "experiments": [
    {"name": "Timestep study", "rows": [{"dt_ms": 0.5, "ratio_measured": -0.5485, "ratio_error_pct": 0.03, "max_force_n": 3.5, "penetration_mm": 0.0, "stable": true}]}
  ],
  "links": [
    {"label": "Asset Gallery", "href": "/assets/gallery/index.html"},
    {"label": "Acceptance Report", "href": "/docs/ACCEPTANCE_REPORT.md"},
    {"label": "Physics Report", "href": "/docs/P0_PHYSICS_REPORT.md"}
  ],
  "attribution": "CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven assets (CC0) · gears generated parametrically in-house"
}
```

## Required UI content

- Brand: **BIONIC HAND LAB** / Precision Dexterous Gear Assembly. Visual identity: deep graphite/navy, warm amber + cyan accents, fine hairline borders, technical editorial typography, generous negative space. Should read like a high-end robotics product lab, not a generic admin dashboard.
- Mode switch (**three modes**: meshing, dexterity, p15; keys 1/2/3), stage rail with per-stage status and current highlight, large unobtrusive 3D stage, synchronized telemetry, charts, playback scrubber with stage markers, camera preset buttons, acceptance/evidence modal (P0/P1 FAIL and P1.5 PASS tabs), asset/credits info, keyboard shortcuts (space play/pause, R restart, 1/2/3 mode, C cycle camera, ? help).
- Must expose the **Acceptance FAIL** clearly (e.g. a compact chip "P0/P1 VERIFIED · V1.1 ASSEMBLY NOT CLAIMED" opening the Evidence modal). Never imply the hand assembled the gears in these runs.
- Responsive at 1440×900 and 1280×720; no horizontal scroll; canvas high-DPI capped at 2; no external CDN/fonts/network required.
- Playback must work from `/api/trajectory?mode=...`; if fetch fails, use bundled mock data so the UI still renders for design review, and display a small "offline preview" notice.

---

## P1.5 extension (mode `p15`)

- Trajectory: `GET /api/trajectory?mode=p15` (661 frames, 60 Hz, 11.0 s, schema `bhl.trajectory.v1`).
- `p15.fixture`: pin radius/top extended/top retracted/travel, guide-bore inner radius/radial clearance, pin mass/friction, gear bore diameter.
- `p15.states`: `IDLE, APPROACH, GRASP, VERIFY_GRASP, RETRACT_LOCATING_PIN, VERIFY_PIN_RELEASE, LIFT, VERIFY_FREE_CLEARANCE, FREE_TRANSPORT, VERIFY_TRANSPORT, P1.5_SUCCESS`.
- `p15.transitions[]`: `{t, state, detail}`; `events[]`: `{t, type, label}`.
- `stages[]`: 11 entries with `id, index, label, start_s, end_s, status, detail`.
- `acceptance`: `stage_scope` ("…no insertion"), `p15_verdict` ("pass"|"fail"), `full_v11_assembly` ("not_claimed"), `target_region {xy, z_range, xy_radius_mm}`.
- Frame additions (in addition to the P0/P1 keys): `state, phase, pin {qpos_mm, qvel_mm_s, ctrl_mm, body_z_mm, top_z_mm, travel_mm, retracted, extension_mm, contacts, force_n, up_force_n}, pin_ncon, pin_force_n, pin_up_force_n, nest_ncon, table_ncon, hub_bottom_mm, pin_top_mm, pin_clearance_mm, horizontal_offset_mm, target_distance_mm, target_region, grip_established, free_of_fixture, gear_speed_m_s`. `metrics` mirrors the main scalars.
- Camera presets: `overview`, `hand` ("Pin & Grasp"), `mesh` ("Fixture Detail"), `transport` ("Transfer Zone").
- `meta.p15`: `{available, verdict, headline, run_id, metrics, checks[], states[], transitions[], fixture, target_region, formal{passed,total,all_20_pass,trials[]}, failures{summary,cases[]}, geometry{before,after,measured,hand_vs_fixture_m}, video_path, poster_path, report_path}`.
- `meta.modes`: third entry `{id:"p15", label:"P1.5 · Retractable Pin", verdict:"pass"}`. Overall `meta.acceptance.verdict` remains `"FAIL"` for full V1.1; `meta.acceptance.p15_verdict` is `"PASS"`.
- UI must render the pin at the recorded pose (`frame.pin.qpos_mm` / `top_z_mm`), a fixed target-zone ring near `(0.021, 0.070)` m, P1.5 state/telemetry, and keep the full-V1.1 FAIL distinct from P1.5 PASS.
