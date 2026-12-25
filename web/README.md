# Bionic Hand Lab — Web Presentation

High-end Three.js product showcase for the **Bionic Hand Lab** P0/P1/P1.5/P2 verification workcell.
It plays back recorded MuJoCo trajectories for four experiments:

| Mode | Experiment | Scope |
|---|---|---|
| `meshing` | **Transmission Verification** — Gear Meshing Test Rig (17T → 31T, 48.000 mm centres, velocity-servoed drive, free 31T wheel) | Fixed-centre test rig only — **not** hand-driven |
| `dexterity` | **Hand Dexterity Test** — CRAFT five-finger hand, contact grasp & arbor-guided lift of a 17T gear on a locating nest | **partial** — gear lifted ≈6.9 mm while the locating pin remains engaged; not a free lift, transport or assembly |
| `p15` | **P1.5 · Retractable Pin** — fixture recovery: 30 g locating pin on a real Z slide retracts 12 mm after `VERIFY_GRASP`; hand-only free lift + held free transport to a fixed transfer zone | **PASS for P1.5 scope only** — fixture recovery / free lift / transfer hold; **not** insertion, second gear, lock or hand-driven meshing |
| `p2` | **P2 · Single-Gear Insertion** — flat free lift, contact-free 30 mm stage deployment, hand-driven lowering onto Ø5.0 mm shaft A (8.5 mm engagement), seating, release and independent retention | **PASS for P2 scope only** — single-gear insertion on shaft A; **not** second gear, phase alignment, lock, hand-driven meshing or full V1.1 |

> **Scope honesty:** full V1.1 end-to-end hand-only assembly is **not claimed**. The UI
> states this in the persistent status chip (`P1.5 + P2 PASS · V1.1: P3/P4 NOT ACHIEVED · PARTIAL`),
> the left-rail scope note, and the **Evidence & Acceptance** tabs (P0/P1 **FAIL**, P1.5 **PASS**,
> P2 **PASS**; overall verdict remains FAIL / PARTIAL).
> The dexterity verdict is rendered literally from the backend (`partial`), and its
> `free_lift` / `transport` checks are shown as `not_achieved`. P1.5 is a **PASS** for its
> own scope (mode chip + P1.5 evidence tab), and P2 is a **PASS** for single-gear insertion
> (mode chip + P2 evidence tab), but the top-level status chip shows **PARTIAL / P3/P4 NOT
> ACHIEVED**, and the P0/P1 evidence tab continues to report the overall **FAIL** verdict.
> P1.5's held transfer zone is **not** placement or insertion; P2 is **not** a second-gear
> assembly, lock or hand-driven meshing.

---

## Run it

Requirements: Node 18+ (built/tested on Node 26), npm, a WebGL 2 browser. No CDN, no
external fonts, no external network requests.

```powershell
cd web
npm install            # three + vite (+ playwright-core for the QA screenshot tool)

# Production build (output → web/dist; bundle under /app/... — see note below)
npm run build

# ── Option A: the real backend (authoritative recorded data) ──
# FastAPI at http://127.0.0.1:8765 serves web/dist at "/" and /api + /assets + /docs.
# Just start the backend, then open http://127.0.0.1:8765/
# (web/dist is already built and served live.)

# ── Option B: offline preview server (bundled sample trajectories) ──
npm run mock           # http://127.0.0.1:8788  (dist + ../assets + ../docs + x-bhl-mock API)

# ── Option C: Vite dev server (proxies /api, /assets, /docs → 127.0.0.1:8765) ──
npm run dev            # http://127.0.0.1:5173
#   BHL_API_URL=http://127.0.0.1:8788 npm run dev  → proxy to the offline preview server

# QA screenshots (Playwright Core + system Chrome; see tools/screenshots.mjs)
npm run shots -- --base http://127.0.0.1:8765
```

### Build output (frozen for capture)

- Built **2026-12-25 20:24:41** (`npm run build`, Vite 5.4.21) — P2 release (app version `0.3.0-p2`)
- `web/dist/index.html` — SHA-256 `D86527799880C562729F1BB904AB0DFB9417F3238788652C4C5CCE4083E3465F`
- Bundle: `/app/index-B4tjb2Vu.js`, `/app/style-D5gVI8oj.css`, `/app/three-tcdWF5sV.js`, `/favicon.svg`
- `dist/index.html` references **`/app/...`** (never `/assets/...`)

> **Why `assetsDir: 'app'`?** The FastAPI backend mounts the repository `assets/`
> directory at `/assets`. Vite's default `assetsDir: 'assets'` would emit
> `/assets/index-*.js` and collide with that mount (404). The bundle therefore goes to
> `/app/`; runtime data/asset URLs remain `/assets/...` exactly as required by
> `docs/DATA_CONTRACT.md`.

---

## Architecture

```
web/
├─ index.html              semantic shell: rail, topbar, hero, telemetry mount, dock, boot veil, modal root
├─ vite.config.js          assetsDir:'app', dev proxy /api+/assets+/docs → backend, single CSS file
├─ public/favicon.svg      local gear-mark favicon
├─ src/
│  ├─ main.js              app controller: boot, data→UI binding, playback clock, scrubbing,
│  │                       keyboard, modals, URL/hook QA surface, timeline, camera chip state
│  ├─ scene.js             Three.js workcell: renderer/lights/HDRI, machined plate + decals + bolts,
│  │                       rig plinth/shafts/washers/bearings/servo/coupling, handling nest + arbor,
│  │                       overhead gantry/wrist clamp, CRAFT hand posing, 3 gear instances,
│  │                       Poly Haven decor, camera presets + orbit + tween + overview fit,
│  │                       projected station labels, soft-shadow/contact-shadow grounding
│  ├─ data.js              same-origin fetch with timeouts + per-resource fallback + tolerant
│  │                       normalisation (missing fields, nulls, stage/event/preset defaults)
│  ├─ mock.js              bundled illustrative trajectories + fallback /api/meta (offline only)
│  ├─ layout.js            workcell constants (moved rig, plate, nest, mount), fallback presets,
│  │                       embedded hand-part pose table, station-label definitions
│  ├─ chart.js             dependency-free dual-trace SVG chart (stage bands, events, live clip,
│  │                       cursor + dots; shared degree scale / dual lift+force scale)
│  ├─ modals.js            Evidence & Acceptance, About & Assets, Help dialog content
│  ├─ util.js              formatting, escaping, status/tones, inline icons, stage palette
│  └─ styles.css           full editorial design system + responsive/height breakpoints + motion
├─ tools/
│  ├─ mock-server.mjs      offline preview server (port 8788) — dist + repo assets/docs + mock API
│  ├─ screenshots.mjs      Playwright Core + system Chrome QA/capture harness
│  ├─ probe-cams.mjs       camera-composition probe utility (used during visual QA)
│  └─ probe-grasp.mjs      grasp close-up probe utility
├─ screenshots/            final QA captures (see below)
├─ dist/                   production build served by FastAPI
└─ package.json            scripts: dev, build, mock, preview, shots
```

### Data flow

1. `main.js` starts `loadWorkcellData()` and `createStage()` in parallel behind the boot veil.
2. `loadWorkcellData()` fetches `/api/meta`, `/api/trajectory?mode=meshing`, `/api/trajectory?mode=dexterity`, `/api/trajectory?mode=p15`
   in parallel (timeouts: meta 4.5 s, trajectories 7 s). Every resource falls back independently to
   the bundled sample; the per-mode provenance is tracked so the telemetry panel flags only the
   pane that is illustrative. The response header `x-bhl-mock: 1` (offline preview server) marks data
   as preview; real backend responses are `LIVE · RECORDED`.
3. `normalizeTrajectory()` accepts both nested `frame.metrics.*` and legacy top-level metric fields,
   `measured_ratio` / `ratio_slope`, missing gears (home transforms), missing/null numeric fields,
   missing/partial stages, events, camera presets and summary checks. The raw payload is kept in
   `traj.raw`; the normalised structure is what the UI consumes.
4. `setMode()` resets time, rebuilds mode switch / hero / stage rail / camera chips / telemetry /
   chart / timeline and applies the trajectory's presets to the stage. Both modes are preloaded, so
   switching is instant and offline.
5. Playback clock: `requestAnimationFrame` with `dt` clamped to 0.1 s; advances `t` by `dt × speed`
   only while playing, not scrubbing and no modal open. Loop wraps at duration; non-loop stops at
   the end. `visibilitychange` resets the clock so a hidden tab never jumps.
6. Each rendered tick samples the recorded trajectory at `t`:
   - **hand qpos** → linear interpolation between adjacent 60 Hz frames → per-node
     `quaternion.setFromAxisAngle(axis, q)` (axis / `qpos_adr` from `hand_visual_manifest.json`,
     embedded fallback table in `layout.js`); root `base` carries the mount
     `[0,−0.03,0.17]` / wxyz `[0.7071,0.7071,0,0]` → Three `(x,y,z,w)=(0.7071,0,0,0.7071)`.
   - **gears** → position lerp + quaternion **slerp** (frame `q` is wxyz → three `(q1,q2,q3,q0)`),
     for `rig_drive`, `rig_driven`, `handling`.
   - telemetry/chart/stage text use the **recorded frame** at or before `t` (no invented values);
     only pose interpolation is continuous.
7. Keyboard, timeline scrubbing, stage-rail jumps, camera chips, speed/loop, evidence/about/help
   and URL/hook overrides all funnel through the same `state.t` / `renderTick()` path.
