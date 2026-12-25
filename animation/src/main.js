/**
 * P3-ANIMATION — UI, timeline controller, telemetry and multi-camera system.
 *
 * All motion comes from the deterministic preset choreography in
 * choreography.js. This is NOT a MuJoCo run and does not claim to be one.
 */
import * as C from './choreography.js';
import { createStage } from './stage.js';

const $ = (id) => document.getElementById(id);
const clamp = C.clamp;
const D2R = Math.PI / 180;

const ui = {
  lang: 'en',
  time: 0,
  playing: true,
  speed: 1,
  loop: false,
  autoCam: true,
  cameraId: 'overview',
  snapNext: true,
  dirty: true,
  modal: false,
  promo: false,
  disposed: false,
  ready: false,
  scrubbing: false,
  wasPlaying: false,
  lastStage: -1,
  lastUI: -1,
};

let stage = null;
let manifestParts = [];
let jointRanges = [];
let rafId = 0;
let lastFrame = performance.now();
let toastTimer = 0;
let scrubWasPlaying = false;

/* ───────────────────────────── i18n ───────────────────────────── */
const T = {
  en: {
    brandSub: 'PRECISION DEXTEROUS ASSEMBLY · 17T / 31T',
    presetBadge: 'PRESET ANIMATION · NOT PHYSICS-VERIFIED',
    versionBadge: 'v1.1.0 · 72.0 s · 12 stages',
    cinema: 'CINEMA',
    cinemaTitle: 'Cinema mode — clean presentation view',
    exitPromo: 'Exit cinema mode',
    promoKicker: 'STAGE',
    promoFacts: ['48.000 mm centre distance', 'ω31 / ω17 = −17 / 31', '12-stage preset timeline', 'v1.1.0'],
    promoTimeSuffix: ' / 01:12',
    presetBadgeShort: 'PRESET ANIMATION · NOT PHYSICS-VERIFIED',
    infoTitle: 'About this animation & honest limits',
    sequenceEyebrow: 'ASSEMBLY SEQUENCE',
    sequenceTitle: '12-stage preset choreography',
    honestNoteTitle: 'Preset, not physics',
    honestNote: 'P3 real grasp & assembly were BLOCKED (R1–R4). This timeline is a staged visual demonstration — not a MuJoCo result.',
    aboutBtn: 'About this animation · honest limits →',
    telemetryEyebrow: 'ANIMATION TELEMETRY',
    telemetryTitle: 'Preset kinematic state',
    presetDotTitle: 'Preset values, not measured',
    presetShort: 'PRESET',
    fCenter: 'Centre distance',
    fRatio: 'Theoretical ratio ω31/ω17',
    fPhase: 'Mesh phase error',
    fPin: 'Pin2 travel',
    fDepth: 'Insertion depth',
    poseTitle: 'GEAR POSES',
    poseTag: 'Z-UP WORKCELL · mm / deg',
    attShort: 'attitude',
    jointsTitle: 'HAND JOINTS',
    jointsTag: 'REAL 20-DOF TOPOLOGY · TARGETS (°)',
    presetStamp: 'PRESET KINEMATIC DATA',
    teleFoot: 'Illustrative values. Not MuJoCo measurements.',
    cameraEyebrow: 'CAMERA',
    autoCam: 'AUTO',
    autoCamTitle: 'Auto camera follows the stage',
    nowViewing: 'NOW VIEWING',
    prevStage: 'Previous stage',
    nextStage: 'Next stage',
    playPause: 'Play / pause (Space)',
    resetTitle: 'Reset (R)',
    loop: 'LOOP',
    loopTitle: 'Loop playback',
    closeBtn: 'Return to the demonstration',
    aboutEyebrow: 'ABOUT THIS DEMONSTRATION',
    aboutTitle: 'A preset animation — not a physics result',
    modalFoot: 'P3-ANIMATION · preset timeline · no physics validation claimed',
    bootNote: 'Loading the real CRAFT hand rig, 17T/31T gear meshes and workshop environment. Preset animation — not a physics experiment.',
    ready: 'Workcell ready — preset sequence',
    phaseLocked: 'LOCKED',
    stageWord: 'STAGE',
    fingers: ['Index', 'Middle', 'Ring', 'Pinky', 'Thumb'],
    jointParts: ['spread', 'a', 'b'],
    thumbParts: ['mcp', 't2', 't3'],
    lockPhase: 'Phase locked — 174.19°',
    lockPhaseDesc: '31T teeth aligned to the 17T mesh phase',
    noPhase: 'not aligned yet',
  },
  zh: {
    brandSub: '精密灵巧装配 · 17T / 31T',
    presetBadge: '预设动画 · 非物理验证',
    versionBadge: 'v1.1.0 · 72.0 s · 12 阶段',
    cinema: '影院模式',
    cinemaTitle: '影院模式 — 纯净演示视图',
    exitPromo: '退出影院模式',
    promoKicker: '阶段',
    promoFacts: ['中心距 48.000 mm', 'ω31 / ω17 = −17 / 31', '12 阶段预设时间轴', 'v1.1.0'],
    promoTimeSuffix: ' / 01:12',
    presetBadgeShort: '预设动画 · 非物理验证',
    infoTitle: '关于本动画与真实限制',
    sequenceEyebrow: '装配流程',
    sequenceTitle: '12 阶段预设编排',
    honestNoteTitle: '预设动画，不是物理实验',
    honestNote: 'P3 真实抓取与装配已被 BLOCKED（R1–R4）。本时间轴为舞台化视觉演示，不是 MuJoCo 结果。',
    aboutBtn: '关于本动画 · 真实限制 →',
    telemetryEyebrow: '动画遥测',
    telemetryTitle: '预设运动学状态',
    presetDotTitle: '预设值，非实测',
    presetShort: '预设',
    fCenter: '中心距',
    fRatio: '理论传动比 ω31/ω17',
    fPhase: '啮合相位误差',
    fPin: '定位销行程',
    fDepth: '插入深度',
    poseTitle: '齿轮位姿',
    poseTag: 'Z 轴向上工作台 · mm / deg',
    attShort: '姿态',
    jointsTitle: '手部关节',
    jointsTag: '真实 20-DOF 拓扑 · 目标角 (°)',
    presetStamp: '预设运动学数据',
    teleFoot: '示意数值，非 MuJoCo 实测。',
    cameraEyebrow: '机位',
    autoCam: '自动',
    autoCamTitle: '自动机位跟随阶段',
    nowViewing: '当前机位',
    prevStage: '上一阶段',
    nextStage: '下一阶段',
    playPause: '播放 / 暂停（空格）',
    resetTitle: '复位（R）',
    loop: '循环',
    loopTitle: '循环播放',
    closeBtn: '返回演示',
    aboutEyebrow: '关于本演示',
    aboutTitle: '预设动画 — 不是物理实验结果',
    modalFoot: 'P3-ANIMATION · 预设时间轴 · 不宣称物理验证',
    bootNote: '正在加载真实 CRAFT 手部骨架、17T/31T 齿轮网格与车间环境。本演示为预设动画，非物理实验。',
    ready: '工作台就绪 — 预设流程',
    phaseLocked: '已锁定',
    stageWord: '阶段',
    fingers: ['食指', '中指', '无名指', '小指', '拇指'],
    jointParts: ['侧摆', 'a', 'b'],
    thumbParts: ['mcp', 't2', 't3'],
    lockPhase: '相位锁定 — 174.19°',
    lockPhaseDesc: '31T 齿相位已对齐 17T 啮合相位',
    noPhase: '尚未对齐',
  },
};
const tr = (k) => (T[ui.lang] && T[ui.lang][k] !== undefined ? T[ui.lang][k] : T.en[k]);
const stageLabel = (s) => (ui.lang === 'zh' ? s.labelZh : s.label);
const stageDesc = (s) => (ui.lang === 'zh' ? s.descZh : s.desc);
const camLabel = (c) => (ui.lang === 'zh' ? c.labelZh : c.label);
const eventLabel = (e) => (ui.lang === 'zh' ? e.labelZh : e.label);

