# Bionic Hand Lab

### Precision Dexterous Gear Assembly · fixed-base CRAFT hand · MuJoCo + Three.js

**Author & maintainer:** **Lei Meng** · [evangel2022@163.com](mailto:evangel2022@163.com)  
**版本 / 中文说明:** [README.zh-CN.md](README.zh-CN.md)  
**Date:** 2026-12-25 (Asia/Shanghai) · **Current release:** `1.1.0` (Bionic Hand Lab v1.1.0 showcase) · **Physics baseline:** P1.5 PASS · P2 PASS · P3-R4 BLOCKED (unchanged)  
**Verdict:** **Showcase product v1.1.0 DELIVERED** (preset animation, with disclosed limits) · **Physics/V1.1 acceptance remains PARTIAL / FAIL** — P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 not executed.

![Bionic Hand Lab v1.1.0 — precision dexterous assembly showcase](docs/media/v1_1_0_banner.png)

> **What v1.1.0 is:** a polished, interactive 3D assembly showcase — **17T / 31T · 48.000 mm · ω31/ω17 = −17/31** — built on the real CRAFT five-finger hand rig, real gear meshes, real mesh phase and local Poly Haven assets. It is a **preset visual demonstration**, not a physics experiment: **`PRESET ANIMATION · NOT PHYSICS-VERIFIED`**. The P3 real grasp/assembly research remains **BLOCKED**; the animation does not change that verdict.

> **P2 is real and measured:** the fixed-base CRAFT hand lifts the 17T gear **flat** off the retractable-pin nest (peak 11.59 mm), carries it over shaft A (0.06 mm off, 7.95° axis tilt), a 30 mm horizontal stage deploys **contact-free** beneath it, the hand lowers the gear **8.5 mm into engagement** on a real Ø5.0 mm tapered shaft (Ø5.2 mm bore, 0.1 mm radial clearance), seats it on the seat, opens all fingers, and the gear stays put: **offA 0.07 mm · axis tilt 0.00° · hand clear 100 % · drift 0.000 mm / 1.5 s · 20/20 formal trials · 5/5 injected faults safely aborted**.  
> **P3 continuation (R1/R2) — BLOCKED:** a systematic 15,000-configuration workspace map, 13 compatible N2–B layouts × 71 MuJoCo dynamic candidates, and two passive fixture families (7-post cage, C-shaped wall) produced **0 usable 31T grasps** for 48 mm assembly. Flat grasps (1.9–4.5°) tilt 30–90° when pin2 retracts; passive guides either let the gear escape (30–37°) or wedge/support it (5 guide contacts, no lift). The only low-tilt free lift (19°) ended ~50.8 mm from B. R3 was **not executed**; no P3 20/20, P3 UI mode or P3 video exists. See [P3 Final Acceptance](docs/P3_FINAL_ACCEPTANCE_REPORT.md), [R1](docs/P3_R1_GRASP_FEASIBILITY_REPORT.md), [R2](docs/P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md).
>
> **P3-ANIMATION — a separate preset visual product (NEW, 2026-12-25):** an independent, interactive Three.js assembly demonstration is available at **`/animation/`** (source in `animation/`; 12 stages / 72.0 s; 8 cameras; EN/中文; timeline; telemetry). It reuses the **real CRAFT hand rig and 20-DOF ranges**, real 17T/31T GLBs, 48.000 mm A–B geometry, the real tooth-phase relation and local Poly Haven HDRI/decor; the grasp pose uses a settled static MuJoCo contact configuration. **All motion is a preset choreography, not a MuJoCo finding**; the top badge and telemetry say `PRESET ANIMATION · NOT PHYSICS-VERIFIED`. It does **not** change the P3-R4 BLOCKED verdict. Demo video: [p3-animation-demo.mp4](docs/media/p3-animation-demo.mp4) (79.0 s). See [P3-ANIMATION Acceptance](docs/P3_ANIMATION_ACCEPTANCE_REPORT.md), [Technical Notes](docs/P3_ANIMATION_TECHNICAL_NOTES.md), [Test Report](docs/P3_ANIMATION_TEST_REPORT.md), [Animation README](animation/README.md).
>
> **Not achieved:** the second 31T gear, second shaft at 48 mm, phase alignment/locking, and hand-driven meshing (P3/P4). The P0/P1 servo-driven meshing rig is historical evidence only and is **not** P4. Full V1.1 therefore remains **FAIL**; project verdict is **PARTIAL**. See [V1.1 Final Acceptance](docs/V1_1_FINAL_ACCEPTANCE.md), [P2 Report](docs/P2_REPORT.md), [P4](docs/P4_REPORT.md), and [P3 continuation reports](reports/p3_continuation/README.md).
>
> **P3-R4 final grasp/attitude campaign — BLOCKED (C):** direct collision-geometry analysis shows the 31T collision `ring_*` pieces form a **solid disc r=3.13–28.5 mm at z±7 mm** (no exposed hub/web; only a 4.5 mm × 10 mm tooth-rim band is grippable). Hub pinch/low collar are geometrically impossible (collar: 114 contact points at rest); a new **75-candidate diametric thumb-opposed rim-pinch** screen yielded **0/75** free low-tilt lifts; pin2 engagement 2/4/6/8/10 mm all failed; 2-pad/3-pad rim grasps tilt 25–90° on fixture release. No Gate 1–4 pass; R4-B/C/D and R3 not executed. See [P3-R4 Final Report](docs/P3_R4_FINAL_REPORT.md), [R4-A](docs/P3_R4A_GRASP_GEOMETRY_REPORT.md), [R4-B](docs/P3_R4B_ATTITUDE_REORIENTATION_REPORT.md), [R4-C](docs/P3_R4C_PASSIVE_RELEASE_REPORT.md), [R4-D](docs/P3_R4D_JOINT_PATH_REPORT.md), [reports/p3_r4/](reports/p3_r4/README.md).