8. **P1.5 extras:** frame records carry `state`, `pin{qpos_mm, qvel_mm_s, ctrl_mm, body_z_mm, top_z_mm, travel_mm,
   retracted, extension_mm, contacts, force_n, up_force_n}`, contact counts (`hand_ncon`, `pin_ncon`, `nest_ncon`,
   `table_ncon`), forces (`hand_contact_force_n`, `pin_force_n`, `pin_up_force_n`), `lift_mm`, `hub_bottom_mm`,
   `pin_top_mm`, `pin_clearance_mm`, `horizontal_offset_mm`, `target_distance_mm`, `target_region` flags,
   `grip_established`, `free_of_fixture`, `gear_speed_m_s` and `metrics`. P1.5 frames have no `stage` field —
   normalisation derives the stage from `state` (stage ids are the 11 state names); `t`, `hand_qpos` and
   `gears.handling` (free 6-DOF body) are read exactly as recorded. The moving pin follows the interpolated
   recorded `pin.top_z_mm` (never a fixed animation); P0/P1 frames have no pin record → pin stays extended at 28 mm.
   `p15` metadata (target region, fixture, checks, states, transitions) and the top-level `meta.p15` evidence
   object (formal trials, fault cases, geometry before/after, pin-force analysis) are passed through to the UI.

### 3D stage

- **Frame:** geometry is authored in the contract's **+Z-up metres** frame inside a `world` group
  rotated −90° about X, so the camera can use a conventional Y-up orbit controller. Camera presets
  and light positions are converted with `(x, y, z) → (x, z, −y)`; gear/hand transforms are applied
  in the contract frame directly.
- **Workcell (in-house procedural Three.js):**
  - machined dark tooling plate `x∈[−0.235, 0.130]`, `y∈[−0.015, 0.195]`, 18 mm thick, rounded
    edge, brushed roughness map, perimeter hex bolts, an amber edge light;
  - 2048 px plate decal: 10 mm grid, ruler ticks, mesh-zone ellipse, station rings/crosshairs,
    `C–C 48.000 mm` dimension line, station labels, `BHL / RIG–01` title block, scale bar, axes;
  - transmission rig relocated to **A = (−0.180, 0.085)**, **B = (−0.132, 0.085)** (48.000 mm),
    plinth **(−0.156, 0.085)** spanning x[−0.194,−0.118] y[0.048,0.122] z[0,0.020], anodised inlay,
    front badge, amber band, bearing seats, thrust washers, steel shafts, chamfered caps;
  - drive servo left of shaft A (−0.214, 0.085): graphite can with ribs, dark rear cap, **orange
    anodised accent ring + emissive lip**, front boss, shaft coupling with orange band, cable loom;
  - handling nest at **(0.012, 0.078)**: dark flange + 4 bolts, amber-anodised pedestal r=0.0095
    z=0.003–0.017, steel **locating pin r=0.0024, z=0.018–0.028** (visible through the 17T bore;
    at the recorded 8.55 mm lift peak the pin still engages the hub, matching the physics);
  - overhead gantry: back-right column (0.112, 0.178) with flange/bolts/amber band, steel joints,
    cantilever boom, drop-rod with amber collar, wrist clamp with saddle + side jaws + bolts;
    column height 0.19 m so the whole gantry stays in the overview frame;
  - lower shelf/plinth at z=−0.22, dark matte floor, baked radial contact-shadow blobs, fog
    (exp², 0.62) blending into the CSS graphite backdrop.
- **Poly Haven decor (local GLTF + textures):** closed red `metal_tool_chest` as the pedestal
  cabinet under the plate (centred x=−0.08; lid rotated shut, floating lid hinge hidden),
  `bench_vice_01` far-left/front, `plastic_crate_03` far-right/back, `adjustable_wrench` +
  `flathead_screwdriver` laid flat at front-left on the shelf. Placement is bounds-driven
  (`Box3`) so no hard-coded model axes leak into the scene.
- **HDRI / PBR / rendering:** `RGBELoader` loads
  `/assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr` → PMREM environment (`environmentIntensity 0.44`);
  ACES Filmic tone mapping (exposure 0.96); PCF soft shadows from a warm-neutral key light
  (2048² map, tight ±0.46 m frustum), cyan rim, cool fill, low warm bounce + station point lights;
  `castShadow` only on hand, gears, workcell fixtures and decor; DPR capped at 2.
- **Fallbacks:** hand → `hand_rest_mounted.glb` → no hand; gears → procedural fallback gear;
  HDRI → lights only; decor items fail independently; WebGL init failure shows a stage fallback
  card while telemetry/charts/evidence remain live.
- **Grounding:** directional soft shadows + contact-shadow blobs + shelf/floor/fog + emissive
  station rings, all local.

### P1.5 · Retractable locating pin (third mode)

- **Annular guide + moving pin (all modes, one physical fixture):** the handling pedestal was rebuilt
  as an orange-anodised body with a **dark annular guide ring** (top z = 18 mm, outer r = 10.1 mm)
  around a **Ø7.2 mm central bore** (inner r = 3.6 mm, floor z = 5.5 mm, steel mouth rim, two guide
  set-screw marks). The locating pin is a **separate steel body** on a `pinGroup` (Ø4.8 mm, 10 mm
  long, chamfered tip, wear band, groove): `pinGroup.position.z = clamp(pin.top_z_mm/1000, 5.5 mm,
  28.5 mm) − 10 mm`, sampled per frame from the recorded P1.5 `pin.top_z_mm` (interpolated between
  60 Hz frames). Extended: 18 → 28 mm (t = 0, grasp/verify); retracting from t ≈ 3.92 s; fully
  retracted top 15.99 mm (inside the bore, 2 mm below the ring top) by ≈ 4.45 s — verified by a
  low-angle probe: no pin is visible above the retracted position, the bore is open, and the gear
  hub remains suspended by the hand. In meshing/dexterity frames there is no pin record → the pin
  remains extended at 28 mm (arbor-guided dexterity lift / parked meshing observation).
- **Handling gear** remains a free body: its pose comes only from `frame.gears.handling` (position
  lerp + quaternion slerp). No object pose is invented; the moving pin never drags the gear.
- **P1.5 transfer zone** (`p15Group`, visible only in `p15` mode): amber dashed ring (r ≈ 8.3 mm,
  20 arcs) + outer faint ring + crosshair ticks + centre dot at the recorded target
  `(0.0228, 0.0652)` m on the plate; an on-plate annotation plane labels **“P1.5 TRANSFER ZONE”**
  (`Ø16 mm target · z 30–41 mm · held free — NOT insertion`) and **“RETRACTABLE LOCATING PIN ↓”**
  (`Ø4.8 mm · 12.0 mm stroke · guide bore Ø7.2 · top 28 → 16 mm`) with dashed leaders to the nest /
  target. The held gear sits above/inside this ring at t ≈ 10.2 s.
- **Live pin cue** (`#labels .pin-cue`, DOM anchored to the 3D pin / gear): amber `↓ PIN RETRACTING ·
  x.xx mm` during retract, mint `✓ PIN CLEAR · 0 contacts · travel … mm` during
  `VERIFY_PIN_RELEASE`, and mint `✓ FREE HOLD · target err x.xx mm` during transport hold; hidden
  outside those states. Station labels for P1.5: overview `RETRACTABLE PIN · 17T NEST` +
  `CRAFT HAND`; transport camera `P1.5 TRANSFER ZONE` (+ the live free-hold cue). Close-ups keep
  labels off (see below).
- **P1.5 telemetry:** PASS verdict + headline; scope line *“Held transfer hold only — NOT insertion,
  2nd gear, lock or hand-driven meshing”*; primary **gear lift** (live mm; peak 14.83 / hold mean
  12.77) and **pin travel** (live mm of 12.0; `extended` → `retracting` → `retracted` hint; sub
  `top 27.98 mm · ext 11.98 mm`); tiles **pin up-force** (live N; sub retract-window max 0.048 N),
  **pin clearance** (live mm; sub free ≥ 0 · hold min +13.59 mm), **target distance** (live mm; sub
  hold max ≤ 3.16 mm), **free of fixture** (`FREE` / `HELD`; sub `nest n · pin n · table n`); contact
  ledger chips `HAND n · force`, `PIN n · force`, `NEST / TABLE`, `GRIP YES/OPEN`, `STROKE 12.02 mm`,
  `FORMAL 20/20`, `HOLD 1.0 s`; state block `State kk / 11 · STATE_ID` + label + detail + range.
  All live values are read from the recorded frame at/before `t`; the run-level key metrics come
  from `trajectory.summary.metrics` / `meta.p15.metrics`.
- **P1.5 charts (`mountP15Chart`)**: two compact 300×76 SVG charts stacked in the telemetry panel,
  sharing the same timing language:
  1. **Pin travel & lift** (mm, shared 0–16 mm scale): amber pin travel (0 → 12.02 mm) and cyan gear
     lift (peak 14.83 mm).
  2. **Contact forces**: cyan hand contact force (N, left axis) and amber upward pin force (mN,
     right axis 0–100 mN; max 0.048 N = 48 mN) — makes the negligible pin up-force visible without
     hiding the hand force.
  Both mark the recorded **retract window 3.85–4.96 s** (amber band, `RETRACT`) and **hold window
  9.41–10.41 s** (cyan band, `HOLD`), stage colour bands, event diamonds, a live clip-path reveal and
  cursor dots. X ticks 0/4/8/11 s.
- **P1.5 stage rail / timeline / dock:** all **11 states** (`IDLE → APPROACH → GRASP → VERIFY_GRASP →
  RETRACT_LOCATING_PIN → VERIFY_PIN_RELEASE → LIFT → VERIFY_FREE_CLEARANCE → FREE_TRANSPORT →
  VERIFY_TRANSPORT → P1.5_SUCCESS`), PASS nodes, click-to-jump; 11-colour timeline segments with 8
  event diamonds (`VERIFY_GRASP PASS`, pin released, free-lift verified, P1.5 SUCCESS) and hover
  tooltips; event toasts on playback crossing. On p15 the rail uses compact stage rows (no per-row
  time ranges — the active state range is shown in telemetry/dock) so all 11 states and 3 mode
  cards fit at 1440×900 and 1280×720.