function formatTime(t) {
  const tt = Math.max(0, t);
  const m = Math.floor(tt / 60);
  const s = tt - m * 60;
  return `${String(m).padStart(2, '0')}:${s.toFixed(1).padStart(4, '0')}`;
}
const pad2 = (n) => String(n).padStart(2, '0');

/* ───────────────────────────── modal copy ───────────────────────────── */
function modalHtml(lang) {
  const isZh = lang === 'zh';
  const links = `
    <p><a href="/docs/V1_1_0_ACCEPTANCE_REPORT.md" target="_blank" rel="noopener">v1.1.0 Acceptance Report</a> ·
       <a href="/docs/V1_1_0_CHANGELOG.md" target="_blank" rel="noopener">v1.1.0 Changelog</a> ·
       <a href="/docs/V1_1_0_TECHNICAL_NOTES.md" target="_blank" rel="noopener">v1.1.0 Technical Notes</a> ·
       <a href="/docs/media/p3-animation-v1.1.0.mp4" target="_blank" rel="noopener">v1.1.0 Promo Film</a></p>
    <p><a href="/docs/P3_R4_FINAL_REPORT.md" target="_blank" rel="noopener">P3-R4 Final Report</a> ·
       <a href="/docs/P3_R4A_GRASP_GEOMETRY_REPORT.md" target="_blank" rel="noopener">R4-A Grasp Geometry</a> ·
       <a href="/docs/P3_R4C_PASSIVE_RELEASE_REPORT.md" target="_blank" rel="noopener">R4-C Passive Release</a></p>
    <p><a href="/docs/P3_ANIMATION_TECHNICAL_NOTES.md" target="_blank" rel="noopener">Animation Technical Notes</a> ·
       <a href="/docs/P3_ANIMATION_ACCEPTANCE_REPORT.md" target="_blank" rel="noopener">Animation Acceptance Report</a> ·
       <a href="/docs/P3_ANIMATION_LICENSE_AUDIT.md" target="_blank" rel="noopener">Asset &amp; Licence Audit</a></p>`;
  if (isZh) {
    return `
      <div class="callout"><b>重要：这是预设动画，不是物理实验。</b> P1.5 与 P2 的真实物理成果仍为 PASS；P3-R1/R2/R4 的真实抓取与装配研究结论为 <b>BLOCKED</b>。本页的抓取、退销、抬升、姿态调整、搬运、下放、释放与传动，全部由 <code>choreography.js</code> 中的确定性时间轴驱动；没有运行 MuJoCo，也不宣称这些动作已通过真实物理验证。<br><b>v1.1.0 更新：</b>优化了场景、灯光、材质、镜头运动、影院模式与正式宣传片；手–17T 碰撞诊断重叠由 v1.0 的 0.55 mm 降至 <b>0</b>；手–31T 最大软接触重叠仍为 <b>2.85 mm</b> 并继续披露。</div>
      <h3>哪些是真实的</h3>
      <div class="two">
        <div><b>手 / HAND</b>CRAFT 五指手真实网格与 20 自由度关节拓扑；关节目标严格限制在 <code>hand_visual_manifest.json</code> 的真实活动范围内；固定基座，无腕部、无机械臂、无第二只手。</div>
        <div><b>齿轮 / GEARS</b>17T 与 31T 真实 GLB 网格，真实尺寸（31T 齿顶半径 33 mm、45.6 g、孔 Ø6.2 mm）；中心距 48.000 mm；理论传动比 ω31/ω17 = −17/31。</div>
        <div><b>环境 / ENVIRONMENT</b>本地 Poly Haven 车间 HDRI 与 CC0 装饰资产；真实阴影、PBR 金属材质与多机位相机。</div>
        <div><b>运动学 / KINEMATICS</b>齿轮啮合相位经过真实齿形碰撞截面校验：正确相位最小齿隙约 0.077 mm，错误半齿距约 −2.88 mm 重叠；传动按 −17/31 的精确关系播放。</div>
      </div>
      <h3>哪些是预设的 / 未验证的</h3>
      <div class="two amber">
        <div><b>GRASP</b>抓取姿态采用真实 MuJoCo 静态落定接触配置（轴倾角约 0.5°，13 个手–31T 接触，0 个手–17T 接触）；但它<b>不是</b>经过动态验证的稳定抓取。P3-R4 已证明当前固定手在 31T 实心碰撞盘上无法形成满足 Gate 1 的抓取。</div>
        <div><b>RELEASE &amp; LIFT</b>定位销 12 mm 回缩、齿轮离开齿轮巢、以及随后所有搬运，均为独立预设轨道；未用 MuJoCo 验证接触、摩擦、滑移、力闭合或倾覆。</div>
        <div><b>ATTITUDE &amp; TRANSPORT</b>14° 倾斜 / 侧倾 / 偏航“手内姿态调整”与 31T 到 B 轴的搬运是视觉编排，不代表真实手内重定向可行；R4-B 未达成。</div>
        <div><b>INSERTION &amp; TRANSMISSION</b>下放至 B 轴、8.50 mm 插入、释放与 180° 传动演示均为运动学预设；不是 P3 20/20 或 5/5 故障实验，也不代表手驱动真实啮合已验证。</div>
      </div>
      <h3>必须披露的结构限制</h3>
      <ul>
        <li>31T 的真实碰撞 <code>ring_*</code> 片构成 r = 3.13–28.5 mm、z ±7 mm 的<b>实心圆盘</b>；可侧向抓取区域只有齿缘 4.5 mm × 10 mm 的窄带。轮毂夹持、低位套环在几何上不可行（R4-A）。</li>
        <li>没有腕部自由度 / 机械臂 / 第二只手；本演示没有修改骨架、指长或关节范围，也没有增加虚构关节。</li>
        <li>所有遥测值（关节角、齿轮位姿、相位误差、插入深度、角速度）均由同一预设时间轴派生，<b>不是</b>传感器或 MuJoCo 测量；界面中以 “PRESET” 明确标记。</li>
        <li>本动画是用户指定的独立演示产品；它<b>不改变</b> P3-R1–R4 的 BLOCKED 结论，也不构成任何机械可行性证明。</li>
      </ul>
      <h3>操作</h3>
      <ul>
        <li><code>Space</code> 播放/暂停 · <code>R</code> 复位 · <code>←/→</code> ±1 s · <code>Shift+←/→</code> 上一/下一阶段 · <code>1–8</code> 切换机位 · <code>A</code> 自动机位 · <code>L</code> 语言 · <code>?</code> 本说明 · <code>Esc</code> 关闭。</li>
        <li>时间轴可拖动；左侧阶段列表可跳转；倍速 0.5× / 1× / 2×；循环开关；8 个机位。</li>
      </ul>
      <h3>依据与致谢</h3>
      ${links}
      <p>作者 / 维护者：Lei Meng · evangel2022@163.com。代码 Apache-2.0；文档 CC BY 4.0；CRAFT Hand MIT（© 2026 Leo Lin）；Poly Haven 资产 CC0。第三方资产许可保持不变，详见许可证审计。</p>`;
  }
  return `
      <div class="callout"><b>Important: this is a preset animation, not a physics experiment.</b> The real-physics results for P1.5 and P2 remain PASS; P3-R1/R2/R4 real grasp and assembly work concluded <b>BLOCKED</b>. Every motion on this page — grasp, pin retract, lift, attitude move, transport, lowering, release and transmission — is driven by the deterministic timeline in <code>choreography.js</code>. No MuJoCo solver runs here, and none of these motions is claimed to be physically verified.<br><b>v1.1.0 update:</b> upgraded scene, lighting, materials, camera motion, cinema mode and the promo film. The hand–17T collision-diagnostic overlap fell from 0.55 mm (v1.0) to <b>0</b>; the hand–31T maximum soft-contact overlap remains <b>2.85 mm</b> and stays disclosed.</div>
    <h3>What is real</h3>
    <div class="two">
      <div><b>HAND</b>The real CRAFT five-finger mesh and 20-DOF joint topology; joint targets are clamped to the real ranges in <code>hand_visual_manifest.json</code>. Fixed base; no wrist, arm or second hand.</div>
      <div><b>GEARS</b>The real 17T and 31T GLB geometry (31T tip radius 33 mm, 45.6 g, Ø6.2 mm bore); A–B centre distance 48.000 mm; theoretical ratio ω31/ω17 = −17/31.</div>
      <div><b>ENVIRONMENT</b>Local Poly Haven workshop HDRI and CC0 decor; real shadows, PBR metal materials and multiple camera stations.</div>
      <div><b>KINEMATICS</b>Mesh phase was checked on the real collision tooth profiles: correct phase ≈ 0.077 mm minimum tooth clearance, a half-pitch error ≈ −2.88 mm overlap. The transmission follows the exact −17/31 relation.</div>
    </div>
    <h3>What is staged / not verified</h3>
    <div class="two amber">
      <div><b>GRASP</b>The grasp pose is a settled static MuJoCo contact configuration (≈0.5° axis tilt, 13 hand–31T contacts, 0 hand–17T contacts) — a real contact snapshot, but <b>not</b> a dynamically validated grasp. P3-R4 showed that this fixed hand on the 31T solid collision disc could not reach Gate 1.</div>
      <div><b>RELEASE &amp; LIFT</b>The 12 mm pin retraction, lift off the nest and all carrying are independent preset tracks; MuJoCo did not validate contact, friction, slip, force closure or tipping.</div>
      <div><b>ATTITUDE &amp; TRANSPORT</b>The 14° tilt / roll / yaw “in-hand attitude move” and the carry to shaft B are visual choreography, not a demonstration that real in-hand reorientation is feasible. R4-B was not achieved.</div>
      <div><b>INSERTION &amp; TRANSMISSION</b>Lowering onto shaft B, the 8.50 mm insertion, release and the 180° drive are kinematic presets — not a P3 20/20 or 5/5 fault study, and not a validated hand-driven meshing experiment.</div>
    </div>
    <h3>Structural limits that are disclosed</h3>
    <ul>
      <li>The real 31T collision <code>ring_*</code> pieces form a <b>solid disc</b> r = 3.13–28.5 mm at z ±7 mm. The only side-graspable band is the 4.5 mm × 10 mm tooth rim. Hub pinch and low collars are geometrically impossible (R4-A).</li>
      <li>No wrist DOF, arm or second hand was added; the skeleton, finger lengths and joint ranges were not modified to invent capability.</li>
      <li>All telemetry (joint angles, gear poses, phase error, insertion depth, angular velocities) is derived from the same preset timeline. It is <b>not</b> sensor or MuJoCo data and is labelled “PRESET” throughout.</li>
      <li>This animation is the separate demonstration product requested for P3-ANIMATION. It does <b>not</b> change the P3-R1–R4 BLOCKED verdict or prove mechanical feasibility.</li>
    </ul>
    <h3>Controls</h3>
    <ul>
      <li><code>Space</code> play/pause · <code>R</code> reset · <code>←/→</code> ±1 s · <code>Shift+←/→</code> previous/next stage · <code>1–8</code> cameras · <code>A</code> auto camera · <code>L</code> language · <code>?</code> this panel · <code>Esc</code> close.</li>
      <li>Drag the timeline; click stages on the left; 0.5× / 1× / 2× speed; loop; 8 camera stations.</li>
    </ul>
    <h3>Evidence &amp; credits</h3>
    ${links}
    <p>Author / maintainer: Lei Meng · evangel2022@163.com. Code Apache-2.0; docs CC BY 4.0; CRAFT Hand MIT (© 2026 Leo Lin); Poly Haven assets CC0. Third-party licences remain unchanged — see the licence audit.</p>`;
}

