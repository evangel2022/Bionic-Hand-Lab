# Bionic Hand Lab — P3-ANIMATION / v1.1.0 Showcase

> **v1.1.0 update (2026-12-25):** this source now builds **Bionic Hand Lab v1.1.0** — upgraded scene/materials/lighting, camera direction, **cinema mode**, lifecycle/error hardening, hand–17T overlap 0, 1920×1080/30 fps formal film, 60 UI checks. See the v1.1.0 guides: [Install & User Guide](../docs/V1_1_0_INSTALL_AND_USER_GUIDE.md) · [Technical Notes](../docs/V1_1_0_TECHNICAL_NOTES.md) · [Changelog](../docs/V1_1_0_CHANGELOG.md) · [Promo film](../docs/media/p3-animation-v1.1.0.mp4); the v1.0.0 description below remains the baseline overview.

> **Preset, interactive 3D assembly demonstration — NOT a MuJoCo physics result.**  
> Real-physics status is unchanged: **P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL**.

**Author / maintainer:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Stack:** Three.js r170 · Vite 5 · FastAPI (existing project server) · Node 26 · Python 3.14  
**Product version:** `1.1.0` (baseline overview text below written for `1.0.0-p3-animation`; see v1.1.0 docs for current build)

---

## 中文说明（简要）

这是按照 P3-ANIMATION 任务书独立开发的 **31T/17T 齿轮装配演示动画产品**，与 MuJoCo 真实物理实验明确分离。它复用真实 CRAFT 五指手骨架（20 个关节 / 15 个驱动自由度，严格按 `hand_visual_manifest.json` 的真实轴与角度范围）、真实 17T/31T 齿轮 GLB、真实 48.000 mm 中心距以及本地 Poly Haven 环境资产；**没有**增加腕部、机械臂或第二只手，也没有改变手骨架与齿轮几何。

**重要：** P3 真实抓取/装配研究（R1–R4）结论仍为 **BLOCKED**；本动画中的抓取、退销、抬升、姿态调整、搬运、下放、释放与传动均为**预设编排**，不是 MuJoCo 验证结果，不证明机械可行性。界面顶部始终显示 `PRESET ANIMATION · NOT PHYSICS-VERIFIED`，遥测均标注 `PRESET`。详见 `/docs/P3_ANIMATION_TECHNICAL_NOTES.md` 与 `/docs/P3_ANIMATION_ACCEPTANCE_REPORT.md`。

**打开方式：** 启动项目服务后访问 `http://127.0.0.1:8765/animation/`。  
**操作：** 空格播放/暂停 · `R` 复位 · `←/→` ±1 s · `Shift+←/→` 上一/下一阶段 · `1–8` 机位 · `A` 自动机位 · `L` 中英文 · `?` 说明 · 拖动时间轴 · 0.5×/1×/2× · 循环 · 8 个机位。  
**视频：** `/reports/p3_animation/video/p3-animation-demo.mp4`（79.0 s，1440×900，15 fps）。

---

## English

### 1. Open & use

```powershell
# from the repository root
.\.venv\Scripts\python.exe -m simulation.server
# browse: http://127.0.0.1:8765/animation/
```

The page is an independent product at `/animation/`; the legacy four-mode app remains at `/` (untouched). The animation is prebuilt in `animation/dist/`; viewing requires no npm install. For rebuilding/dev, the existing `web/node_modules` (Three.js, Vite, Playwright-core) is reused.

**Controls**

| Action | UI / keyboard |
|---|---|
| Play / pause | Play button / `Space` |
| Reset (pause at 0) | Reset button / `R` |
| Seek ±1 s | Timeline drag / `←` `→` |
| Previous / next stage | Buttons / `Shift+←` `Shift+→` / stage list |
| Speed 0.5× / 1× / 2× | Bottom segmented control |
| Loop | `LOOP` toggle |
| Cameras | 8 camera buttons / `1–8`; `AUTO` / `A` follows the stage |
| Language | EN / 中文 buttons / `L` |
| About & honest limits | Info button / `?` / `I`; `Esc` closes |

