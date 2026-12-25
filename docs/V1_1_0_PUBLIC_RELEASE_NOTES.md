# Bionic Hand Lab v1.1.0 — Public Release Notes

**Release:** v1.1.0 · **Title:** Bionic Hand Lab v1.1.0 · **Date:** 2026-12-25  
**Author:** Lei Meng · **Contact:** evangel2022@163.com  
**Repository:** https://github.com/evangel2022/Bionic-Hand-Lab  
**Release page:** https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0

> **PRESET ANIMATION · NOT PHYSICS-VERIFIED.** This is a polished, interactive 3D assembly **showcase** built on real CRAFT hand and gear assets. It does **not** change the real-physics research verdict: **P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL**.

---

## 中文（简要）

**Bionic Hand Lab v1.1.0** 是一个面向展示与演示的工业机器人 3D 产品：固定基座 CRAFT 五指手与 17T/31T 齿轮在 **48.000 mm** 中心距下完成 12 阶段装配演示，理论传动比 **ω31/ω17 = −17/31**。包含 12 阶段 72.0 s 完整动画、8 机位、可交互时间轴、影院模式、中英文技术面板，以及 **1920×1080 / 30 fps / 79.0 s** 正式宣传片。

**真实 / 预设边界（必须阅读）**
- **真实资产/几何：** CRAFT 手真实 20 关节拓扑与活动范围、真实 17T/31T 网格、真实碰撞齿数 17/31、真实齿形校验（间隙 0.0759–0.0769 mm）；真实 P1.5/P2 物理成果保留。
- **真实物理结论未变：** P1.5 PASS、P2 PASS；P3-R1/R2/R4 **BLOCKED**；P3-R3/P4 未执行；完整 V1.1 **FAIL**、项目 **PARTIAL**。
- **预设内容：** 退销、抬升、手内姿态调整、搬运、下放、插入、释放与 17T 主动传动均为预设编排，**不是 MuJoCo 物理验证**。抓取姿态使用 MuJoCo 静态落定接触快照（轴倾角约 0.5°、13 个手–31T 接触、0 个手–17T 接触），但不是动态抓取验证；手–31T 仍有 ≤2.85 mm 软接触重叠（已披露），手–17T 为 0。
- 17T 主动传动为运动学展示，不是手驱动啮合实测；17T 预先落座在 A 轴，未重跑 P2 插入；无腕部/机械臂/第二只手。

**v1.1.0 亮点**
- 视觉升级：汽油蓝渐变背景、校准后的 PBR 金属/HDRI、ACES + 克制 Bloom、A/B/48.000 mm 蚀刻铭牌、逐阶段推拉/环绕镜头、更紧凑英雄机位。
- 接触改善：手–17T 碰撞诊断重叠 **0.55 → 0.00 mm**；手–31T 保持披露 2.85 mm。
- 电影化镜头与节奏重排；相位偏航峰值帧间步长 3.02°→2.56°。
- **Cinema 模式**、加载进度、显式错误 + 重试、WebGL 上下文丢失提示、`dispose()` GPU 资源释放、刷新/重入、长时运行稳定。
- 正式影片：**1920×1080 · 30 fps · H.264 High / yuv420p · 79.0 s**（无声，可选 EN/ZH SRT + 旁白脚本）。
- 测试：20 Node、60 Playwright UI、76 pytest、交付审计 130/130、0 断链、81/81 资产哈希；独立消费者安装与完整实时播放测试通过。

**下载与安装**
- 消费者包：`Bionic-Hand-Lab-v1.1.0.zip`（230,005,504 bytes = 219.35 MiB）
- **SHA-256：** `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697`
- 解压 → 运行 `scripts\quickstart.bat`（或 `.\scripts\quickstart.ps1`）→ 打开 `http://127.0.0.1:8765/animation/`。需 Windows + Python 3.11+ + Chrome/Edge；**查看预构建展示不需要 Node.js**。首次安装 Python 依赖需要网络（PyPI 或镜像）。
- 手动：`python -m venv .venv` → `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.\.venv\Scripts\python.exe -m simulation.server`。
- 已知提示：若首次 `pip install` 被中断，请删除解压目录中的 `.venv` 后重跑 quickstart（原 v1.1.0 ZIP 为该行为，已记录）。