/* ───────────────────────────── DOM building ───────────────────────────── */
function buildStages() {
  const list = $('stageList');
  list.innerHTML = '';
  C.STAGES.forEach((s, i) => {
    const b = document.createElement('button');
    b.className = 'stage-item';
    b.type = 'button';
    b.dataset.index = i;
    const dur = s.end - s.start;
    b.innerHTML = `<span class="s-num">${pad2(i + 1)}</span><span class="s-name">${stageLabel(s)}</span><span class="s-dur">${dur.toFixed(1)}s</span><span class="s-prog"><i></i></span>`;
    b.setAttribute('aria-label', `${i + 1}. ${stageLabel(s)}`);
    b.addEventListener('click', () => jumpStage(i));
    list.appendChild(b);
  });
}

function buildCameras() {
  const wrap = $('cameraList');
  wrap.innerHTML = '';
  C.CAMERAS.forEach((c, i) => {
    const b = document.createElement('button');
    b.className = 'cam-btn';
    b.type = 'button';
    b.dataset.camera = c.id;
    b.innerHTML = `<span class="cam-num">${i + 1}</span>${camLabel(c)}`;
    b.title = `${camLabel(c)} (${i + 1})`;
    b.addEventListener('click', () => setCameraManual(c.id));
    wrap.appendChild(b);
  });
}