### 2. What the 72 s / 12-stage animation shows

1. **Workcell Initialize** (0–4.0 s) — 17T pinion seated at A; 31T gear on elevated nest N2 with locating pin; hand at open home; fixed gantry.
2. **Hand Approach** (4.0–8.5) — fingers straight/open approach N2 (designed not to sweep through the seated 17T at A).
3. **Finger Closure** (8.5–12.5) — closure to a settled contact pose (axis tilt ≈0.5°, 13 hand–31T contacts, 0 hand–17T in the static source state).
4. **Locating Pin Retract** (12.5–16.5) — modelled Ø5.8 mm pin lowers 12.0 mm; travel rail/pointer makes the motion visible; the gear is held by the staged grasp.
5. **Gear Lift** (16.5–22.0) — gear clears nest/pin and is drawn to the lifted hold point (48,64,60) mm.
6. **Attitude Adjust** (22.0–28.5) — preset in-hand move: axis tilts to ≈13.4°, rolls 6°, yaw 0→30°, then returns level.
7. **Transport to B** (28.5–34.5) — swings above the assembly area to (60,60,68) mm.
8. **Phase Alignment** (34.5–41.0) — moves above B (60,70,52) mm; 31T yaw rotates 65°→174.193548°; phase lock at 41.0 s.
9. **Lower & Mesh** (41.0–48.0) — hand lowers to shaft B; first tooth contact ≈44.0 s, shaft entry ≈44.3 s, seated 47.3 s, insertion depth 8.50 mm.
10. **Release & Withdraw** (48.0–54.5) — fingers open; hand returns home; gears stay seated and meshed.
11. **Transmission Demo** (54.5–64.5) — 17T drives +180° (eased); 31T rotates −98.71°; exact ω31/ω17 = −17/31; hand parked.
12. **Final Product** (64.5–72.0) — assembled pair at 48.000 mm; slow hero orbit.

Every stage description, top badge and telemetry panel identifies this as a **preset** demonstration.

### 3. Real assets & real geometry

- **CRAFT hand:** `assets/hand/web/hand_rig.glb`; 20 hinge joints, 15 actuators; 4th joint of each finger/thumb coupled to 3rd as in MuJoCo; axes and ranges read from `assets/hand/hand_visual_manifest.json`. No skeleton/length change, no added wrist/arm/second hand. Joint targets are clamped to real ranges; dense tests find zero violations.
- **Gears:** real `gear_z17.glb` / `gear_z31.glb`; 48.000 mm centre distance; phase 174.193548° = π − π/31; half-pitch error would be 5.806°.
- **Fixtures:** tooling plate; A/B seats (top 20.0 mm) and tapered shafts (top 28.5 mm); elevated N2=(36,90) mm ring (top 43.0 mm) with Ø5.8 mm pin / 12 mm travel; static hand gantry. All are passive presentation geometry; nothing moves the gear except the preset timeline.
- **Environment:** local Poly Haven workshop HDRI + CC0 decor (chest, vice, crate, wrench, screwdriver); PBR metal materials; ACES tone mapping; PCF soft shadows.

### 4. Kinematic & geometric checks

- **Tooth clearance** (`tools/check_gear_mesh.py`, real collision tooth STLs): animation mesh phase samples have **0.0759–0.0769 mm** minimum clearance; correct static phase 0.0769 mm; half-pitch error **−2.8753 mm** overlap. This validates mesh phase, not dynamics.
- **Hand/gear collision diagnostic** (`tools/check_hand_gear_clearance.py`): preset poses are teleported into a throw-away MuJoCo data with the real P3 collision model (not a physics run). Max hand–31T overlap **2.85 mm** (soft contact during lift), max hand–17T **0.55 mm** (close pass near phase alignment); **0** before approach, **0** hand–17T during grasp, **0** after release. Gross interpenetration was eliminated; residual is contact-proxy overlap, not a force-closure proof.
- **No object-pose writes during playback:** gear poses are computed by the deterministic preset timeline in JS, not by MuJoCo; `stateAt(t)` is a pure function. The diagnostic teleport is isolated to the evidence script and never used by the animation.

