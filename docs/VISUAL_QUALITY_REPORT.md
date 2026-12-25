# Visual Quality Report

> **UPDATE 2026-12-25 20:20 (P2 UI):** The UI was extended from three to **four modes** by web-engineer: `?mode=p2` adds the horizontal deployable stage/shaft-A visualization, 30 mm stage slide, P2 telemetry (offA, axis tilt, insertion depth, stage travel, seat/shaft contacts, hand clear), P2 state rail and **P2 PASS** evidence tab. P0/P1 FAIL and P1.5 PASS tabs are preserved. P3/P4 modes do not exist. Final build hash, screenshots and QA notes are recorded in the P2 section below / [docs/media/README.md](media/README.md); the top bar keeps P3/P4/full V1.1 not achieved (project PARTIAL).

## P2 UI addendum (2026-12-25 ~20:28)

**Final frozen P2 build** (`web/dist`):

| File | SHA-256 | Size |
|---|---|---|
| `web/dist/index.html` | `d86527799880c562729f1bb904ab0dfb9417f3238788652c4c5cce4083e3465f` | 12.4 KB |
| `web/dist/app/index-B4tjb2Vu.js` | `93ab0bf6b0102c9d1596b4a95e14be9ffe930268020b8ae47a4ca0abfc485b71` | 269,660 B |
| `web/dist/app/style-D5gVI8oj.css` | `1c142ba14dae28020db82e77687129b0cfb63cb0bf3a9c84dd1b84526698fb14` | 67,411 B |
| `web/dist/app/three-tcdWF5sV.js` | `b0814c371dbe7bc4c20798d28b2d8c5971e397de8e38ecdb798cda0d039aadce` | 541,611 B |

**P2 mode (`?mode=p2`, keyboard `4`)**:

- New 3D geometry from recorded frames: fixed stem, 80 g horizontal stage (seat + Ø5.0 mm tapered shaft + stepped Ø2.8→5.0 mm lead-in tip), shaft A labels; stage parked at x = 42.1 mm until ~t = 7.91 s, then slides 30 mm to x = 12.1 mm according to `stage.qpos_mm`; shaft A is visually separate from the P1.5 nest/retractable pin.
- Live telemetry cards: lift, insertion depth (with LOWERING state), stage travel (PARKED/DEPLOYED), offA, axis tilt, P2 contact force, seated/hand-clear; state rail 11 states; two charts (offA & axis tilt; stage travel & insertion depth) with alignment bands and deploy/insertion/release markers.
- Evidence modal: **P2 PASS** default tab in P2 mode, 10 checks, geometry/alignment table, 20/20 formal table, 5/5 fault table, explicit "single gear only — P3 second gear, phase/lock and P4 hand-driven meshing NOT achieved". P0/P1 FAIL and P1.5 PASS tabs remain reachable.
- Top bar: **`P1.5 + P2 PASS · V1.1: P3/P4 NOT ACHIEVED · PARTIAL`**; scope note repeats single-gear boundary.

**QA (lead smoke + captures, hardware GPU ANGLE/D3D11, 1440×900):**

- `?mode=p2&camera=mesh&paused=1&t=13.3`: mode=p2, modal=null, source=live, **0 console/page errors**; final still shows seated gear, 120 seat contacts, offA 0.07 mm, tilt 0.00°, hand clear.
- Evidence auto-opens P2 tab; modal scrollHeight 2910 / client 808; P2 evidence screenshots at scroll 0/700/1500/2102 captured.
- 1440×900 stills: grasp, flat lift, above shaft (stage parked), stage deployed, insertion, release, final, final overview, evidence ×4; 1280×720 responsive insertion captured.
- P2 demo video: 15 fps capture of recorded 60 Hz states, intro/outro cards, ≈47.8 s; `docs/media/p2-demo.mp4` + `p2-poster.jpg`.
- Web-engineer captured 20+ P2 checks in `web/screenshots/p2-*` including P1.5/P0/P1 evidence-tab accessibility checks and 1280×720; see [docs/media/README.md](media/README.md).
- One wording defect found during review ("Ø4.6 mm lead-in tip") was corrected to **Ø2.8 mm lead-in tip** (actual top radius 1.4 mm) and the build re-captured; final hash above is after the correction.