**视频与截图**
- 正式影片：[docs/media/p3-animation-v1.1.0.mp4](https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/media/p3-animation-v1.1.0.mp4)（79.0 s，1920×1080，30 fps；SHA-256 `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a`）。
- 字幕/脚本：[docs/V1_1_0_VIDEO_SCRIPT.md](https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/V1_1_0_VIDEO_SCRIPT.md)、`docs/media/p3-animation-v1.1.0-en.srt`、`-zh.srt`。
- 封面/横幅/动图：`docs/media/v1_1_0_banner.png`、`v1_1_0_cover.png`、`v1_1_0_demo.gif`；截图在 `docs/media/`、`reports/v1_1_0/screenshots/`。

**许可证：** 代码 Apache-2.0；文档/原创美术 CC BY 4.0；CRAFT Hand MIT（© 2026 Leo Lin）；Poly Haven CC0。第三方许可证保持原样；未打包第三方音乐/配音/字体。详见仓库 `docs/V1_1_0_LICENSE_AUDIT.md`、`THIRD_PARTY_LICENSES.md`、`assets/LICENSES.md`。

---

## English

**Bionic Hand Lab v1.1.0** is a presentation-grade 3D showcase of a fixed-base CRAFT five-finger hand handling a 31T gear and meshing it with a 17T pinion at **48.000 mm** centre distance: 12 stages, 72.0 s, 8 cameras, interactive deterministic timeline, cinema mode, bilingual telemetry, and a **1920×1080 / 30 fps / 79.0 s** promo film.

### Real vs preset — read before presenting

- **Real assets / geometry:** real CRAFT 20-joint / 15-actuator topology, axes and ranges; real 17T/31T GLBs; real 17/31 collision teeth; real tooth-profile clearance **0.0759–0.0769 mm**; 48.000 mm; ω31/ω17 = **−17/31**; preserved real P1.5/P2 physics results.
- **Real-physics verdict unchanged:** **P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.**
- **Preset choreography:** pin retraction, lift, in-hand attitude, carry, lowering, insertion, release and the 17T-driven transmission are staged — **not MuJoCo-validated**. The grasp pose is a settled static MuJoCo contact snapshot (≈0.5° axis tilt, 13 hand–31T contacts, 0 hand–17T contacts), not a dynamic grasp validation. Residual hand–31T soft-contact overlap ≤**2.85 mm** (disclosed); hand–17T **0.00 mm**.
- Transmission is a kinematic demonstration (hand parked), not a measured hand-driven meshing test. 17T is initially seated at A (P2 insertion not re-run). No wrist/arm/second hand added. 31T collision ring is a solid disc r=3.13–28.5 mm — a structural limit.

### What’s new in v1.1.0

- Visual upgrade: petrol-gradient backdrop, calibrated PBR metals/HDRI, ACES + restrained bloom, etched A / B / 48.000 mm plate legends, per-stage push-in/orbit camera direction, tighter 16:9 hero.
- Contact improvement: hand–17T collision-diagnostic overlap **0.55 → 0.00 mm**; hand–31T stays ≤2.85 mm (disclosed).
- Re-timed lift/attitude/phase; max 30 fps yaw step 3.02° → 2.56°; closer final framing.
- **Cinema mode**, loading %, explicit fatal error + Retry, WebGL context-loss notice, `dispose()` GPU cleanup, refresh/re-entry, long-run memory stability.
- **Formal film:** 1920×1080 · 30 fps · H.264 High / yuv420p · 79.0 s (3 s intro + 72 s body + 4 s outro) · silent with EN/ZH SRT + narration script · project-made cards · live captured body (2,160 deterministic frames, hardware GPU, 0 console errors).
- Tests: **20 Node**, **60 Playwright UI** (0 errors), **76 pytest**, audit **130/130 files / 0 broken links / 81/81 assets**, P2 frame-hash regression pass, standalone consumer install + full real-time playback pass.