---

# ✦ v1.1.0 Showcase — 17T / 31T Assembly in Motion

**Repository:** [github.com/evangel2022/Bionic-Hand-Lab](https://github.com/evangel2022/Bionic-Hand-Lab) · **Release:** [v1.1.0](https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0)

A precision assembly cell where a **fixed-base CRAFT five-finger hand** handles a **31T gear (Ø66 mm, 45.6 g)** and presents it to a **17T pinion** at **48.000 mm** — an interactive Three.js showcase with a full 12-stage film, 8 camera stations, deterministic timeline and bilingual technical UI.

> **The problem it solves:** how do you present complex dexterous gear assembly clearly and credibly when the real P3 grasp research is still blocked? Bionic Hand Lab v1.1.0 separates the two honestly: **real physics results stay real, preset animation is clearly labelled, and every geometry/kinematics claim is checked.** The result is a product you can demo, inspect and hand to an audience — without pretending a blocked physics problem is solved.

![Bionic Hand Lab v1.1.0 — cover](docs/media/v1_1_0_cover.png)

*Final product — 17T pinion meshed with the 31T gear on fixed twin shafts, 48.000 mm centre distance. Live Three.js preset animation; PRESET badge always visible.*

## Watch the film

- **Formal promo film (v1.1.0):** [docs/media/p3-animation-v1.1.0.mp4](docs/media/p3-animation-v1.1.0.mp4) — **1920×1080 · 30 fps · H.264 · 79.0 s** · 3 s intro + 72.0 s 12-stage film + 4 s outro · no music/voice (subtitles & narration script provided: [video script](docs/V1_1_0_VIDEO_SCRIPT.md)).
- **Earlier v1.0.0 film (archived):** [docs/media/p3-animation-demo.mp4](docs/media/p3-animation-demo.mp4) — 1440×900 · 15 fps · 79.0 s.
- **Interactive product:** start the server and open **`http://127.0.0.1:8765/animation/`** (click **CINEMA** for the clean presentation view).

![Animated preview — preset 17T/31T assembly](docs/media/v1_1_0_demo.gif)

*Short preview (13 s, 720 px, 12 fps) — phase alignment → lower & mesh → 17T-driven transmission → final product. Full 1080p30 film above.*

| Grasp — 31T on the locating nest | Phase alignment & lowering |
|---|---|
| ![grasp](docs/media/v1_1_0_grasp.png) | ![mesh](docs/media/v1_1_0_mesh.png) |
| **Transmission — 17T drive, ω31/ω17 = −17/31** | **Cinema mode — final product** |
| ![transmission](docs/media/v1_1_0_transmission.png) | ![promo](docs/media/v1_1_0_promo_final.png) |

More stage screenshots: [docs/media/README.md](docs/media/README.md) and `reports/v1_1_0/screenshots/`.

## What is inside

- **12-stage / 72.0 s assembly film** — initialize → hand approach → finger closure → pin retract → lift → attitude adjust → transport → phase alignment → lower & mesh → release & withdraw → transmission → final product.
- **8 camera stations** — Workcell, Grasp close-up, Locating pin, Attitude adjust, Transport, Phase align, Mesh & seat, Final product; Auto follows the stage, manual override anytime.
- **Full timeline control** — play/pause, reset, drag-scrub, stage jump, prev/next, 0.5×/1×/2×, loop; deterministic seek/repeat; keyboard shortcuts (`Space`, `R`, `←/→`, `Shift+←/→`, `1–8`, `A`, `L`, `?`, `Esc`).
- **Cinema / promo mode** — one click or `?promo=1` gives a clean chapter overlay over the live animation (used for the formal film).
- **Technical telemetry panel** — 15 hand joint targets, 17T/31T poses & yaw/tilt, pin travel, insertion depth, phase error/lock, angular velocities, 48.000 mm, −17/31 — all marked **PRESET**.
- **Bilingual EN / 中文 UI** with About & honest-limits modal, keyboard support and responsive layouts (1920 → 390 px).
- **Product hardening** — asset loading progress, explicit fatal + retry on load failure, WebGL context-loss handling, GPU resource disposal, refresh/re-entry, repeated-playback stability, no horizontal scroll.
- **v1.1.0 visual upgrade** — petrol gradient backdrop, calibrated PBR metals & environment, soft ACES tone mapping + restrained bloom, etched A/B/48.000 mm plate legends, re-timed lift/attitude/phase, per-stage camera push-in/orbit, richer hero shot.
- **Contact improvement** — hand–17T collision-diagnostic overlap **0.55 mm → 0** (carry/phase pulse removed); hand–31T maximum soft-contact overlap remains **2.85 mm**, disclosed.
- **Evidence & docs** — v1.1.0 acceptance, technical notes, install guide, changelog, licence audit, test report, promo script/SRT, SHA-256 manifest and independent release package.

## Architecture

```
CRAFT hand rig + 20-DOF manifest ─┐
real 17T/31T gear GLBs + spec ────┼─► Three.js stage (stage.js)
Poly Haven HDRI + CC0 decor ──────┘        │  PBR / ACES / subtle bloom / shadows / 8 cameras
                                           ▼
choreography.js (pure, deterministic) ─► 12 stages · 72.0 s · poses · gear path · phase · ratio
                                           │
                      ┌────────────────────┴─────────────────────┐
                      ▼                                          ▼
        interactive product UI (main.js)                 cinema / promo overlay
  timeline · cameras · telemetry · EN/中文 · modal      chapter titles · progress · clean view
                      │                                          │
                      └────────────► FastAPI (simulation/server.py) ◄── /animation static mount
                                    legacy four-mode app at / (untouched)
```

**Real vs preset vs static diagnostic**

| Layer | Status |
|---|---|
| CRAFT hand topology, axes, ranges; 17T/31T geometry; 48.000 mm; 174.193548° mesh phase; −17/31 ratio | **Real / checked** — manifest signature, 17/31 collision tooth counts, tooth-profile clearance 0.0759–0.0769 mm; half-pitch error −2.8753 mm |
| P1.5 / P2 physical results | **Real PASS, preserved** — 20/20, 5/5, 8.50 mm, offA 0.07 mm, tilt 0.00° |
| P3-R1/R2/R4 real grasp/assembly | **BLOCKED** — unchanged; 31T collision ring is a solid disc r=3.13–28.5 mm; no Gate 1–4 pass |
| Grasp pose | **Settled static MuJoCo contact snapshot** (≈0.5° axis tilt, 13 hand–31T contacts, 0 hand–17T) — a real state, not a dynamic grasp validation |
| Pin retract, lift, attitude, carry, insertion, release, drive | **Preset choreography** — not MuJoCo-validated; disclosed in UI, modal, docs |
| Collision diagnostic | **Static diagnostic** — hand–31T ≤2.85 mm soft-contact overlap; hand–17T 0; 0 hand–gear contacts after release |
| 17T-driven transmission | **Kinematic display** — exact −17/31, not a measured hand-driven meshing experiment |

## Install & run

**Requirements:** Windows 10/11, Python 3.11+ (tested 3.14.4), a WebGL2 browser (Chrome/Edge recommended). Node.js is **not needed** to view the prebuilt showcase.

```powershell
# from the release root (or repository root)
.\scripts\quickstart.ps1          # creates .venv if needed, installs Python deps, starts server
# or double-click scripts\quickstart.bat
# then open:
#   http://127.0.0.1:8765/animation/     ← v1.1.0 showcase
#   http://127.0.0.1:8765/               ← legacy four-mode physics viewer
```

Manual: `python -m venv .venv` → `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.\.venv\Scripts\python.exe -m simulation.server`.  
Developer rebuild: `node web/node_modules/vite/bin/vite.js build --config animation/vite.config.js`; tests: see [Test Report](docs/V1_1_0_TEST_REPORT.md). Full guide: [Install & User Guide](docs/V1_1_0_INSTALL_AND_USER_GUIDE.md).

## Controls

| Action | UI / keyboard |
|---|---|
| Play / pause · reset | Play button / `Space` · Reset / `R` |
| Seek ±1 s · previous / next stage | Timeline drag / `←` `→` · `Shift+←/→` or side list |
| Speed · loop | 0.5× / 1× / 2× · LOOP |
| Cameras 1–8 · auto camera | camera buttons / `1–8` · AUTO / `A` |
| Cinema mode | CINEMA button or `?promo=1`; `Esc` exits |
| Language · About & limits | EN / 中文 or `L` · info button / `?` |
| URL state | `?t=25&camera=mesh&lang=zh&paused=1&promo=1&fx=0` |

## Technical parameters

| Parameter | Value |
|---|---|
| Gears | 17T pinion · 31T gear (real GLBs; 17/31 real collision teeth) |
| Centre distance | **48.000 mm** at all times |
| Theoretical ratio | **ω31 / ω17 = −17 / 31 = −0.548387** (final: 17T +180.0°, 31T −98.71°) |
| Mesh phase | **174.193548°** = π − π/31; continuous; tooth clearance 0.0759–0.0769 mm |
| 31T | Ø66 mm tip, 45.6 g, Ø6.2 mm bore; collision ring solid disc r=3.13–28.5 mm |
| Hand | CRAFT 5-finger, **20 hinge joints / 15 driven DOF**; real axes/ranges; no wrist/arm/second hand |
| Pin / seats | Ø5.8 mm pin, 12.0 mm travel; seat top 20.0 mm; shaft top 28.5 mm; insertion **8.50 mm** |
| Timeline | 12 stages · 72.0 s · 30 fps film; 8 cameras; deterministic |
| Film | **1920×1080 · 30 fps · H.264 High / yuv420p · 79.0 s** (3 s intro + 72.0 s + 4 s outro) |
| Tests | 20 Node · **60 Playwright UI** · **76 pytest** · audit OK (see Test Report) |

## v1.1.0 changes (short)

Visual scene & materials · camera direction & re-timed phase/lift · cinema mode · **new 1920×1080 / 30 fps formal film with intro/outro** · hand–17T overlap → 0 · lifecycle/error/retry/dispose hardening · expanded tests · bilingual promotional README + install/technical/changelog/acceptance docs · clean consumer release package. Full list: [V1_1_0_CHANGELOG.md](docs/V1_1_0_CHANGELOG.md).

## Licence & contact

Code **Apache-2.0** · docs/artwork **CC BY 4.0** · CRAFT Hand **MIT** (© 2026 Leo Lin) · Poly Haven **CC0**. Third-party assets keep their original licences — see [Licence Audit](docs/V1_1_0_LICENSE_AUDIT.md), [THIRD_PARTY_LICENSES.md](docs/THIRD_PARTY_LICENSES.md), [assets/LICENSES.md](assets/LICENSES.md). No third-party music, voice or fonts are bundled.

**Author & maintainer:** **Lei Meng** · **evangel2022@163.com**  
**Release:** `Bionic-Hand-Lab-v1.1.0` · [GitHub Release v1.1.0](https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0) · SHA-256 `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697` · [Acceptance report](docs/V1_1_0_ACCEPTANCE_REPORT.md)

---

## Historical physics research record (P0–P4 / P1.5 / P2 / P3)

*Everything below preserves the original P1.5/P2 physical results and P3-R1–R4 BLOCKED evidence. The v1.1.0 showcase does not alter those conclusions.*

![P2 seated gear](docs/media/p2-final-1440.png)

*P2 at release (t ≈ 13.2 s): hand clear, gear seated on the fixed seat around the Ø5.0 mm shaft at A. Live view of recorded MuJoCo states — not a prerendered animation. Screenshots/video are listed in [docs/media/README.md](docs/media/README.md).*

---

## 1. What works

| Capability | Result | Evidence |
|---|---|---|
| Professional assets & CAD | CRAFT Hand (MIT), 6 Poly Haven models + HDRI + PBR set (CC0); 17T/31T involute gears m=2, α=20°, a=48.000 mm, 96 convex collision pieces | [assets/manifest.json](assets/manifest.json), [GEAR_GEOMETRY_AUDIT.md](docs/GEAR_GEOMETRY_AUDIT.md) |
| P0/P1 fixed-centre meshing | Servo-driven 17T→31T: ratio **−0.54838874** vs −17/31 (**0.0003 %** error); opposite rotation | [P0_PHYSICS_REPORT.md](docs/P0_PHYSICS_REPORT.md), [latest_meshing.json](runs/latest_meshing.json) |
| P1 hand dexterity | Contact grasp + arbor-guided lift, peak 8.55 mm, returned within 0.14 mm — **partial** (pin stays engaged) | [latest_dexterity.json](runs/latest_dexterity.json) |
| P1.5 retractable pin | Real 30 g pin on Z slide, 12.015 mm travel; max upward pin force 0.051 N; gear rise −0.14 mm; flat-free hold, 13.39 mm transport | [P1_5_REPORT.md](docs/P1_5_REPORT.md), 20/20, 5/5 faults |
| **P2 flat lift + transport** | Peak 11.59 mm free lift; axis tilt ≤ 10° in verify window; target offA **0.062 mm**, tilt **7.95°**; 0 fixture contacts | [P2_REPORT.md](docs/P2_REPORT.md) |
| **P2 alignment & stage** | Shaft A (12.1, 68.1) mm; Ø5.0 shaft in Ø5.2 bore (0.1 mm radial clearance), 8.5 mm engagement; 30 mm stage deploys with **0 gear-contact frames**, gear displacement 0.22 mm | [p2_geometry.json](experiments/p2_geometry.json) |
| **P2 insertion, seating, release** | Hand lowers 9 mm onto tapered tip; final offA **0.07 mm**, axis tilt **0.00°**, hand clear **100 %**, 120 seat contacts, drift **0.000 mm** / 1.5 s | [latest_p2.json](runs/latest_p2.json) |
| **P2 repeatability & faults** | **20/20** formal, all frames byte-identical; **5/5** faults detected → `SAFE_ABORT`, 0 false success | [p2_formal_20.json](experiments/p2_formal_20.json), [p2_failures.json](experiments/p2_failures.json) |
| Four-mode Three.js lab | Transmission (PASS) · historical dexterity (PARTIAL) · P1.5 (PASS) · **P2 (PASS)**; 3D stage/shaft, state rail, telemetry, charts, evidence modal, cameras, keyboard | [VISUAL_QUALITY_REPORT.md](docs/VISUAL_QUALITY_REPORT.md), `web/dist` |
| Reproducible pipeline | MuJoCo 3.8.1 → 60 Hz trajectory JSON → FastAPI → Three.js; deterministic; **76 tests** | [DATA_CONTRACT.md](docs/DATA_CONTRACT.md), [EXPERIMENT_LOG.md](docs/EXPERIMENT_LOG.md) |

### P2 in one paragraph

`simulation/p2.py` runs 11 states over 14.0 s (841 frames @ 60 Hz, dt 1 ms): `INITIALIZE → FIRST_GEAR_APPROACH → FIRST_GEAR_GRASP → FIRST_PIN_RETRACT → FIRST_GEAR_FREE_LIFT → FIRST_GEAR_TRANSPORT → FIRST_SHAFT_ALIGNMENT → FIRST_GEAR_INSERTION → FIRST_GEAR_SEATING → FIRST_GEAR_RELEASE → P2_SUCCESS`. The gear is a free 6-DOF body throughout; no pose is written after initialisation. The 80 g horizontal stage carries only the seat/shaft/tip and is parked 30 mm away until the gear is held above shaft A; its deployment is verified contact-free. The hand — not the fixture — performs the axial lowering and release. See [P2_REPORT.md](docs/P2_REPORT.md) for geometry, rejected designs, trajectory and checks.

## 2. What is NOT there (honest boundary)

- **P3 — two-gear assembly at 48 mm: BLOCKED.** R1/R2 systematic study concluded **`INFEASIBLE_WITH_CURRENT_HARDWARE`** for the fixed CRAFT hand: 15,000-config workspace map (96–107 rim centres, 334 hub centres), 13 compatible N2–B layouts, 71 dynamic candidates → **0 usable**; the only low-tilt free lift was ~50.8 mm from B at 19°. Passive post cage and C-wall failed to give a free flat hand-only lift (escape vs wedge/support). R3, P3 20/20, P3 fault study, P3 UI and P3 video were **not executed**. Details: [P3 Final Acceptance](docs/P3_FINAL_ACCEPTANCE_REPORT.md), [R1](docs/P3_R1_GRASP_FEASIBILITY_REPORT.md), [R2](docs/P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md), [R3-not-executed](docs/P3_R3_ASSEMBLY_REPORT.md), `reports/p3_continuation/`.
- **P4 — hand-driven meshing: NOT EXECUTED.** Blocked by P3. The preserved P0/P1 fixed-centre rig is **servo-driven** and must not be counted as hand-driven meshing. See [P4_REPORT.md](docs/P4_REPORT.md).
- No lock, no two-gear formal 20/20, no full V1.1 state machine, no P3/P4 UI modes, no full V1.1 video. P2 has an **active 80 g stage** (disclosed fixture optimization, contact-free during deployment); a strict “fixed shaft at all times” reading is a valid reservation.
- No hardware validation. Pin μ = 0.005 and other contact parameters are simulation design assumptions. P2 is a deterministic fixed-input study, not a statistical Monte-Carlo robustness campaign.

## 3. Run it

Requirements: Windows 10/11, Python 3.14 (tested 3.14.4), Node.js 20+ (tested 26), Chrome/Edge, ~1 GB disk. No WSL, drivers or admin rights.

```powershell
cd Bionic-Hand-Lab
.\scripts\setup.ps1          # one-time
.\scripts\run_all.ps1        # re-record + studies + tests + serve
.\scripts\serve.ps1          # if runs/dist/.venv already present
```

Open **http://127.0.0.1:8765**; the server binds only to `127.0.0.1:8765`.

Manual commands:

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -m simulation.p2            # production -> runs/latest_p2.json
.\.venv\Scripts\python.exe -m simulation.p2_geometry   # alignment/insertion/clearance
.\.venv\Scripts\python.exe -m simulation.p2_formal     # 20/20
.\.venv\Scripts\python.exe -m simulation.p2_failures   # 5 faults
.\.venv\Scripts\python.exe -m simulation.p3_reach      # P3 analysis only
.\.venv\Scripts\python.exe -m simulation.p15           # frozen P1.5
.\.venv\Scripts\python.exe -m pytest tests -q          # 76 passed
.\.venv\Scripts\python.exe -m simulation.server
```

### UI controls

| Input | Action |
|---|---|
| `Space` | Play / pause |
| `R` | Restart current run |
| `1` / `2` / `3` / `4` | Transmission / Dexterity / P1.5 / **P2** |
| `C` | Cycle camera presets |
| `E` | Evidence & Acceptance panel |
| `?` | Keyboard help |

Recorded modes: `?mode=meshing`, `?mode=dexterity`, `?mode=p15`, **`?mode=p2`**. Evidence tabs: P0/P1 FAIL, P1.5 PASS, **P2 PASS**; the top bar always keeps P3/P4/full V1.1 not achieved (project **PARTIAL**).

## 4. Evidence index

- **[V1.1 Final Acceptance](docs/V1_1_FINAL_ACCEPTANCE.md)** — requirement matrix, final PARTIAL verdict, Git/change inventory
- **[P2 Report](docs/P2_REPORT.md)** — design alternatives, fixture geometry, timeline, trajectory, checks, limits
- [P3 Report](docs/P3_REPORT.md) · [P4 Report](docs/P4_REPORT.md)
- [Physics & Geometry Authenticity](docs/PHYSICS_AUTHENTICITY_REPORT.md) · [Fault Recovery](docs/FAULT_RECOVERY_REPORT.md) · [Robustness](docs/ROBUSTNESS_REPORT.md)
- [P1.5 Report](docs/P1_5_REPORT.md) · [P0 Physics](docs/P0_PHYSICS_REPORT.md) · [Acceptance history](docs/ACCEPTANCE_REPORT.md)
- [Visual Quality](docs/VISUAL_QUALITY_REPORT.md) · [Control Architecture](docs/CONTROL_ARCHITECTURE.md) · [Data Contract](docs/DATA_CONTRACT.md) · [Experiment Log](docs/EXPERIMENT_LOG.md)
- P2 data: [p2_geometry.json](experiments/p2_geometry.json) · [p2_formal_20.json](experiments/p2_formal_20.json) / [.csv](experiments/p2_formal_20.csv) · [p2_failures.json](experiments/p2_failures.json) · [p3_reach_analysis.json](experiments/p3_reach_analysis.json)
- Recorded runs: [runs/latest_p2.json](runs/latest_p2.json), [runs/index.json](runs/index.json); P1.5/P0/P1 runs preserved
- Media & SHA-256: [docs/media/README.md](docs/media/README.md); releases: [release/README.md](release/README.md), [SHA256SUMS.txt](SHA256SUMS.txt)
- Tests: `tests/` — 76 total (21 gear + 20 hand + 6 simulation + 5 API + 7 P1.5 + 5 P2 + 3 P3 experimental + 4 P3-ANIMATION v1.0 guards + 5 v1.1/release guards); plus 20 Node choreography/invariant tests and 60 Playwright UI checks

## 5. Repository map

```
Bionic-Hand-Lab/
├─ assets/        CRAFT hand (MIT), 17T/31T gears, Poly Haven CC0, gallery, manifest
├─ simulation/    scene.py, p2*.py, p15*.py, runner.py, p3_reach.py, server.py, ...
├─ runs/          timestamped trajectory.json / metrics.json / run.log + latest_*.json
├─ experiments/   P2 geometry/formal/failures, P3 reach probe, historical P0/P1/P1.5 studies
├─ web/           Vite + Three.js UI (four modes), src/, dist/, screenshots/
├─ tests/         76 automated tests
├─ docs/          reports, media, licenses, acceptance
├─ tools/         gear/hand builders, capture, audit, media tools
├─ scripts/       setup.ps1, run_all.ps1, serve.ps1
├─ release/       historical release notes/checksums (archives via GitHub Releases / research archive)
├─ LICENSE        Apache-2.0 (project code)     ├─ NOTICE
└─ README.md / README.zh-CN.md
```

## 6. Licenses & attribution

- **Project code, simulation, in-house gears, docs:** Apache-2.0 ([LICENSE](LICENSE)) / documentation CC BY 4.0 ([docs/LICENSE](docs/LICENSE)); © 2026 **Lei Meng**.
- **CRAFT Hand:** MIT, © 2026 Leo Lin — original license preserved at [assets/hand/CRAFT-hand-MJCF/LICENSE](assets/hand/CRAFT-hand-MJCF/LICENSE).
- **Poly Haven assets:** CC0 1.0 — authors/sources in [assets/manifest.json](assets/manifest.json); audit in [assets/LICENSES.md](assets/LICENSES.md).
- Third-party components and notices: [NOTICE](NOTICE), [docs/THIRD_PARTY_LICENSES.md](docs/THIRD_PARTY_LICENSES.md). Third-party assets are not relicensed under Apache-2.0.

## 7. Next steps to full V1.1

1. **P3.1 — 31T handling:** design a 31T surround grasp/nest/second retractable pin (Ø6 mm-class) and validate flat lift/transport; pick a 48 mm shaft-B pair inside a validated hand region.
2. **P3.2 — phase & lock:** phase/key feature or hand phase adjustment at a = 48.000 mm; keep gear 1 seated; insert/seat/release gear 2; locking.
3. **P4 — hand-driven meshing:** fixed hand drives the assembled 17T gear; measure real angles/ratio/contact/torque; no servo; 20/20 + faults; full V1.1 state machine/UI/video only when backed by runs.

---

*No git commit, tag, push or GitHub Release has been created. Git has no commits; all files are uncommitted. Publication remains under the user's control.*  
*CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven (CC0) · parametric gears and workcell by Lei Meng · MuJoCo 3.8.1 · Three.js*