- **Evidence & Acceptance modal — tabs:** `P0 / P1 evidence` (FAIL) and `P1.5 · Retractable locating
  pin` (PASS). Default tab: `p15` when the current mode is P1.5, otherwise `p01`; override with
  `&tab=p15` / `&tab=p01` or by clicking the tabs. Both tabs remain accessible in every mode.
  - **P1.5 tab:** green PASS hero (`FIXTURE RECOVERY · FREE LIFT · TRANSFER HOLD`), headline,
    scope-limited seal, explicit statement *“P1.5 PASS does NOT change the V1.1 verdict: full
    assembly remains FAIL / NOT ACHIEVED”*; evidence strip (lift peak 14.83 mm, free hold mean
    12.77 mm, min free clearance +13.59 mm vs P0/P1 −1.45 mm, hold target error ≤3.16 mm); 11 P1.5
    checks in a two-column list; **geometry before → after → measured** table (pin fixture, pin top
    28→16 mm, clearance −1.45→+13.59 mm, travel 12.01 mm, guide bore 1.2 mm radial clearance / Ø7.2
    mm / Ø4.8 mm pin, hand-only lift, transfer target, result); **pin force analysis** cards (max
    upward pin force 0.0481 N = 24.3% of gear weight 0.198 N; max pin contact 1.452 N; gear rise
    during retract 0.00 mm, drop 1.35 mm as pin leaves); **formal repeatability** 20/20 with
    success/sha/fault tiles and the 20-trial table (pin travel, lift, hold mean, target max, free
    clearance, hold contact, warnings, frame SHA); **failure handling** 5/5 detected, 5/5
    `SAFE_ABORT`, no false success + 5 fault-case rows; **remaining limits** (no insertion, no
    second gear, no lock, no hand-driven meshing; held transfer zone is not placement; no hardware
    validation; V1.1 remains FAIL); source links (P1.5 report, demo video, poster, baseline
    reports, gallery, runs).
  - **P0/P1 tab:** unchanged FAIL evidence content, updated from the live `meta.acceptance` (now
    13 passed / 7 not achieved, P1.5 verdict noted, overall FAIL). When opened from P1.5 mode its
    “current run” block becomes **P0/P1 baseline runs** (meshing PASS + dexterity PARTIAL) so the
    P0/P1 evidence stays truthful; switch to mode 1/2 for the per-check current-run view.
- **About & Help:** About adds a P1.5 fixture-recovery credit card (30 g slide pin, 12 mm stroke,
  annular Ø7.2 mm guide, 20/20 formal, 5/5 SAFE_ABORT) and includes P1.5 report / video / poster
  links from `meta.links` / `meta.p15`; Help documents keys `1 / 2 / 3` and the P1.5 scope limits.
- **Mock fallback:** `mock.js` adds a procedural `p15` sample (661 frames, same 11 states, 12 mm
  retract, 14.83 mm lift peak, transfer-hold) + `MOCK_META.p15`; `mock-server.mjs` serves it at
  `/api/trajectory?mode=p15`; the UI flags it as a bundled sample. Live backend remains
  authoritative. (The bundled P0/P1 mocks are unchanged from the earlier milestone.)

### P2 · Single-gear insertion (fourth mode)

- **Assembly shaft A + deployable stage (`p2Group`, visible only in `p2` mode):** a Ø20 mm steel
  seat disc (top z = 20.0 mm, amber rim, 4 bolts, concentric groove) carrying a real **Ø5.0 mm
  stepped shaft** rendered with a `LatheGeometry` profile (Ø5.0 mm base → stepped lead-in →
  **Ø2.8 mm lead-in tip** at z = 28.5 mm; 8.5 mm engagement, bronze base collar + wear band).
  The seat + shaft sit on a sliding carriage that follows `frame.stage.qpos_mm`:
  `x = 42.1 mm − qpos/1000` → parked at **x 42.1 mm** until t = 8.06 s, deploying to **x 12.1 mm**
  by ≈ 8.51 s (travel 30.04 mm), y = 68.1 mm. Fixed on the plate: two guide rails with amber
  witness strips, 5 mm travel ticks, end stops, a dark parked-position support stem, actuator
  housing + lead screw, a cyan target footprint ring at shaft A, and a cyan strobing ring that
  travels with the stage. The P1.5 annular nest + retractable pin remain in place behind it
  (pin retracted 16 mm from 4.45 s) — the stage/seat/shaft are visually and physically separate
  from the orange nest; the P1.5 transfer overlay is hidden in P2.
- **Recorded motion only:** gear/seat/shaft positions come from `frame.gears.handling`,
  `frame.stage.qpos_mm` and the recorded fixture constants (`P2_SHAFT` in `layout.js`); the browser
  never moves the gear or stage procedurally. At t = 13.2 s the recorded gear hub rests on the
  seat at (12.04, 68.12, 26.92) mm, 0 hand contacts, 120 seat contacts.
- **P2 labels & cue:** overview `CRAFT HAND · FLAT GRASP` + `SHAFT A · SEAT Ø20 mm` (label follows
  the moving shaft; hidden while a live P2 cue is shown to avoid stacking);
  `Shaft & Seat` camera label `SHAFT A · Ø5.0 → Ø5.2 BORE` (`0.1 mm radial clearance · seat top
  20 mm · 8.5 mm engagement`); `Stage & Shaft` label `DEPLOYABLE STAGE + SHAFT A`. Live `p2-cue`:
  cyan `ALIGNED · offA … · tilt …°`, amber `→ STAGE DEPLOYING · x mm`, mint `✓ STAGE DEPLOYED ·
  30 mm · 0 gear contacts`, amber `↓ INSERT · depth x.xx mm`, `SEATED · HAND RELEASING`,
  `SEATED · HAND CLEAR · 120 seat contacts`, and mint `✓ RETAINED · 0 hand contacts · 120 seat
  contacts`.
- **P2 telemetry:** PASS verdict + headline; scope line *“Single-gear only — NOT second gear,
  phase, lock or hand-driven meshing”*; primary **insertion depth** (live, gated to 0 before
  `FIRST_GEAR_INSERTION`; target 8.50 mm · offA at insertion 0.25 mm) and **stage travel** (live
  mm; hint `parked` → `deploying` → `deployed`; measured 30.04 mm); tiles **Off A** (live mm; sub
  final 0.07 mm · target ≤1.0 mm), **Axis tilt** (live °; sub final 0.00° · target ≤12°),
  **P2 contact force** (live N; sub final seat 120 · shaft 0), **Seated / hand clear** (`SEATED` /
  `OPEN`; sub `hand clear YES/NO · n hand contacts`); contact ledger `HAND`, `PIN`, `P2`,
  `Seat / shaft`, `GRIP`, `Hand clear 100%`, `Formal 20/20`; state block `State kk / 11 · STATE_ID`
  + label + detail. Key metrics: 8.50 mm depth, 0.07 mm offA, 0.00° tilt, hand clear 100%,
  20/20 formal (also in hero chips).
- **P2 charts (`mountP2Chart`)**:
  1. **OffA & axis tilt** (offA 0–14 mm left, tilt 0–14° right, shared grid): amber offA, cyan tilt;
     horizontal alignment target bands `offA ≤ 1.0 mm` and `tilt ≤ 12°`; `ALIGN` window 7.91–8.76 s.
  2. **Stage travel & insertion depth** (shared 0–32 mm): amber stage travel (0 → 30 mm), cyan
     insertion depth (0 → 8.5 mm, shown only from `FIRST_GEAR_INSERTION`); `DEPLOY` 8.06–8.51 s,
     `INSERT` 8.76–9.96 s and a `RELEASE 10.46` marker line. Both charts carry event diamonds,
     stage bands, clip-path reveal and live cursor dots.
- **P2 rail/timeline:** all **11 states** (`INITIALIZE → FIRST_GEAR_APPROACH → FIRST_GEAR_GRASP →
  FIRST_PIN_RETRACT → FIRST_GEAR_FREE_LIFT → FIRST_GEAR_TRANSPORT → FIRST_SHAFT_ALIGNMENT →
  FIRST_GEAR_INSERTION → FIRST_GEAR_SEATING → FIRST_GEAR_RELEASE → P2_SUCCESS`), 15 events (8
  distinct moments), click-to-jump; same compact 4-card rail rules as P1.5 at 900/720 px.
- **Evidence tab `P2 · Single-gear insertion` (PASS)** alongside P0/P1 (FAIL) and P1.5 (PASS):
  scope banner; explicit statement *“P2 PASS covers single-gear insertion only — V1.1 assembly
  remains FAIL / PARTIAL: P3 second gear and P4 hand-driven meshing are NOT achieved”*; evidence
  strip (insertion 8.50 mm; final offA 0.07 mm · tilt 0.00°; stage 30.04 mm / 0.22 mm displacement
  / 0 contact frames; 120 seat · 0 shaft contacts); 10 checks; **geometry & alignment table**
  (shaft A, Ø5.0 stepped shaft with Ø2.8 mm lead-in tip in Ø5.2 mm bore → 0.1 mm radial clearance,
  8.5 mm engagement, stage park 42.1 → 12.1 mm, deploy displacement 0.22 mm / 0 contact frames,
  alignment 0.065 mm / 7.94°, insertion 8.50 mm / 0.25 mm / 2.27° / force 0.187 N, seating
  99% / 120 contacts, release 100% hand clear / 0.000 mm drift, inherited pin release); 3 highlight
  cards; 20/20 formal trials table (lift, tilt@target, offA@target, stage, deploy, depth, final
  offA/tilt, hand clear, seat fraction, SHA); 5/5 fault cases (grasp, alignment, stage deploy, lift,
  insertion → SAFE_ABORT); 6 remaining limits; P2 report / demo video / poster + all source links.
  P1.5 tab and P0/P1 tab remain fully functional; P0/P1 “current run” becomes baseline runs when
  opened from P1.5 or P2.