**Limitations:** P3/P4/V1.1 UI modes are not present (no backend runs; deliberately not fabricated). P2 camera framing sometimes lets the hand occlude the stage/shaft; the `Stage & Shaft` and `Shaft & Seat` presets expose it, and the final/released view is unobstructed. All visuals remain recorded-state playback, not prerendered animation.

**Project:** Bionic Hand Lab — P0/P1 milestone  
**Date:** 2026-12-25  
**Reviewer:** Lead (DSH), using the delivered Three.js UI rendered in Google Chrome and actual asset previews in the gallery.

---

## 1. Verdict

**Visual quality: PASS for the delivered P0/P1 scope.** The workcell reads as a high-end robotics product lab, not a primitive prototype: a real research-grade five-finger hand asset, machined bronze/steel involute gears, a dark anodised tooling plate, Poly Haven industrial props with real PBR maps, a workshop HDRI, and a restrained graphite/amber/cyan presentation layer. The main display assets are **not** generated from boxes/cylinders/spheres.

This report assesses visual and presentation quality only. It does not change the project acceptance verdict: full V1.1 assembly is **FAIL** (see [ACCEPTANCE_REPORT.md](ACCEPTANCE_REPORT.md)).

---

## 2. What is on screen

| Element | Source | Quality assessment |
|---|---|---|
| CRAFT five-finger hand | 21 STL meshes / 438,494 tris, 217,971 verts, CRAFT Hand MIT; articulated `hand_rig.glb` in UI | Real 3D-printed research hand: independent finger links, geared/proximal knuckles, tendon routing features, visible fasteners and wrist flange. Not a stylised or primitive hand. Materials assigned per link (gunmetal, satin titanium, graphite polymer, orange anodised accent, soft black rubber pads). |
| 17T / 31T gears | In-house parametric CAD, involute m=2 α=20°, hubs, spokes, lightening windows, tip chamfers; GLB PBR | True gear silhouettes with curved involute flanks, root fillets, bevels, hubs and windows; steel 17T and phosphor-bronze 31T read as machined precision parts. No cylinder-substitute gear. |
| Workcell | Procedural Three.js set: tooling plate, plinth, shafts/washers, drive servo, handling pedestal/pin, gantry/mount, decals | Purpose-built precision assembly vignette; rivets/bolts, machined edge highlights, engraved station text, light pools, contact shadows. Complements rather than replaces the professional assets. |
| Industrial decor | Poly Haven CC0: `metal_tool_chest` (base cabinet), `bench_vice_01` (far left), `plastic_crate_03` / `metal_toolbox` (rear right), `adjustable_wrench`, `flathead_screwdriver` | High-detail photogrammetry/PBR models with 1k diffuse/normal/ARM maps. Weathered industrial look is deliberately used at the perimeter to frame the pristine assembly tooling. |
| Environment light | Poly Haven `aerodynamics_workshop` 1k HDR (CC0) | Warm key and cool workshop fill; gives convincing metal reflections and a coherent industrial lab context without external CDN. |
| Typography & HUD | System fonts (Bahnschrift / Segoe UI / Consolas style), custom CSS; editorial display title, mono telemetry, hairlines | Strong hierarchy: italic serif-style “Verification/Test” accent, compact data blocks, two-column telemetry cards, angle/force charts, stage timeline with event ticks, clear PASS / PARTIAL / FAIL chips. |
| Evidence panel | HTML/CSS modal fed by `/api/meta` and trajectory summary | Prominent **FAIL / NOT ACHIEVED** headline, scope warning banner, passed vs not-achieved lists, key metrics, links to reports. The limitation is impossible to miss. |

---

## 3. Evidence — final screenshots

The images in [`docs/media/`](media/) are captures of the shipped app populated from the recorded MuJoCo runs. They were taken at 1440×900 (with 1280×720 responsive checks) after the camera/label corrections described in §4.