function buildBands() {
  const bands = $('stageBands');
  bands.innerHTML = '';
  C.STAGES.forEach((s, i) => {
    const d = document.createElement('div');
    d.className = 'band';
    d.style.width = `${((s.end - s.start) / C.DURATION) * 100}%`;
    d.dataset.index = i;
    d.title = `${pad2(i + 1)} · ${stageLabel(s)} · ${formatTime(s.start)}`;
    d.innerHTML = '<i></i>';
    d.addEventListener('click', () => jumpStage(i));
    bands.appendChild(d);
  });
  const dots = $('eventDots');
  dots.innerHTML = '';
  C.EVENTS.forEach((e) => {
    const d = document.createElement('div');
    d.className = 'event-dot' + (['phase', 'mesh', 'seat', 'drive', 'final'].includes(e.type) ? ' big' : '');
    d.style.left = `${(e.t / C.DURATION) * 100}%`;
    d.title = `${formatTime(e.t)} · ${eventLabel(e)}`;
    dots.appendChild(d);
  });
}

function buildJoints() {
  const grid = $('jointGrid');
  grid.innerHTML = '';
  const labels = tr('fingers');
  const parts = tr('jointParts');
  for (let i = 0; i < 5; i++) {
    const row = document.createElement('div');
    row.className = 'joint-row';
    const nm = document.createElement('div');
    nm.className = 'j-name';
    const isThumb = i === 4;
    const partNames = isThumb ? tr('thumbParts') : parts;
    nm.innerHTML = `${labels[i]}<small>${partNames.join(' · ')}</small>`;
    row.appendChild(nm);
    for (let k = 0; k < 3; k++) {
      const c = document.createElement('div');
      c.className = 'j-cell' + (isThumb ? ' em' : '');
      c.dataset.finger = i; c.dataset.cell = k;
      c.innerHTML = `<i></i><b>—</b>`;
      row.appendChild(c);
    }
    grid.appendChild(row);
  }
}

function buildJointRanges(parts) {
  const lim = Array.from({ length: 20 }, () => [-180, 180]);
  for (const p of parts) if (p.qpos_adr != null && Array.isArray(p.range_deg)) lim[p.qpos_adr] = p.range_deg;
  const rows = [];
  for (let i = 0; i < 4; i++) rows.push([lim[4 * i], lim[4 * i + 1], lim[4 * i + 2]]);
  rows.push([lim[16], lim[17], lim[18]]);
  jointRanges = rows;
}

/* ───────────────────────────── modal / language ───────────────────────────── */
function openModal() {
  ui.modal = true;
  $('modalBody').innerHTML = modalHtml(ui.lang);
  $('modalBackdrop').hidden = false;
  $('btnCloseModal').focus();
}
function closeModal() {
  ui.modal = false;
  $('modalBackdrop').hidden = true;
  if (stage) $('btnInfo').focus();
}

function applyStaticI18n() {
  document.documentElement.lang = ui.lang === 'zh' ? 'zh-CN' : 'en';
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const k = el.dataset.i18n;
    if (T[ui.lang][k] !== undefined) el.textContent = T[ui.lang][k];
  });
  document.querySelectorAll('[data-i18n-title]').forEach((el) => {
    const k = el.dataset.i18nTitle;
    if (T[ui.lang][k] !== undefined) el.title = T[ui.lang][k];
  });
  $('langEn').classList.toggle('active', ui.lang === 'en');
  $('langZh').classList.toggle('active', ui.lang === 'zh');
  $('timeTotal').textContent = formatTime(C.DURATION);
}

function setLang(lang) {
  ui.lang = lang === 'zh' ? 'zh' : 'en';
  applyStaticI18n();
  buildStages();
  buildCameras();
  buildJoints();
  buildBands();
  if (ui.modal) $('modalBody').innerHTML = modalHtml(ui.lang);
  if (ui.ready) applyNow(true);
  else updateUI(C.stateAt(ui.time));
}

