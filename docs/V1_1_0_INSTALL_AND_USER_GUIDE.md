# Bionic Hand Lab v1.1.0 — Install, Run & User Guide

**Release:** `Bionic-Hand-Lab-v1.1.0` · **Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**What you get:** an interactive Three.js showcase (`/animation/`), a prebuilt legacy 4-mode physics viewer (`/`), the formal promo film, screenshots, and essential docs. **Preset animation — not a physics experiment.**

---

## 1. Quick start (recommended, Windows)

**Requirements:** Windows 10/11 · Python 3.11+ (tested on 3.14.4) · Chrome or Edge with WebGL2. **Node.js is not required** to view the prebuilt showcase.

1. Extract `Bionic-Hand-Lab-v1.1.0.zip` (or use the `Bionic-Hand-Lab-v1.1.0/` folder).
2. Run **`scripts\quickstart.bat`** (double-click) or in PowerShell:

   ```powershell
   .\scripts\quickstart.ps1
   ```
   On first run it creates `.venv`, installs Python dependencies from `requirements.txt`, starts the local server and opens:
   - **Showcase:** <http://127.0.0.1:8765/animation/>
   - Legacy 4-mode viewer: <http://127.0.0.1:8765/>
3. Press `Ctrl+C` in the console to stop the server.

If port 8765 is already in use by a running Bionic Hand Lab instance, quickstart simply opens the page.

### Manual start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m simulation.server
# open http://127.0.0.1:8765/animation/
```

No internet access is required at runtime: all models, HDRI, textures, videos and libraries are local/bundled (the 3D app is prebuilt in `animation/dist` and `web/dist`).

### Run without installing Python (video only)

Open `docs/media/p3-animation-v1.1.0.mp4` in any H.264-capable player (VLC, Windows Media Player, Chrome/Edge). Optional subtitles: `docs/media/p3-animation-v1.1.0-en.srt` / `-zh.srt`.

---

## 2. Using the showcase

Open `http://127.0.0.1:8765/animation/`.

### First load

A boot overlay shows asset loading progress (CRAFT hand rig → 17T/31T gear meshes → workshop HDRI → stage). It disappears when ready. If a required asset fails, an explicit error with a **Retry / reload** button appears instead of hanging. A subtle toast reports non-fatal missing decor/HDRI.

### Controls

| Action | How |
|---|---|
| Play / pause | Play button or `Space` |
| Reset (paused at 0) | Reset button or `R` |
| Seek | Drag the timeline; `←`/`→` = ±1 s |
| Stage jump | Click a stage in the left list or a timeline band; `Shift+←`/`Shift+→` = previous/next |
| Previous / next stage | ‹ / › buttons |
| Speed | 0.5× / 1× / 2× |
| Loop | `LOOP` toggle |
| Cameras | 8 buttons or `1`–`8`; `AUTO` follows the stage; `A` toggles |
| Cinema mode | `CINEMA` button (or URL `?promo=1`); `Esc` or `EXIT` returns |
| Language | `EN` / `中文` or `L` |
| About & honest limits | Info button ⓘ or `?` / `I`; `Esc` closes |
| URL state | `?t=25&camera=mesh&lang=zh&paused=1&promo=1&fx=0&loop=1&speed=2&info=1` |

The **top amber badge** always reads `PRESET ANIMATION · NOT PHYSICS-VERIFIED`; the telemetry panel is marked `PRESET`; the letter **A/B/48.000 mm** legends are etched on the sub-plate.

### The 12 stages

1. **Workcell Initialize** (0–4.0 s) — 17T at A; 31T on N2; pin extended; hand home.
2. **Hand Approach** (4.0–8.5) — straight/open fingers approach the nest, clearing the seated 17T.
3. **Finger Closure** (8.5–12.5) — closure to the settled static grasp pose.
4. **Locating Pin Retract** (12.5–16.5) — pin moves 12.0 mm down; travel rail/pointer makes it visible.
5. **Gear Lift** (16.5–22.0) — 31T clears nest/pin and is drawn to the lifted hold point.
6. **Attitude Adjust** (22.0–28.5) — tilt to ≈13.4°, roll 6°, yaw 0→30°, then level.
7. **Transport to B** (28.5–34.5) — swings above the assembly area.
8. **Phase Alignment** (34.5–41.0) — moves above B; yaw →174.193548°; lock at 41.0 s.
9. **Lower & Mesh** (41.0–48.0) — tooth contact ≈44.0 s; shaft entry ≈44.3 s; seated 47.3 s; insertion 8.50 mm.
10. **Release & Withdraw** (48.0–54.5) — fingers open; hand returns home; gears stay seated.
11. **Transmission Demo** (54.5–64.5) — 17T +180°; 31T −98.71°; exact −17/31.
12. **Final Product** (64.5–72.0) — hero view of the assembled pair at 48.000 mm.

### Telemetry meanings (all PRESET-derived)

| Field | Meaning |
|---|---|
| Centre distance | 48.000 mm (fixed by A/B geometry) |
| Theoretical ratio | ω31/ω17 = −17/31 = −0.548387 |
| Mesh phase error | difference from ideal phase; `LOCKED · 0.00°` from 41.0 s |
| Pin2 travel | 0 → 12.0 mm during pin retract |
| Insertion depth | 0 → 8.50 mm; begins when 31T hub reaches shaft B top |
| Gear poses | 17T fixed at A; 31T X/Y/Z mm + tilt/yaw; A=(12.1,68.1,27), B=(60.1,68.1,27) |
| ω17 / ω31 | instantaneous preset angular velocities (deg/s); zero outside drive |
| Hand joints | 15 actuator targets (index/middle/ring/pinky: spread,a,b; thumb: mcp,t2,t3) with real range bars |