- **Top status chip:** when `meta.p2.verdict === pass`, renders **P1.5 + P2 PASS · V1.1: P3/P4 NOT
  ACHIEVED · PARTIAL** in amber (`data-tone="partial"`), never claiming full V1.1. Overall
  `meta.acceptance.verdict` stays FAIL and the P0/P1 evidence tab still shows FAIL / NOT ACHIEVED.
- **About / Help:** new P2 credit card (shaft A, 30 mm stage, 8.50 mm engagement, 20/20 formal,
  5/5 SAFE_ABORT), P2 report/video/poster links, keys `1/2/3/4`, P2 note in Help.
- **Mock fallback:** procedural `p2` sample (841 frames, 14 s, same 11 states, 30 mm stage slide,
  flat lift, insertion, seating, release) + `MOCK_META.p2`; `mock-server.mjs` serves
  `/api/trajectory?mode=p2`; flagged as bundled illustrative sample. Live data always wins.

### Camera presets

Buttons/chips are built from each trajectory's `camera_presets`; **overview auto-fits** the
workcell + decor by pushing the camera back along the preset's ray when the preset is tighter than
the viewport (fit half-width 0.405 m at target plane; direction, target and fov unchanged).

Composition overrides (mirrored in `layout.js` fallbacks **and** `scene.js` `CAMERA_OVERRIDES`
so stale or slightly-too-close trajectory presets cannot break the visual composition):

| Mode | Preset | Station (Z-up) | Target | FOV | Note |
|---|---|---|---|---|---|
| meshing | overview | `[-0.165,-0.39,0.43]` | `[-0.065,0.082,0.038]` | 32 | auto-fit |
| meshing | mesh | `[-0.13,-0.115,0.155]` | `[-0.156,0.085,0.033]` | 28 | lead-verified close-up |
| meshing | rig | `[-0.085,-0.035,0.19]` | `[-0.156,0.085,0.032]` | 30 | lead-verified |
| meshing | hand | `[0.20,-0.24,0.28]` | `[0.012,0.085,0.045]` | 28 | replaces the old inside-wrist preset |
| dexterity | overview | `[0.30,-0.34,0.40]` | `[-0.02,0.09,0.05]` | 32 | right-front wide, auto-fit; grasp visible |
| dexterity | hand | `[0.20,-0.05,0.23]` | `[0.012,0.084,0.036]` | 27 | lead-verified "FINAL GOOD" grasp close-up at t≈3.4 |
| dexterity | mesh | `[0.16,-0.12,0.21]` | `[0.012,0.084,0.036]` | 27 | lead-verified front detail |
| p15 | overview | `[0.30,-0.34,0.40]` | `[-0.02,0.09,0.05]` | 32 | recorded preset; auto-fit; target ring + decal visible |
| p15 | hand (`Pin & Grasp`) | `[0.20,-0.05,0.23]` | `[0.016,0.077,0.036]` | 27 | recorded preset; extended pin / grip |
| p15 | mesh (`Fixture Detail`) | `[0.16,-0.12,0.21]` | `[0.016,0.074,0.032]` | 27 | recorded preset; bore + moving pin + lift |
| p15 | transport (`Transfer Zone`) | `[0.205,-0.01,0.205]` | `[0.021,0.071,0.036]` | 27 | recorded preset; held gear over target ring |
| p2 | overview | `[0.30,-0.34,0.40]` | `[-0.01,0.085,0.05]` | 32 | recorded preset; auto-fit; stage + parked shaft visible |
| p2 | hand (`Grip & Gear`) | `[0.20,-0.05,0.23]` | `[0.012,0.072,0.036]` | 27 | recorded preset; flat grasp / lowering |
| p2 | mesh (`Shaft & Seat`) | `[0.13,-0.09,0.15]` | `[0.013,0.069,0.027]` | 26 | recorded preset; seat, shaft, bore entry & retention |
| p2 | transport (`Stage & Shaft`) | `[0.15,0.015,0.155]` | `[0.014,0.069,0.028]` | 26 | recorded preset; deployed stage under the held gear |

> The dexterity presets originally shipped with the run placed the camera inside the CRAFT wrist
> from behind, so the curled finger pads hid the lifted 17T gear. This was a **camera** issue, not
> a hand-pose bug — the recorded `hand_qpos` is applied unchanged. The stations above were probed
> with `setCameraPose` at t = 3.4 s (hold) and chosen so the lifted gear, orange thumb pad, silver
> finger pads and locating pedestal are all readable. `setCameraPose` remains exposed via
> `window.__BHL__.setCameraPose({position,target,fov})` for future camera QA. Do not move the
> dexterity close-ups closer: the curled fingers will occlude the gear again.

Orbit: drag = orbit around target; wheel = dolly (0.07–1.6 m); double-click = return to the active
preset; clicking a camera chip tweens (1 s, cubic ease) to the preset. The active preset stays
highlighted while orbiting; clicking it resets.

**Station labels** (`#labels` DOM, projected each frame) are shown only on the `overview` camera
(`layout.js → STATION_LABELS >> presets: ['overview']`), so close-ups stay clean and do not overlap
the editorial headline. Meshing overview labels: `A–B · TEST RIG`, `CRAFT HAND · PARKED`;
dexterity overview labels: `CRAFT HAND`, `C · HANDLING NEST` (anchored to the live gear position);
P1.5 overview labels: `RETRACTABLE PIN · 17T NEST`, `CRAFT HAND` (plus the on-plate transfer-zone
and pin annotations, and the live `pin-cue`), with `P1.5 TRANSFER ZONE` shown on the `transport`
camera.
Labels are hidden when their anchor leaves the safe stage rect or would sit under telemetry.
Close-up cameras add `body[data-camera="…"]`, which strengthens the hero's legibility gradient and
hides the hero meta chips.

### Interface

- **Left rail:** brand/gear mark, three-card mode switch (verdict pill + `1`/`2`/`3` key hints), run sequence with
  per-stage status node, active highlight, time range and click-to-jump, scope note + evidence
  link, attribution / credits / gallery links / version.
- **Hero:** editorial kicker + index, two-line display headline with serif-italic amber accent,
  trajectory subtitle, data-driven chips (ratio targets, max speed, duration, frame count).
- **Telemetry panel (live, per mode):**
  - meshing — verdict + headline; **measured ratio** (live sliding-window slope, `—` until the
    recorded steady window emits it) with target `−17/31 = −0.548387`; **deviation %** (audit
    slope error in sub-label); tiles: drive angle, driven angle, drive speed, contact force; chips:
    teeth contacts (`ncon_gear`), contact fraction, peak force; dual-trace **angle track** chart;
    stage number/range/name/detail; run id + `dt 1.00 ms · implicitfast · Newton`.
  - dexterity — **lift (mm, arbor-guided)** with peak/hold-mean sub-label; **hand contact force**
    with peak/hold sub-label; tiles: hand contacts (`hand_ncon`), pad slip, **grip established**
    (`ESTABLISHED`/`OPEN`), lift peak; chips: hold window 1.4 s, hold mean 6.91 mm, seat offset
    0.14 mm; dual-scale **lift & contact** chart; stage detail; run id + physics.
  - `Bundled sample trajectory` note appears only when that mode fell back to mock data.
  - p15 — see *P1.5 · Retractable locating pin* above (lift, pin travel/top/extension, pin up-force,
    pin clearance, target distance, free-of-fixture, hand/pin/nest/table contacts + forces, grip,
    run key metrics, two charts, 11-state block).
- **Chart:** custom SVG; full trace faint + clip-path revealed prefix; stage bands in the same
  palette as the timeline; event diamonds; live cursor + current-value dots; meshing shares one
  degree scale (drive 0→432°, driven 0→−237°), dexterity shares a 0→10 scale for mm and N.
- **Dock:** play/pause (amber circle), restart, current stage + status, `mm:ss.cc / mm:ss.cc`,
  speed 0.5×/1×/2×, loop, timeline. Timeline: stage-coloured segmented track, event diamonds,
  glowing playhead knob, hover tooltip (stage + time or nearest event), drag-to-seek with
  pointer capture (resumes if it was playing), keyboard `role="slider"` with aria values.
- **Playback:** auto-plays once on boot; loop on by default; restart → t=0 and play; Space play/pause;
  R restart; 1/2/3 switch mode; C cycle camera; E evidence; I about; ? help; L loop; ←/→ ±0.25 s;
  Home/End; Esc close modal. Modals pause the clock and trap Tab; clock resumes on close.
- **Event toasts:** bottom-left callout when playback crosses a recorded event (time + label,
  tone by event type); never fired by scrubbing/seeking. 2.9 s auto-dismiss.
- **Evidence & Acceptance modal** (status chip, scope link, `E`): tabbed **P0/P1 (FAIL)** and
  **P1.5 · Retractable locating pin (PASS)**; see the P1.5 section above for the P1.5 tab. The
  P0/P1 tab is the original FAIL / NOT ACHIEVED view: hero from
  `/api/meta.acceptance` (scope, headline, summary, verdict definition, evidence strip); explicit
  "Full V1.1 hand-only assembly is NOT claimed" statement; passed vs not-achieved columns; current
  run headline + `summary.checks` + run provenance (run id, created, stage scope, frames, engine,
  integrator, solver, dt, sample rate, note); experiment tables from `meta.experiments`
  (`dt`, ratio, error, peak force, penetration, contact fraction, stable) with column/formatting
  tolerance; all `meta.links` + guaranteed Acceptance Report, Physics Report and Asset Gallery
  links. Shows a "bundled sample" warning if the current mode is mock.
