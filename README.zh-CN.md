# Bionic Hand Lab（仿生手实验室）

### 固定基座 CRAFT 五指手 · 精密齿轮装配 · MuJoCo + Three.js 可复现实验台

**作者 / 维护者：** **Lei Meng（孟磊）** · [evangel2022@163.com](mailto:evangel2022@163.com)  
**English README:** [README.md](README.md)  
**日期：** 2026-12-25（Asia/Shanghai）· **当前发布：** `1.1.0`（Bionic Hand Lab v1.1.0 展示产品）· **物理基线：** P1.5 PASS · P2 PASS · P3-R4 BLOCKED（保持不变）  
**最终结论：** **展示产品 v1.1.0 已交付**（预设动画，限制已披露）· **物理/V1.1 验收仍为 PARTIAL / FAIL** — P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 未执行。

![Bionic Hand Lab v1.1.0 — precision dexterous assembly showcase](docs/media/v1_1_0_banner.png)

> **v1.1.0 是什么：** 一个精致、可交互的 3D 装配展示产品 —— **17T / 31T · 48.000 mm · ω31/ω17 = −17/31** —— 基于真实 CRAFT 五指手骨架、真实齿轮网格、真实啮合相位与本地 Poly Haven 资产。它是**预设视觉演示，不是物理实验**：**`PRESET ANIMATION · NOT PHYSICS-VERIFIED`**。P3 真实抓取/装配研究仍为 **BLOCKED**；本动画不改变该结论。

> **P2 是真实物理结果：** 固定基座 CRAFT 手从 P1.5 可伸缩定位销齿轮巢中**水平地**抬起 17T 齿轮（峰值 11.59 mm），搬运到装配轴 A 上方（偏差 0.06 mm，轴线倾角 7.95°），30 mm 水平工装在齿轮下方**无接触**展开，随后由**手部**把齿轮下放约 9 mm，套入真实的 Ø5.0 mm 锥形导入轴（齿轮孔 Ø5.2 mm，径向间隙 0.1 mm），落座、松开全部手指，齿轮独立保持：**偏心 0.07 mm · 轴线倾角 0.00° · 手部脱离 100 % · 1.5 s 漂移 0.000 mm · 正式 20/20 · 5/5 注入故障全部安全中止**。  
> **P3 连续攻关（R1/R2）— BLOCKED：** 15,000 组手部配置工作空间图、13 个兼容 N2–B 布局 × 71 个 MuJoCo 动力学候选、两类被动夹具（7 柱导向笼、C 形防倾倒墙）均未找到可用于 48 mm 装配的 31T 抓取。平抓（1.9–4.5°）在 pin2 退销后被挤偏至 30–90°；被动导向要么让齿轮逃出（30–37°），要么楔紧/托住齿轮（5 个导向接触、无法抬升）。唯一低倾角自由抬升（19°）落在距 B 约 50.8 mm 处。R3 **未执行**；无 P3 20/20、无 P3 UI 模式、无 P3 视频。详见 [P3 最终验收](docs/P3_FINAL_ACCEPTANCE_REPORT.md)、[R1](docs/P3_R1_GRASP_FEASIBILITY_REPORT.md)、[R2](docs/P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md)。
>
> **P3-ANIMATION — 独立的预设演示产品（新增，2026-12-25）：** 一个独立可交互的 Three.js 装配演示系统已上线 **`/animation/`**（源码 `animation/`；12 阶段 / 72.0 s；8 机位；中英文；时间轴；遥测）。它复用**真实 CRAFT 手骨架与 20-DOF 活动范围**、真实 17T/31T 网格、48.000 mm A–B 几何、真实齿相位关系与本地 Poly Haven HDRI/装饰；抓取姿态采用 MuJoCo 静态落定接触姿态。**所有运动均为预设编排，不是 MuJoCo 结论**；页面顶部与遥测明确标注 `PRESET ANIMATION · NOT PHYSICS-VERIFIED`，**不改变 P3-R4 BLOCKED 结论**。演示视频：[p3-animation-demo.mp4](docs/media/p3-animation-demo.mp4)（79.0 s）。详见 [P3-ANIMATION 验收](docs/P3_ANIMATION_ACCEPTANCE_REPORT.md)、[技术说明](docs/P3_ANIMATION_TECHNICAL_NOTES.md)、[测试报告](docs/P3_ANIMATION_TEST_REPORT.md)、[动画 README](animation/README.md)。
>
> **未实现：** 第二只 31T 齿轮、相距 48 mm 的第二根固定轴、相位对准/锁止、手驱动真实啮合（P3/P4）。P0/P1 伺服驱动啮合台仅是历史证据，**不能算作 P4**。完整 V1.1 仍为 **FAIL**，项目结论为 **PARTIAL**。详见 [V1.1 最终验收](docs/V1_1_FINAL_ACCEPTANCE.md)、[P2 报告](docs/P2_REPORT.md)、[P4](docs/P4_REPORT.md)、[P3 连续攻关报告](reports/p3_continuation/README.md)。
>
> **P3-R4 最终抓取/姿态攻关 — BLOCKED（C）：** 直接碰撞几何分析表明 31T 的 `ring_*` 碰撞片构成 **r=3.13–28.5 mm、z±7 mm 的实心圆盘**（无开放轮毂/辐板；仅 4.5 mm × 10 mm 齿缘带可夹持）。轮毂夹持/低位套环在几何上不可行（套环静止时即产生 114 个接触点）；新的 **75 个对径拇指-对向轮缘夹持候选** 动态筛选 **0/75** 获得自由低倾角抬升；pin2 啮合 2/4/6/8/10 mm 均失败；2–3 垫轮缘抓取在解除定位后倾覆 25–90°。Gate 1–4 均未通过；R4-B/C/D 与 R3 未执行。详见 [P3-R4 最终报告](docs/P3_R4_FINAL_REPORT.md)、[R4-A](docs/P3_R4A_GRASP_GEOMETRY_REPORT.md)、[R4-B](docs/P3_R4B_ATTITUDE_REORIENTATION_REPORT.md)、[R4-C](docs/P3_R4C_PASSIVE_RELEASE_REPORT.md)、[R4-D](docs/P3_R4D_JOINT_PATH_REPORT.md)、[reports/p3_r4/](reports/p3_r4/README.md)。