### Download & run

- **Asset:** `Bionic-Hand-Lab-v1.1.0.zip` — **230,005,504 bytes (219.35 MiB)**
- **SHA-256:** `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697`
- Extract → run `scripts\quickstart.bat` (or `.\scripts\quickstart.ps1`) → open <http://127.0.0.1:8765/animation/>. Requirements: Windows 10/11, Python 3.11+ (tested 3.14.4), Chrome/Edge WebGL2. **No Node.js needed** to view the prebuilt showcase. First dependency install needs network (PyPI or a mirror).
- Manual: `python -m venv .venv` → `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.\.venv\Scripts\python.exe -m simulation.server`.
- Note: if the first `pip install` is interrupted, delete the extracted `.venv` and rerun quickstart (behaviour of the original v1.1.0 ZIP; documented in the install test report).
- Other assets: `Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt`, `V1_1_0_SHA256_MANIFEST.txt`, `Bionic-Hand-Lab-v1.1.0-Release-Notes.md`, `INSTALL_AND_USER_GUIDE.md`, `HISTORICAL_ARTIFACTS_SHA256.txt`.

### Film, media & docs

- Promo film: [docs/media/p3-animation-v1.1.0.mp4](https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/media/p3-animation-v1.1.0.mp4) — 45,030,190 bytes; SHA-256 `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a`.
- Video script + SRT: [docs/V1_1_0_VIDEO_SCRIPT.md](https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/V1_1_0_VIDEO_SCRIPT.md), `docs/media/p3-animation-v1.1.0-en.srt`, `-zh.srt`.
- Cover/banner/GIF: `docs/media/v1_1_0_banner.png`, `v1_1_0_cover.png`, `v1_1_0_demo.gif`; curated stills in `docs/media/` and `reports/v1_1_0/screenshots/`.
- Acceptance: [docs/V1_1_0_ACCEPTANCE_REPORT.md](https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/V1_1_0_ACCEPTANCE_REPORT.md); changelog, install guide, technical notes, test report, licence audit, sensitive scan report and public release audit are in `docs/`.

### Licences

Project code **Apache-2.0**; docs & original artwork **CC BY 4.0**; CRAFT Hand **MIT** (© 2026 Leo Lin); Poly Haven **CC0**. Third-party licences retained unchanged; no third-party music, voice-over or font files bundled. See `docs/V1_1_0_LICENSE_AUDIT.md`, `docs/THIRD_PARTY_LICENSES.md`, `assets/LICENSES.md`.

### Preserved historical releases (not in this Git history; kept in the local research archive)

| Artifact | SHA-256 |
|---|---|
| P2 single-gear release `Bionic-Hand-Lab-v0.3.0-p2.zip` | `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a` |
| P3-R2 feasibility archive `Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip` | `ab5732ec08bfbc29087a3c6048b38b33176b783ae0e1d3ce57299e717a63c19a` |
| P3-R4 feasibility archive `Bionic-Hand-Lab-v0.3.0-p3r4-blocked.zip` | `be73ba1391cf20044ecaa8f1f347fd04ff8be95531e40a368ecdc961e8ad9786` |
| P3-Animation v1.0.0 `Bionic-Hand-Lab-P3-Animation-v1.0.0.zip` | `b623ef7fe40281e5b52e5988f7dc9c0633867b63bb9f61b6376533aefb38a340` |
| v1.0.0 film `docs/media/p3-animation-demo.mp4` | `477b67192c85f9568fe2327cd5ed105db73cebc402217a891ce19742aa1fc7b4` |

**Author & maintainer:** **Lei Meng** · **evangel2022@163.com**  
*Designed to be seen. Honest by design.*