/* ───────────────────────────── camera selection ───────────────────────────── */
function activeCameraId() {
  if (ui.promo) return C.stageAt(ui.time).camera;
  return ui.autoCam ? C.stageAt(ui.time).camera : ui.cameraId;
}
function setCameraManual(id) {
  if (ui.promo) return;
  if (!C.CAMERAS.some((c) => c.id === id)) return;
  ui.autoCam = false;
  ui.cameraId = id;
  ui.dirty = true;
  syncCameraButtons();
  if (stage) {
    const st = C.stateAt(ui.time);
    stage.update(st, { cameraId: activeCameraId(), snap: false, dt: 0.016 });
    updateLabels(st);
  }
}
function setAutoCam(on) {
  if (ui.promo) return;
  ui.autoCam = !!on;
  ui.dirty = true;
  syncCameraButtons();
}
function syncCameraButtons() {
  const active = activeCameraId();
  document.querySelectorAll('.cam-btn').forEach((b) => b.classList.toggle('active', b.dataset.camera === active));
  $('btnAutoCam').classList.toggle('active', ui.autoCam);
  const c = C.CAMERAS.find((x) => x.id === active);
  $('camCurrent').textContent = c ? camLabel(c) : active;
}

/* ───────────────────────────── cinema / promo mode ───────────────────────────── */
function updatePromo(st) {
  const $n = $('promoNum'); if (!$n) return;
  const s = C.stageAt(st.t), idx = st.stageIndex;
  $n.textContent = pad2(idx + 1);
  $('promoKicker').textContent = ui.lang === 'zh' ? `${tr('promoKicker')} ${pad2(idx + 1)} · ${s.labelZh}` : `${tr('promoKicker')} ${pad2(idx + 1)} · ${s.label}`;
  $('promoTitle').textContent = stageLabel(s);
  $('promoDesc').textContent = stageDesc(s);
  $('promoBar').style.width = `${((st.t / C.DURATION) * 100).toFixed(2)}%`;
  const mm = Math.floor(st.t / 60), ss = Math.floor(st.t % 60);
  $('promoTime').textContent = `${pad2(mm)}:${pad2(ss)}`;
  $('promoFacts').innerHTML = tr('promoFacts').map((x) => `<span>${x}</span>`).join('');
}
function enterPromo() {
  if (ui.promo) return;
  ui.promo = true; ui.autoCam = true;
  document.body.classList.add('promo');
  ui.dirty = true;
  if (stage) applyNow(true); else updateUI(C.stateAt(ui.time));
}
function exitPromo() {
  if (!ui.promo) return;
  ui.promo = false;
  document.body.classList.remove('promo');
  ui.dirty = true;
  if (stage) applyNow(true); else updateUI(C.stateAt(ui.time));
}
function showToast(msg, ms = 6500) {
  const el = $('toast'); if (!el) return;
  el.textContent = msg; el.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), ms);
}
function showFatal(msg) {
  ui.playing = false;
  const el = $('fatal'); if (!el) return;
  $('fatalMsg').textContent = msg;
  el.hidden = false;
  try { $('btnRetry').focus(); } catch { /* ignore */ }
}

/* ───────────────────────────── labels ───────────────────────────── */
const labelDefs = [
  { id: 'labelA', cls: 'amber' },
  { id: 'labelGear', cls: '' },
  { id: 'labelDim', cls: '' },
  { id: 'labelPin', cls: 'amber' },
];
function buildLabels() {
  const wrap = $('labels');
  wrap.innerHTML = '';
  for (const d of labelDefs) {
    const el = document.createElement('div');
    el.id = d.id; el.className = `tag ${d.cls}`;
    el.innerHTML = `<div class="tag-card"><i></i><span></span></div><div class="tag-line"></div>`;
    wrap.appendChild(el);
  }
}
function setTag(id, text, x, y, z, visible, opacity = 1) {
  const el = $(id);
  if (!el) return;
  const p = new THREE_VEC(x, z, -y);
  p.project(stage.camera);
  const w = window.innerWidth, h = window.innerHeight;
  const inView = p.z > -1 && p.z < 1 && p.x > -1.04 && p.x < 1.04 && p.y > -1.04 && p.y < 1.04;
  if (!visible || !inView) { el.style.opacity = '0'; return; }
  const sx = (p.x * 0.5 + 0.5) * w;
  const sy = (-p.y * 0.5 + 0.5) * h;
  el.style.left = `${sx.toFixed(1)}px`;
  el.style.top = `${sy.toFixed(1)}px`;
  el.style.opacity = String(opacity);
  el.querySelector('.tag-card span').textContent = text;
}
function updateLabels(st) {
  if (!stage) return;
  if (ui.promo) {
    for (const d of labelDefs) { const el = $(d.id); if (el) el.style.opacity = '0'; }
    return;
  }
  const inStage = st.stage;
  const camId = activeCameraId();
  const isPin = camId === 'pin';
  const isMesh = camId === 'mesh';
  const isHero = ['hero', 'overview'].includes(camId);
  setTag('labelA', ui.lang === 'zh' ? '17T 小齿轮 · 主动轮' : '17T PINION · DRIVE', C.A[0] - 0.004, C.A[1] + 0.002, 0.043, isHero, 0.9);
  setTag('labelGear', ui.lang === 'zh' ? '31T 大齿轮 · Ø66 mm' : '31T GEAR · Ø66 mm', st.gear31.p[0], st.gear31.p[1], st.gear31.p[2] + 0.032, isHero, 0.92);
  setTag('labelDim', ui.lang === 'zh' ? 'A ↔ B · 48.000 mm' : 'A ↔ B · 48.000 mm', 0.0361, 0.0430, 0.006, ['INITIALIZE', 'TRANSPORT', 'PHASE_ALIGN', 'FINAL'].includes(inStage) && isHero, 0.95);
  setTag('labelPin', ui.lang === 'zh' ? '定位销 · Ø5.8 mm · 行程 12 mm' : 'LOCATING PIN · Ø5.8 mm · 12 mm TRAVEL', C.NEST[0], C.NEST[1] - 0.040, 0.044, isPin && ['PIN_RETRACT', 'GRASP', 'APPROACH'].includes(inStage), 0.95);
}