### Cinema / promo mode

Click **CINEMA** or open `/animation/?promo=1`. Product panels are hidden; a chapter overlay shows stage number, title, a one-line explanation, fact strip, progress and the preset badge. The 8 stage cameras are used automatically. Press `Esc` or `EXIT` to return. The v1.1.0 promo film was captured from this mode at 1920×1080 / 30 fps.

### About / honest limits

The ⓘ button opens the bilingual disclosure: real assets/topology, real physics status (P1.5 PASS, P2 PASS, P3-R4 BLOCKED), what is staged (grasp release, lift, attitude, carry, insertion, release, transmission), the 31T solid collision disc, residual hand–31T overlap ≤2.85 mm, and links to v1.1.0 evidence.

---

## 3. Performance, compatibility & troubleshooting

| Symptom | Action |
|---|---|
| Page stays on boot or shows fatal | Confirm `http://127.0.0.1:8765/animation/` is served by this project (not `file://`). Click **Retry / reload**; check console/network for `/assets/...`. |
| Low frame rate / integrated GPU | Add `?fx=0` to disable bloom composer; reduce browser window size; close other GPU-heavy tabs. |
| WebGL context lost | An explicit overlay appears; reload the page. `dispose()` is exposed for automation/cleanup. |
| Port 8765 busy | Stop the other process or set `BHL_PORT` for `python -m simulation.server` (URL port must match). Quickstart detects an existing Bionic instance and opens it. |
| Language wrong | `?lang=zh` or the EN / 中文 buttons. |
| Screenshots/video only | See `screenshots/` and `docs/media/` in this package. |
| Uninstall | Delete the extracted folder. No registry, service, driver, system config or global install is modified. |

**Tested browsers:** Chrome 160 headless & visible (Windows 11, ANGLE/D3D11 hardware and SwiftShader), responsive layouts 1920×1080, 1440×900, 1280×800, 1024×768, 768×900, 390×844. Other Chromium-based browsers should work; Safari/Firefox are not certified.

**Stability notes:** deterministic seeking; long-run two full passes 0..72 s left GPU geometry/texture counts unchanged (221/36); `dispose()` released geometries 221→1, textures 35→14; refresh/re-entry rebuilds cleanly; blocked-asset path shows Retry and recovers after reload. No telemetry is sent anywhere; the server is local only.

---

## 4. Package layout (consumer release)

```
Bionic-Hand-Lab-v1.1.0/
├─ README.md / README.zh-CN.md        promotional bilingual readme
├─ LICENSE / NOTICE                    Apache-2.0 code / attribution
├─ requirements.txt
├─ scripts/  quickstart.ps1/.bat  serve.ps1  setup.ps1
├─ animation/dist/                    prebuilt interactive showcase (Three.js)
├─ web/dist/                          prebuilt legacy 4-mode viewer
├─ simulation/                        local FastAPI server (no research code required)
├─ assets/                            real CRAFT hand, gears, Poly Haven HDRI/decor + licences
├─ runs/ experiments/                 P1.5/P2 runs & small metadata for legacy viewer
├─ docs/                              v1.1 docs, P2/P3 summaries, THIRD_PARTY_LICENSES, media
├─ screenshots/                       curated 1920×1080 / 1440×900 stage shots
└─ SHA256SUMS.txt                     every-file checksum
```

Research archive (P3-R1–R4 raw evidence, reports, tests, v1.0.0 release, source of animation) stays in the project repository `reports/`, `docs/P3_*`, `animation/src`, `tests/` — **not** duplicated into the consumer package.

## 5. Developer rebuild & tests (repository, not consumer package)

```powershell
# front-end build (reuses existing web/node_modules; install with npm ci if absent)
node web/node_modules/vite/bin/vite.js build --config animation/vite.config.js

# tests
node --test animation/tests/*.test.mjs          # 20 Node tests
node animation/tests/ui-regression.mjs          # 60 Playwright UI checks (needs server + Chrome)
.\.venv\Scripts\python.exe -m pytest tests -q   # full suite incl. v1.1 guards
.\.venv\Scripts\python.exe tools\audit_project.py

# evidence / video (optional)
.\.venv\Scripts\python.exe animation\tools\check_gear_mesh.py
.\.venv\Scripts\python.exe animation\tools\check_hand_gear_clearance.py
node animation\tools\capture_promo_v11.mjs
.\.venv\Scripts\python.exe animation\tools\make_cards_v11.py
```

## 6. Honest boundary (read before presenting)

- **Real physics:** P1.5 PASS, P2 PASS; P3-R1/R2/R4 **BLOCKED**; P3-R3/P4 not executed; full V1.1 FAIL / PARTIAL.
- **Showcase v1.1.0:** preset visual product. Grasp pose = settled static MuJoCo contact snapshot; everything else is choreography. Residual hand–31T soft-contact overlap 2.85 mm; hand–17T 0; not a force-closure or dynamic-stability proof.
- **Transmission** is a kinematic 17T-drive demonstration, not measured hand-driven meshing.
- Do **not** describe this showcase as a P3 physics pass or mechanical feasibility proof.

Contact: **Lei Meng · evangel2022@163.com**