### 5. Honest limits

1. **P3 real grasp/assembly remains BLOCKED.** P3-R4 showed the fixed CRAFT hand on the 31T solid collision disc cannot satisfy Gates 1–4. This animation is a user-directed visual product, not a solution or proof.
2. The **grasp pose** is a settled static MuJoCo contact configuration, but **pin retract, lift, attitude, carry, insertion, release and transmission are preset** and not physically validated. R4-B in-hand reorientation was NOT achieved.
3. **Transmission** is a kinematic demo (prescribed 17T drive); no torque/load/friction measurement. The hand is parked during the drive.
4. **17T is already seated at A**; P2's insertion of 17T is not re-run. The 17T/31T phase relation and 48 mm distance use the rig geometry verified in the tooth-clearance check.
5. **Contact approximation** as above; visual GLB and collision proxies differ. No claim of zero overlap at sub-frame level, force closure, slip margin, or dynamic stability.
6. No P3 20/20, no P3 5/5 fault study, no P3 production state machine, no legacy P3 mode/telemetry replacement. The `/animation/` product is independent.

### 6. Architecture

| File | Purpose |
|---|---|
| `src/choreography.js` | Pure timeline/data: stages, hand targets, gear path, pin, phase, ratio, insertion, events, `stateAt(t)`, joint-range clamp |
| `src/stage.js` | Three.js stage & asset loading (hand rig, gear GLBs, HDRI, decor), workcell/fixture geometry, camera controller, per-frame update |
| `src/main.js` | UI, i18n, stage list, timeline, speed/loop, cameras, telemetry, labels, modal, keyboard, URL params, `window.__ANIM__` hook |
| `index.html`, `src/styles.css` | Bilingual industrial UI & responsive layout |
| `tests/choreography.test.mjs` + `tests/v1_1.test.mjs` | 20 Node tests (v1.1: 13 choreography + 7 topology/timeline/determinism invariants) |
| `tests/ui-regression.mjs` | 60 Playwright UI checks (v1.1: incl. cinema, dispose, refresh, retry, 1920×1080) + screenshots |
| `tools/` | evidence scripts: mesh clearance, collision diagnostic, static grasp/snapshot recording, grip solver, card/video capture |

**Deterministic hook** for QA/capture: `window.__ANIM__` (`seek`, `play`, `pause`, `reset`, `jumpStage`, `setCamera`, `setAutoCam`, `setLang`, `getState`, `getSnapshot`, `getDiagnostics`). URL: `?paused=1&t=25&camera=mesh&lang=zh&loop=1&speed=2&info=1`.

### 7. Build / test

```powershell
# rebuild front-end into animation/dist (uses existing web/node_modules)
node web/node_modules/vite/bin/vite.js build --config animation/vite.config.js

# tests
node --test animation/tests/*.test.mjs                 # 20
node animation/tests/ui-regression.mjs                 # 60, needs server + Chrome
.\.venv\Scripts\python.exe -m pytest tests -q         # 76 total

# evidence
.\.venv\Scripts\python.exe animation/tools/check_gear_mesh.py
.\.venv\Scripts\python.exe animation/tools/check_hand_gear_clearance.py

# reference renders / media
node animation/tools/capture_body.mjs
.\.venv\Scripts\python.exe animation/tools/make_cards.py
# then ffmpeg (imageio-ffmpeg binary) -> reports/p3_animation/video/p3-animation-demo.mp4
```

Full product/report links: `docs/P3_ANIMATION_ACCEPTANCE_REPORT.md`, `docs/P3_ANIMATION_TECHNICAL_NOTES.md`, `docs/P3_ANIMATION_TEST_REPORT.md`, `docs/P3_ANIMATION_LICENSE_AUDIT.md`, `reports/p3_animation/README.md`.

### 8. Licences & credits

Code Apache-2.0; docs/artwork CC BY 4.0 (© 2026 Lei Meng). CRAFT Hand MIT (© 2026 Leo Lin); Poly Haven assets CC0; third-party licences unchanged. No new third-party downloads. Contact: **Lei Meng · evangel2022@163.com**.
