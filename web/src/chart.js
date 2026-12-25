/**
 * Dual-trace telemetry chart (SVG, crisp at any DPR, no chart library).
 *
 * meshing   → drive angle (°) + driven angle (°), shared degree scale
 * dexterity → arbor-guided lift (mm) + hand contact force (N), shared 0..max scale
 *
 * Full traces are drawn faintly; a clip-path reveals the recorded prefix as the
 * playhead advances. Stage bands and event markers share the timeline language.
 */
import { clamp, esc, eventTone, fmt, pretty, STAGE_COLORS } from './util.js';

const W = 320;
const H = 132;
const L = 36;
const R = 12;
const T = 13;
const B = 20;
const PW = W - L - R;
const PH = H - T - B;

export function mountChart(container, traj, mode) {
  const frames = traj.frames;
  const dur = Math.max(1e-6, traj.duration_s || 1);
  const xOf = (t) => L + clamp(t / dur, 0, 1) * PW;
  const yOf = (v, a, b) => T + (1 - clamp((v - a) / (b - a), 0, 1)) * PH;

  let series;
  let ticks;
  let aria;
  if (mode === 'meshing') {
    const drive = frames.map((f) => f.metrics.drive_angle_deg);
    const driven = frames.map((f) => f.metrics.driven_angle_deg);
    const all = [...drive, ...driven].filter(Number.isFinite);
    const minV = all.length ? Math.min(...all) : -260;
    const maxV = all.length ? Math.max(...all) : 460;
    const yMin = Math.floor((minV - 25) / 50) * 50;
    const yMax = Math.ceil((maxV + 25) / 50) * 50;
    const rawTicks = niceTicks(yMin, yMax, 4);
    ticks = rawTicks;
    series = [
      { key: 'drive_angle_deg', color: '#ffb264', label: 'Drive', values: drive, map: (v) => yOf(v, yMin, yMax), area: false },
      { key: 'driven_angle_deg', color: '#6adce6', label: 'Driven', values: driven, map: (v) => yOf(v, yMin, yMax), area: false },
    ];
    aria = 'Dual-trace chart of drive and driven gear angles in degrees over the 11 second transmission run.';
  } else {
    const lift = frames.map((f) => f.metrics.lift_mm);
    const force = frames.map((f) => f.metrics.hand_contact_force_n);
    const maxV = Math.max(10, Math.ceil(Math.max(...lift, ...force, 0) / 2) * 2);
    ticks = [0, maxV / 2, maxV];
    series = [
      { key: 'lift_mm', color: '#ffb264', label: 'Lift', values: lift, map: (v) => yOf(v, 0, maxV), area: true },
      { key: 'hand_contact_force_n', color: '#6adce6', label: 'Contact', values: force, map: (v) => yOf(v, 0, maxV), area: false },
    ];
    aria = 'Dual-trace chart of handling-gear lift in millimetres and hand contact force in newtons over the 8 second dexterity run.';
  }

  const pathFor = (values, map) => {
    let d = '';
    let started = false;
    for (let i = 0; i < frames.length; i++) {
      const v = values[i];
      if (v === null || v === undefined || !Number.isFinite(v)) {
        started = false;
        continue;
      }
      const x = xOf(frames[i].t);
      const y = map(v);
      d += `${started ? 'L' : 'M'}${x.toFixed(2)} ${y.toFixed(2)}`;
      started = true;
    }
    return d;
  };
  const areaFor = (values, map) => {
    let d = '';
    let started = false;
    for (let i = 0; i < frames.length; i++) {
      const v = values[i];
      if (v === null || !Number.isFinite(v)) {
        started = false;
        continue;
      }
      const x = xOf(frames[i].t);
      const y = map(v);
      d += `${started ? 'L' : 'M'}${x.toFixed(2)} ${y.toFixed(2)}`;
      started = true;
    }
    if (!d) return '';
    return `${d}L${xOf(dur).toFixed(2)} ${(T + PH).toFixed(2)}L${xOf(frames[0].t).toFixed(2)} ${(T + PH).toFixed(2)}Z`;
  };

  const bands = (traj.stages || [])
    .map((s, i) => {
      const x0 = xOf(s.start_s);
      const x1 = xOf(s.end_s);
      return `<rect x="${x0.toFixed(2)}" y="${T}" width="${Math.max(0, x1 - x0).toFixed(2)}" height="${PH}" fill="${STAGE_COLORS[i % STAGE_COLORS.length]}" opacity="${i % 2 ? 0.035 : 0.065}"/>`;
    })
    .join('');
  const bandStarts = (traj.stages || [])
    .slice(1)
    .map((s) => `<line x1="${xOf(s.start_s).toFixed(2)}" y1="${T}" x2="${xOf(s.start_s).toFixed(2)}" y2="${T + PH}" stroke="rgba(255,255,255,.075)" stroke-width="1"/>`)
    .join('');

  const grid = ticks
    .map((v) => {
      const y = mode === 'meshing' ? yOf(v, Number(ticks[0]), Number(ticks[ticks.length - 1])) : yOf(v, 0, ticks[ticks.length - 1]);
      return `<line x1="${L}" y1="${y.toFixed(2)}" x2="${W - R}" y2="${y.toFixed(2)}" stroke="rgba(255,255,255,${v === 0 ? 0.14 : 0.07})" stroke-width="1" ${v === 0 ? '' : 'stroke-dasharray="2 3"'}/><text x="${L - 6}" y="${(y + 2.6).toFixed(2)}" text-anchor="end" font-size="7.6" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.62)">${esc(fmt(v, 0))}</text>`;
    })
    .join('');

  const events = (traj.events || [])
    .map((e) => {
      const x = xOf(e.t);
      const tone = eventTone(e.type);
      const col = tone === 'amber' ? '#ffb264' : '#6adce6';
      return `<line x1="${x.toFixed(2)}" y1="${T}" x2="${x.toFixed(2)}" y2="${T + PH}" stroke="rgba(255,255,255,.14)" stroke-width="1" stroke-dasharray="2 3"/><path d="M${x.toFixed(2)} ${T - 5.5}l3.2 3.2-3.2 3.2-3.2-3.2Z" fill="${col}" opacity=".9"/>`;
    })
    .join('');

  const xTicks = [0, dur / 2, dur]
    .map((tt, i) => `<text x="${xOf(tt).toFixed(2)}" y="${H - 5}" text-anchor="${i === 0 ? 'start' : i === 2 ? 'end' : 'middle'}" font-size="7.6" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.5)">${tt.toFixed(0)} s</text>`)
    .join('');

  const fullPaths = series
    .map((s) => `<path d="${pathFor(s.values, s.map)}" fill="none" stroke="${s.color}" stroke-width="1.15" stroke-opacity=".26" stroke-linejoin="round" stroke-linecap="round"/>`)
    .join('');
  const livePaths = series
    .map((s) => `<path d="${pathFor(s.values, s.map)}" fill="none" stroke="${s.color}" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round"/>${s.area ? `<path d="${areaFor(s.values, s.map)}" fill="url(#chartArea)" opacity=".9"/>` : ''}`)
    .join('');
  const dots = series
    .map((s, i) => `<circle class="chart-dot" data-i="${i}" r="2.7" cx="${L}" cy="${T + PH}" fill="${s.color}" stroke="rgba(7,10,15,.95)" stroke-width="1.4" opacity="0"/>`)
    .join('');

  container.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(aria)}" preserveAspectRatio="xMidYMid meet">
    <defs>
      <clipPath id="chartClip"><rect class="chart-clip" x="${L}" y="0" width="0" height="${H}"/></clipPath>
      <linearGradient id="chartArea" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#ffb264" stop-opacity=".2"/>
        <stop offset="1" stop-color="#ffb264" stop-opacity="0"/>
      </linearGradient>
    </defs>
    <g class="chart-bands">${bands}</g>
    ${bandStarts}
    <g class="chart-grid">${grid}</g>
    ${xTicks}
    <g class="chart-events">${events}</g>
    <g class="chart-full">${fullPaths}</g>
    <g class="chart-live" clip-path="url(#chartClip)">${livePaths}</g>
    <line class="chart-cursor" x1="${L}" y1="${T}" x2="${L}" y2="${T + PH}" stroke="rgba(255,255,255,.42)" stroke-width="1"/>
    <g class="chart-dots">${dots}</g>
  </svg>`;

  const clipRect = container.querySelector('.chart-clip');
  const cursor = container.querySelector('.chart-cursor');
  const dotEls = Array.from(container.querySelectorAll('.chart-dot'));

  function update(sample, t) {
    if (!clipRect) return;
    const tt = clamp(t, 0, dur);
    const cx = xOf(tt);
    clipRect.setAttribute('width', Math.max(0, cx - L).toFixed(2));
    cursor.setAttribute('x1', cx.toFixed(2));
    cursor.setAttribute('x2', cx.toFixed(2));
    for (let i = 0; i < series.length; i++) {
      const el = dotEls[i];
      if (!el) continue;
      const v = sample.metrics[series[i].key];
      if (v === null || v === undefined || !Number.isFinite(v)) {
        el.setAttribute('opacity', '0');
      } else {
        el.setAttribute('opacity', '1');
        el.setAttribute('cx', cx.toFixed(2));
        el.setAttribute('cy', series[i].map(v).toFixed(2));
      }
    }
  }

  return { update, W, H };
}

function niceTicks(min, max, count = 4) {
  const span = max - min;
  if (!(span > 0)) return [min, max];
  const rawStep = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const candidates = [1, 2, 2.5, 5, 10].map((m) => m * mag);
  let step = candidates.find((s) => s >= rawStep) || candidates[candidates.length - 1];
  const out = [];
  let start = Math.ceil(min / step) * step;
  for (let v = start; v <= max + step * 0.001; v += step) out.push(Math.round(v * 1e6) / 1e6);
  if (!out.length) return [min, max];
  return out;
}

/* ═══════════════════════════════════════════════════════════════════════════
   P1.5 retractable-pin charts — two compact traces sharing the same window marks
   variant 'motion' → pin travel (mm) + gear lift (mm), one shared mm scale
   variant 'force'  → hand contact force (N, left) + pin up-force (mN, right)
   ═══════════════════════════════════════════════════════════════════════════ */

export function mountP15Chart(container, traj, variant = 'motion') {
  const W2 = 300;
  const H2 = 76;
  const L2 = 28;
  const R2 = 16;
  const T2 = 11;
  const B2 = 10;
  const PW2 = W2 - L2 - R2;
  const PH2 = H2 - T2 - B2;
  const frames = traj.frames;
  const dur = Math.max(1e-6, traj.duration_s || 1);
  const xOf = (t) => L2 + clamp(t / dur, 0, 1) * PW2;
  const yOf = (v, a, b) => T2 + (1 - clamp((v - a) / (b - a), 0, 1)) * PH2;
  const uid = `p15-${variant}`;

  const stages = traj.stages || [];
  const st = (id) => stages.find((s) => s.id === id);
  const retractS = st('RETRACT_LOCATING_PIN') || { start_s: 3.85, end_s: 4.96 };
  const holdS = st('VERIFY_TRANSPORT') || { start_s: 9.41, end_s: 10.41 };
  const windows = [
    { a: retractS.start_s, b: (st('VERIFY_PIN_RELEASE') || retractS).end_s, label: 'RETRACT', color: '#ffb264' },
    { a: holdS.start_s, b: holdS.end_s, label: 'HOLD', color: '#6adce6' },
  ];

  const pinTravel = frames.map((f) => (f.pin ? f.pin.travel_mm : f.metrics.pin_travel_mm ?? 0));
  const lift = frames.map((f) => f.lift_mm ?? f.metrics.lift_mm ?? 0);
  const handForce = frames.map((f) => f.hand_contact_force_n ?? 0);
  const pinUpMn = frames.map((f) => (f.pin_up_force_n ?? f.metrics.pin_up_force_n ?? 0) * 1000);

  let series;
  let ticksL;
  let ticksR = null;
  let aria;
  if (variant === 'force') {
    const maxHand = Math.max(10, Math.ceil(Math.max(...handForce, 0) / 5) * 5);
    ticksL = [0, maxHand / 2, maxHand];
    ticksR = [0, 50, 100];
    series = [
      { key: 'hand', color: '#6adce6', values: handForce, map: (v) => yOf(v, 0, maxHand), area: false },
      { key: 'pinUp', color: '#ffb264', values: pinUpMn, map: (v) => yOf(v, 0, 100), area: false },
    ];
    aria = 'Chart of hand contact force in newtons and upward pin force in millinewtons versus time; retract window 3.85 to 4.96 seconds and hold window 9.41 to 10.41 seconds are marked.';
  } else {
    ticksL = [0, 4, 8, 12, 16];
    series = [
      { key: 'pinTravel', color: '#ffb264', values: pinTravel, map: (v) => yOf(v, 0, 16), area: false },
      { key: 'lift', color: '#6adce6', values: lift, map: (v) => yOf(v, 0, 16), area: true },
    ];
    aria = 'Chart of locating-pin travel and gear lift in millimetres versus time; retract window 3.85 to 4.96 seconds and hold window 9.41 to 10.41 seconds are marked.';
  }

  const pathFor = (values, map) => {
    let d = '';
    let started = false;
    for (let i = 0; i < frames.length; i++) {
      const v = values[i];
      if (v === null || v === undefined || !Number.isFinite(v)) {
        started = false;
        continue;
      }
      d += `${started ? 'L' : 'M'}${xOf(frames[i].t).toFixed(2)} ${map(v).toFixed(2)}`;
      started = true;
    }
    return d;
  };
  const areaFor = (values, map) => {
    const d = pathFor(values, map);
    if (!d) return '';
    return `${d}L${xOf(dur).toFixed(2)} ${(T2 + PH2).toFixed(2)}L${xOf(frames[0]?.t || 0).toFixed(2)} ${(T2 + PH2).toFixed(2)}Z`;
  };

  const winHtml = windows
    .map(
      (w) =>
        `<rect x="${xOf(w.a).toFixed(2)}" y="${T2}" width="${Math.max(1, xOf(w.b) - xOf(w.a)).toFixed(2)}" height="${PH2}" fill="${w.color}" opacity=".11"/><line x1="${xOf(w.a).toFixed(2)}" y1="${T2}" x2="${xOf(w.a).toFixed(2)}" y2="${T2 + PH2}" stroke="${w.color}" stroke-opacity=".55" stroke-width="1" stroke-dasharray="2 2"/><line x1="${xOf(w.b).toFixed(2)}" y1="${T2}" x2="${xOf(w.b).toFixed(2)}" y2="${T2 + PH2}" stroke="${w.color}" stroke-opacity=".55" stroke-width="1" stroke-dasharray="2 2"/><text x="${(xOf(w.a) + 2.5).toFixed(2)}" y="${T2 + 7.5}" font-size="6.2" letter-spacing=".05em" font-family="'Cascadia Mono',Consolas,monospace" fill="${w.color}" opacity=".95">${w.label}</text>`,
    )
    .join('');

  const grid = ticksL
    .map((v, i) => {
      const y = yOf(v, 0, ticksL[ticksL.length - 1]);
      const right = ticksR ? `<text x="${W2 - R2 + 4}" y="${(y + 2.2).toFixed(2)}" text-anchor="start" font-size="6.4" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.55)">${esc(fmt(ticksR[i], 0))}</text>` : '';
      return `<line x1="${L2}" y1="${y.toFixed(2)}" x2="${W2 - R2}" y2="${y.toFixed(2)}" stroke="rgba(255,255,255,${v === 0 ? 0.15 : 0.07})" stroke-width="1" ${v === 0 ? '' : 'stroke-dasharray="2 3"'}/><text x="${L2 - 5}" y="${(y + 2.4).toFixed(2)}" text-anchor="end" font-size="7" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.6)">${esc(fmt(v, 0))}</text>${right}`;
    })
    .join('');

  const evHtml = (traj.events || [])
    .map((e) => {
      const x = xOf(e.t);
      const col = eventTone(e.type) === 'amber' ? '#ffb264' : '#6adce6';
      return `<path d="M${x.toFixed(2)} ${T2 - 8.2}l2.5 2.5-2.5 2.5-2.5-2.5Z" fill="${col}" opacity=".85"/>`;
    })
    .join('');

  const tickVals = dur >= 9 ? [0, 4, 8, dur] : [0, dur / 2, dur];
  const xTicks = tickVals
    .filter((v, i, a) => a.indexOf(v) === i && v <= dur + 0.001)
    .map((tt, i, arr) => `<text x="${xOf(tt).toFixed(2)}" y="${H2 - 3.6}" text-anchor="${i === 0 ? 'start' : tt >= dur - 0.01 ? 'end' : 'middle'}" font-size="7" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.5)">${tt.toFixed(0)} s</text>`)
    .join('');

  const livePaths = series
    .map(
      (s) =>
        `<path d="${pathFor(s.values, s.map)}" fill="none" stroke="${s.color}" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>${s.area ? `<path d="${areaFor(s.values, s.map)}" fill="url(#${uid}-area)" opacity=".85"/>` : ''}`,
    )
    .join('');
  const fullPaths = series
    .map((s) => `<path d="${pathFor(s.values, s.map)}" fill="none" stroke="${s.color}" stroke-width="1.05" stroke-opacity=".24" stroke-linejoin="round" stroke-linecap="round"/>`)
    .join('');
  const dots = series
    .map((s, i) => `<circle class="chart-dot" data-i="${i}" r="2.5" cx="${L2}" cy="${T2 + PH2}" fill="${s.color}" stroke="rgba(7,10,15,.95)" stroke-width="1.3" opacity="0"/>`)
    .join('');

  container.innerHTML = `<svg class="chart-svg chart-svg-p15" viewBox="0 0 ${W2} ${H2}" role="img" aria-label="${esc(aria)}" preserveAspectRatio="xMidYMid meet">
    <defs>
      <clipPath id="${uid}-clip"><rect class="chart-clip" x="${L2}" y="0" width="0" height="${H2}"/></clipPath>
      <linearGradient id="${uid}-area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6adce6" stop-opacity=".18"/><stop offset="1" stop-color="#6adce6" stop-opacity="0"/></linearGradient>
    </defs>
    ${winHtml}
    ${grid}
    ${xTicks}
    <g class="chart-events">${evHtml}</g>
    ${fullPaths}
    <g clip-path="url(#${uid}-clip)">${livePaths}</g>
    <line class="chart-cursor" x1="${L2}" y1="${T2}" x2="${L2}" y2="${T2 + PH2}" stroke="rgba(255,255,255,.42)" stroke-width="1"/>
    ${dots}
  </svg>`;

  const clipRect = container.querySelector('.chart-clip');
  const cursor = container.querySelector('.chart-cursor');
  const dotEls = Array.from(container.querySelectorAll('.chart-dot'));

  function update(sample, t) {
    if (!clipRect) return;
    const cx = xOf(clamp(t, 0, dur));
    clipRect.setAttribute('width', Math.max(0, cx - L2).toFixed(2));
    cursor.setAttribute('x1', cx.toFixed(2));
    cursor.setAttribute('x2', cx.toFixed(2));
    for (let i = 0; i < series.length; i++) {
      const el = dotEls[i];
      if (!el) continue;
      let v = null;
      if (series[i].key === 'hand') v = sample.hand_contact_force_n;
      else if (series[i].key === 'pinUp') v = (sample.pin_up_force_n ?? 0) * 1000;
      else if (series[i].key === 'pinTravel') v = sample.pin ? sample.pin.travel_mm : sample.metrics?.pin_travel_mm;
      else v = sample.lift_mm;
      if (v === null || v === undefined || !Number.isFinite(v)) {
        el.setAttribute('opacity', '0');
      } else {
        el.setAttribute('opacity', '1');
        el.setAttribute('cx', cx.toFixed(2));
        el.setAttribute('cy', series[i].map(v).toFixed(2));
      }
    }
  }

  return { update, W: W2, H: H2 };
}