- **About & Assets modal** (`I`, info button, rail credits): adds the P1.5 retractable-fixture card
  and P1.5 report/video/poster links; credits CRAFT Hand (MIT, © 2026 Leo Lin),
  Poly Haven (CC0: HDRI, chest, vice, crate, wrench, screwdriver, metal plate), in-house parametric
  gears, MuJoCo 3.8.1 / Three.js; scope honesty; provenance links (gallery, licences, manifest,
  CRAFT licence).
- **Help modal** (`?`): keyboard + pointer controls (1/2/3 modes) and the P1.5 scope note.
- **Boot veil:** progress steps driven by real load progress (manifest → geometry → hand → gears →
  HDRI → decor → camera → ready); fades after first rendered frame.
- **Responsive:** 1440×900, 1280×720 and 1920×1080 desktop layouts with height breakpoints
  (`≤820 px`, `≤740 px`) that compact rail rows, telemetry and chart; `≤1024 px` switches to a
  scrollable overlay layout: compact header + mode switch, hero, a fixed full-viewport 3D stage
  visible behind a spacer, telemetry card below, fixed compact dock; labels hidden. No horizontal
  scroll is introduced at any width. Local system fonts only (Bahnschrift / Segoe UI / Cascadia
  Mono / Georgia-family serif stacks).

---

## QA hooks (deterministic capture)

### URL query

```
/?mode=meshing|dexterity|p15|p2
 &t=<seconds>          seek to time (clamped); disables auto-play
 &camera=<presetId>    meshing: overview | mesh | rig | hand; dexterity: overview | hand | mesh;
                       p15: overview | hand | mesh | transport; p2: overview | hand | mesh | transport
 &paused=1             do not auto-play
 &evidence=1           open Evidence & Acceptance after ready (pauses)
 &tab=p01|p15|p2       evidence tab (default: p2 in P2, p15 in P1.5, otherwise p01)
 &about=1              open About & Assets after ready (pauses)
```
For P1.5, replace the first line with `/?mode=p15` (the block above lists both `meshing` and
`dexterity` as alternatives).
Auto-play is disabled whenever `t`, `paused=1`, `evidence=1` or `about=1` is present.
`body[data-ready="1"]` is set only after the scene + data are loaded and the first frame is
rendered (boot veil hidden). `window.__BHL_READY__` mirrors it.

### `window.__BHL__`

```js
seek(t)                       // set time, render immediately, keeps paused/playing state
setMode(m)                    // 'meshing' | 'dexterity' | 'p15' | 'p2'; keeps current playing state
setCamera(id, immediate=true) // preset id; default immediate for deterministic capture
setCameraPose({position,target,fov}, immediate=true) // arbitrary Z-up pose (camera QA)
pause() / play()
openModal('evidence'|'about'|'help', {tab:'p01'|'p15'|'p2'}) / closeModal()
state()                       // {ready, mode, t, duration, playing, speed, loop, camera, modal,
                              //  source, modeSource, currentStage, frames, verdict, stage:{...}}
```
`state().stage` includes diagnostics: hand/handDynamic/gearGLBs/env/decor/decorFailed/errors,
renderer draw calls & triangles, projected labels, current camera position, gear positions,
`pinTopMm` / `pinWorldZ` (moving pin), `p15Overlay` (transfer-zone visibility), `p2Overlay`
(assembly station visibility), `p2StageXmm` / `p2StageQmm` (recorded stage slide) and `mode`.

### `data-testid` selectors

| testid | element |
|---|---|
| `mode-meshing`, `mode-dexterity`, `mode-p15`, `mode-p2` | mode switch cards |
| `play-toggle` | play/pause button |
| `restart` | restart button |
| `timeline` | scrubber (role=slider; drag or ←/→) |
| `camera-overview`, `camera-mesh`, `camera-rig`, `camera-hand`, `camera-transport` | camera chips (per current mode) |
| `evidence-open` | top status chip → Evidence & Acceptance |
| `evidence-modal` | Evidence dialog root |
| `evidence-tab-p01`, `evidence-tab-p15`, `evidence-tab-p2` | Evidence tabs (P0/P1 FAIL · P1.5 PASS · P2 PASS); active tab is mirrored on `[data-testid="evidence-modal"][data-evidence-tab-active]` |
| `about-open` | topbar info button → About & Assets |
| `about-modal`, `help-modal` | dialogs |
| `loop-toggle` | loop button |
| `speed-toggle` | each speed button (shared testid; `data-speed="0.5" | "1" | "2"`) |
| `stage-<stageId>` | rail stage rows. dexterity: `stage-approach` … `stage-settle`; meshing: `stage-spin_up`, `stage-engage`, `stage-steady`, `stage-audit`; P1.5 stage ids are the 11 state names: `stage-IDLE` … `stage-P1.5_SUCCESS`; P2: `stage-INITIALIZE`, `stage-FIRST_GEAR_APPROACH`, `stage-FIRST_GEAR_GRASP`, `stage-FIRST_PIN_RETRACT`, `stage-FIRST_GEAR_FREE_LIFT`, `stage-FIRST_GEAR_TRANSPORT`, `stage-FIRST_SHAFT_ALIGNMENT`, `stage-FIRST_GEAR_INSERTION`, `stage-FIRST_GEAR_SEATING`, `stage-FIRST_GEAR_RELEASE`, `stage-P2_SUCCESS` |

Examples:

```powershell
# hero stills (paused)
http://127.0.0.1:8765/?mode=meshing&t=6.7&camera=overview&paused=1
http://127.0.0.1:8765/?mode=dexterity&t=3.4&camera=hand&paused=1
http://127.0.0.1:8765/?mode=dexterity&t=3.4&camera=mesh&paused=1
http://127.0.0.1:8765/?mode=dexterity&t=3.4&camera=overview&paused=1
http://127.0.0.1:8765/?mode=dexterity&t=3.4&paused=1&evidence=1

# P1.5 capture set (paused stills; evidence defaults to the P1.5 tab)
http://127.0.0.1:8765/?mode=p15&t=3.7&camera=hand&paused=1      # pin extended + VERIFY_GRASP
http://127.0.0.1:8765/?mode=p15&t=4.1&camera=mesh&paused=1      # pin mid-retract
http://127.0.0.1:8765/?mode=p15&t=4.45&camera=mesh&paused=1     # pin retracted, gear still held
http://127.0.0.1:8765/?mode=p15&t=5.62&camera=overview&paused=1 # free lift peak 14.83 mm
http://127.0.0.1:8765/?mode=p15&t=10.2&camera=transport&paused=1 # target hold (free hold cue)
http://127.0.0.1:8765/?mode=p15&t=10.2&paused=1&evidence=1&tab=p15
http://127.0.0.1:8765/?mode=p15&t=10.2&paused=1&evidence=1&tab=p01

# P2 capture set (paused stills; evidence defaults to the P2 tab)
http://127.0.0.1:8765/?mode=p2&t=6.2&camera=overview&paused=1    # flat free lift
http://127.0.0.1:8765/?mode=p2&t=7.9&camera=overview&paused=1    # above shaft, stage parked
http://127.0.0.1:8765/?mode=p2&t=8.7&camera=transport&paused=1   # stage deployed under held gear
http://127.0.0.1:8765/?mode=p2&t=9.8&camera=mesh&paused=1        # lowering / INSERT cue
http://127.0.0.1:8765/?mode=p2&t=13.2&camera=mesh&paused=1       # seated / released / retained
http://127.0.0.1:8765/?mode=p2&t=13.2&paused=1&evidence=1&tab=p2
```

Playwright notes: the harness uses Playwright Core + system Chrome with **default GPU** (no
`--use-angle=swiftshader`); screenshots take ~70 ms. Wait for `body[data-ready="1"]`, then for
`#boot[hidden]` (≈ 1.4 s after ready) and ~0.8–1.2 s for decor/camera settle. Use plain
`page.screenshot()` (`animations: 'disabled'` can stall on the WebGL canvas). QA harness:
`node tools/screenshots.mjs --only p15-` (P1.5 set), `--only verify` (meshing/dexterity regression),
`--only 1280x720`, or no filter for everything.

---

## Screenshots (`web/screenshots/`)

Captured 2026-12-25 against the **live backend** at `http://127.0.0.1:8765` (real recorded data,
LIVE · RECORDED), Playwright Core + system Chrome headless with default GPU, DPR 1.
The `p15-*` set and `verify-*` set are from the final 19:03:08 P1.5 build; the earlier
`meshing-*` / `dexterity-*` / `about` / `help` / `evidence` PNGs from the 13:56:12 milestone are
kept for reference.

**P1.5 required capture set** (`web/screenshots/p15-*.png`):