| Screenshot | What it shows |
|---|---|
| [`ui-meshing-1440.png`](media/ui-meshing-1440.png) | Transmission Verification — Gear Mesh camera: 17T steel pinion driving 31T bronze gear on the BHL RIG-01 plinth, live angle/ratio/force telemetry |
| [`ui-meshing-overview-1440.png`](media/ui-meshing-overview-1440.png) | Whole workcell: rig on the left, CRAFT hand on the right, tooling plate, tool chest, vice, crate and HDRI context |
| [`ui-dexterity-1440.png`](media/ui-dexterity-1440.png) | Hand Dexterity — Grasp Close-up: three pads wrapped around the lifted 17T gear, locating pedestal glowing beneath, lift/contact telemetry |
| [`ui-dexterity-front-1440.png`](media/ui-dexterity-front-1440.png) | Front Detail: lifted gear suspended above the arbor, hand behind; shows the partial verdict and pin limitation in the header |
| [`ui-evidence-1440.png`](media/ui-evidence-1440.png) | Evidence & Acceptance modal — FAIL verdict, P0/P1 passed items and not-achieved list |
| `ui-meshing-1280.png`, `ui-dexterity-1280.png` | 1280×720 responsiveness checks |
| [`bionic-hand-lab-demo.mp4`](media/bionic-hand-lab-demo.mp4) | ≈45 s P0/P1 demo video (intro card → transmission → hand lift → evidence → outro card) |

The asset-side evidence is in [`assets/gallery/index.html`](../assets/gallery/index.html): 45 local gallery items including 6 actual glTF renders, an HDRI tone-map, a PBR map sheet, hand/gear previews, and candidate comparison sheets. The gallery opens standalone over `file://`.

![Hand preview](../assets/hand/hand_preview.png)

*CRAFT hand preview generated from the actual mesh at rest. The Three.js view shows the articulated, PBR-material version.*

![Gear verification plate](../assets/gears/gear_geometry_verification.png)

*Gear geometry verification plate (2400×1540): involute profiles, mesh phase, measured geometry and collision-study summary.*

---

## 4. Visual QA findings and fixes

The following issues were observed in actual rendered captures and corrected before the final build:

1. **Dexterity cameras were blocked by the wrist/forearm or by the curled fingers.** The first draft placed “Grasp Close-up” and “Front Detail” on the −Y side or too close to the mount axis; the wrist filled the frame. A second pass (front/low at ~0.14 m) showed the fingers, but the four curled pads occluded the lifted gear. Over a dozen stations were tested with the live build; the final close-ups look from the upper-right/back past the fingertips: Grasp Close-up `[0.20, −0.05, 0.23] → [0.012, 0.084, 0.036]` (fov 27) and Front Detail `[0.16, −0.12, 0.21] → [0.012, 0.084, 0.036]` (fov 27). The 17T gear, orange thumb pad, silver finger pads and arbor pedestal are all visible.
2. **Meshing close-up was clipped.** The first Gear Mesh camera sat ~0.10 m from the gear centres, so the 31T gear filled the viewport and clipped. Moved to ~0.24 m at `[−0.130, −0.115, 0.155]`, showing both gears, the meshing zone and the drive servo.
3. **Rig vs hand collision (physics + visual).** The originally planned rig at x=−0.120/−0.072 m put the parked CRAFT thumb inside the 31T gear; the workcell was moved 60 mm left to x=−0.180/−0.132 m and the tooling plate was extended to x=−0.235 m. This cleared both the physics contact and the visual composition.
4. **Station callouts overlapped the headline in close-ups.** The floating callouts were reviewed in each camera; the dexterity close-up callout was removed and remaining callouts are shown only in views where they do not collide with the display title, subtitle or telemetry.
5. **Vite bundle vs repo asset path collision.** Built JS/CSS use `/app/...` (`assetsDir: 'app'`) while runtime data/models/HDRI stay under `/assets/...`; verified `/` and all chunks return 200 from the backend.
6. **Hero framing.** The overview auto-frame shows the rig, handling nest and hand together. The dexterity overview uses a high front-left station `[0.30, −0.34, 0.40] → [−0.02, 0.09, 0.05]`; the meshing overview is auto-fitted along the preset ray so the whole workcell and decor fit. Both keep the stations readable and the hand as foreground context without losing the rig.
7. **Boot veil captured in one QA still.** A first 1440px dexterity capture caught the 100 % boot overlay under SwiftShader; the capture tool now waits for `#boot[hidden]` before taking a still. All delivered stills and the video show the settled UI.

---

## 5. Honest visual limitations

