/** Tiny shared UI helpers: formatting, escaping, inline icons. */

export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

/** Stage accent palette (amber / cyan family, tuned for the graphite stage). */
export const STAGE_COLORS = ['#ffb264', '#6adce6', '#ff9b70', '#7fe3c8', '#ffd08a', '#8db8e0', '#e0a76f', '#76d6cc'];

export const eventTone = (type) => {
  const t = String(type || '').toLowerCase();
  return ['engagement', 'contact', 'lift', 'peak', 'grasp', 'audit', 'pin_released', 'retract', 'success', 'stage_deployed', 'insertion', 'release'].includes(t) ? 'amber' : 'cyan';
};

export const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** Typographic minus for negative numbers in display text. */
export const pretty = (s) => String(s ?? '').replace(/(^|[\s(])-(?=\d)/g, '$1−');

export function fmt(v, d = 2) {
  if (v === null || v === undefined || !Number.isFinite(Number(v))) return '—';
  return pretty(Number(v).toFixed(d));
}

export function fmtPct(v) {
  if (v === null || v === undefined || !Number.isFinite(Number(v))) return '—';
  const n = Number(v);
  const a = Math.abs(n);
  if (a === 0) return '0.000';
  if (a < 0.01) return n.toFixed(4);
  if (a < 0.1) return n.toFixed(3);
  return n.toFixed(2);
}

export function fmtForce(v) {
  if (!Number.isFinite(Number(v))) return '—';
  const n = Number(v);
  return Math.abs(n) >= 10 ? n.toFixed(1) : n.toFixed(2);
}

/** mm:ss.cc */
export function fmtTime(t) {
  const tt = Math.max(0, Number(t) || 0);
  const m = Math.floor(tt / 60);
  const s = tt - m * 60;
  return `${String(m).padStart(2, '0')}:${s.toFixed(2).padStart(5, '0')}`;
}

export function fmtDateTime(iso) {
  if (!iso) return '—';
  const s = String(iso);
  const m = s.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?$/);
  if (!m) return s;
  const tz = m[3] ? ` ${m[3] === 'Z' ? 'UTC' : m[3]}` : '';
  return `${m[1]} ${m[2]}${tz}`;
}

export function titleCase(key) {
  return String(key)
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .replace(/\bMm\b/g, 'mm')
    .replace(/\bMs\b/g, 'ms')
    .replace(/\bHz\b/g, 'Hz')
    .replace(/\bN\b/g, 'N');
}

/* ───────────────────────── icons (inline, 1.2–1.5 stroke) ───────────────────────── */

const svg = (inner, vb = '0 0 16 16') => `<svg viewBox="${vb}" width="14" height="14" fill="none" aria-hidden="true">${inner}</svg>`;

export const ICONS = {
  check: svg('<path d="M3.1 8.5l3.1 3.1 6.7-7" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'),
  x: svg('<path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'),
  minus: svg('<path d="M3.5 8h9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'),
  alert: svg('<path d="M8 2.6l6 10.6H2L8 2.6Z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/><path d="M8 6.5v3.1" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="8" cy="11.5" r=".8" fill="currentColor"/>'),
  arrow: svg('<path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'),
  arrowUpRight: svg('<path d="M4.5 11.5l7-7M6 4.5h5.5V10" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'),
  cam: svg('<circle cx="8" cy="8" r="5.2" stroke="currentColor" stroke-width="1.2"/><circle cx="8" cy="8" r="2" stroke="currentColor" stroke-width="1.2"/><path d="M8 1.2v2M8 12.8v2M1.2 8h2M12.8 8h2" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/>'),
  info: svg('<circle cx="8" cy="8" r="6.2" stroke="currentColor" stroke-width="1.2"/><path d="M8 7.3v3.9M8 5.1v.2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'),
  close: svg('<path d="M3.5 3.5l9 9M12.5 3.5l-9 9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'),
  shield: svg('<path d="M8 1.8l5 1.9v4.1c0 3-2.1 5.2-5 6.4-2.9-1.2-5-3.4-5-6.4V3.7l5-1.9Z" stroke="currentColor" stroke-width="1.25" stroke-linejoin="round"/><path d="M5.7 8l1.6 1.6 3-3.1" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>'),
  spark: svg('<path d="M8 1.6l1.6 4.8 4.8 1.6-4.8 1.6L8 14.4l-1.6-4.8L1.6 8l4.8-1.6L8 1.6Z" stroke="currentColor" stroke-width="1.1" stroke-linejoin="round"/>'),
  target: svg('<circle cx="8" cy="8" r="5.8" stroke="currentColor" stroke-width="1.2"/><circle cx="8" cy="8" r="1.5" fill="currentColor"/><path d="M8 0.8v2.4M8 12.8v2.4M0.8 8h2.4M12.8 8h2.4" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/>'),
  keyboard: svg('<rect x="1.4" y="3.6" width="13.2" height="8.8" rx="1.6" stroke="currentColor" stroke-width="1.2"/><path d="M4 6.4h.1M6.3 6.4h.1M8.6 6.4h.1M10.9 6.4h.1M5 9.4h6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>'),
  external: svg('<path d="M6 3.5H3.6a1 1 0 0 0-1 1v7.9a1 1 0 0 0 1 1h7.9a1 1 0 0 0 1-1V10M9 2.8h4.2V7M12.7 3.3 7.4 8.6" stroke="currentColor" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>'),
};

export function iconForStatus(status) {
  const s = String(status || '').toLowerCase();
  if (s === 'pass' || s === 'passed' || s === 'true' || s === 'ok') return { icon: ICONS.check, tone: 'pass' };
  if (s === 'fail' || s === 'failed' || s === 'false') return { icon: ICONS.x, tone: 'fail' };
  if (s === 'partial' || s === 'reservation' || s === 'reservations') return { icon: ICONS.alert, tone: 'partial' };
  if (s === 'not_achieved' || s === 'not-achieved' || s === 'not achieved' || s === 'missing') return { icon: ICONS.minus, tone: 'not' };
  return { icon: ICONS.alert, tone: 'partial' };
}

export function verdictTone(verdict) {
  const v = String(verdict || '').toLowerCase();
  if (v === 'pass') return 'pass';
  if (v === 'fail') return 'fail';
  return 'partial';
}

export function verdictLabel(verdict) {
  return String(verdict || 'partial').replace(/_/g, ' ').toUpperCase();
}