| File | URL parameters | Notes |
|---|---|---|
| `p15-00-overview-grasp-1440x900.png` | `mode=p15&t=3.7&camera=overview&paused=1` | wide workcell; pin label + transfer-zone decal; 11-state rail |
| `p15-01-grasp-pin-extended-1440x900.png` | `mode=p15&t=3.7&camera=hand&paused=1` | (a) initial **pin extended** (top 27.98 mm) + VERIFY_GRASP, pin contacts 4 / 1.90 N, lift 5.87 mm |
| `p15-02-pin-mid-retract-1440x900.png` | `mode=p15&t=4.1&camera=mesh&paused=1` | (b) **mid-retract**: pin travel 6.61 mm, top 21.43 mm, `PIN RETRACTING` cue, clearance 1.70 mm |
| `p15-03-pin-retracted-held-1440x900.png` | `mode=p15&t=4.45&camera=mesh&paused=1` | (c) **fully retracted** (travel 12.01 mm, top 15.99 mm, bore open, no pin stub) while gear is still held 4.77 mm above the nest |
| `p15-04-free-lift-peak-1440x900.png` | `mode=p15&t=5.62&camera=overview&paused=1` | (d) **free lift peak** 14.83 mm, pin clearance 16.84 mm, FREE, target distance 8.23 mm |
| `p15-04b-free-lift-peak-hand-1440x900.png` | `mode=p15&t=5.62&camera=hand&paused=1` | lift-peak close-up (`Pin & Grasp`) |
| `p15-05-target-hold-1440x900.png` | `mode=p15&t=10.2&camera=transport&paused=1` | (e) **target hold late**: gear held above the amber transfer ring, target error 3.10 mm, FREE HOLD cue + zone label |
| `p15-05b-target-hold-overview-1440x900.png` | `mode=p15&t=10.2&camera=overview&paused=1` | target hold in the wide workcell view |
| `p15-06-evidence-1440x900.png` | `mode=p15&t=10.2&paused=1&evidence=1&tab=p15` | (f) **Evidence — P1.5 panel**: PASS / NOT-claim banner, evidence strip, 11 checks; tabs for P0/P1 FAIL and P1.5 PASS |
| `p15-06-evidence-scroll1..5-1440x900.png` | same + modal scrolled | geometry before→after, pin-force analysis, 20/20 formal trials table, 5/5 fault table, limits + source links |
| `p15-06b-evidence-p01tab-1440x900.png` | `mode=p15&t=10.2&paused=1&evidence=1&tab=p01` | P0/P1 FAIL tab opened from P1.5 (overall FAIL + baseline runs) |
| `p15-07-overview-1280x720.png` | `mode=p15&t=4.45&camera=overview&paused=1` | 1280×720: 11-state rail, 3 mode cards, compact telemetry fit; no horizontal scroll |
| `p15-08-hand-1280x720.png` | `mode=p15&t=10.2&camera=hand&paused=1` | 1280×720 target hold close-up |
| `p15-09-evidence-1280x720.png` | `mode=p15&t=10.2&paused=1&evidence=1&tab=p15` | 1280×720 P1.5 evidence |
| `p15-10-about-1440x900.png` | `mode=p15&t=3.7&paused=1&about=1` | About & Assets with the new P1.5 fixture card and links |
| `p15-offline-preview-1440x900.png` | `http://127.0.0.1:8788/?mode=p15&t=4.45&camera=mesh&paused=1` | offline preview server with the bundled procedural P1.5 sample (`OFFLINE PREVIEW`, sample note); pin retracted top 16 mm, stage `RETRACT_LOCATING_PIN` |

**P2 required capture set** (`web/screenshots/p2-*.png`, from the final 20:24:41 build):

| File | URL parameters | Notes |
|---|---|---|
| `p2-00-grasp-pin-extended-1440x900.png` | `mode=p2&t=3.7&camera=hand&paused=1` | grasp + pin extended before P2 lift |
| `p2-01-flat-free-lift-1440x900.png` | `mode=p2&t=6.2&camera=overview&paused=1` | (a) **flat free lift**; parked stage visible; lift ≈11.2 mm, tilt ≈10° |
| `p2-01b-flat-free-lift-hand-1440x900.png` | `mode=p2&t=6.2&camera=hand&paused=1` | flat free lift close-up (`Grip & Gear`) |
| `p2-02-above-shaft-predeploy-1440x900.png` | `mode=p2&t=7.9&camera=overview&paused=1` | (b) **above shaft before deploy**: offA ≈0.06 mm, tilt ≈8°, stage still parked |
| `p2-02b-above-shaft-transport-1440x900.png` | `mode=p2&t=7.9&camera=transport&paused=1` | gear over the cyan target footprint before the stage arrives |
| `p2-03-stage-deploying-1440x900.png` | `mode=p2&t=8.3&camera=overview&paused=1` | stage sliding (qpos 26.4 mm), `STAGE DEPLOYING` cue |
| `p2-03b-stage-deployed-1440x900.png` | `mode=p2&t=8.7&camera=transport&paused=1` | (c) **stage deployed** (30 mm, contact-free) under the flat-held gear; shaft + seat visible |
| `p2-03c-stage-deployed-overview-1440x900.png` | `mode=p2&t=8.7&camera=overview&paused=1` | deployed stage in workcell context |
| `p2-04-lowering-insertion-1440x900.png` | `mode=p2&t=9.8&camera=mesh&paused=1` | (d) **lowering / insertion**: depth 8.16 mm, `INSERT` cue, seat contacts |
| `p2-04b-lowering-overview-1440x900.png` | `mode=p2&t=9.8&camera=overview&paused=1` | lowering in overview |
| `p2-05-seated-released-1440x900.png` | `mode=p2&t=13.2&camera=mesh&paused=1` | (e) **seated / released**: 8.50 mm, offA 0.07 mm, tilt 0.00°, hand clear; `RETAINED` cue |
| `p2-05b-seated-released-transport-1440x900.png` | `mode=p2&t=13.2&camera=transport&paused=1` | seated gear on the stage seat, fingers clear |
| `p2-05c-seated-released-overview-1440x900.png` | `mode=p2&t=13.2&camera=overview&paused=1` | retained gear in workcell context |
| `p2-06-evidence-1440x900.png` | `mode=p2&t=13.2&paused=1&evidence=1&tab=p2` | (f) **Evidence — P2 panel** (PASS, checks, strip); 3 tabs visible |
| `p2-06-evidence-scroll1..6-1440x900.png` | same + modal scrolled | geometry/alignment table, alignment/stage/retention cards, 20/20 formal table, 5/5 fault table, limits + links |
| `p2-06b-evidence-p15tab-1440x900.png` | `…&evidence=1&tab=p15` | P1.5 PASS tab still works from P2 |
| `p2-06c-evidence-p01tab-1440x900.png` | `…&evidence=1&tab=p01` | P0/P1 FAIL tab (baseline runs) still works from P2 |
| `p2-07-overview-1280x720.png` | `mode=p2&t=8.7&camera=overview&paused=1` | 1280×720: 4-card rail + 11 states fit; telemetry fits above dock; no horizontal scroll |
| `p2-08-insertion-1280x720.png` | `mode=p2&t=9.8&camera=mesh&paused=1` | 1280×720 lowering close-up |
| `p2-09-evidence-1280x720.png` | `mode=p2&t=13.2&paused=1&evidence=1&tab=p2` | 1280×720 P2 evidence |
| `p2-10-about-1440x900.png` | `mode=p2&t=8.7&paused=1&about=1` | About with P2 credit card + links |
| `p2-offline-preview-1440x900.png` | `http://127.0.0.1:8788/?mode=p2&t=13.2&camera=overview&paused=1` | offline mock P2 sample (sample note, 16 mm pin, stage deployed) |

**Regression captures for the preserved modes** (from the final 20:24:41 build; old P0/P1/P1.5 PNGs kept):

| File | URL parameters | Notes |
|---|---|---|
| `verify-meshing-overview-1440x900.png` | `mode=meshing&t=6.7&camera=overview&paused=1` | meshing unchanged + third mode card; live values 0.0003% etc. |
| `verify-dexterity-overview-1440x900.png` | `mode=dexterity&t=3.4&camera=overview&paused=1` | dexterity overview unchanged |
| `verify-dexterity-hand-1440x900.png` | `mode=dexterity&t=3.4&camera=hand&paused=1` | dexterity grasp close-up; annular pedestal top with pin extended through the bore |
| `verify-meshing-1280x720.png` / `verify-dexterity-1280x720.png` | corresponding | 1280×720 layouts |
| `verify-p15-overview-1440x900.png`, `verify-p15-mesh-1440x900.png` | `mode=p15&t=4.45|4.1…` | P1.5 preserved with 4-card rail; pin retracted / retracting |
| `verify-p15-evidence-1440x900.png` | `mode=p15&t=10.2&paused=1&evidence=1&tab=p15` | P1.5 evidence tab still PASS with P2 tab added |
| `verify-p15-overview-1280x720.png` | `mode=p15&t=4.45&camera=overview&paused=1` | 1280×720 P1.5 layout with 4 mode cards + 11 states |

**Earlier milestone set (13:56:12 build, kept):**

| File | URL parameters | Notes |
|---|---|---|
| `meshing-overview-1440x900.png` | `mode=meshing&t=6.7&camera=overview&paused=1` | live steady-window frame; chart cursor at 6.7 s; auto-framed overview |
| `meshing-mesh-1440x900.png` | `mode=meshing&t=6.7&camera=mesh&paused=1` | 17T steel pinion + 31T bronze wheel, rig close-up |
| `meshing-rig-1440x900.png` | `mode=meshing&t=6.7&camera=rig&paused=1` | fixture, servo, shafts, washers |
| `meshing-hand-1440x900.png` | `mode=meshing&t=6.7&camera=hand&paused=1` | parked open hand over the 17T handling nest |
| `dexterity-overview-hold-1440x900.png` | `mode=dexterity&t=3.4&camera=overview&paused=1` | hold stage, lift 6.90 mm, grip ESTABLISHED, partial verdict |
| `dexterity-hand-hold-1440x900.png` | `mode=dexterity&t=3.4&camera=hand&paused=1` | **final** grasp close-up ([0.20,-0.05,0.23]); gear + orange thumb pad + silver pads + pedestal visible |
| `dexterity-front-hold-1440x900.png` | `mode=dexterity&t=3.4&camera=mesh&paused=1` | **final** front detail ([0.16,-0.12,0.21]) |
| `evidence-1440x900.png` | `mode=dexterity&t=3.4&paused=1&evidence=1` | Evidence & Acceptance — FAIL / NOT ACHIEVED, passed/not-achieved lists, evidence strip, current run, timestep study, reports |
| `about-1440x900.png` | `mode=meshing&t=6.7&paused=1&about=1` | About & Assets / credits |
| `help-1440x900.png` | `mode=meshing&t=6.7&paused=1` + help button | keyboard/pointer shortcuts |
| `meshing-overview-1280x720.png` | `mode=meshing&t=6.7&camera=overview&paused=1` | 1280×720 layout — rail, telemetry, dock, chart all fit; no horizontal scroll |
| `dexterity-overview-1280x720.png` | `mode=dexterity&t=3.5&camera=overview&paused=1` | 1280×720 layout with 8-stage rail; full workcell + hand + decor |
| `evidence-1280x720.png` | `mode=meshing&t=6.7&paused=1&evidence=1` | 1280×720 Evidence & Acceptance modal (scrollable) |