- **CRAFT is a research hand, not a consumer product.** Its 3D-printed brackets, exposed tendons/servo horns and blocky wrist flange are authentic to the open-source hardware. It is not a painted humanoid skin or a commercial glossy bionic prosthetic. The material treatment (gunmetal/titanium/orange) elevates it, but the underlying geometry is the real CRAFT asset.
- **No UV texture maps on the hand.** The original hand is STL; the GLB uses PBR metallic/roughness factors and smooth normals, not baked textures. Micro-scratches/normal detail are therefore limited to geometry detail and lighting.
- **Gear materials are procedural PBR factors** (metallic/roughness), not photographic textures. Geometry is the main fidelity contributor; the bronze 31T and steel 17T read correctly under the HDRI.
- **Poly Haven decor is intentionally weathered** (tool chest, vice, crate) while the assembly tooling is clean. This contrast is a design choice; it is not a sterile white-room lab.
- **Procedural workcell environment** (plate, plinth, servo, labels) is built for this lab and is not a third-party industrial machine asset. Main display assets (hand, gears, decor, HDRI) remain professional/licensed.
- **Static screenshots and the 1440×900/15 fps video** do not demonstrate motion blur or temporal anti-aliasing. Final media was captured in headless Chrome on the local NVIDIA GeForce RTX 5050 via ANGLE/D3D11 (≈70–85 ms per 1280×720 screenshot; the forced-SwiftShader fallback was ≈2.7 s/frame and was only used for early layout QA). This is a recorded-state playback, not a benchmark of a live 1 kHz simulation front end; no formal FPS profiling or high-refresh test was performed. The scene uses capped DPR, selective shadows and a single 8 MB hand GLB.
- **No audio narration** in the demo video; captions/labels are in the UI and intro/outro cards.

---

## 6. Compliance against brief §2.6

| Requirement | Result |
|---|---|
| Avoid primitive-assembly look for hand/fingers/gears/workbench | PASS — CRAFT STL hand, parametric involute gears, Poly Haven industrial props/HDRI; primitives only for auxiliary fixture elements/collision bodies |
| Natural finger proportions | PASS — inherited from CRAFT human-scale five-finger geometry |
| True gear tooth form | PASS — involute flanks, root fillet, tip chamfer, hub/windows; verified in [GEAR_GEOMETRY_AUDIT.md](GEAR_GEOMETRY_AUDIT.md) |
| Materials present / not plastic-looking metal | PASS — HDRI + metallic-roughness PBR for steel, bronze, anodised orange, gunmetal |
| Correct scale / no visible mismatch | PASS — all in metres; hand 0.16 m-scale, 17T Ø38 mm, 31T Ø66 mm, 48.000 mm centres; verified via contact and geometry |
| No missing textures | PASS for Poly Haven assets (1k maps); N/A for STL-derived hand/gear (no source UVs) — disclosed |
| Visual vs collision alignment | PASS — capsule/pad proxies validated against meshes; convex tooth pieces generated from the same profiles. Note visual tip chamfer is not in the collision hull (conservative; documented) |
| Asset gallery with actual visuals, not URLs only | PASS — 45-item self-contained gallery; contact sheets, real renders and comparison images |

---

## 7. Recommended visual improvements (not blockers)

1. Add a baked normal/roughness texture pass for the hand (e.g. procedural triplanar grunge) while preserving the source geometry, to break up the large flat PBR surfaces.
2. Add a subtle depth-of-field/bloom pass (EffectComposer) for close-ups; currently avoided for headless reliability and frame-time safety.
3. Add an in-scene “assembly station” shaft/funnel once insertion is implemented, and record a real assembly video to replace the current P0/P1 demo.
4. Add multilingual captions (Chinese/English) if the demo is presented to a bilingual audience.

---

## 8. P1.5 addendum — retractable locating pin mode

The existing Three.js app was extended (not rebuilt) with a third mode **P1.5 · Retractable Pin**. Build frozen 2026-12-25 19:03:08, `web/dist/index.html` SHA-256 `38ca5fc942605d3c549ee664ff58394d6fe0915f4b2d00e8e281c8f7a02b2b4f`; `/app/index-C19MbFQx.js` (208 KB). P0/P1 modes and their historical screenshots/video remain unchanged.

### 8.1 What was added