/* ───────────────────────────── UI update ───────────────────────────── */
function updateUI(st) {
  ui.lastUI = st.t;
  const s = C.stageAt(st.t);
  const idx = st.stageIndex;
  const n = C.STAGES.length;
  const u = st.stageProgress;
  $('seqCounter').textContent = `${pad2(idx + 1)} / ${n}`;
  document.querySelectorAll('.stage-item').forEach((el, i) => {
    el.classList.toggle('active', i === idx);
    el.classList.toggle('done', i < idx);
    if (i === idx) el.style.setProperty('--u', `${(u * 100).toFixed(1)}%`);
    else el.style.removeProperty('--u');
  });
  const items = document.querySelectorAll('.stage-item');
  const act = items[idx];
  if (act && act.scrollIntoView) {
    const list = $('stageList');
    const top = act.offsetTop, bottom = top + act.offsetHeight;
    if (top < list.scrollTop + 4 || bottom > list.scrollTop + list.clientHeight - 4) list.scrollTop = Math.max(0, top - 34);
  }
  // now card
  $('teleIndex').textContent = pad2(idx + 1);
  $('teleStage').textContent = stageLabel(s);
  $('teleKicker').textContent = `${tr('stageWord')} ${pad2(idx + 1)} / ${n} · ${formatTime(st.t)}`;
  $('telePct').textContent = `${Math.round(u * 100)}%`;
  $('teleBar').style.width = `${(u * 100).toFixed(1)}%`;
  $('teleDesc').textContent = stageDesc(s);
  // facts
  const ph = $('telePhase');
  if (st.phaseAligned) { ph.textContent = `${tr('phaseLocked')} · 0.00°`; ph.className = 'v good'; }
  else if (st.t < C.STAGE_BY_ID.PHASE_ALIGN.start) { ph.textContent = '—'; ph.className = 'v'; }
  else { ph.textContent = `${st.phaseErrorDeg.toFixed(1)}°`; ph.className = 'v warn'; }
  $('telePin').innerHTML = `${st.pin.travelMm.toFixed(1)} <small>mm</small>`;
  $('telePin').className = 'v' + (st.pin.travelMm >= 11.99 ? ' good' : '');
  $('teleDepth').innerHTML = `${st.insertionDepthMm.toFixed(2)} <small>mm</small>`;
  $('teleDepth').className = 'v' + (st.insertionDepthMm >= 8.49 ? ' good' : '');
  // poses
  $('tele17').textContent = `A · yaw ${st.gear17.yawDeg.toFixed(1)}°`;
  $('tele31').textContent = `X ${(st.gear31.p[0] * 1000).toFixed(2)} · Y ${(st.gear31.p[1] * 1000).toFixed(2)} · Z ${(st.gear31.p[2] * 1000).toFixed(2)} mm`;
  $('tele31Att').textContent = `tilt ${st.gear31.tiltDeg.toFixed(1)}° · yaw ${(((st.gear31.yawDeg % 360) + 360) % 360).toFixed(1)}°`;
  $('teleOmega').textContent = `17T ${st.omega17DegS.toFixed(1)}°/s · 31T ${st.omega31DegS.toFixed(1)}°/s`;
  // joints
  const jcells = document.querySelectorAll('.j-cell');
  jcells.forEach((cell) => {
    const fi = Number(cell.dataset.finger), k = Number(cell.dataset.cell);
    const v = st.handPose[fi * 3 + k];
    const rng = jointRanges[fi] ? jointRanges[fi][k] : [-180, 180];
    const norm = clamp((v - rng[0]) / Math.max(1e-6, rng[1] - rng[0]), 0, 1) * 100;
    cell.querySelector('i').style.width = `${norm.toFixed(1)}%`;
    cell.querySelector('b').textContent = `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(1)}`;
  });
  // timeline
  const pct = (st.t / C.DURATION) * 100;
  $('playhead').style.left = `${pct}%`;
  $('scrub').value = String(st.t);
  document.querySelectorAll('.band').forEach((b, i) => {
    b.classList.toggle('done', i < idx);
    b.classList.toggle('active', i === idx);
    b.querySelector('i').style.width = i === idx ? `${(u * 100).toFixed(1)}%` : '0%';
  });
  document.querySelectorAll('.event-dot').forEach((d, i) => d.classList.toggle('past', C.EVENTS[i].t <= st.t + 0.001));
  $('timeNow').textContent = formatTime(st.t);
  const prevEv = [...C.EVENTS].reverse().find((e) => e.t <= st.t + 0.001);
  $('eventNow').textContent = prevEv ? eventLabel(prevEv) : tr('ready');
  // camera UI
  syncCameraButtons();
  updatePromo(st);
  // play icon
  $('iconPlay').style.display = ui.playing ? 'none' : '';
  $('iconPause').style.display = ui.playing ? '' : 'none';
  $('btnPlay').setAttribute('aria-label', ui.playing ? 'Pause' : 'Play');
  $('btnLoop').classList.toggle('active', ui.loop);
  document.querySelectorAll('#speedGroup button').forEach((b) => b.classList.toggle('active', Number(b.dataset.speed) === ui.speed));
}

/* ───────────────────────────── playback control ───────────────────────────── */
function applyNow(snap = true) {
  if (!stage) return;
  const st = C.stateAt(ui.time);
  stage.update(st, { cameraId: activeCameraId(), snap, dt: 0.016 });
  updateLabels(st);
  updateUI(st);
  ui.dirty = false;
  ui.snapNext = false;
}

function setPlaying(on) {
  if (on && ui.time >= C.DURATION - 1e-4) {
    ui.time = 0; ui.snapNext = true;
  }
  ui.playing = !!on;
  lastFrame = performance.now();
  if (stage) {
    if (ui.playing && ui.time === 0) applyNow(true);
    else updateUI(C.stateAt(ui.time));
  }
}
function togglePlay() { setPlaying(!ui.playing); }

function seek(t, { pause = false } = {}) {
  ui.time = C.clampTime(t);
  if (pause) ui.playing = false;
  ui.snapNext = true;
  ui.dirty = true;
  if (stage) applyNow(true);
}