All live captures are from `http://127.0.0.1:8765` (`source: live`, decor fully loaded, 0 app
errors). Screenshot capture is read-only; `web/dist` was not modified after the 19:03:08 build.

---

## Data-contract notes & deviations

- **Live schema used as documented:** `schema`, `run_id`, `mode`, `title`, `subtitle`, `created_at`,
  `duration_s`, `fps`, `physics`, `stages`, `events`, `camera_presets`, `frames`
  (`t`, `stage`, `hand_qpos[20]`, `gears.{rig_drive,rig_driven,handling}.{p,q}`, `metrics`),
  `summary.{verdict,headline,metrics,checks,stats}`, plus `acceptance` / `software` passthroughs.
  `/api/meta`: `app`, `modes`, `acceptance`, `experiments`, `links`, `attribution`, `disclaimer`.
- **P1.5 fields used as documented:** `mode:"p15"`; `p15.{fixture,target_region,states,transitions,fault}`;
  `stages` (11, ids = state names); `events` (verify/grasp/pin_released/free_lift/success);
  `camera_presets` (overview, hand `Pin & Grasp`, mesh `Fixture Detail`, transport `Transfer Zone`);
  per-frame `state`, `pin{…}`, contacts, forces, lift, hub/pin-top/clearance/offset/target-distance,
  `target_region`, `grip_established`, `free_of_fixture`, `gear_speed_m_s`, `gears.handling` free-body
  pose, `hand_qpos`; top-level `meta.p15` (`verdict`, `headline`, `metrics`, 11 `checks`, `states`,
  `transitions`, `fixture`, `target_region`, `formal` + 20 `trials`, `failures.summary` + 5 `cases`,
  `geometry.{before,after,measured}`, `video_path`, `poster_path`, `report_path`) and updated
  `meta.acceptance` (`p15_verdict`, `p15_scope`, `p15_report_path`, 13 passed / 7 not achieved).
- **P1.5 recorded values verified in the UI:** PASS; lift peak 14.83 mm at t = 5.62 s; hold mean
  12.77 mm (1.0 s hold, 100% contact, 100% free); pin travel 12.015 mm; pin top 27.98 → 15.99 mm
  (2 mm below hub bottom at rest); pin up-force max during retract 0.0481 N vs gear weight 0.1982 N;
  gear rise during retract 0.00 mm (drops 1.35 mm as pin leaves); free clearance min 13.59 mm;
  target distance max 3.16 mm; final gear (20.48, 67.67, 37.26) mm; 20/20 formal trials, all frame
  hashes identical; 5/5 injected faults detected → SAFE_ABORT; 0 solver warnings.
- **P2 fields used as documented:** `mode:"p2"`; `p2.{fixture,stage,states,transitions,scope}`;
  11 `stages` (ids = state names); 15 `events`; cameras `overview`, `hand` (`Grip & Gear`),
  `mesh` (`Shaft & Seat`), `transport` (`Stage & Shaft`); per-frame `state`, `phase`,
  `pin{…}`, **`stage{qpos_mm, deployed, force_n}`**, `p2_ncon`, `p2_contact_force_n`, `p2_names[]`,
  `on_seat_contacts`, `on_shaft_contacts`, `hand_ncon`, `hand_contact_force_n`, `nest_ncon`,
  `table_ncon`, `lift_mm`, `hub_bottom_mm`, `pin_clearance_mm`, `offA_mm`, `axis_tilt_deg`,
  `yaw_deg`, `insertion_depth_mm`, `seated`, `hand_clear`, `gear_speed_m_s`, `grip_established`,
  `gears.handling` free-body pose, `hand_qpos`, `metrics`; `meta.p2` (`verdict`, `scope`,
  `headline`, `run_id`, `metrics`, 10 `checks`, `states`, `transitions`, `fixture`, `stage`,
  `formal` + 20 `trials`, `failures.summary` + 5 cases, `geometry` measured, video/poster/report
  paths) and updated `meta.acceptance` (`p2_verdict`, overall FAIL / PARTIAL, 17 passed / 7 not
  achieved, headline “P1.5 + P2 PASS; P3/P4 and full V1.1 assembly not achieved”).
  `insertion_depth_mm` is a geometric projection (shaft top 28.5 mm − hub bottom, clamped 0–8.5)
  and reads 8.5 mm while the gear is still on the nest; the UI therefore displays/plots **0**
  before `FIRST_GEAR_INSERTION` and the recorded value from that state onwards.
- **P2 recorded values verified in the UI:** PASS; lift peak 11.59 mm; offA at target 0.062 mm,
  tilt 7.95°; stage travel 30.038 mm; deploy gear displacement 0.223 mm with 0 contact frames;
  insertion depth 8.50 mm, offA 0.25 mm, tilt 2.269°, insertion contact force max 0.187 N
  (peak p2 force all run 3.659 N); final offA 0.067 mm, tilt 0.00°, hand clear 100%,
  drift 0.000 mm over 1.5 s, final seat/shaft contacts 120/0, final p2 force 0.205 N;
  20/20 formal trials, all frame hashes identical; 5/5 faults → SAFE_ABORT; 0 solver warnings.
- **Tolerated variants:** nested or top-level metric fields (`metrics.measured_ratio` or
  `ratio_slope`; `ratio_error_pct`); missing/null values; missing `events`, `checks`, `stages`,
  `camera_presets`, `physics`; partial preset sets (fallbacks appended). Stages without
  `start_s/end_s` derive from frame stage changes. A trajectory with no frames still renders a
  single held frame rather than throwing.
- **Recorded real values observed** (live API): meshing 661 frames / 11 s / verdict `pass`, ratio
  −0.548389 vs −0.548387 (0.0003%), contact fraction 20.3%, peak force 58.7 N, mean force on
  contact 4.12 N; dexterity 481 frames / 8 s / verdict `partial`, peak lift 8.55 mm, hold mean
  6.91 mm, lift at t = 3.4 s is 6.90 mm, grip established, free_lift/transport `not_achieved`,
  stage ids `approach, pre_grasp, lift, hold, lower, release, retreat, settle`.
- **Bundled mock (`src/mock.js`)** is labelled *illustrative preview data* everywhere it appears
  and is only used when the API is unreachable/invalid. It follows the earlier design brief
  (meshing pass; dexterity **partial**, ~6 mm arbor-guided lift, 7 stages) — the real recorded run
  supersedes it with 8 stages and 8.55 mm peak / 6.91 mm hold mean. It is not a recorded state and
  the UI says so (`OFFLINE PREVIEW` / `Bundled sample trajectory`).
- **Bundled P1.5 mock** is a procedural illustrative sample (661 frames, same 11 states, 12 mm
  retract, 14.83 mm lift peak, fixed target hold) + a compact `MOCK_META.p15`; served by
  `npm run mock` and used automatically when `/api/trajectory?mode=p15` fails. Its formal trial
  table is empty and geometry table is omitted in the fallback (the modal handles that
  gracefully); live backend values always replace it. Never treated as recorded data.
- **Bundled P2 mock** is a procedural illustrative sample (841 frames / 14 s, same 11 states,
  30 mm stage slide, flat lift 11.59 mm, insertion 8.50 mm, seated + hand clear at the end) +
  compact `MOCK_META.p2`; served by `npm run mock` at `/api/trajectory?mode=p2` and used
  automatically if that request fails. Its formal trial / geometry tables are empty in mock and
  the modal shows graceful fallbacks; live values always win.
- **Mock dexterity verdict is `partial`**, never `pass`; its checks mark free lift/transport as
  `not_achieved`. The live evidence modal always uses the backend's own acceptance text.
- **Camera deviations:** see *Camera presets* above — overview auto-fit + approved composition
  stations (`CAMERA_OVERRIDES`). P1.5 uses the recorded preset stations as-is (overview auto-fits
  like the other modes); no P1.5 override was needed. P2 also uses the recorded preset stations
  as-is (overview auto-fits). Preset **ids and labels** are always taken from the trajectory.
- **P1.5 visual helpers:** the moving pin is driven by the recorded `pin.top_z_mm`; the transfer
  ring/plate annotations and the live `pin-cue` are presentation overlays derived from recorded
  state/target-region values (no invented motion, no object teleporting). The pedestal is now an
  annular guide with a central bore in **all** modes (consistent fixture); in P0/P1 modes the
  extended pin occupies the bore as before.
- **P2 visual helpers:** the sliding stage x is `42.1 mm − frame.stage.qpos_mm/1000`; seat, shaft
  and carriage move rigidly with it. Shaft/seat geometry is a faithful visual reconstruction of
  the MuJoCo geoms (seat r=10 mm top z=20 mm; shaft base Ø5.0 mm, top z=28.5 mm, stepped
  lead-in with **Ø2.8 mm tip**); the browser does not simulate contact. The cyan target ring,
  stage travel ticks, labels and live `p2-cue` are presentation overlays derived from recorded
  state. The P1.5 annular nest/pin remain present and unchanged behind the stage.