- **Moving pin, derived from physics state only.** The previous static pin was replaced in the Three.js handling nest by a separate steel pin body whose top follows the recorded `pin.top_z_mm` per frame (28.0 → 16.0 mm). The pedestal is rendered as an annular guide ring with a central bore; a `pin-cue` label appears only during retraction. A low-angle QA probe confirmed the bore is visually open at full retract with no pin stub above the retracted position.
- **Target/transfer zone.** A fixed amber dashed ring + plate annotation at `(0.021, 0.070)` m marks the P1.5 transfer zone; the gear is held above it in the final hold.
- **11-state stage rail** (IDLE → APPROACH → GRASP → VERIFY_GRASP → RETRACT_LOCATING_PIN → VERIFY_PIN_RELEASE → LIFT → VERIFY_FREE_CLEARANCE → FREE_TRANSPORT → VERIFY_TRANSPORT → P1.5_SUCCESS) with per-state PASS highlight; current state range shown in the dock and telemetry.
- **P1.5 telemetry**: gear lift (hand-only), pin travel + top z + extension state, pin up-force, pin clearance, target distance, hand/pin/nest/table contacts, grip, free-of-fixture, scope note. Two charts: pin travel/lift vs t; hand force + pin up-force vs t, with retract (3.85–4.96 s) and hold (9.41–10.41 s) bands.
- **Evidence tabs**: P1.5 PASS panel (11 checks, geometry before→after→measured, pin-force cards, 20/20 formal table, 5/5 fault table, 6 limits, links) and the preserved P0/P1 FAIL panel (historical runs). The top status chip still reads **P0/P1 VERIFIED · V1.1 ASSEMBLY: NOT ACHIEVED · FAIL** in every mode; the P1.5 tab/panel states explicitly that P1.5 PASS does not change the full-V1.1 verdict.
- **About/Help** updated for P1.5; keyboard `3` selects P1.5; cameras `overview`, `hand` (Pin & Grasp), `mesh` (Fixture Detail), `transport` (Transfer Zone); `?mode=p15&t=…&camera=…&paused=1&evidence=1&tab=p15|p01` deep links; offline procedural mock updated with P1.5 sample.

### 8.2 Reviewed P1.5 stills (from the frozen build)

| Evidence state | Still |
|---|---|
| Initial / grasp, pin extended | [p15-grasp-pin-extended-1440.png](media/p15-grasp-pin-extended-1440.png), [overview](media/p15-overview-grasp-1440.png) |
| Pin mid-retract | [p15-pin-retracting-1440.png](media/p15-pin-retracting-1440.png) |
| Pin fully retracted, gear still held | [p15-pin-retracted-1440.png](media/p15-pin-retracted-1440.png) |
| Hand-only free lift peak | [p15-free-lift-1440.png](media/p15-free-lift-1440.png), [overview](media/p15-overview-lift-1440.png) |
| Free transport hold | [p15-transport-hold-1440.png](media/p15-transport-hold-1440.png), [overview](media/p15-overview-hold-1440.png) |
| Evidence | [P1.5 PASS](media/p15-evidence-1440.png), [geometry](media/p15-evidence-geometry-1440.png), [20 trials](media/p15-evidence-20trials-1440.png), [faults](media/p15-evidence-faults-1440.png), [P0/P1 FAIL tab](media/p15-evidence-p01-fail-1440.png) |
| Responsive | [1280 overview](media/p15-overview-1280.png), [1280 hand](media/p15-hold-1280.png), [1280 evidence](media/p15-evidence-1280.png) |

Checks: all 1440×900 and 1280×720 layouts have no horizontal overflow; 0 console/page errors in live and offline-mock runs; three modes switch cleanly from the frozen build; the pin retracts at the recorded times and stays retracted through the final hold; the transfer ring and pin cue are legible; the evidence tabs are clickable and Esc closes the modal. The top status chip keeps full V1.1 FAIL distinct from P1.5 PASS.

### 8.3 P1.5 visual limitations

- The browser renders recorded MuJoCo state; the pin/gear/hand are **not** live-simulated in Three.js. Pin motion is a rigid visual body driven by `pin.top_z_mm`, not a browser-side servomechanism.
- The transfer ring, plate annotations and retraction cue are presentation overlays derived from recorded state/target-region values. The target zone is a **held** transfer area; there is no receiver/shaft or placement animation because no insertion/placement exists.
- At 1280×720 the P1.5 telemetry is tall, so the secondary scope line and per-row stage ranges are hidden to fit; the full scope/limits remain in the Evidence panel and rail. Below 1024 px the layout switches to an overlay and hides the small pin cue.
- The P0/P1 evidence modal gained a tab header and a baseline-runs block when opened from P1.5; its FAIL content remains intact. Stills/video from the P0/P1 build do not show the new tabs; that is expected for preserved media.
- P1.5 demo video is silent (like P0/P1) and 47.8 s; intro/outro are static cards, the 39 s body is recorded UI. No motion blur/temporal AA or FPS benchmark is claimed.