/* ═══════════════════════════════════════════════════════════════════════════
   P2 · single-gear insertion charts
     align  → offA (mm) + axis tilt (deg) vs time, with alignment target bands
     insert → stage travel (mm) + insertion depth (mm) vs time, with
              DEPLOY 8.06–8.51 s, INSERTION 8.76–9.96 s and RELEASE at 10.46 s
   ═══════════════════════════════════════════════════════════════════════════ */

const P2_INSERTION_STATES = new Set(['FIRST_GEAR_INSERTION', 'FIRST_GEAR_SEATING', 'FIRST_GEAR_RELEASE', 'P2_SUCCESS']);
export function p2DepthOf(frame) {
  if (!frame) return 0;
  return P2_INSERTION_STATES.has(frame.state) ? Number(frame.insertion_depth_mm) || 0 : 0;
}

export function mountP2Chart(container, traj, variant = 'align') {
  const W2 = 300;
  const H2 = 76;
  const L2 = 28;
  const R2 = 16;
  const T2 = 11;
  const B2 = 10;
  const PW2 = W2 - L2 - R2;
  const PH2 = H2 - T2 - B2;
  const frames = traj.frames;
  const dur = Math.max(1e-6, traj.duration_s || 1);
  const xOf = (t) => L2 + clamp(t / dur, 0, 1) * PW2;
  const yOf = (v, a, b) => T2 + (1 - clamp((v - a) / (b - a), 0, 1)) * PH2;
  const uid = `p2-${variant}`;

  const offA = frames.map((f) => f.offA_mm ?? 0);
  const tilt = frames.map((f) => f.axis_tilt_deg ?? 0);
  const stageTravel = frames.map((f) => f.p2Stage?.qpos_mm ?? 0);
  const depth = frames.map((f) => p2DepthOf(f));

  let series;
  let ticks;
  let gridMax;
  let aria;
  let targetBands = '';
  let windows = [];
  if (variant === 'insert') {
    gridMax = 32;
    ticks = [0, 8, 16, 24, 32];
    series = [
      { key: 'stage', color: '#ffb264', values: stageTravel, map: (v) => yOf(v, 0, gridMax), area: false },
      { key: 'depth', color: '#6adce6', values: depth, map: (v) => yOf(v, 0, gridMax), area: true },
    ];
    windows = [
      { a: 8.06, b: 8.51, label: 'DEPLOY', color: '#ffb264', dy: 7.4 },
      { a: 8.76, b: 9.96, label: 'INSERT', color: '#6adce6', dy: 15.4 },
    ];
    aria = 'Chart of stage travel in millimetres and insertion depth in millimetres versus time; deploy window 8.06 to 8.51 seconds, insertion window 8.76 to 9.96 seconds and release at 10.46 seconds are marked.';
  } else {
    gridMax = 14;
    ticks = [0, 4, 8, 12];
    series = [
      { key: 'offA', color: '#ffb264', values: offA, map: (v) => yOf(v, 0, gridMax), area: true },
      { key: 'tilt', color: '#6adce6', values: tilt, map: (v) => yOf(v, 0, gridMax), area: false },
    ];
    windows = [{ a: 7.91, b: 8.76, label: 'ALIGN', color: '#ffb264' }];
    aria = 'Chart of bore-to-shaft offset offA in millimetres and gear axis tilt in degrees versus time; alignment target bands offA at or below 1.0 millimetre and tilt at or below 12 degrees; alignment window 7.91 to 8.76 seconds is marked.';
  }

  const pathFor = (values, map) => {
    let d = '';
    let started = false;
    for (let i = 0; i < frames.length; i++) {
      const v = values[i];
      if (v === null || v === undefined || !Number.isFinite(v)) {
        started = false;
        continue;
      }
      d += `${started ? 'L' : 'M'}${xOf(frames[i].t).toFixed(2)} ${map(v).toFixed(2)}`;
      started = true;
    }
    return d;
  };
  const areaFor = (values, map) => {
    const d = pathFor(values, map);
    if (!d) return '';
    return `${d}L${xOf(dur).toFixed(2)} ${(T2 + PH2).toFixed(2)}L${xOf(frames[0]?.t || 0).toFixed(2)} ${(T2 + PH2).toFixed(2)}Z`;
  };

  if (variant !== 'insert') {
    const yOff = yOf(1.0, 0, gridMax);
    const yTilt = yOf(12.0, 0, gridMax);
    targetBands = `
      <rect x="${L2}" y="${yOff.toFixed(2)}" width="${PW2}" height="${(yOf(0, 0, gridMax) - yOff).toFixed(2)}" fill="#ffb264" opacity=".07"/>
      <line x1="${L2}" y1="${yOff.toFixed(2)}" x2="${W2 - R2}" y2="${yOff.toFixed(2)}" stroke="#ffb264" stroke-opacity=".42" stroke-width="1" stroke-dasharray="3 3"/>
      <text x="${W2 - R2 - 2}" y="${(yOff - 2.2).toFixed(2)}" text-anchor="end" font-size="5.8" letter-spacing=".03em" font-family="'Cascadia Mono',Consolas,monospace" fill="#ffcf9e" opacity=".9">offA target ≤1.0 mm</text>
      <rect x="${L2}" y="${yTilt.toFixed(2)}" width="${PW2}" height="${(yOf(0, 0, gridMax) - yTilt).toFixed(2)}" fill="#6adce6" opacity=".03"/>
      <line x1="${L2}" y1="${yTilt.toFixed(2)}" x2="${W2 - R2}" y2="${yTilt.toFixed(2)}" stroke="#6adce6" stroke-opacity=".36" stroke-width="1" stroke-dasharray="3 3"/>
      <text x="${W2 - R2 - 2}" y="${(yTilt - 2.2).toFixed(2)}" text-anchor="end" font-size="5.8" letter-spacing=".03em" font-family="'Cascadia Mono',Consolas,monospace" fill="#a8eef3" opacity=".85">tilt target ≤12°</text>`;
  }

  const winHtml = windows
    .map(
      (w) =>
        `<rect x="${xOf(w.a).toFixed(2)}" y="${T2}" width="${Math.max(1, xOf(w.b) - xOf(w.a)).toFixed(2)}" height="${PH2}" fill="${w.color}" opacity=".1"/><line x1="${xOf(w.a).toFixed(2)}" y1="${T2}" x2="${xOf(w.a).toFixed(2)}" y2="${T2 + PH2}" stroke="${w.color}" stroke-opacity=".5" stroke-width="1" stroke-dasharray="2 2"/><line x1="${xOf(w.b).toFixed(2)}" y1="${T2}" x2="${xOf(w.b).toFixed(2)}" y2="${T2 + PH2}" stroke="${w.color}" stroke-opacity=".5" stroke-width="1" stroke-dasharray="2 2"/><text x="${(xOf(w.a) + 2.5).toFixed(2)}" y="${T2 + (w.dy ?? 7.5)}" font-size="5.9" letter-spacing=".04em" font-family="'Cascadia Mono',Consolas,monospace" fill="${w.color}" opacity=".95">${w.label}</text>`,
    )
    .join('');

  const releaseLine =
    variant === 'insert'
      ? `<line x1="${xOf(10.46).toFixed(2)}" y1="${T2}" x2="${xOf(10.46).toFixed(2)}" y2="${T2 + PH2}" stroke="#7fe8cf" stroke-opacity=".8" stroke-width="1" stroke-dasharray="2 2"/><text x="${(xOf(10.46) + 2.4).toFixed(2)}" y="${T2 + 7.5}" font-size="5.9" letter-spacing=".04em" font-family="'Cascadia Mono',Consolas,monospace" fill="#9af3df" opacity=".95">RELEASE 10.46</text>`
      : '';

  const grid = ticks
    .map((v, i) => {
      const y = yOf(v, 0, gridMax);
      const right = `<text x="${W2 - R2 + 4}" y="${(y + 2.2).toFixed(2)}" text-anchor="start" font-size="6.4" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.55)">${esc(fmt(v, 0))}</text>`;
      return `<line x1="${L2}" y1="${y.toFixed(2)}" x2="${W2 - R2}" y2="${y.toFixed(2)}" stroke="rgba(255,255,255,${v === 0 ? 0.15 : 0.07})" stroke-width="1" ${v === 0 ? '' : 'stroke-dasharray="2 3"'}/><text x="${L2 - 5}" y="${(y + 2.4).toFixed(2)}" text-anchor="end" font-size="7" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.6)">${esc(fmt(v, 0))}</text>${right}`;
    })
    .join('');

  const evHtml = (traj.events || [])
    .map((e) => {
      const x = xOf(e.t);
      const col = eventTone(e.type) === 'amber' ? '#ffb264' : '#6adce6';
      return `<path d="M${x.toFixed(2)} ${T2 - 8.2}l2.5 2.5-2.5 2.5-2.5-2.5Z" fill="${col}" opacity=".85"/>`;
    })
    .join('');

  const tickVals = [0, 4, 8, 12, dur];
  const xTicks = tickVals
    .filter((v, i, a) => a.indexOf(v) === i && v <= dur + 0.001)
    .map((tt, i) => `<text x="${xOf(tt).toFixed(2)}" y="${H2 - 3.6}" text-anchor="${i === 0 ? 'start' : tt >= dur - 0.01 ? 'end' : 'middle'}" font-size="7" font-family="'Cascadia Mono',Consolas,monospace" fill="rgba(176,188,204,.5)">${tt.toFixed(0)} s</text>`)
    .join('');

  const livePaths = series
    .map(
      (s) =>
        `<path d="${pathFor(s.values, s.map)}" fill="none" stroke="${s.color}" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>${s.area ? `<path d="${areaFor(s.values, s.map)}" fill="url(#${uid}-area)" opacity=".85"/>` : ''}`,
    )
    .join('');
  const fullPaths = series
    .map((s) => `<path d="${pathFor(s.values, s.map)}" fill="none" stroke="${s.color}" stroke-width="1.05" stroke-opacity=".24" stroke-linejoin="round" stroke-linecap="round"/>`)
    .join('');
  const dots = series
    .map((s, i) => `<circle class="chart-dot" data-i="${i}" r="2.5" cx="${L2}" cy="${T2 + PH2}" fill="${s.color}" stroke="rgba(7,10,15,.95)" stroke-width="1.3" opacity="0"/>`)
    .join('');

  container.innerHTML = `<svg class="chart-svg chart-svg-p2" viewBox="0 0 ${W2} ${H2}" role="img" aria-label="${esc(aria)}" preserveAspectRatio="xMidYMid meet">
    <defs>
      <clipPath id="${uid}-clip"><rect class="chart-clip" x="${L2}" y="0" width="0" height="${H2}"/></clipPath>
      <linearGradient id="${uid}-area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${variant === 'insert' ? '#6adce6' : '#ffb264'}" stop-opacity=".2"/><stop offset="1" stop-color="${variant === 'insert' ? '#6adce6' : '#ffb264'}" stop-opacity="0"/></linearGradient>
    </defs>
    ${targetBands}
    ${winHtml}
    ${releaseLine}
    ${grid}
    ${xTicks}
    <g class="chart-events">${evHtml}</g>
    ${fullPaths}
    <g clip-path="url(#${uid}-clip)">${livePaths}</g>
    <line class="chart-cursor" x1="${L2}" y1="${T2}" x2="${L2}" y2="${T2 + PH2}" stroke="rgba(255,255,255,.42)" stroke-width="1"/>
    ${dots}
  </svg>`;

  const clipRect = container.querySelector('.chart-clip');
  const cursor = container.querySelector('.chart-cursor');
  const dotEls = Array.from(container.querySelectorAll('.chart-dot'));

  function update(sample, t) {
    if (!clipRect) return;
    const cx = xOf(clamp(t, 0, dur));
    clipRect.setAttribute('width', Math.max(0, cx - L2).toFixed(2));
    cursor.setAttribute('x1', cx.toFixed(2));
    cursor.setAttribute('x2', cx.toFixed(2));
    for (let i = 0; i < series.length; i++) {
      const el = dotEls[i];
      if (!el) continue;
      let v;
      if (series[i].key === 'offA') v = sample.offA_mm;
      else if (series[i].key === 'tilt') v = sample.axis_tilt_deg;
      else if (series[i].key === 'stage') v = sample.p2Stage?.qpos_mm;
      else v = p2DepthOf(sample.a ?? sample);
      if (v === null || v === undefined || !Number.isFinite(v)) {
        el.setAttribute('opacity', '0');
      } else {
        el.setAttribute('opacity', '1');
        el.setAttribute('cx', cx.toFixed(2));
        el.setAttribute('cy', series[i].map(v).toFixed(2));
      }
    }
  }

  return { update, W: W2, H: H2 };
}