- **Sources / provenance states:** `LIVE · RECORDED` (real backend), `PREVIEW API` (offline mock
  server), `OFFLINE PREVIEW` (bundled fallback). Per-mode fallback is flagged inside telemetry.
- No backend/schema/asset changes were made by this task; only `web/` was written.

---

## Verification checklist (final)

- `npm run build` green; `dist/index.html` references `/app/...`; backend at 8765 serves
  `GET /` → 200 and `/app/index-B4tjb2Vu.js` → 200; `/api/health` → version `0.3.0-p2`, runs all four.
- Live integration: `/api/meta`, all four `/api/trajectory` modes load; `handDynamic:true`,
  `gearGLBs:2`, `env:true`, all 5 decor pieces loaded, 0 application errors in console
  (headless Chrome with default GPU; the earlier SwiftShader-only warnings are gone).
- Hand: 20-axis `hand_qpos` applied per frame with slerp/lerp between 60 Hz frames; mount and
  rest hierarchy unchanged throughout camera QA (verified: hand pose identical across builds;
  close-up occlusion was camera placement only).
- Gears: 3 instances (`rig_drive` 17T, `rig_driven` 31T, `handling` 17T); frames' `q` wxyz
  reordered to xyzw and slerped.
- Timeline/chart/telemetry/stage rail/camera chips synced at t = 3.4 s (dexterity hold) and
  t = 6.7 s (meshing steady); evidence modal FAIL state, lists, evidence strip, experiment table
  and links verified; about/help verified.
- P1.5: pin top follows the record (28 → 21.43 → 15.99 mm at t = 3.7 / 4.1 / 4.45 s; visual probe
  confirms no pin stub above the retracted position and an open bore); lift 5.87 → 14.83 → 12.63 mm
  at t = 3.7 / 5.62 / 10.2 s; pin state `EXTENDED` → `RETRACTING` → `RETRACTED`; cue visible during
  retract and hold; charts show retract 3.85–4.96 s and hold 9.41–10.41 s windows.
- P1.5 functional QA (Playwright): mode card → p15; keyboard `3`; camera `transport` chip; seek;
  play/pause; speed 2×; loop toggle; camera cycle `overview → hand`; Evidence opens P1.5 tab by
  default; tab switch p15 → p01 (2 baseline runs) → p15 (20 formal rows); close button & Esc;
  top status chip reads `P1.5 + P2 PASS · V1.1: P3/P4 NOT ACHIEVED · PARTIAL` (P2 build; the P1.5
  build showed the earlier FAIL chip); About & Help mention P1.5 and expose the video/report/poster
  links; 0 errors.
- Offline preview (`npm run mock` → 8788): P1.5 loads from the procedural sample with pin at 16 mm
  and the `Bundled sample trajectory` note; no errors.
- P2: stage x follows `frame.stage.qpos_mm` (42.1 → 15.69 → 12.1 mm at t = 6.2 / 8.3 / 8.7 s);
  shaft A is visibly separate from the P1.5 nest and slides with the seat; at 13.2 s the gear sits
  on the seat with 0 hand contacts / 120 seat contacts; cue states verified (`ALIGNED`,
  `STAGE DEPLOYING`, `STAGE DEPLOYED`, `INSERT`, `RETAINED`); depth shows 0.00 mm until insertion
  (0.00 → 8.16 → 8.50 mm at t = 6.2 / 9.8 / 13.2 s); offA 3.65 → 0.06 → 0.07; tilt 10.0 → 7.95 → 0.00.
- P2 functional QA (Playwright): keyboard `4` → p2; mode card; camera `transport`; seek 9.8/13.2;
  pause/play; Evidence default tab `p2`; tabs p2 → p15 (PASS) → p01 (FAIL, 2 baseline runs) → p2
  (9 geometry rows); `E` opens p2 tab; close/Esc; Help `1/2/3/4` + P2 note; About P2 card + P2
  video link; top chip `P1.5 + P2 PASS · V1.1: P3/P4 NOT ACHIEVED · PARTIAL`; 0 console errors.
- P2 evidence content verified: 10 checks, 9 geometry rows, 20 trial rows, 5 fault rows, 6 limits,
  P2 report/video/poster links; **no `Ø4.6`** anywhere in P2 evidence (corrected to **Ø2.8 mm
  lead-in tip** → Ø5.0 mm shaft in Ø5.2 mm bore); 3 tabs present.
- Offline preview `?mode=p2`: 841 frames, mock run, stage deployed at 12.1 mm, pin 16 mm,
  `SEATED`, depth 8.50 mm, sample note shown, 0 errors.
- Layout: P2 1440×900 telemetry ends 768 px (8.7 s) / 752 px (13.2 s) vs dock top 789; P2 1280×720
  telemetry ends 627 px vs dock top 642; rail scrollHeight = 720 (4 cards + 11 states + scope + foot
  fit). P1.5 1440/1280 and meshing/dexterity 1280 still fit; no horizontal overflow.
- 1440×900 and 1280×720 captures listed above; no horizontal overflow; no console errors.

### Known limitations

- WebGL 2 + hardware acceleration recommended; headless software GL renders correctly but is slow
  (≈ 190–290 draw calls, ≈ 590–604 k triangles with all decor + 8.6 MB CRAFT hand). With default
  GPU (Playwright + system Chrome) a 1440×900 capture takes ~70 ms.
- P1.5 telemetry is dense by design (two stacked charts + contact ledger + 11 states). At
  1440×900 it fits with ~28 px clearance above the dock; at 1280×720 the secondary scope line and
  run footer are hidden so it fits with ~12 px clearance; the rail hides per-row stage ranges on
  p15. Below 1024 px the app switches to the scrollable overlay layout and the pin cue is hidden.
- The P1.5 pin is a rigid steel body whose **top position** follows the recorded `pin.top_z_mm`;
  the slide body/shaft below is a visual representation (no separate physics is simulated in the
  browser). Gear and hand poses always come from recorded frames.
- P1.5 evidence has its own tab and its mode chip/tab verdict is PASS; the overall V1.1 verdict
  still stays **FAIL / PARTIAL** in the P0/P1 evidence tab and is never presented as PASS.
- P2 evidence has its own tab and P2 mode chip PASS; the top status chip now reads **P1.5 + P2
  PASS · V1.1: P3/P4 NOT ACHIEVED · PARTIAL** (amber). It never claims full V1.1; the overall
  `acceptance.verdict` remains FAIL and the P0/P1 evidence tab shows FAIL / NOT ACHIEVED.
- P2 adds 4-card + 11-state rails: at ≤820 px height the p15/p2 rail uses tighter card/row
  spacing, hides per-row stage time ranges and the p15/p2 run footer, and clamps the P2/P1.5 stage
  detail to one line; the 1440×900 rail still shows full detail. P2/P1.5 telemetry is dense (two
  charts + ledger + stage); everything fits above the dock at both target viewports.
- P2 is **single-gear insertion on shaft A only**: no second gear (P3), no phase alignment, no
  locking/retention feature, no hand-driven meshing (P4), no hardware validation. The MuJoCo
  shaft/seat/stage are rendered visually; the browser does not simulate contact.
- Orbit state is not persisted; double-click resets to the active preset.
- Trajectory files are immutable recordings; the UI never simulates physics.
- Overview auto-fit and the close-up station overrides are tuned for the current workcell
  composition; if the rig/hand layout or camera targets change materially, revisit
  `resolvePreset()` / `CAMERA_OVERRIDES` in `src/scene.js` and the fallback presets in
  `src/layout.js`.
- The bundled sample trajectories are illustrative only (see above).

---

## Credits & licences

- **CRAFT Hand** — MIT, © 2026 Leo Lin. Articulated hand meshes / joint structure; see
  `assets/hand/CRAFT-hand-MJCF/LICENSE` and `assets/LICENSES.md`.
- **Poly Haven** — CC0 1.0. `aerodynamics_workshop_1k.hdr`, `metal_tool_chest`, `bench_vice_01`,
  `plastic_crate_03`, `adjustable_wrench`, `flathead_screwdriver`, `metal_plate` PBR maps; SHA-256
  provenance in `assets/manifest.json`, terms in `assets/LICENSES.md`, gallery in
  `assets/gallery/index.html`.
- **Parametric gears** — generated in-house by `tools/generate_gears.py` (module 2.0 mm, 20°
  pressure angle, 17T/31T, 48.000 mm centres); no third-party gear geometry.
- **Simulation** — MuJoCo 3.8.1 (`implicitfast`, Newton, dt 1 ms; trajectories sampled at 60 Hz by
  the backend). All 3D data shown is recorded MuJoCo state; the browser only interpolates.
- **P1.5 retractable locating pin** — in-house fixture/simulation work (30 g Z-slide pin, 12 mm
  stroke, annular guide pedestal, fixed transfer zone, 20/20 formal trials, 5/5 fault injection).
  Source material: `/docs/P1_5_REPORT.md`, `/docs/media/p15-demo.mp4`, `/docs/media/p15-poster.jpg`
  (linked from the P1.5 evidence tab and About modal via `meta.links` / `meta.p15`). The P1.5 demo
  video is produced by the lead; this task does not generate it.
- **P2 single-gear insertion** — in-house simulation/fixture work (Ø5.0 mm stepped shaft with
  Ø2.8 mm lead-in tip, Ø20 mm seat, 30 mm deployable stage, 20/20 formal trials, 5/5 fault
  injection). Source material: `/docs/P2_REPORT.md`, `/docs/media/p2-demo.mp4`,
  `/docs/media/p2-poster.jpg` (linked from the P2 evidence tab and About modal via `meta.links` /
  `meta.p2`). The P2 demo video is produced by the lead; this task does not generate it.
- **Interface** — Three.js (MIT), Vite (MIT), system/local fonts only; no CDN or external requests.