function jumpStage(i) {
  const idx = clamp(Number(i) || 0, 0, C.STAGES.length - 1);
  ui.time = C.STAGES[idx].start;
  ui.snapNext = true;
  if (stage) applyNow(true);
}
function prevStage() {
  const idx = C.stageIndexAt(ui.time);
  jumpStage(Math.max(0, idx - 1));
}
function nextStage() {
  const idx = C.stageIndexAt(ui.time);
  jumpStage(Math.min(C.STAGES.length - 1, idx + 1));
}
function resetAll() {
  ui.time = 0;
  ui.playing = false;
  ui.snapNext = true;
  if (stage) applyNow(true);
}
function setSpeed(v) {
  ui.speed = [0.5, 1, 2].includes(Number(v)) ? Number(v) : 1;
  if (stage) updateUI(C.stateAt(ui.time));
}
function setLoop(on) {
  ui.loop = !!on;
  $('btnLoop').classList.toggle('active', ui.loop);
}

/* ───────────────────────────── render loop ───────────────────────────── */
function tick(now) {
  rafId = requestAnimationFrame(tick);
  if (!stage || !ui.ready || ui.disposed) return;
  // Wall-clock based playback: even on slow/software GPUs the timeline keeps
  // real-time pace (a low frame rate skips frames instead of slowing the demo).
  const dt = Math.min(1.0, Math.max(0, (now - lastFrame) / 1000));
  lastFrame = now;
  if (ui.playing) {
    ui.time += dt * ui.speed;
    if (ui.time >= C.DURATION) {
      if (ui.loop) ui.time = ui.time % C.DURATION;
      else { ui.time = C.DURATION; ui.playing = false; }
    }
    ui.dirty = true;
  }
  if (ui.dirty || ui.playing) {
    const st = C.stateAt(ui.time);
    try {
      stage.update(st, { cameraId: activeCameraId(), snap: ui.snapNext, dt: ui.playing ? dt : 0.016 });
      updateLabels(st);
      updateUI(st);
      ui.snapNext = false;
      ui.dirty = false;
    } catch (err) {
      console.error(err);
      showFatal(`Playback error: ${err && err.message ? err.message : err}. Reload to restart the demonstration.`);
    }
  }
}

/* ───────────────────────────── events / keyboard ───────────────────────────── */
function onKey(e) {
  const tag = (e.target && e.target.tagName) || '';
  if (tag === 'INPUT' || tag === 'TEXTAREA') {
    if (e.key === 'Escape') e.target.blur();
    return;
  }
  if (e.key === 'Escape' && ui.modal) { e.preventDefault(); closeModal(); return; }
  if (ui.modal) return;
  if (ui.promo && e.key === 'Escape') { e.preventDefault(); exitPromo(); return; }
  if (e.code === 'Space') { e.preventDefault(); togglePlay(); return; }
  if (e.key === 'r' || e.key === 'R') { e.preventDefault(); resetAll(); return; }
  if (e.key === 'ArrowLeft') { e.preventDefault(); if (e.shiftKey) prevStage(); else seek(clamp(ui.time - 1, 0, C.DURATION)); return; }
  if (e.key === 'ArrowRight') { e.preventDefault(); if (e.shiftKey) nextStage(); else seek(clamp(ui.time + 1, 0, C.DURATION)); return; }
  if (e.key === 'a' || e.key === 'A') { setAutoCam(!ui.autoCam); return; }
  if (e.key === 'l' || e.key === 'L') { setLang(ui.lang === 'en' ? 'zh' : 'en'); return; }
  if (e.key === '?' || e.key === 'i' || e.key === 'I') { openModal(); return; }
  if (/^[1-8]$/.test(e.key)) {
    const c = C.CAMERAS[Number(e.key) - 1];
    if (c) setCameraManual(c.id);
  }
}

function onResize() {
  if (!stage || ui.disposed) return;
  try { stage.resize(); applyNow(true); } catch (err) { console.error(err); }
}

function disposeAll() {
  if (ui.disposed) return;
  ui.disposed = true;
  ui.playing = false;
  cancelAnimationFrame(rafId);
  window.removeEventListener('keydown', onKey);
  window.removeEventListener('resize', onResize);
  try { stage?.dispose?.(); } catch (err) { console.error(err); }
  ui.ready = false;
  if (window.__ANIM__) { window.__ANIM__.ready = false; window.__ANIM__.disposed = true; }
}