---

# ✦ v1.1.0 展示产品 —— 17T / 31T 装配动态演示

**代码仓库：** [github.com/evangel2022/Bionic-Hand-Lab](https://github.com/evangel2022/Bionic-Hand-Lab) · **发布：** [v1.1.0](https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0)

一个精密装配展示单元：**固定基座 CRAFT 五指手**抓持 **31T 齿轮（Ø66 mm，45.6 g）**，在 **48.000 mm** 中心距与 **17T 小齿轮**完成相位对准、下放与啮合。产品包含 12 阶段完整演示、8 个机位、确定性时间轴、影院模式、中英文技术面板以及正式宣传片。

> **它解决的问题：** 当 P3 真实抓取研究仍处于 BLOCKED 时，如何清晰、可信地展示复杂灵巧齿轮装配？Bionic Hand Lab v1.1.0 把两件事诚实分开：**真实物理结果保持真实，预设动画明确标注，几何与运动学声明逐项校验。** 这是一个可以直接演示、检查、交付观众的产品 —— 而不是把未解决的物理问题包装成成功。

![Bionic Hand Lab v1.1.0 封面](docs/media/v1_1_0_cover.png)

*最终产品 —— 17T 小齿轮与 31T 大齿轮在固定双轴上精确啮合，中心距 48.000 mm。画面为实时 Three.js 预设动画；PRESET 标识全程可见。*

## 观看正式宣传片

- **v1.1.0 正式宣传片：** [docs/media/p3-animation-v1.1.0.mp4](docs/media/p3-animation-v1.1.0.mp4) — **1920×1080 · 30 fps · H.264 · 79.0 s** · 3 s 片头 + 72.0 s 12 阶段正片 + 4 s 片尾 · 无音乐/无配音（提供可替换字幕与旁白脚本：[视频脚本](docs/V1_1_0_VIDEO_SCRIPT.md)）。
- **v1.0.0 历史视频（归档保留）：** [docs/media/p3-animation-demo.mp4](docs/media/p3-animation-demo.mp4) — 1440×900 · 15 fps · 79.0 s。
- **可交互产品：** 启动服务后打开 **`http://127.0.0.1:8765/animation/`**；点击 **CINEMA / 影院模式** 进入纯净演示视图。

![动态预览 — 预设 17T/31T 装配](docs/media/v1_1_0_demo.gif)

*短片预览（13 s，720 px，12 fps）—— 相位对准 → 下放与啮合 → 17T 主动传动 → 最终产品。完整 1080p30 影片见上。*

| 抓取 —— 31T 位于定位巢 | 相位对准与下放 |
|---|---|
| ![抓取](docs/media/v1_1_0_grasp.png) | ![啮合](docs/media/v1_1_0_mesh.png) |
| **传动 —— 17T 主动，ω31/ω17 = −17/31** | **影院模式 —— 最终产品** |
| ![传动](docs/media/v1_1_0_transmission.png) | ![宣传片](docs/media/v1_1_0_promo_final.png) |

更多阶段截图见 [docs/media/README.md](docs/media/README.md) 与 `reports/v1_1_0/screenshots/`。

## 产品功能

- **12 阶段 / 72.0 s 完整装配演示**：场景初始化 → 手部接近 → 手指闭合 → 定位销回缩 → 齿轮抬升 → 姿态调整 → 搬运 → 相位对准 → 下放与啮合 → 手指释放 → 齿轮传动 → 最终产品。
- **8 个机位**：工作台全景、手部抓取特写、定位销特写、姿态调整特写、搬运视角、相位对齐特写、啮合特写、最终产品展示；Auto 机位跟随阶段，支持手动覆盖。
- **完整时间轴交互**：播放/暂停、复位、拖动、阶段跳转、上一/下一阶段、0.5×/1×/2×、循环；确定性 seek 与重复播放；快捷键 `Space`、`R`、`←/→`、`Shift+←/→`、`1–8`、`A`、`L`、`?`、`Esc`。
- **影院 / 宣传片模式**：一键或 `?promo=1` 进入纯净章节字幕视图（正式宣传片即由此模式采集）。
- **技术参数面板**：15 个手部关节目标角、17T/31T 位姿与偏航/倾角、定位销行程、插入深度、相位误差/锁定、角速度、48.000 mm、−17/31；全部标记 **PRESET**。
- **中英文 UI**：全部阶段、说明、遥测、About 与真实限制弹窗；响应式布局（1920 → 390 px）。
- **产品化加固**：模型加载进度、加载失败明确报错 + 重试、WebGL 上下文丢失提示、GPU 资源释放、页面刷新/重新进入、重复播放稳定性、无横向滚动。
- **v1.1.0 视觉升级**：深色汽油蓝渐变背景、校准后的 PBR 金属与环境反射、柔和 ACES + 克制 Bloom、A/B/48.000 mm 蚀刻铭牌、抬升/姿态/相位节奏重排、逐阶段推拉/环绕镜头、最终英雄镜头优化。
- **接触改善**：手–17T 碰撞诊断重叠 **0.55 mm → 0**（移除搬运/相位阶段手部脉冲）；手–31T 最大软接触重叠仍为 **2.85 mm**，继续披露。
- **完整交付**：v1.1.0 验收、技术说明、安装指南、更新日志、许可证审计、测试报告、宣传片脚本/SRT、SHA-256 清单与独立发布包。

## 系统架构

```
CRAFT 手骨架 + 20-DOF manifest ─┐
真实 17T/31T 齿轮 GLB + spec ───┼─► Three.js 舞台（stage.js）
Poly Haven HDRI + CC0 装饰 ────┘        │  PBR / ACES / 柔和 Bloom / 阴影 / 8 机位
                                         ▼
choreography.js（纯函数、确定性）─► 12 阶段 · 72.0 s · 姿态 · 齿轮轨迹 · 相位 · 传动比
                                         │
                    ┌────────────────────┴─────────────────────┐
                    ▼                                          ▼
       交互式产品 UI（main.js）                        影院 / 宣传片模式
 时间轴 · 机位 · 遥测 · 中英文 · 弹窗           章节字幕 · 进度 · 纯净画面
                    │                                          │
                    └────────────► FastAPI（simulation/server.py）◄── /animation 静态挂载
                                   旧四模式应用仍在 /（未改动）
```

**真实 / 预设 / 静态诊断**

| 层级 | 状态 |
|---|---|
| CRAFT 手拓扑、轴、范围；17T/31T 几何；48.000 mm；174.193548° 啮合相位；−17/31 传动比 | **真实 / 已校验** — manifest 签名、17/31 真实碰撞齿数、真实齿形间隙 0.0759–0.0769 mm；半齿距错误 −2.8753 mm |
| P1.5 / P2 物理成果 | **真实 PASS，完整保留** — 20/20、5/5、8.50 mm、offA 0.07 mm、倾角 0.00° |
| P3-R1/R2/R4 真实抓取/装配 | **BLOCKED（未改）** — 31T 碰撞 `ring_*` 为 r=3.13–28.5 mm 实心盘；Gate 1–4 未通过 |
| 抓取姿态 | **MuJoCo 静态落定接触快照**（轴线倾角约 0.5°，13 个手–31T 接触，0 个手–17T 接触）—— 真实接触状态，但不是动态抓取验证 |
| 退销、抬升、姿态调整、搬运、插入、释放、传动 | **预设编排** — 未经 MuJoCo 验证；在 UI、弹窗、文档中明确披露 |
| 碰撞诊断 | **静态诊断** — 手–31T 最大 2.85 mm 软接触重叠；手–17T 0；释放后 0 手–齿轮接触 |
| 17T 主动传动展示 | **运动学展示** — 精确 −17/31，不是手驱动啮合实测 |

## 安装与运行

**环境要求：** Windows 10/11，Python 3.11+（已在 3.14.4 测试），支持 WebGL2 的浏览器（推荐 Chrome / Edge）。**查看预构建演示不需要 Node.js。**

```powershell
# 在发布包根目录（或仓库根目录）
.\scripts\quickstart.ps1          # 自动创建 .venv、安装 Python 依赖并启动服务
# 或双击 scripts\quickstart.bat
# 然后打开：
#   http://127.0.0.1:8765/animation/     ← v1.1.0 展示产品
#   http://127.0.0.1:8765/               ← 旧四模式物理查看器
```

手动运行：`python -m venv .venv` → `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` → `.\.venv\Scripts\python.exe -m simulation.server`。  
开发者重建：`node web/node_modules/vite/bin/vite.js build --config animation/vite.config.js`；测试见 [测试报告](docs/V1_1_0_TEST_REPORT.md)。完整说明：[安装与使用指南](docs/V1_1_0_INSTALL_AND_USER_GUIDE.md)。

## 演示操作

| 操作 | 界面 / 快捷键 |
|---|---|
| 播放 / 暂停 · 复位 | 播放按钮 / `Space` · 复位按钮 / `R` |
| 快进快退 ±1 s · 上一/下一阶段 | 拖动时间轴 / `←` `→` · `Shift+←/→` 或左侧阶段列表 |
| 倍速 · 循环 | 0.5× / 1× / 2× · LOOP |
| 机位 1–8 · 自动机位 | 机位按钮 / `1–8` · AUTO / `A` |
| 影院模式 | CINEMA 按钮或 `?promo=1`；`Esc` 退出 |
| 中英文 · About 与限制 | EN / 中文 或 `L` · 信息按钮 / `?` |
| URL 状态 | `?t=25&camera=mesh&lang=zh&paused=1&promo=1&fx=0` |

## 技术参数

| 参数 | 数值 |
|---|---|
| 齿轮 | 17T 小齿轮 · 31T 大齿轮（真实 GLB；真实碰撞齿数 17/31） |
| 中心距 | 全程 **48.000 mm** |
| 理论传动比 | **ω31 / ω17 = −17 / 31 = −0.548387**（结束：17T +180.0°，31T −98.71°） |
| 啮合相位 | **174.193548°** = π − π/31；连续；真实齿形间隙 0.0759–0.0769 mm |
| 31T | 齿顶 Ø66 mm，45.6 g，孔 Ø6.2 mm；碰撞体环形片构成 r=3.13–28.5 mm 实心盘 |
| 手部 | CRAFT 五指手，**20 个铰链关节 / 15 个驱动自由度**；真实轴与范围；无腕部/机械臂/第二只手 |
| 定位销 / 座 | 销 Ø5.8 mm，行程 12.0 mm；座面顶 20.0 mm；轴顶 28.5 mm；插入 **8.50 mm** |
| 时间轴 | 12 阶段 · 72.0 s · 30 fps 影片；8 机位；确定性 |
| 影片 | **1920×1080 · 30 fps · H.264 High / yuv420p · 79.0 s**（3 s 片头 + 72.0 s + 4 s 片尾） |
| 测试 | 20 项 Node · **60 项 Playwright UI** · **76 项 pytest** · 交付审计通过（详见测试报告） |

## v1.1.0 更新摘要

视觉场景与材质 · 镜头导演与相位/抬升节奏重排 · 影院模式 · **全新 1920×1080 / 30 fps 正式宣传片（含片头片尾）** · 手–17T 重叠降至 0 · 生命周期/错误重试/资源释放加固 · 扩展测试 · 中英文宣传型 README 与安装/技术/更新日志/验收文档 · 独立干净的消费者发布包。完整列表：[V1_1_0_CHANGELOG.md](docs/V1_1_0_CHANGELOG.md)。

## 许可证与联系方式

代码 **Apache-2.0** · 文档/美术 **CC BY 4.0** · CRAFT Hand **MIT**（© 2026 Leo Lin）· Poly Haven **CC0**。第三方资产保留原许可证 —— 见 [许可证审计](docs/V1_1_0_LICENSE_AUDIT.md)、[THIRD_PARTY_LICENSES.md](docs/THIRD_PARTY_LICENSES.md)、[assets/LICENSES.md](assets/LICENSES.md)。未打包任何第三方音乐、配音或字体。

**作者 / 维护者：** **Lei Meng（孟磊）** · **evangel2022@163.com**  
**发布：** `Bionic-Hand-Lab-v1.1.0` · [GitHub Release v1.1.0](https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0) · SHA-256 `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697` · [最终验收报告](docs/V1_1_0_ACCEPTANCE_REPORT.md)

---

## 历史物理研究记录（P0–P4 / P1.5 / P2 / P3）

*以下内容保留原始 P1.5/P2 物理结果与 P3-R1–R4 BLOCKED 证据。v1.1.0 展示产品不改变这些结论。*

![P2 落座](docs/media/p2-final-1440.png)

*P2 释放后（t ≈ 13.2 s）：手部已脱离，齿轮落在固定座面上，套在 A 轴 Ø5.0 mm 轴上。画面来自已记录的 MuJoCo 状态，实时回放，不是预渲染动画。截图/视频见 [docs/media/README.md](docs/media/README.md)。*

---

## 1. 已完成内容

| 能力 | 结果 | 证据 |
|---|---|---|
| 专业资产与 CAD | CRAFT 手（MIT）、6 个 Poly Haven 模型 + HDRI + PBR（CC0）；17T/31T 渐开线直齿轮 m=2、α=20°、标准中心距 48.000 mm、96 个凸包碰撞片 | [assets/manifest.json](assets/manifest.json)、[GEAR_GEOMETRY_AUDIT.md](docs/GEAR_GEOMETRY_AUDIT.md) |
| P0/P1 固定中心啮合 | 伺服驱动 17T→31T：实测传动比 **−0.54838874**，理论 −17/31，误差 **0.0003 %**；反向转动 | [P0_PHYSICS_REPORT.md](docs/P0_PHYSICS_REPORT.md) |
| P1 手部灵巧性 | 接触抓取 + 芯轴引导抬升，峰值 8.55 mm，回巢偏差 0.14 mm —— **partial**（定位销未脱离） | [latest_dexterity.json](runs/latest_dexterity.json) |
| P1.5 可伸缩定位销 | 真实 30 g 定位销 Z 向滑轨，行程 12.015 mm；最大向上销力 0.051 N；齿轮抬升 −0.14 mm；自由搬运 13.39 mm | [P1_5_REPORT.md](docs/P1_5_REPORT.md)、20/20、5/5 故障 |
| **P2 水平自由抬升/搬运** | 自由抬升峰值 11.59 mm；验证窗口倾角 ≤ 10°；目标点偏心 **0.062 mm**、倾角 **7.95°**；搬运过程 0 工装接触 | [P2_REPORT.md](docs/P2_REPORT.md) |
| **P2 对准与工装** | 轴 A (12.1, 68.1) mm；Ø5.0 轴 / Ø5.2 孔（径向间隙 0.1 mm），啮合深度 8.5 mm；30 mm 工装展开时**齿轮接触帧 0**，齿轮位移 0.22 mm | [p2_geometry.json](experiments/p2_geometry.json) |
| **P2 插入、落座、释放** | 手部下放 9 mm，沿锥形导入；最终偏心 **0.07 mm**、轴线倾角 **0.00°**、手部脱离 **100 %**、120 个座面接触、1.5 s 漂移 **0.000 mm** | [latest_p2.json](runs/latest_p2.json) |
| **P2 重复性与故障** | **20/20** 正式试验，全部帧逐字节一致；**5/5** 故障被检测 → `SAFE_ABORT`，0 误报成功 | [p2_formal_20.json](experiments/p2_formal_20.json)、[p2_failures.json](experiments/p2_failures.json) |
| 四模式 Three.js 实验台 | 固定中心啮合（PASS）· 历史灵巧性（PARTIAL）· P1.5（PASS）· **P2（PASS）**；3D 工装/轴、状态轨、遥测、曲线、证据面板、镜头、快捷键 | [VISUAL_QUALITY_REPORT.md](docs/VISUAL_QUALITY_REPORT.md)、`web/dist` |
| 可复现流水线 | MuJoCo 3.8.1 → 60 Hz 轨迹 JSON → FastAPI → Three.js；确定性；**76 项测试** | [DATA_CONTRACT.md](docs/DATA_CONTRACT.md)、[EXPERIMENT_LOG.md](docs/EXPERIMENT_LOG.md) |

### P2 流程概要

`simulation/p2.py` 在 14.0 s 内运行 11 个状态（841 帧 @ 60 Hz，dt 1 ms）：`INITIALIZE → FIRST_GEAR_APPROACH → FIRST_GEAR_GRASP → FIRST_PIN_RETRACT → FIRST_GEAR_FREE_LIFT → FIRST_GEAR_TRANSPORT → FIRST_SHAFT_ALIGNMENT → FIRST_GEAR_INSERTION → FIRST_GEAR_SEATING → FIRST_GEAR_RELEASE → P2_SUCCESS`。齿轮始终是自由 6 自由度刚体，初始化后不写任何位姿。80 g 水平工装只承载座面/轴/导入端，展开前停在 30 mm 之外；展开经检测对齿轮**零接触**。轴向插入和释放由**手**完成，不是工装推入。

## 2. 尚未完成（如实说明）

- **P3 — 48 mm 双齿轮装配：BLOCKED。** R1/R2 系统研究结论：当前固定 CRAFT 手 **`INFEASIBLE_WITH_CURRENT_HARDWARE`**。15,000 组工作空间图（96–107 个轮缘中心、334 个轮毂中心）、13 个兼容 N2–B 布局、71 个动力学候选 → **0 个可用于装配**；唯一低倾角自由抬升距 B 约 50.8 mm、倾角 19°。被动柱笼和 C 形墙均未产生自由水平抬升（逃出 vs 楔紧/托住）。R3、P3 20/20、P3 故障研究、P3 UI 与 P3 视频**均未执行**。详见 [P3 最终验收](docs/P3_FINAL_ACCEPTANCE_REPORT.md)、[R1](docs/P3_R1_GRASP_FEASIBILITY_REPORT.md)、[R2](docs/P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md)、[R3-未执行](docs/P3_R3_ASSEMBLY_REPORT.md)、`reports/p3_continuation/`。
- **P4 — 手驱动真实啮合：未执行。** 依赖 P3。保留的 P0/P1 固定中心啮合台是**伺服驱动**，不能冒充手驱动啮合。详见 [P4_REPORT.md](docs/P4_REPORT.md)。
- 无锁止、无双齿轮 20/20、无完整 V1.1 状态机、无 P3/P4 UI 模式、无完整 V1.1 视频。P2 使用了**受披露的 80 g 有源水平工装**（仅定位轴/座，展开时零接触）；如果严格按“轴必须始终固定”理解，这是一个保留意见。无硬件验证；P2 是确定性固定输入试验，不是蒙特卡洛鲁棒性统计。

## 3. 运行

要求：Windows 10/11、Python 3.14（实测 3.14.4）、Node.js 20+（实测 26）、Chrome/Edge、约 1 GB 磁盘。无需 WSL/驱动/管理员权限。

```powershell
cd Bionic-Hand-Lab
.\scripts\setup.ps1          # 首次
.\scripts\run_all.ps1        # 重新录制 + 研究 + 测试 + 启动
.\scripts\serve.ps1          # 已有 runs/dist/.venv 时直接启动
```

打开 **http://127.0.0.1:8765**（仅绑定本机）。P2 命令：

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -m simulation.p2            # 正式运行
.\.venv\Scripts\python.exe -m simulation.p2_geometry   # 对准/插入/间隙
.\.venv\Scripts\python.exe -m simulation.p2_formal     # 20/20
.\.venv\Scripts\python.exe -m simulation.p2_failures   # 5 个故障
.\.venv\Scripts\python.exe -m simulation.p3_reach      # 仅 P3 分析
.\.venv\Scripts\python.exe -m pytest tests -q          # 76 项
.\.venv\Scripts\python.exe -m simulation.server
```

### 界面快捷键

| 按键 | 作用 |
|---|---|
| `Space` | 播放 / 暂停 |
| `R` | 重播当前运行 |
| `1` / `2` / `3` / `4` | 啮合验证 / 灵巧性 / P1.5 / **P2** |
| `C` | 切换镜头预设 |
| `E` | 证据与验收面板 |
| `?` | 快捷键帮助 |

已录制模式：`?mode=meshing`、`?mode=dexterity`、`?mode=p15`、**`?mode=p2`**。证据页签：P0/P1 FAIL、P1.5 PASS、**P2 PASS**；顶栏始终标明 P3/P4 与完整 V1.1 未完成（项目 PARTIAL）。

## 4. 证据索引

- **[V1.1 最终验收](docs/V1_1_FINAL_ACCEPTANCE.md)** — 需求逐条矩阵、最终 PARTIAL 结论、Git/改动清单
- **[P2 报告](docs/P2_REPORT.md)** — 方案迭代与被否决方案、几何、时序、轨迹、检查项、边界
- [P3 报告](docs/P3_REPORT.md) · [P4 报告](docs/P4_REPORT.md)
- [物理与几何真实性审查](docs/PHYSICS_AUTHENTICITY_REPORT.md) · [故障恢复](docs/FAULT_RECOVERY_REPORT.md) · [鲁棒性/复现性](docs/ROBUSTNESS_REPORT.md)
- [P1.5 报告](docs/P1_5_REPORT.md) · [P0 物理报告](docs/P0_PHYSICS_REPORT.md) · [历史验收](docs/ACCEPTANCE_REPORT.md) · [视觉质量](docs/VISUAL_QUALITY_REPORT.md)
- 数据：[p2_geometry.json](experiments/p2_geometry.json) · [p2_formal_20.json](experiments/p2_formal_20.json) / [.csv](experiments/p2_formal_20.csv) · [p2_failures.json](experiments/p2_failures.json) · [p3_reach_analysis.json](experiments/p3_reach_analysis.json)
- 运行记录：[runs/latest_p2.json](runs/latest_p2.json)、[runs/index.json](runs/index.json)；P1.5/P0/P1 记录保留
- 媒体与 SHA-256：[docs/media/README.md](docs/media/README.md)；发布：[release/README.md](release/README.md)、[SHA256SUMS.txt](SHA256SUMS.txt)
- 测试：`tests/` 共 **76** 项（21 齿轮 + 20 手结构 + 6 仿真 + 5 API + 7 P1.5 + 5 P2 + 3 P3 实验 + 4 P3-ANIMATION v1.0 产品护栏 + 5 v1.1/发布护栏）；另含 20 项 Node 编排/不变量测试与 60 项 Playwright UI 检查

## 5. 目录

```
Bionic-Hand-Lab/
├─ assets/        CRAFT 手（MIT）、17T/31T 齿轮、Poly Haven（CC0）、图库、清单
├─ simulation/    scene.py、p2*.py、p15*.py、runner.py、p3_reach.py、server.py 等
├─ runs/          带时间戳的 trajectory.json / metrics.json / run.log + latest_*.json
├─ experiments/   P2 几何/20 次/故障、P3 可达性探测、历史 P0/P1/P1.5 研究
├─ web/           Vite + Three.js（四模式）、src/、dist/、screenshots/
├─ tests/         76 项自动测试
├─ docs/          报告、媒体、许可证、验收
├─ tools/         齿轮/手部生成、截图、审计、媒体工具
├─ scripts/       setup.ps1、run_all.ps1、serve.ps1
├─ release/       历史发布说明/校验清单（压缩包见 GitHub Releases / 研究归档）
├─ LICENSE（Apache-2.0）  ├─ NOTICE
└─ README.md / README.zh-CN.md
```

## 6. 许可证与署名

- **项目代码、仿真、自研齿轮、文档：** Apache-2.0（[LICENSE](LICENSE)）；文档 CC BY 4.0（[docs/LICENSE](docs/LICENSE)）；© 2026 **Lei Meng**。
- **CRAFT Hand：** MIT，© 2026 Leo Lin —— 原始许可证保留于 [assets/hand/CRAFT-hand-MJCF/LICENSE](assets/hand/CRAFT-hand-MJCF/LICENSE)。
- **Poly Haven 资产：** CC0 1.0 —— 作者/来源见 [assets/manifest.json](assets/manifest.json)，审计见 [assets/LICENSES.md](assets/LICENSES.md)。
- 第三方组件与声明：[NOTICE](NOTICE)、[docs/THIRD_PARTY_LICENSES.md](docs/THIRD_PARTY_LICENSES.md)。第三方资产不再按 Apache-2.0 重新许可。

## 7. 走向完整 V1.1 的下一步

1. **P3.1 — 31T 搬运：** 设计 31T 包围抓取/第二巢/第二可伸缩销（Ø6 mm 级），验证水平抬升与搬运；在验证过的可达区域内选择相距 48 mm 的轴 B。
2. **P3.2 — 相位与锁止：** 在 a = 48.000 mm 下实现相位/键或手部相位调整；保持第一齿轮落座，插入/落座/释放第二齿轮；锁止。
3. **P4 — 手驱动啮合：** 固定手驱动已装配的 17T，测量真实角度/传动比/接触/力矩；不得用伺服；20/20 + 故障；仅在真实运行基础上增加完整 V1.1 状态机/UI/视频。

---

*未执行任何 git commit、tag、push 或 GitHub Release。Git 尚无提交，所有文件均未提交；发布权保留在用户手中。*  
*CRAFT Hand（MIT，© 2026 Leo Lin）· Poly Haven（CC0）· 自研齿轮与工作台：Lei Meng · MuJoCo 3.8.1 · Three.js*