/* ───────────────────────────── init ───────────────────────────── */
async function init() {
  buildLabels();
  buildStages();
  buildCameras();
  buildJoints();
  buildBands();
  applyStaticI18n();
  $('btnPlay').addEventListener('click', togglePlay);
  $('btnReset').addEventListener('click', resetAll);
  $('btnPrev').addEventListener('click', prevStage);
  $('btnNext').addEventListener('click', nextStage);
  $('btnLoop').addEventListener('click', () => setLoop(!ui.loop));
  $('btnAutoCam').addEventListener('click', () => setAutoCam(!ui.autoCam));
  document.querySelectorAll('#speedGroup button').forEach((b) => b.addEventListener('click', () => setSpeed(b.dataset.speed)));
  $('langEn').addEventListener('click', () => setLang('en'));
  $('langZh').addEventListener('click', () => setLang('zh'));
  $('btnInfo').addEventListener('click', openModal);
  $('btnAbout2').addEventListener('click', openModal);
  $('btnCinema').addEventListener('click', () => {
    enterPromo();
    if (ui.time >= C.DURATION - 0.01) seek(0);
    setPlaying(true);
  });
  $('btnExitPromo').addEventListener('click', exitPromo);
  $('btnRetry').addEventListener('click', () => location.reload());
  $('btnCloseModal').addEventListener('click', closeModal);
  $('btnModalClose2').addEventListener('click', closeModal);
  $('modalBackdrop').addEventListener('click', (e) => { if (e.target === $('modalBackdrop')) closeModal(); });
  window.addEventListener('keydown', onKey);
  window.addEventListener('resize', onResize);
  window.addEventListener('pagehide', (ev) => { if (!ev.persisted) disposeAll(); });
  const stageCanvas = $('stage');
  stageCanvas.addEventListener('webglcontextlost', (ev) => {
    ev.preventDefault();
    if (ui.disposed) return;
    showFatal('The WebGL context was lost. Reload to restart the demonstration.');
  }, false);

  // scrub interactions
  const scrub = $('scrub');
  scrub.addEventListener('input', () => {
    if (!ui.scrubbing) { ui.scrubbing = true; ui.wasPlaying = ui.playing; ui.playing = false; }
    ui.time = C.clampTime(Number(scrub.value));
    ui.snapNext = true;
    if (stage) applyNow(true);
  });
  const endScrub = () => {
    if (!ui.scrubbing) return;
    ui.scrubbing = false;
    if (ui.wasPlaying) ui.playing = true;
    if (stage) updateUI(C.stateAt(ui.time));
  };
  scrub.addEventListener('change', endScrub);
  scrub.addEventListener('pointerup', endScrub);
  scrub.addEventListener('pointercancel', endScrub);

  // query params
  const q = new URLSearchParams(location.search);
  if (q.get('lang') === 'zh') ui.lang = 'zh';
  if (q.get('camera') && C.CAMERAS.some((c) => c.id === q.get('camera'))) { ui.autoCam = false; ui.cameraId = q.get('camera'); }
  if (q.get('t') && Number.isFinite(Number(q.get('t')))) ui.time = C.clampTime(Number(q.get('t')));
  if (q.get('paused') === '1' || q.get('autoplay') === '0') ui.playing = false;
  if (q.get('loop') === '1') ui.loop = true;
  if (q.get('speed') && [0.5, 1, 2].includes(Number(q.get('speed')))) ui.speed = Number(q.get('speed'));
  if (q.get('promo') === '1') { ui.promo = true; ui.autoCam = true; }
  applyStaticI18n();

  try {
    stage = await createStage({
      canvas: $('stage'),
      onProgress: (pct, label) => {
        $('bootBar').style.width = `${Math.max(4, pct)}%`;
        if (label) $('bootLabel').textContent = label;
        const pctEl = $('bootPct'); if (pctEl) pctEl.textContent = `${Math.round(pct)}%`;
      },
    });
    manifestParts = stage.manifestParts;
    buildJointRanges(manifestParts);
    // choose camera after query state is applied
    ui.ready = true;
    if (ui.promo) document.body.classList.add('promo');
    $('boot').classList.add('done');
    await new Promise((r) => setTimeout(r, 420));
    applyNow(true);
    if (stage.diagnostics && stage.diagnostics.errors && stage.diagnostics.errors.length) {
      showToast(`Some optional workshop assets were unavailable (${stage.diagnostics.errors.length}); the animation still runs.`);
    }
    lastFrame = performance.now();
    rafId = requestAnimationFrame(tick);
    if (q.get('info') === '1') openModal();
    window.__ANIM__.ready = true;
  } catch (err) {
    console.error(err);
    $('boot').classList.add('done');
    showFatal(`P3-ANIMATION could not start: ${err && err.message ? err.message : err}. The real CRAFT hand, gear GLBs and HDRI are served from /assets by the project server. Check the console and docs/P3_ANIMATION_TECHNICAL_NOTES.md.`);
  }
}

/* A minimal Three-compatible vector for label projection (uses stage.camera's matrices). */
class THREE_VEC {
  constructor(x, y, z) { this.x = x; this.y = y; this.z = z; }
  project(camera) {
    // camera.matrixWorldInverse and projectionMatrix are Three.js objects; do the math manually
    const e = camera.matrixWorldInverse.elements;
    const x = this.x, y = this.y, z = this.z;
    const vx = e[0] * x + e[4] * y + e[8] * z + e[12];
    const vy = e[1] * x + e[5] * y + e[9] * z + e[13];
    const vz = e[2] * x + e[6] * y + e[10] * z + e[14];
    const m = camera.projectionMatrix.elements;
    const cx = m[0] * vx + m[4] * vy + m[8] * vz + m[12];
    const cy = m[1] * vx + m[5] * vy + m[9] * vz + m[13];
    const cz = m[2] * vx + m[6] * vy + m[10] * vz + m[14];
    const cw = m[3] * vx + m[7] * vy + m[11] * vz + m[15];
    const iw = cw !== 0 ? 1 / cw : 1;
    this.x = cx * iw; this.y = cy * iw; this.z = cz * iw;
    return this;
  }
}

/* Public deterministic hook for screenshots / video capture / UI tests. */
window.__ANIM__ = {
  ready: false,
  disposed: false,
  duration: C.DURATION,
  fps: C.FPS,
  version: C.PRODUCT_VERSION,
  stages: C.STAGES,
  cameras: C.CAMERAS,
  events: C.EVENTS,
  stateAt: (t) => C.stateAt(t),
  seek: (t) => { seek(Number(t), { pause: true }); return C.stateAt(ui.time); },
  play: () => setPlaying(true),
  pause: () => setPlaying(false),
  reset: () => resetAll(),
  jumpStage: (i) => jumpStage(i),
  setSpeed: (v) => setSpeed(v),
  setLoop: (b) => setLoop(b),
  setLang: (l) => setLang(l),
  setCamera: (id) => setCameraManual(id),
  setAutoCam: (b) => setAutoCam(b),
  openModal,
  closeModal,
  enterPromo,
  exitPromo,
  dispose: disposeAll,
  render: () => applyNow(true),
  getTime: () => ui.time,
  getPlaying: () => ui.playing,
  getCamera: () => activeCameraId(),
  getLanguage: () => ui.lang,
  getState: () => C.stateAt(ui.time),
  getDiagnostics: () => (stage ? { ...stage.diagnostics, disposed: ui.disposed, info: stage.getInfo ? stage.getInfo() : null } : { disposed: ui.disposed }),
  getRendererInfo: () => (stage && stage.getInfo ? stage.getInfo() : null),
  getAnchors: () => (stage ? stage.anchors : null),
  getSnapshot: () => ({
    time: ui.time, playing: ui.playing, speed: ui.speed, loop: ui.loop,
    autoCam: ui.autoCam, camera: activeCameraId(), language: ui.lang,
    stage: C.stageAt(ui.time).id, stageIndex: C.stageIndexAt(ui.time),
    modal: ui.modal, promo: ui.promo, disposed: ui.disposed, version: C.PRODUCT_VERSION,
    dom: {
      teleStage: $('teleStage').textContent, telePhase: $('telePhase').textContent,
      telePin: $('telePin').textContent, teleDepth: $('teleDepth').textContent,
      tele31: $('tele31').textContent, teleOmega: $('teleOmega').textContent,
      timeNow: $('timeNow').textContent, eventNow: $('eventNow').textContent,
      seqCounter: $('seqCounter').textContent, camCurrent: $('camCurrent').textContent,
    },
  }),
};

init();
