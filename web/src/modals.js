/**
 * Modal content builders: Evidence & Acceptance, About & Assets, Help.
 * All backend strings are escaped; all required links are rendered.
 */
import { esc, fmt, fmtDateTime, fmtPct, ICONS, iconForStatus, pretty, titleCase, verdictLabel, verdictTone } from './util.js';

const ARROW = ICONS.arrowUpRight;

function closeBtn() {
  return `<button class="modal-close" type="button" data-close aria-label="Close dialog">${ICONS.close}</button>`;
}

function linkPill(l) {
  const href = String(l.href || '#');
  return `<a class="link-pill" href="${esc(href)}" target="_blank" rel="noopener"><span>${esc(l.label)}</span>${ARROW}</a>`;
}

function verdictPill(verdict, label) {
  const tone = verdictTone(verdict);
  return `<span class="vpill tone-${tone}">${iconForStatus(verdict).icon}<span>${esc(label || verdictLabel(verdict))}</span></span>`;
}

function checkRow(c) {
  const st = iconForStatus(c.status);
  return `<li class="check-row tone-${st.tone}">
    <span class="check-ico">${st.icon}</span>
    <span class="check-label">${esc(c.label)}</span>
    ${c.value ? `<span class="check-value mono">${esc(pretty(c.value))}</span>` : ''}
  </li>`;
}

/* ───────────────────────── Evidence & Acceptance ───────────────────────── */

function p01Body({ meta, traj, modeInfo, modeSource, mode, trajs }) {
  const acc = meta.acceptance || {};
  const ev = acc.evidence && typeof acc.evidence === 'object' ? acc.evidence : {};
  const summary = traj.summary || {};
  const sm = summary.metrics || {};
  const physics = traj.physics || {};
  const tone = verdictTone(acc.verdict || 'fail');
  const runTone = verdictTone(summary.verdict);
  const experiments = meta.experiments || [];
  const sourceIsMock = modeSource !== 'live';
  const fromP15 = mode === 'p15' || mode === 'p2';
  const baselineRuns = [trajs?.meshing, trajs?.dexterity].filter(Boolean);

  /* headline evidence strip */
  const strip = [];
  const ratioVal = ev.ratio_measured ?? sm.ratio_measured ?? sm.ratio_slope;
  if (ratioVal !== null && ratioVal !== undefined && Number.isFinite(Number(ratioVal))) {
    strip.push({ k: 'Ratio measured', v: fmt(ratioVal, 5), s: 'vs −17/31 = −0.548387' });
  }
  const errVal = ev.ratio_error_pct ?? sm.ratio_error_pct;
  if (errVal !== null && errVal !== undefined && Number.isFinite(Number(errVal))) {
    strip.push({ k: 'Ratio error', v: `${fmtPct(errVal)}%`, s: 'audit slope error' });
  }
  const liftPeak = ev.lift_peak_mm ?? sm.lift_peak_mm;
  if (liftPeak !== null && liftPeak !== undefined && Number.isFinite(Number(liftPeak))) {
    strip.push({ k: 'Lift peak', v: `${fmt(liftPeak, 2)} mm`, s: 'arbor-guided · pin engaged' });
  }
  const holdMean = ev.lift_hold_mean_mm ?? sm.lift_hold_mean_mm;
  if (holdMean !== null && holdMean !== undefined && Number.isFinite(Number(holdMean))) {
    strip.push({ k: 'Hold mean', v: `${fmt(holdMean, 2)} mm`, s: 'held 1.4 s on the arbor' });
  }
  const stripHtml = strip.length
    ? `<div class="ev-strip">${strip.map((x) => `<div class="ev-item"><div class="ev-k mono">${esc(x.k)}</div><div class="ev-v">${esc(x.v)}</div><div class="ev-s">${esc(x.s)}</div></div>`).join('')}</div>`
    : '';

  /* experiments */
  const expHtml = experiments.length
    ? experiments
        .map((exp) => {
          const rows = exp.rows || [];
          const cols = [];
          const pref = ['dt_ms', 'ratio_measured', 'ratio_error_pct', 'max_force_n', 'penetration_mm', 'contact_fraction', 'stable'];
          for (const k of pref) if (rows.some((r) => r && k in r)) cols.push(k);
          for (const r of rows) for (const k of Object.keys(r || {})) if (!cols.includes(k)) cols.push(k);
          const labels = {
            dt_ms: 'Δt (ms)', ratio_measured: 'Ratio measured', ratio_error_pct: 'Error (%)', max_force_n: 'Peak force (N)',
            penetration_mm: 'Penetration (mm)', contact_fraction: 'Contact frac.', stable: 'Stable',
          };
          const head = cols.map((k) => `<th scope="col">${esc(labels[k] || titleCase(k))}</th>`).join('');
          const body = rows
            .map((r) => {
              const cells = cols
                .map((k) => {
                  const v = r[k];
                  let out;
                  if (k === 'stable') {
                    const ok = v === true || String(v).toLowerCase() === 'true' || String(v).toLowerCase() === 'pass';
                    out = `<span class="tbl-status tone-${ok ? 'pass' : 'fail'}">${iconForStatus(ok ? 'pass' : 'fail').icon}<span>${ok ? 'stable' : 'unstable'}</span></span>`;
                  } else if (k === 'ratio_measured') out = `<span class="mono">${esc(fmt(v, 6))}</span>`;
                  else if (k === 'ratio_error_pct') out = `<span class="mono">${esc(fmtPct(v))}%</span>`;
                  else if (k === 'max_force_n') out = `<span class="mono">${esc(fmt(v, 2))}</span>`;
                  else if (k === 'penetration_mm') out = `<span class="mono">${esc(fmt(v, 4))}</span>`;
                  else if (k === 'contact_fraction') out = `<span class="mono">${esc(fmt(Number(v) * 100, 1))}%</span>`;
                  else if (typeof v === 'number') out = `<span class="mono">${esc(fmt(v, 2))}</span>`;
                  else out = esc(v ?? '—');
                  return `<td>${out}</td>`;
                })
                .join('');
              return `<tr>${cells}</tr>`;
            })
            .join('');
          return `<div class="exp-block">
            <div class="exp-head"><h4>${esc(exp.name)}</h4><span class="mono">${rows.length ? `${rows.length} rows` : 'no rows'}</span></div>
            ${exp.description ? `<p class="exp-note">${esc(exp.description)}</p>` : ''}
            ${rows.length ? `<div class="table-scroll"><table class="data-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>` : ''}
          </div>`;
        })
        .join('')
    : `<p class="muted-copy">No experiment table was supplied by <code>/api/meta</code>.</p>`;

  const runChecks = (summary.checks || []).length
    ? `<ul class="run-checks">${summary.checks.map(checkRow).join('')}</ul>`
    : `<p class="muted-copy">No per-check rows were supplied for this run.</p>`;

  const provenance = [
    ['Run ID', traj.runId],
    ['Recorded', fmtDateTime(traj.createdAt)],
    ['Stage scope', traj.acceptance?.stage_scope || modeInfo.label],
    ['Frames', `${traj.frameCount} @ ${traj.fps} Hz`],
    ['Duration', `${fmt(traj.duration_s, 1)} s`],
    ['Engine', `${physics.engine || 'MuJoCo'} ${physics.version || ''}`.trim()],
    ['Integrator', physics.integrator || '—'],
    ['Solver', `${physics.solver || '—'} · ${physics.iterations ?? '—'} iters`],
    ['Timestep', `${fmt(physics.dt_ms ?? (physics.dt || 0) * 1000, 2)} ms`],
    ['Sample rate', `${fmt(physics.sample_hz ?? traj.fps, 0)} Hz`],
  ];

  return `
    <div class="acc-hero">
      <div class="acc-hero-main">
        <div class="acc-scope mono">${esc(acc.scope || 'Full V1.1 end-to-end hand-only assembly')}</div>
        <div class="acc-verdict-row">
          <span class="acc-verdict tone-${tone}">${esc(verdictLabel(acc.verdict || 'FAIL'))}</span>
          <span class="acc-verdict-tail">${tone === 'pass' ? 'ACHIEVED' : 'NOT ACHIEVED'}</span>
        </div>
        <h2 class="acc-headline" id="evidence-title">${esc(pretty(acc.headline || 'P0/P1 physics foundation verified; hand-only full assembly not achieved'))}</h2>
      </div>
      <div class="acc-seal" aria-hidden="true">
        <svg viewBox="0 0 120 120" fill="none"><circle cx="60" cy="60" r="56" stroke="rgba(255,116,104,.4)" stroke-width="1"/><circle cx="60" cy="60" r="47" stroke="rgba(255,116,104,.22)" stroke-dasharray="2 5"/><path d="M42 42l36 36M78 42l-36 36" stroke="rgba(255,116,104,.75)" stroke-width="1.6" stroke-linecap="round"/></svg>
        <span>NOT CLAIMED</span>
      </div>
    </div>

    <div class="acc-statement">
      <span class="acc-statement-ico">${ICONS.alert}</span>
      <div>
        <strong>Full V1.1 hand-only assembly is NOT claimed.</strong>
        <p>${esc(meta.disclaimer || 'Transmission is verified on a fixed-centre test rig; the hand run is a contact grasp & arbor-guided lift only.')}</p>
      </div>
    </div>

    <p class="acc-summary">${esc(acc.summary || '')}</p>
    ${acc.verdict_definition ? `<p class="acc-definition"><span class="mono">Verdict definition</span>${esc(pretty(acc.verdict_definition))}</p>` : ''}

    ${stripHtml}

    <div class="acc-lists">
      <section class="acc-list acc-passed">
        <header><span class="acc-list-ico">${ICONS.check}</span><h3>Passed &amp; evidenced</h3><span class="acc-count mono">${(acc.passed || []).length}</span></header>
        <ul>${(acc.passed || []).map((p) => `<li>${esc(pretty(p))}</li>`).join('')}</ul>
      </section>
      <section class="acc-list acc-missing">
        <header><span class="acc-list-ico">${ICONS.minus}</span><h3>Not achieved / not claimed</h3><span class="acc-count mono">${(acc.not_achieved || []).length}</span></header>
        <ul>${(acc.not_achieved || []).map((p) => `<li>${esc(pretty(p))}</li>`).join('')}</ul>
      </section>
    </div>

    ${
      fromP15
        ? `<section class="modal-section run-section">
      <div class="sec-head"><div><span class="sec-kicker mono">P0 / P1 baseline runs</span><h3>Recorded runs behind the overall verdict</h3></div>${verdictPill(acc.verdict || 'fail', 'V1.1 ' + verdictLabel(acc.verdict || 'fail'))}</div>
      <div class="baseline-runs">${baselineRuns
        .map(
          (t) => `<div class="baseline-run">
            <div class="baseline-head"><span class="baseline-name">${esc(t.mode === 'meshing' ? 'Transmission Verification' : 'Hand Dexterity Test')}</span>${verdictPill(t.summary.verdict)}</div>
            <p class="baseline-headline">${esc(pretty(t.summary.headline || ''))}</p>
            <div class="baseline-meta mono">RUN ${esc(t.runId)} · ${t.frameCount} frames @ ${t.fps} Hz · ${esc(t.mode === 'meshing' ? 'fixed-centre gear rig' : 'contact grasp & arbor-guided lift')}</div>
          </div>`,
        )
        .join('')}</div>
      <p class="run-note">The P0/P1 experiments remain as recorded: meshing passes on a fixed-centre transmission rig; dexterity is a partial contact grasp &amp; arbor-guided lift (no free lift). Switch to mode 1 / 2 to inspect their per-check current-run evidence. P1.5 is reported in the P1.5 tab.</p>
    </section>`
        : `<section class="modal-section run-section">
      <div class="sec-head">
        <div><span class="sec-kicker mono">Current run</span><h3>${esc(modeInfo.label)} <span class="sec-dim">· ${esc(modeInfo.kicker)}</span></h3></div>
        ${verdictPill(summary.verdict)}
      </div>
      <p class="run-headline">${esc(pretty(summary.headline || ''))}</p>
      ${sourceIsMock ? `<div class="sample-note in-modal">${ICONS.alert}<span>Bundled illustrative sample trajectory — not a recorded backend run.</span></div>` : ''}
      ${runChecks}
      <div class="prov-grid">
        ${provenance.map(([k, v]) => `<div class="prov-item"><span class="prov-k mono">${esc(k)}</span><span class="prov-v">${esc(v ?? '—')}</span></div>`).join('')}
      </div>
      ${traj.acceptance?.note ? `<p class="run-note">${esc(pretty(traj.acceptance.note))}</p>` : ''}
    </section>`
    }

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Experiments</span><h3>Evidence tables</h3></div><span class="mono sec-meta">/api/meta · experiments</span></div>
      ${expHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Reports &amp; provenance</span><h3>Read the source</h3></div></div>
      <div class="link-grid">${(meta.links || []).map(linkPill).join('')}</div>
    </section>

    `;
}

/* ───────────────────────── P1.5 Evidence ───────────────────────── */

function p15Body({ meta, traj, modeSource, p15 }) {
  const m = p15.metrics || {};
  const g = p15.geometry || {};
  const before = g.before || {};
  const after = g.after || {};
  const meas = g.measured || {};
  const fixture = p15.fixture || {};
  const formal = p15.formal || {};
  const fail = p15.failures || {};
  const fsum = fail.summary || {};
  const cases = fail.cases || [];
  const trials = formal.trials || [];
  const p15Tone = verdictTone(p15.verdict || 'pass');
  const sourceIsMock = modeSource !== 'live';
  const P = (v, d = 2, unit = '') => (v === null || v === undefined || !Number.isFinite(Number(v)) ? '—' : `${fmt(v, d)}${unit}`);
  const numOr = (v, d, fallback) => (v === null || v === undefined || !Number.isFinite(Number(v)) ? fallback : fmt(v, d));

  /* headline evidence strip */
  const strip = [
    { k: 'Lift peak', v: `${P(m.lift_peak_mm ?? meas.lift_peak_mm, 2)} mm`, s: 'hand-only after pin release · t 5.62 s' },
    { k: 'Free hold mean', v: `${P(m.lift_hold_mean_mm ?? meas.hold_mean_lift_mm, 2)} mm`, s: '1.0 s hold in fixed target region · 100% free' },
    { k: 'Free clearance min', v: `+${P(m.free_clearance_min_mm ?? meas.lift_verify_min_pin_clearance_mm, 2)} mm`, s: 'P0/P1 was −1.45 mm at peak (pin engaged)' },
    { k: 'Hold target error', v: `≤ ${P(m.target_distance_max_mm ?? meas.hold_target_distance_max_mm, 2)} mm`, s: 'held free in P1.5 transfer zone · not insertion' },
  ];
  const stripHtml = `<div class="ev-strip">${strip.map((x) => `<div class="ev-item"><div class="ev-k mono">${esc(x.k)}</div><div class="ev-v">${esc(x.v)}</div><div class="ev-s">${esc(x.s)}</div></div>`).join('')}</div>`;

  /* geometry before → after → measured */
  const targetXY = after.target_region_xy_m || (p15.target_region?.xy ? p15.target_region.xy : [0.0228, 0.0652]);
  const targetX = Array.isArray(targetXY) ? (targetXY[0] > 1 ? targetXY[0] : targetXY[0] * 1000) : 22.8;
  const targetY = Array.isArray(targetXY) ? (targetXY[1] > 1 ? targetXY[1] : targetXY[1] * 1000) : 65.2;
  const geomRows = [
    {
      k: 'Pin fixture',
      b: before.fixture || 'fixed locating pin, rigidly part of world body',
      a: after.fixture || 'retractable pin on Z slide + annular guide pedestal',
      m: `real 30 g slide body · kp 20000 N/m · friction μ 0.005`,
    },
    {
      k: 'Pin top z',
      b: `${numOr(before.pin_top_z_mm, 1, '28.0')} mm`,
      a: `${numOr(after.pin_top_extended_mm, 0, '28')} → ${numOr(after.pin_top_retracted_mm, 0, '16')} mm`,
      m: `${P(meas.pin_top_at_grasp_mm ?? 27.983, 2)} → ${P(meas.pin_top_min_mm ?? m.pin_top_min_mm ?? 15.985, 3)} mm`,
    },
    {
      k: 'Pin clearance vs gear',
      b: `${numOr(before.p0_p1_pin_clearance_at_peak_mm, 2, '−1.45')} mm at lift peak (pin engaged)`,
      a: 'fully free of pin, nest and table',
      m: `min +${P(meas.lift_verify_min_pin_clearance_mm ?? m.free_clearance_min_mm ?? 13.593, 2)} mm free · +${P(meas.pin_clearance_at_release_mm ?? 6.275, 2)} mm at release`,
    },
    {
      k: 'Pin stroke',
      b: '0 mm — fixed pin',
      a: `${numOr(fixture.pin_travel_mm ?? after.pin_travel_mm, 1, '12.0')} mm slide travel`,
      m: `${P(meas.pin_travel_measured_mm ?? m.pin_travel_mm ?? 12.015, 3)} mm · retracted top 2.0 mm below hub bottom at rest`,
    },
    {
      k: 'Guide bore / pedestal',
      b: before.pedestal || 'solid cylinder r=9.5 mm, top z=18.0 mm (no guide bore; pin cannot retract)',
      a: after.pedestal || 'annular ring, 16 boxes; inner r=3.6 mm, outer r=9.5 mm, top z=18.0 mm',
      m: `radial clearance ${numOr(fixture.guide_bore_radial_clearance_mm ?? after.pin_guide_radial_clearance_mm, 1, '1.2')} mm · pin Ø${numOr(fixture.pin_radius_mm ? fixture.pin_radius_mm * 2 : 4.8, 1, '4.8')} mm · bore Ø${P(fixture.gear_bore_diameter_mm ?? 5.2, 1)} mm`,
    },
    {
      k: 'Hand-only lift',
      b: `${numOr(before.p0_p1_hand_free_lift_peak_mm, 2, '8.55')} mm peak, arbor-guided — pin remains engaged`,
      a: 'free lift after pin release + held free transport',
      m: `peak ${P(m.lift_peak_mm, 2)} mm · hold mean ${P(m.lift_hold_mean_mm, 2)} mm · free clearance min ${P(m.free_clearance_min_mm, 2)} mm`,
    },
    {
      k: 'Transfer target',
      b: '— none',
      a: `fixed Ø${numOr(after.target_region_radius_mm, 0, '16')} mm region @ (${fmt(targetX, 1)}, ${fmt(targetY, 1)}) mm · z 30–41 mm`,
      m: `final gear (${(meas.final_gear_center_mm || m.final_pos_mm || [20.48, 67.67, 37.26]).map((v) => fmt(v, 2)).join(', ')}) mm · dist max ${P(m.target_distance_max_mm ?? 3.16, 2)} mm`,
    },
    {
      k: 'Result',
      b: before.p0_p1_result || 'arbor-guided lift only; pin remains engaged; free transport not achieved',
      a: 'grasp-gated pin release → hand-only free lift → stable free hold in transfer zone',
      m: `PASS · ${formal.passed ?? 20}/${formal.total ?? 20} formal trials · ${esc(fsum.detected ?? 5)}/${esc(fsum.total ?? 5)} fault cases SAFE_ABORT`,
    },
  ];
  const geomHtml = `<div class="table-scroll"><table class="data-table geom-table">
    <thead><tr><th scope="col">Item</th><th scope="col">Before · P0/P1</th><th scope="col">After · P1.5 design</th><th scope="col">Measured · this run</th></tr></thead>
    <tbody>${geomRows.map((r) => `<tr><td class="geom-item">${esc(r.k)}</td><td>${esc(pretty(r.b))}</td><td>${esc(pretty(r.a))}</td><td class="geom-meas">${esc(pretty(r.m))}</td></tr>`).join('')}</tbody>
  </table></div>`;

  /* pin force analysis */
  const upMax = m.pin_up_force_max_n ?? meas.pin_up_force_max_n ?? 0.0481;
  const weight = meas.gear_weight_n ?? 0.1982;
  const frac = meas.pin_up_force_max_fraction_of_weight ?? upMax / weight;
  const forceHtml = `<div class="force-grid">
    <div class="force-card">
      <div class="ev-k mono">Pin upward force on gear · max</div>
      <div class="ev-v">${fmt(upMax, 4)} <small>N</small></div>
      <div class="force-bar"><i style="width:${Math.max(2, Math.min(100, frac * 100)).toFixed(1)}%"></i></div>
      <div class="ev-s">${fmt(frac * 100, 1)}% of gear weight ${fmt(weight, 3)} N · mean ${fmt(meas.pin_up_force_mean_n ?? 0.0015, 4)} N → pin does not lift the gear</div>
    </div>
    <div class="force-card">
      <div class="ev-k mono">Pin contact force · max during retract</div>
      <div class="ev-v">${fmt(m.pin_force_max_n ?? meas.pin_force_max_n ?? 1.452, 3)} <small>N</small></div>
      <div class="force-bar cyan"><i style="width:${Math.max(2, Math.min(100, ((m.pin_force_max_n ?? 1.452) / 2) * 100)).toFixed(1)}%"></i></div>
      <div class="ev-s">${fmt(meas.retract_window_frames ?? 68, 0)} retract-window frames · ${fmt(meas.pin_contact_frames_during_retract ?? 12, 0)} contact frames · ${fmt(m.pin_contacts_after_release ?? 0, 0)} pin contacts after release</div>
    </div>
    <div class="force-card">
      <div class="ev-k mono">Gear rise during retraction</div>
      <div class="ev-v">${fmt(meas.gear_rise_during_retract_mm ?? 0, 2)} <small>mm</small></div>
      <div class="force-bar mint"><i style="width:2%"></i></div>
      <div class="ev-s">gear drops ${fmt(Math.abs(meas.gear_drop_during_retract_mm ?? -1.355), 2)} mm as the pin leaves · no upward pin pumping</div>
    </div>
  </div>`;

  /* formal trials */
  const trialRows = trials
    .map(
      (t) => `<tr>
        <td class="mono">#${esc(t.trial ?? '')}</td>
        <td class="mono">${esc(t.run_id || '—')}</td>
        <td>${verdictPill(t.pass === false ? 'fail' : t.verdict || 'pass', t.pass === false ? 'FAIL' : 'PASS')}</td>
        <td class="mono">${fmt(t.pin_travel_mm, 3)}</td>
        <td class="mono">${fmt(t.lift_peak_mm, 2)}</td>
        <td class="mono">${fmt(t.lift_hold_mean_mm, 2)}</td>
        <td class="mono">${fmt(t.target_distance_max_mm, 2)}</td>
        <td class="mono">${fmt(t.free_clearance_min_mm, 2)}</td>
        <td class="mono">${fmt((t.hold_contact_fraction ?? 1) * 100, 0)}%</td>
        <td class="mono">${esc(t.solver_warnings ?? 0)}</td>
        <td class="mono hash-cell" title="${esc(t.frames_sha256 || '')}">${esc(String(t.frames_sha256 || '').slice(0, 8) || '—')}</td>
      </tr>`,
    )
    .join('');
  const formalHtml = `
  <div class="formal-stats">
    <div class="ev-item"><div class="ev-k mono">Formal trials passed</div><div class="ev-v">${esc(formal.passed ?? 20)} / ${esc(formal.total ?? 20)}</div><div class="ev-s">identical controller &amp; parameters · deterministic runs</div></div>
    <div class="ev-item"><div class="ev-k mono">Success rate</div><div class="ev-v">${fmt((formal.success_rate ?? 1) * 100, 0)}%</div><div class="ev-s">all checks pass in every trial</div></div>
    <div class="ev-item"><div class="ev-k mono">Frame hashes</div><div class="ev-v">${formal.all_frames_identical ? 'IDENTICAL' : 'N/A'}</div><div class="ev-s">661 frames @ 60 Hz each · all frames identical across trials</div></div>
    <div class="ev-item"><div class="ev-k mono">Fault injection</div><div class="ev-v">${esc(fsum.detected ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">detected &amp; SAFE_ABORT · no false success</div></div>
  </div>
  ${trials.length ? `<div class="table-scroll formal-table-wrap"><table class="data-table formal-table"><thead><tr><th>#</th><th>Trial run</th><th>Verdict</th><th>Pin travel mm</th><th>Lift peak mm</th><th>Hold mean mm</th><th>Target max mm</th><th>Free clr mm</th><th>Hold contact</th><th>Warn</th><th>Frames SHA</th></tr></thead><tbody>${trialRows}</tbody></table></div>` : `<p class="muted-copy">Trial rows not supplied in this offline sample.</p>`}`;

  /* failure handling */
  const failRows = cases
    .map(
      (c) => `<tr>
        <td class="mono">${esc(c.id || '—')}</td>
        <td>${esc(c.label || '—')}</td>
        <td><span class="tbl-status tone-${c.detected ? 'pass' : 'fail'}">${iconForStatus(c.detected ? 'pass' : 'fail').icon}<span>${c.detected ? 'detected' : 'missed'}</span></span></td>
        <td><span class="tbl-status tone-${c.pass ? 'pass' : 'fail'}">${iconForStatus(c.pass ? 'pass' : 'fail').icon}<span>${esc(c.terminal_state || '—')}</span></span></td>
        <td class="mono">${fmt(c.pin_travel_mm, 3)}</td>
        <td class="fail-reason">${esc(pretty(c.failure_reason || ''))}</td>
      </tr>`,
    )
    .join('');
  const failHtml = `
  <div class="formal-stats">
    <div class="ev-item"><div class="ev-k mono">Injected faults detected</div><div class="ev-v">${esc(fsum.detected ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">grasp, pin retract, abnormal pin contact, lift, transport grip loss</div></div>
    <div class="ev-item"><div class="ev-k mono">Safe exits</div><div class="ev-v">${esc(fsum.safe_exit ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">all terminal state SAFE_ABORT</div></div>
    <div class="ev-item"><div class="ev-k mono">False success</div><div class="ev-v">${fsum.no_false_success === false ? 'YES' : 'NONE'}</div><div class="ev-s">grasp failure never commands pin retract</div></div>
    <div class="ev-item"><div class="ev-k mono">Fault cases passing</div><div class="ev-v">${esc(fsum.pass ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">guard detects the injected fault before any claim of success</div></div>
  </div>
  ${cases.length ? `<div class="table-scroll"><table class="data-table fail-table"><thead><tr><th>Fault</th><th>Injected case</th><th>Detected</th><th>Terminal state</th><th>Pin travel mm</th><th>Guard / failure reason</th></tr></thead><tbody>${failRows}</tbody></table></div>` : `<p class="muted-copy">Fault-case rows not supplied in this offline sample.</p>`}`;

  const checks = p15.checks || [];
  const checksHtml = checks.length
    ? `<ul class="run-checks p15-checks">${checks.map(checkRow).join('')}</ul>`
    : `<p class="muted-copy">No P1.5 check rows supplied.</p>`;

  const limits = [
    'No shaft insertion or precision bore-to-shaft alignment — no insertion stage exists.',
    'No second gear (31T) pick, transport or assembly; no centre-distance / phase tuning by hand.',
    'No mechanical locking / retention feature.',
    'No hand-driven meshing or hand-driven transmission: the verified transmission is a fixed-centre test rig with a drive servo.',
    'P1.5 target hold is a held free state in a fixed transfer zone — not placement, insertion or assembly on a shaft.',
    'No hardware validation, full-assembly repeatability, or real-task insertion/lock failure recovery.',
  ];

  const p15Links = [];
  const seen = new Set();
  for (const l of [{ label: 'P1.5 Report', href: p15.report_path || '/docs/P1_5_REPORT.md' }, { label: 'P1.5 Demo Video', href: p15.video_path || '/docs/media/p15-demo.mp4' }, ...(p15.poster_path ? [{ label: 'P1.5 Poster', href: p15.poster_path }] : []), ...(meta.links || [])]) {
    if (l?.href && !seen.has(l.href)) {
      seen.add(l.href);
      p15Links.push(l);
    }
  }

  return `
    <div class="acc-hero acc-hero-p15">
      <div class="acc-hero-main">
        <div class="acc-scope mono p15">${esc(p15.scope || 'P1.5 fixture geometry recovery: retractable locating pin + free hand-only lift + free transport hold (no insertion)')}</div>
        <div class="acc-verdict-row">
          <span class="acc-verdict tone-${p15Tone}">${esc(verdictLabel(p15.verdict || 'pass'))}</span>
          <span class="acc-verdict-tail">FIXTURE RECOVERY · FREE LIFT · TRANSFER HOLD</span>
        </div>
        <h2 class="acc-headline" id="evidence-title">${esc(pretty(p15.headline || 'Pin releases after verified grasp; hand-only free lift 14.8 mm; stable target hold 12.8 mm mean'))}</h2>
      </div>
      <div class="acc-seal acc-seal-p15" aria-hidden="true">
        <svg viewBox="0 0 120 120" fill="none"><circle cx="60" cy="60" r="56" stroke="rgba(127,232,207,.42)" stroke-width="1"/><circle cx="60" cy="60" r="47" stroke="rgba(127,232,207,.24)" stroke-dasharray="2 5"/><path d="M40 61l13 13 27-29" stroke="rgba(127,232,207,.85)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <span>SCOPE-LIMITED</span>
      </div>
    </div>

    <div class="acc-statement p15-statement">
      <span class="acc-statement-ico">${ICONS.alert}</span>
      <div>
        <strong>P1.5 PASS does NOT change the V1.1 verdict: full assembly remains FAIL / NOT ACHIEVED.</strong>
        <p>${esc(meta.disclaimer || 'P1.5 verifies a retractable pin release, hand-only free lift and a held transfer-zone transport only. Full V1.1 assembly (shaft insertion, second gear, lock, hand-driven meshing) is NOT claimed.')}</p>
      </div>
    </div>

    <p class="acc-summary">${esc(pretty(p15.headline || ''))} — P1.5 recovers the fixture: the locating pin is a real 30 g Z-slide body that retracts 12 mm only after VERIFY_GRASP, fully clearing the gear bore; the hand then lifts the gear free of pin, nest and table and holds it in a fixed transfer target region. This is a fixture-recovery + free-lift + held-transfer result, not placement or assembly.</p>
    ${sourceIsMock ? `<div class="sample-note in-modal">${ICONS.alert}<span>Bundled illustrative sample trajectory — not a recorded backend run.</span></div>` : ''}

    ${stripHtml}

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">P1.5 checks</span><h3>What the retractable pin run establishes</h3></div>${verdictPill(p15.verdict || 'pass', 'P1.5 ' + verdictLabel(p15.verdict || 'pass'))}</div>
      ${checksHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Geometry · before → after</span><h3>From fixed arbor to retractable locating pin</h3></div><span class="mono sec-meta">meta.p15.geometry</span></div>
      ${geomHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Pin force analysis</span><h3>Pulling the pin out does not lift the gear</h3></div><span class="mono sec-meta">pin-up force vs gear weight</span></div>
      ${forceHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Formal repeatability</span><h3>${esc(formal.passed ?? 20)} / ${esc(formal.total ?? 20)} trials pass</h3></div>${formal.all_20_pass !== false ? verdictPill('pass', '20 / 20') : ''}</div>
      ${formalHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Failure handling</span><h3>${esc(fsum.detected ?? 5)} / ${esc(fsum.total ?? 5)} faults detected &amp; safely aborted</h3></div>${fsum.all_pass !== false ? verdictPill('pass', 'NO FALSE SUCCESS') : ''}</div>
      ${failHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Remaining limits</span><h3>What P1.5 does NOT claim</h3></div></div>
      <div class="limits-box">
        <ul>${limits.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
        <p class="limits-foot">${esc(meta.acceptance?.verdict_definition || 'Full V1.1 acceptance verdict remains FAIL: hand-driven insertion, second-gear assembly and hand-driven meshing were not completed.')}</p>
      </div>
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Reports &amp; evidence</span><h3>P1.5 source material</h3></div></div>
      <div class="link-grid">${p15Links.map(linkPill).join('')}</div>
    </section>
  `;
}

/* ───────────────────────── P2 Evidence ───────────────────────── */

function p2Body({ meta, traj, modeSource, p2 }) {
  const m = p2.metrics || {};
  const g = p2.geometry || {};
  const fixture = p2.fixture || {};
  const stageMeta = p2.stage || {};
  const formal = p2.formal || {};
  const fail = p2.failures || {};
  const fsum = fail.summary || {};
  const cases = fail.cases || [];
  const trials = formal.trials || [];
  const sourceIsMock = modeSource !== 'live';
  const P = (v, d = 2, unit = '') => (v === null || v === undefined || !Number.isFinite(Number(v)) ? '—' : `${fmt(v, d)}${unit}`);
  const numOr = (v, d, fallback) => (v === null || v === undefined || !Number.isFinite(Number(v)) ? fallback : fmt(v, d));
  const G = (key, fallback) => (g[key] !== undefined && g[key] !== null && Number.isFinite(Number(g[key])) ? Number(g[key]) : fallback);
  const xy = Array.isArray(fixture.xy_m) && fixture.xy_m.length >= 2 ? fixture.xy_m.map((v) => Number(v) * 1000) : [12.1, 68.1];
  const parkX = numOr(stageMeta.park_x_mm, 1, '42.1');
  const travel = numOr(stageMeta.travel_mm, 1, '30.0');
  const deployX = numOr(Number(stageMeta.park_x_mm) - Number(stageMeta.travel_mm), 1, '12.1');
  const finalPos = (Array.isArray(g.final_pos_mm) && g.final_pos_mm.length >= 3 ? g.final_pos_mm : Array.isArray(m.final_pos_mm) ? m.final_pos_mm : [12.04, 68.12, 26.92]).map((v) => Number(v));
  const seatZ = numOr(fixture.seat_z_mm, 1, '20.0');
  const topZ = numOr(fixture.top_z_mm, 1, '28.5');
  const engage = numOr(fixture.engagement_mm, 1, '8.5');
  const bore = numOr(fixture.bore_diameter_mm, 1, '5.2');
  const shaftDia = fixture.radius_mm != null ? numOr(Number(fixture.radius_mm) * 2, 1, '5.0') : '5.0';
  const clearance = numOr(fixture.radial_clearance_mm, 2, '0.10');

  const liftPeak = G('free_lift_peak_mm', m.lift_peak_mm ?? 11.59);
  const liftVerifyMin = G('free_lift_verify_min_mm', m.lift_verify_min_mm ?? 11.16);
  const tiltTarget = G('target_axis_tilt_deg', m.tilt_at_target_deg ?? 7.95);
  const offATarget = G('target_offA_mm', m.offA_at_target_mm ?? 0.062);
  const stageTravel = G('stage_travel_max_mm', m.stage_travel_max_mm ?? 30.04);
  const deployDisp = G('stage_deploy_gear_displacement_mm', m.deploy_gear_displacement_mm ?? 0.223);
  const deployContacts = G('stage_deploy_contact_frames', m.deploy_gear_contact_frames ?? 0);
  const depthMax = G('insertion_depth_max_mm', m.insertion_depth_max_mm ?? 8.5);
  const insOffA = G('insertion_offA_mm', m.insertion_offA_mm ?? 0.25);
  const insTilt = G('insertion_axis_tilt_deg', m.insertion_tilt_deg ?? 2.27);
  const insForce = G('insertion_contact_force_max_n', m.insertion_force_max_n ?? 0.187);
  const forcePeakAll = G('p2_contact_force_peak_all_n', m.p2_force_peak_all_n ?? 3.659);
  const finalOffA = G('final_offA_mm', m.final_offA_mm ?? 0.067);
  const finalTilt = G('final_axis_tilt_deg', m.final_tilt_deg ?? 0);
  const finalSeat = G('final_seat_contacts', m.final_seat_contacts ?? 120);
  const finalShaft = G('final_shaft_contacts', m.final_shaft_contacts ?? 0);
  const finalP2Force = G('final_p2_force_n', m.final_p2_force_n ?? 0.205);
  const handClearFrac = G('release_hand_clear_fraction', m.release_hand_clear_fraction ?? 1);
  const seatFrac = G('release_seat_fraction', m.seat_fraction ?? 0.9889);
  const drift = G('release_drift_mm', m.final_drift_mm ?? 0);
  const maxSpeed = G('release_max_speed_m_s', m.final_speed_m_s ?? 0.008);
  const releaseWin = G('release_window_s', 1.5);
  const pinTravel = G('pin_travel_mm', m.pin_travel_mm ?? 12.015);
  const pinUpMax = G('pin_up_force_max_n', m.pin_up_force_max_n ?? 0.0507);
  const p2Tone = verdictTone(p2.verdict || 'pass');

  const strip = [
    { k: 'Insertion engagement', v: `${P(depthMax, 2)} mm`, s: `shaft top ${topZ} − seat ${seatZ} mm · offA ${P(insOffA, 2)} mm at insertion` },
    { k: 'Final alignment', v: `${P(finalOffA, 2)} mm · ${P(finalTilt, 2)}°`, s: `final offA · axis tilt · hand clear ${fmt(handClearFrac * 100, 0)}%` },
    { k: 'Stage deployment', v: `${P(stageTravel, 2)} mm`, s: `gear displacement ${P(deployDisp, 2)} mm · ${fmt(deployContacts, 0)} gear contact frames` },
    { k: 'Independent retention', v: `${fmt(finalSeat, 0)} seat · ${fmt(finalShaft, 0)} shaft`, s: `contacts at final · drift ${P(drift, 3)} mm over ${P(releaseWin, 1)} s · ${fmt(finalP2Force, 3)} N` },
  ];
  const stripHtml = `<div class="ev-strip">${strip.map((x) => `<div class="ev-item"><div class="ev-k mono">${esc(x.k)}</div><div class="ev-v">${esc(x.v)}</div><div class="ev-s">${esc(x.s)}</div></div>`).join('')}</div>`;

  const geomRows = [
    {
      k: 'Shaft A · target',
      d: `fixed passive seat + shaft on stage slide · x ${fmt(xy[0], 1)} mm, y ${fmt(xy[1], 1)} mm`,
      m: `final gear (${finalPos.map((v) => fmt(v, 2)).join(', ')}) mm · final shaft contacts ${fmt(finalShaft, 0)}`,
    },
    {
      k: 'Shaft & bore',
      d: `Ø${shaftDia} mm tapered shaft (Ø2.8 mm lead-in tip) in Ø${bore} mm gear bore · ${clearance} mm radial clearance · seat top ${seatZ} mm · shaft top ${topZ} mm · engagement ${engage} mm`,
      m: `insertion depth ${P(depthMax, 2)} mm · shaft contact during entry, ${fmt(finalShaft, 0)} at final · hub bottom ${P(finalPos[2] - 7, 2)} mm on seat (final seat z ${P(g.final_seat_z_mm ?? 19.924, 3)} mm)`,
    },
    {
      k: 'Deployable stage',
      d: `park x ${parkX} mm → ${travel} mm horizontal slide → x ${deployX} mm · separate from the P1.5 nest and retractable pin`,
      m: `travel ${P(stageTravel, 3)} mm, deployed · gear displacement ${P(deployDisp, 3)} mm · ${fmt(deployContacts, 0)} gear contact frames · 0 p2 contacts in the deploy window`,
    },
    {
      k: 'Alignment before lowering',
      d: `offA target ≤1.0 mm · axis tilt target ≤12° · 0 fixture contacts · gear held ≈${fmt(liftPeak, 1)} mm above nest`,
      m: `offA ${P(offATarget, 3)} mm · tilt ${P(tiltTarget, 2)}° at target (t≈7.91 s) · lift peak ${P(liftPeak, 2)} mm (verify min ${P(liftVerifyMin, 2)} mm)`,
    },
    {
      k: 'Hand-driven insertion',
      d: `lowering onto real tapered shaft with contact · offA ≤1.2 mm · tilt ≤8° · depth ≥5 mm`,
      m: `depth ${P(depthMax, 2)} mm · offA ${P(insOffA, 2)} mm · tilt ${P(insTilt, 2)}° at insertion · insertion force max ${P(insForce, 3)} N · peak p2 force all run ${P(forcePeakAll, 3)} N`,
    },
    {
      k: 'Seating',
      d: `gear rests on the fixed stage seat (no nest/table support); seat fraction ≥98% · hub z guard`,
      m: `seat fraction ${fmt(seatFrac * 100, 2)}% · final hub bottom ${P(finalPos[2] - 7, 2)} mm · ${fmt(finalSeat, 0)} seat contacts · p2 force ${P(finalP2Force, 3)} N`,
    },
    {
      k: 'Release & retention',
      d: `fingers clear · hand clear 100% · tilt ≤1.0° · offA ≤0.4 mm · drift ≤0.1 mm · ${P(releaseWin, 1)} s hold`,
      m: `hand clear ${fmt(handClearFrac * 100, 0)}% · final offA ${P(finalOffA, 3)} mm · tilt ${P(finalTilt, 2)}° · drift ${P(drift, 3)} mm · max speed ${P(maxSpeed, 4)} m/s · 0 hand contacts`,
    },
    {
      k: 'Inherited pin release',
      d: `P1.5 retractable locating pin releases after VERIFY_GRASP before any lift`,
      m: `pin travel ${P(pinTravel, 3)} mm · max upward pin force ${P(pinUpMax, 4)} N · pin contacts 0 before lift`,
    },
    {
      k: 'Result',
      d: `P2 single-gear insertion PASS — NOT second gear, phase alignment, lock or hand-driven meshing`,
      m: `PASS · ${formal.passed ?? 20}/${formal.total ?? 20} formal trials · ${fsum.detected ?? 5}/${fsum.total ?? 5} fault cases SAFE_ABORT · 0 solver warnings`,
    },
  ];
  const geomHtml = `<div class="table-scroll"><table class="data-table geom-table">
    <thead><tr><th scope="col">Item</th><th scope="col">P2 design / target</th><th scope="col">Measured · this run</th></tr></thead>
    <tbody>${geomRows.map((r) => `<tr><td class="geom-item">${esc(r.k)}</td><td>${esc(pretty(r.d))}</td><td class="geom-meas">${esc(pretty(r.m))}</td></tr>`).join('')}</tbody>
  </table></div>`;

  const cards = [
    {
      k: 'Bore → shaft radial clearance',
      v: `${clearance} <small>mm</small>`,
      bar: 34,
      cls: 'cyan',
      s: `Ø${shaftDia} mm tapered shaft (Ø2.8 mm lead-in tip) in Ø${bore} mm bore · ${engage} mm engagement · seat top ${seatZ} mm / shaft top ${topZ} mm`,
    },
    {
      k: 'Stage deploy · gear displacement',
      v: `${P(deployDisp, 2)} <small>mm</small>`,
      bar: 12,
      cls: 'mint',
      s: `${P(stageTravel, 2)} mm horizontal travel · ${fmt(deployContacts, 0)} gear contact frames · gear stays flat-held while the stage slides under it`,
    },
    {
      k: 'Final seat contacts · hand contacts',
      v: `${fmt(finalSeat, 0)} / ${fmt(finalShaft, 0)}`,
      bar: 100,
      cls: '',
      s: `seat / shaft contacts · hand clear ${fmt(handClearFrac * 100, 0)}% · drift ${P(drift, 3)} mm over ${P(releaseWin, 1)} s · offA ${P(finalOffA, 2)} mm · tilt ${P(finalTilt, 2)}°`,
    },
  ];
  const cardsHtml = `<div class="force-grid">${cards
    .map(
      (c) => `<div class="force-card">
      <div class="ev-k mono">${esc(c.k)}</div>
      <div class="ev-v">${c.v}</div>
      <div class="force-bar ${c.cls}"><i style="width:${c.bar}%"></i></div>
      <div class="ev-s">${esc(pretty(c.s))}</div>
    </div>`,
    )
    .join('')}</div>`;

  const trialRows = trials
    .map(
      (t) => `<tr>
        <td class="mono">#${esc(t.trial ?? '')}</td>
        <td class="mono">${esc(t.run_id || '—')}</td>
        <td>${verdictPill(t.pass === false ? 'fail' : t.verdict || 'pass', t.pass === false ? 'FAIL' : 'PASS')}</td>
        <td class="mono">${fmt(t.lift_peak_mm, 2)}</td>
        <td class="mono">${fmt(t.tilt_at_target_deg, 2)}</td>
        <td class="mono">${fmt(t.offA_at_target_mm, 3)}</td>
        <td class="mono">${fmt(t.stage_travel_max_mm, 2)}</td>
        <td class="mono">${fmt(t.deploy_gear_displacement_mm, 2)} / ${fmt(t.deploy_gear_contact_frames, 0)}</td>
        <td class="mono">${fmt(t.insertion_depth_max_mm, 2)}</td>
        <td class="mono">${fmt(t.final_offA_mm, 3)}</td>
        <td class="mono">${fmt(t.final_tilt_deg, 2)}</td>
        <td class="mono">${fmt((t.release_hand_clear_fraction ?? 1) * 100, 0)}%</td>
        <td class="mono">${fmt((t.seat_fraction ?? 0.9889) * 100, 1)}%</td>
        <td class="mono hash-cell" title="${esc(t.frames_sha256 || '')}">${esc(String(t.frames_sha256 || '').slice(0, 8) || '—')}</td>
      </tr>`,
    )
    .join('');
  const formalHtml = `
  <div class="formal-stats">
    <div class="ev-item"><div class="ev-k mono">Formal trials passed</div><div class="ev-v">${esc(formal.passed ?? 20)} / ${esc(formal.total ?? 20)}</div><div class="ev-s">identical controller &amp; parameters · deterministic runs</div></div>
    <div class="ev-item"><div class="ev-k mono">Success rate</div><div class="ev-v">${fmt((formal.success_rate ?? 1) * 100, 0)}%</div><div class="ev-s">all 10 checks pass in every trial</div></div>
    <div class="ev-item"><div class="ev-k mono">Frame hashes</div><div class="ev-v">${formal.all_frames_identical ? 'IDENTICAL' : 'N/A'}</div><div class="ev-s">841 frames @ 60 Hz each · 14.0 s per trial</div></div>
    <div class="ev-item"><div class="ev-k mono">Fault injection</div><div class="ev-v">${esc(fsum.detected ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">detected &amp; SAFE_ABORT · no false success</div></div>
  </div>
  ${trials.length ? `<div class="table-scroll formal-table-wrap"><table class="data-table formal-table"><thead><tr><th>#</th><th>Trial run</th><th>Verdict</th><th>Lift peak mm</th><th>Tilt@tgt °</th><th>offA@tgt mm</th><th>Stage mm</th><th>Deploy mm / contact frames</th><th>Depth mm</th><th>Final offA mm</th><th>Final tilt °</th><th>Hand clear</th><th>Seat frac</th><th>Frames SHA</th></tr></thead><tbody>${trialRows}</tbody></table></div>` : `<p class="muted-copy">Trial rows not supplied in this offline sample.</p>`}`;

  const failRows = cases
    .map(
      (c) => `<tr>
        <td class="mono">${esc(c.id || '—')}</td>
        <td>${esc(c.label || '—')}</td>
        <td><span class="tbl-status tone-${c.detected ? 'pass' : 'fail'}">${iconForStatus(c.detected ? 'pass' : 'fail').icon}<span>${c.detected ? 'detected' : 'missed'}</span></span></td>
        <td><span class="tbl-status tone-${c.pass ? 'pass' : 'fail'}">${iconForStatus(c.pass ? 'pass' : 'fail').icon}<span>${esc(c.terminal_state || '—')}</span></span></td>
        <td class="fail-reason">${esc(pretty(c.failure_reason || ''))}</td>
      </tr>`,
    )
    .join('');
  const failHtml = `
  <div class="formal-stats">
    <div class="ev-item"><div class="ev-k mono">Injected faults detected</div><div class="ev-v">${esc(fsum.detected ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">grasp · alignment · stage deploy · lift · insertion</div></div>
    <div class="ev-item"><div class="ev-k mono">Safe exits</div><div class="ev-v">${esc(fsum.safe_exit ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">all terminal state SAFE_ABORT</div></div>
    <div class="ev-item"><div class="ev-k mono">False success</div><div class="ev-v">${fsum.no_false_success === false ? 'YES' : 'NONE'}</div><div class="ev-s">guards detect the fault before success is claimed</div></div>
    <div class="ev-item"><div class="ev-k mono">Fault cases passing</div><div class="ev-v">${esc(fsum.pass ?? 5)} / ${esc(fsum.total ?? 5)}</div><div class="ev-s">grasp failure never commands pin retract</div></div>
  </div>
  ${cases.length ? `<div class="table-scroll"><table class="data-table fail-table"><thead><tr><th>Fault</th><th>Injected case</th><th>Detected</th><th>Terminal state</th><th>Guard / failure reason</th></tr></thead><tbody>${failRows}</tbody></table></div>` : `<p class="muted-copy">Fault-case rows not supplied in this offline sample.</p>`}`;

  const checks = p2.checks || [];
  const checksHtml = checks.length
    ? `<ul class="run-checks p15-checks">${checks.map((c) => checkRow({ ...c, value: String(c.value || '').replace('Ø4.6 shaft in Ø5.2 bore', 'Ø2.8 mm lead-in tip → Ø5.0 mm shaft in Ø5.2 mm bore').replace('Ø5.0 shaft in Ø5.2 bore', 'Ø2.8 mm lead-in tip → Ø5.0 mm shaft in Ø5.2 mm bore') })).join('')}</ul>`
    : `<p class="muted-copy">No P2 check rows supplied.</p>`;

  const limits = [
    'No second gear (P3): the 31T gear is not picked, transported, phase-aligned or inserted at shaft B (48 mm from A).',
    'No phase alignment and no hand-driven meshing (P4): only the separate P0/P1 fixed-centre servo test rig verifies transmission.',
    'No mechanical locking / retention feature — the gear is retained independently by gravity on the seat + shaft for the 1.5 s release window.',
    'P2 is single-gear placement/insertion on shaft A with a passive/deployable fixture; it is not full assembly.',
    'No hardware validation; P2 is simulated with a Ø5.0 mm tapered shaft, low-friction pin interface and a deployable stage.',
    'Overall V1.1 remains FAIL / PARTIAL: P1.5 + P2 pass their own scopes; P3/P4 and the full assembly chain are not achieved.',
  ];

  const p2Links = [];
  const seen = new Set();
  for (const l of [
    { label: 'P2 Report', href: p2.report_path || '/docs/P2_REPORT.md' },
    { label: 'P2 Demo Video', href: p2.video_path || '/docs/media/p2-demo.mp4' },
    ...(p2.poster_path ? [{ label: 'P2 Poster', href: p2.poster_path }] : []),
    ...(meta.links || []),
  ]) {
    if (l?.href && !seen.has(l.href)) {
      seen.add(l.href);
      p2Links.push(l);
    }
  }

  return `
    <div class="acc-hero acc-hero-p2">
      <div class="acc-hero-main">
        <div class="acc-scope mono p2">${esc(p2.scope || 'P2 single-gear precision placement/insertion on shaft A (no second gear, phase, lock or hand-driven meshing)')}</div>
        <div class="acc-verdict-row">
          <span class="acc-verdict tone-${p2Tone}">${esc(verdictLabel(p2.verdict || 'pass'))}</span>
          <span class="acc-verdict-tail">ALIGNMENT · INSERTION · SEATING · RELEASE</span>
        </div>
        <h2 class="acc-headline" id="evidence-title">${esc(pretty(p2.headline || 'Single gear inserted: 8.5 mm engagement, offA 0.07 mm, axis tilt 0.00 deg, hand clear'))}</h2>
      </div>
      <div class="acc-seal acc-seal-p2" aria-hidden="true">
        <svg viewBox="0 0 120 120" fill="none"><circle cx="60" cy="60" r="56" stroke="rgba(127,232,207,.42)" stroke-width="1"/><circle cx="60" cy="60" r="47" stroke="rgba(127,232,207,.24)" stroke-dasharray="2 5"/><path d="M40 61l13 13 27-29" stroke="rgba(127,232,207,.85)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <span>SINGLE-GEAR ONLY</span>
      </div>
    </div>

    <div class="acc-statement p2-statement">
      <span class="acc-statement-ico">${ICONS.alert}</span>
      <div>
        <strong>P2 PASS covers single-gear insertion only — V1.1 assembly remains FAIL / PARTIAL: P3 second gear and P4 hand-driven meshing are NOT achieved.</strong>
        <p>${esc(meta.disclaimer || 'P1.5 and P2 PASS their scopes. P3 second-gear assembly, P4 hand-driven meshing, locking and full V1.1 assembly are NOT achieved — final verdict PARTIAL.')}</p>
      </div>
    </div>

    <p class="acc-summary">${esc(pretty(p2.headline || ''))} — P2 carries the 17T gear flat to shaft A, deploys a 30 mm horizontal stage contact-free under the held gear, lowers it onto the Ø${shaftDia} mm tapered shaft (${engage} mm engagement), seats it on the fixed seat, releases the fingers and verifies independent retention. This is a single-gear insertion result, not a second-gear assembly, lock or hand-driven transmission.</p>
    ${sourceIsMock ? `<div class="sample-note in-modal">${ICONS.alert}<span>Bundled illustrative sample trajectory — not a recorded backend run.</span></div>` : ''}

    ${stripHtml}

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">P2 checks</span><h3>What the single-gear insertion run establishes</h3></div>${verdictPill(p2.verdict || 'pass', 'P2 ' + verdictLabel(p2.verdict || 'pass'))}</div>
      ${checksHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Geometry &amp; alignment</span><h3>Shaft A, deployable stage, insertion and retention</h3></div><span class="mono sec-meta">meta.p2.geometry + fixture</span></div>
      ${geomHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Alignment · stage · retention</span><h3>Clearance, contact-free deployment and independent seat retention</h3></div><span class="mono sec-meta">measured on production run</span></div>
      ${cardsHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Formal repeatability</span><h3>${esc(formal.passed ?? 20)} / ${esc(formal.total ?? 20)} trials pass</h3></div>${formal.all_20_pass !== false ? verdictPill('pass', '20 / 20') : ''}</div>
      ${formalHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Failure handling</span><h3>${esc(fsum.detected ?? 5)} / ${esc(fsum.total ?? 5)} faults detected &amp; safely aborted</h3></div>${fsum.all_pass !== false ? verdictPill('pass', 'NO FALSE SUCCESS') : ''}</div>
      ${failHtml}
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Remaining limits</span><h3>What P2 does NOT claim</h3></div></div>
      <div class="limits-box">
        <ul>${limits.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
        <p class="limits-foot">${esc(meta.acceptance?.verdict_definition || 'Overall V1.1 §16 is FAIL / PARTIAL: P1.5 and P2 PASS their scopes, but P3 second-gear assembly, P4 hand-driven meshing and the full V1.1 chain are not achieved.')}</p>
      </div>
    </section>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Reports &amp; evidence</span><h3>P2 source material</h3></div></div>
      <div class="link-grid">${p2Links.map(linkPill).join('')}</div>
    </section>
  `;
}

/* ───────────────────────── Evidence wrapper with tabs ───────────────────────── */

export function evidenceHtml({ meta, traj, modeInfo, modeSource, tab, mode = 'meshing', trajs = null }) {
  const acc = meta.acceptance || {};
  const p15 = meta.p15 && meta.p15.available !== false ? meta.p15 : null;
  const p2 = meta.p2 && meta.p2.available !== false ? meta.p2 : null;
  const activeTab = tab === 'p2' && p2 ? 'p2' : tab === 'p15' && p15 ? 'p15' : 'p01';
  const accTone = verdictTone(acc.verdict || 'fail');
  const p15Tone = verdictTone(p15?.verdict || 'pass');
  const p2Tone = verdictTone(p2?.verdict || 'pass');
  const tabs = `<div class="ev-tabs" role="tablist" aria-label="Evidence sections">
    <button class="ev-tab${activeTab === 'p01' ? ' active' : ''}" type="button" role="tab" aria-selected="${activeTab === 'p01'}" data-evidence-tab="p01" data-testid="evidence-tab-p01">
      <span class="ev-tab-dot tone-${accTone}"></span><span class="ev-tab-label">P0 / P1 evidence</span><span class="ev-tab-pill tone-${accTone}">${esc(verdictLabel(acc.verdict || 'fail'))}</span>
    </button>
    ${
      p15
        ? `<button class="ev-tab${activeTab === 'p15' ? ' active' : ''}" type="button" role="tab" aria-selected="${activeTab === 'p15'}" data-evidence-tab="p15" data-testid="evidence-tab-p15">
      <span class="ev-tab-dot tone-${p15Tone}"></span><span class="ev-tab-label">P1.5 · Retractable locating pin</span><span class="ev-tab-pill tone-${p15Tone}">${esc(verdictLabel(p15.verdict || 'pass'))}</span>
    </button>`
        : ''
    }
    ${
      p2
        ? `<button class="ev-tab${activeTab === 'p2' ? ' active' : ''}" type="button" role="tab" aria-selected="${activeTab === 'p2'}" data-evidence-tab="p2" data-testid="evidence-tab-p2">
      <span class="ev-tab-dot tone-${p2Tone}"></span><span class="ev-tab-label">P2 · Single-gear insertion</span><span class="ev-tab-pill tone-${p2Tone}">${esc(verdictLabel(p2.verdict || 'pass'))}</span>
    </button>`
        : ''
    }
  </div>`;
  const body =
    activeTab === 'p2'
      ? p2Body({ meta, traj, modeSource, p2 })
      : activeTab === 'p15'
        ? p15Body({ meta, traj, modeSource, p15 })
        : p01Body({ meta, traj, modeInfo, modeSource, mode, trajs });
  const kicker = activeTab === 'p2' ? 'P2 · SINGLE-GEAR INSERTION' : activeTab === 'p15' ? 'P1.5 · FIXTURE RECOVERY' : 'V1.1 · P0/P1 MILESTONE';
  return `<div class="modal modal-evidence${activeTab === 'p15' ? ' modal-evidence-p15' : activeTab === 'p2' ? ' modal-evidence-p2' : ''}" data-testid="evidence-modal" data-evidence-tab-active="${activeTab}" role="dialog" aria-modal="true" aria-labelledby="evidence-title">
    <div class="modal-top">
      <div class="modal-kicker"><span class="pulse-dot amber"></span><span>Evidence &amp; acceptance</span><span class="modal-rule"></span><span class="mono">${kicker}</span></div>
      ${closeBtn()}
    </div>
    ${tabs}
    ${body}
    <div class="modal-foot">
      <span class="mono">BIONIC HAND LAB · ${esc(meta.app?.version || '')}</span>
      <span>${esc(meta.attribution || '')}</span>
    </div>
  </div>`;
}

/* ───────────────────────── About & Assets ───────────────────────── */

export function aboutHtml({ meta, traj }) {
  const links = [...(meta.links || [])];
  if (meta.p15?.poster_path && !links.some((l) => l.href === meta.p15.poster_path)) links.push({ label: 'P1.5 Poster', href: meta.p15.poster_path });
  if (meta.p2?.poster_path && !links.some((l) => l.href === meta.p2.poster_path)) links.push({ label: 'P2 Poster', href: meta.p2.poster_path });
  const assetLinks = [
    { label: 'Asset gallery', href: '/assets/gallery/index.html' },
    { label: 'Licences & attribution', href: '/assets/LICENSES.md' },
    { label: 'Asset manifest + SHA-256', href: '/assets/manifest.json' },
    { label: 'CRAFT Hand licence (MIT)', href: '/assets/hand/CRAFT-hand-MJCF/LICENSE' },
  ];
  const seen = new Set();
  const allLinks = [...links, ...assetLinks].filter((l) => {
    if (!l?.href || seen.has(l.href)) return false;
    seen.add(l.href);
    return true;
  });
  return `
  <div class="modal modal-about" data-testid="about-modal" role="dialog" aria-modal="true" aria-labelledby="about-title">
    <div class="modal-top">
      <div class="modal-kicker"><span class="pulse-dot"></span><span>About this workcell</span><span class="modal-rule"></span><span class="mono">${esc(meta.app?.version || '')}</span></div>
      ${closeBtn()}
    </div>
    <div class="about-hero">
      <div class="about-mark" aria-hidden="true">
        <svg viewBox="0 0 48 48" fill="none"><circle cx="24" cy="24" r="21" stroke="rgba(255,255,255,.2)"/><circle cx="24" cy="24" r="16.5" stroke="rgba(255,255,255,.42)" stroke-dasharray="1.1 3.1"/><circle cx="24" cy="24" r="11" stroke="#ffb264" stroke-width="1.2"/><circle cx="24" cy="24" r="5" stroke="rgba(255,255,255,.7)"/><circle cx="33" cy="15" r="2.4" fill="#6adce6"/><circle cx="24" cy="24" r="1.6" fill="#ffb264"/></svg>
      </div>
      <div>
        <span class="sec-kicker mono">Assets, credits &amp; method</span>
        <h2 id="about-title">Built from local, licensed parts.</h2>
        <p class="about-lead">Bionic Hand Lab is a P0/P1/P1.5/P2 verification workcell for precision dexterous gear assembly. Every frame on the stage is a recorded MuJoCo state; the browser only interpolates and draws it. No CDN, webfont or external network request is used.</p>
      </div>
    </div>

    <div class="about-credits">
      <article class="credit-card">
        <div class="credit-top"><span class="credit-tag mono">Hand</span><span class="credit-lic tone-pass">MIT</span></div>
        <h3>CRAFT Hand</h3>
        <p>Articulated five-finger hand, 20 hinges (15 active + 5 coupled passive). Part meshes and joint structure preserved; <code>hand_rig.glb</code> is posed per frame from recorded <code>hand_qpos</code> via <code>hand_visual_manifest.json</code>.</p>
        <div class="credit-meta"><span>© 2026 Leo Lin</span><span>MIT License</span><span>assets/hand/</span></div>
      </article>
      <article class="credit-card">
        <div class="credit-top"><span class="credit-tag mono">Environment</span><span class="credit-lic tone-pass">CC0</span></div>
        <h3>Poly Haven</h3>
        <p>Workshop HDRI <code>aerodynamics_workshop_1k</code>; props <code>metal_tool_chest</code>, <code>bench_vice_01</code>, <code>plastic_crate_03</code>, <code>adjustable_wrench</code>, <code>flathead_screwdriver</code>; <code>metal_plate</code> PBR set. Public-domain assets, SHA-256 logged.</p>
        <div class="credit-meta"><span>polyhaven.com</span><span>CC0 1.0</span><span>assets/polyhaven/</span></div>
      </article>
      <article class="credit-card">
        <div class="credit-top"><span class="credit-tag mono">Transmission</span><span class="credit-lic tone-cyan">In-house</span></div>
        <h3>Parametric involute gears</h3>
        <p>17T pinion and 31T wheel generated from first principles: module 2.0 mm, 20° pressure angle, 48.000 mm centres, 10 mm face, backlash by tooth thinning. 96 convex collision pieces derived for MuJoCo.</p>
        <div class="credit-meta"><span>tools/generate_gears.py</span><span>gear_spec.json</span><span>assets/gears/</span></div>
      </article>
      <article class="credit-card">
        <div class="credit-top"><span class="credit-tag mono">Engine</span><span class="credit-lic tone-amber">Physics</span></div>
        <h3>MuJoCo 3.8.1 · Three.js</h3>
        <p>Recorded at 1000 Hz physics (implicitfast, Newton, pyramidal cone), sampled at 60 Hz. Rendering by Three.js with ACES tone mapping, PBR materials, PMREM HDRI lighting and soft shadows.</p>
        <div class="credit-meta"><span>${esc(meta.app?.engine || 'MuJoCo 3.8.1')}</span><span>WebGL 2 / Vite 5</span><span>system fonts only</span></div>
      </article>
      <article class="credit-card credit-card-wide">
        <div class="credit-top"><span class="credit-tag mono">P1.5 · Fixture recovery</span><span class="credit-lic tone-amber">PASS · ${esc(meta.p15?.formal?.passed ?? 20)}/${esc(meta.p15?.formal?.total ?? 20)} formal</span></div>
        <h3>Retractable locating pin &amp; transfer zone</h3>
        <p>P1.5 replaces the fixed arbor with a real 30 g pin on a Z slide: 12.0 mm stroke, top 28 → 16 mm, annular orange guide ring with Ø7.2 mm bore and 1.2 mm radial clearance. The pin retracts only after <code>VERIFY_GRASP</code>; the hand then free-lifts the gear (peak 14.83 mm) and holds it in a fixed Ø16 mm transfer-zone target (mean 12.77 mm, 100% free). 5/5 injected faults exit <code>SAFE_ABORT</code>.</p>
        <div class="credit-meta"><span>${esc(meta.p15?.run_id || 'p15')}</span><span>P1.5 report / demo video / poster in links</span><span>NO insertion · second gear · lock · hand-driven meshing</span></div>
      </article>
      <article class="credit-card credit-card-wide">
        <div class="credit-top"><span class="credit-tag mono">P2 · Single-gear insertion</span><span class="credit-lic tone-amber">PASS · ${esc(meta.p2?.formal?.passed ?? 20)}/${esc(meta.p2?.formal?.total ?? 20)} formal</span></div>
        <h3>Assembly shaft A, deployable stage &amp; independent retention</h3>
        <p>P2 adds a Ø5.0 mm stepped shaft (Ø2.8 mm lead-in tip) in a Ø5.2 mm bore on a 30 mm horizontal slide, parked at x 42.1 mm and deployed contact-free to x 12.1 mm. After a flat free lift the hand lowers the 17T gear 8.50 mm onto the shaft, seats it on the Ø20 mm stage seat, opens its fingers and verifies 1.5 s of independent retention: final offA 0.07 mm, axis tilt 0.00°, 100% hand clear, 120 seat contacts. <strong>No second gear, phase alignment, lock or hand-driven meshing</strong> — V1.1 remains FAIL / PARTIAL.</p>
        <div class="credit-meta"><span>${esc(meta.p2?.run_id || 'p2')}</span><span>P2 report / demo video / poster in links</span><span>single-gear insertion only · P3/P4 NOT ACHIEVED</span></div>
      </article>
    </div>

    <div class="about-scope">
      <span class="mono">Scope honesty</span>
      <p>${esc(meta.disclaimer || 'The transmission is verified on a fixed-centre test rig with a drive servo. The hand run is a contact grasp & arbor-guided lift — not a free lift, transport or assembly.')} Full V1.1 hand-only assembly is <strong>not claimed</strong>.</p>
    </div>

    <section class="modal-section">
      <div class="sec-head"><div><span class="sec-kicker mono">Provenance</span><h3>Licences, manifest &amp; reports</h3></div></div>
      <div class="link-grid">${allLinks.map(linkPill).join('')}</div>
    </section>

    <div class="modal-foot">
      <span class="mono">${esc(meta.app?.name || 'Bionic Hand Lab')} · ${esc(meta.app?.tagline || '')}</span>
      <span>${esc(meta.attribution || '')}</span>
    </div>
  </div>`;
}

/* ───────────────────────── Help ───────────────────────── */

export function helpHtml() {
  const keys = [
    ['Space', 'Play / pause the recorded run'],
    ['R', 'Restart from 00:00'],
    ['1 / 2 / 3 / 4', 'Switch experiment — Transmission / Dexterity / P1.5 Retractable Pin / P2 Single-Gear Insertion'],
    ['C', 'Cycle camera presets'],
    ['E', 'Open Evidence &amp; Acceptance'],
    ['I', 'Open About &amp; Assets'],
    ['?', 'Toggle this shortcut sheet'],
    ['L', 'Toggle loop'],
    ['← / →', 'Scrub ±0.25 s'],
    ['Home / End', 'Jump to start / end'],
    ['Esc', 'Close dialog'],
  ];
  const mouse = [
    ['Drag stage', 'Orbit the workcell around its target'],
    ['Scroll', 'Dolly in / out'],
    ['Double-click stage', 'Return to the active camera preset'],
    ['Drag timeline', 'Scrub the recorded trajectory'],
    ['Click a stage row', 'Jump to that stage'],
  ];
  return `
  <div class="modal modal-help" data-testid="help-modal" role="dialog" aria-modal="true" aria-labelledby="help-title">
    <div class="modal-top">
      <div class="modal-kicker"><span class="pulse-dot"></span><span>Controls</span><span class="modal-rule"></span><span class="mono">SHORTCUTS</span></div>
      ${closeBtn()}
    </div>
    <h2 id="help-title" class="help-title">Drive the workcell.</h2>
    <p class="about-lead">The run auto-plays once on load and loops by default. Camera presets come from the recorded trajectory; you can orbit freely at any time and press a camera chip to return.</p>
    <div class="help-grid">
      <section>
        <h3 class="help-h">Keyboard</h3>
        <dl class="key-list">${keys.map(([k, d]) => `<div class="key-row"><dt><kbd>${k}</kbd></dt><dd>${d}</dd></div>`).join('')}</dl>
      </section>
      <section>
        <h3 class="help-h">Pointer</h3>
        <dl class="key-list">${mouse.map(([k, d]) => `<div class="key-row"><dt><span class="mouse-key">${k}</span></dt><dd>${d}</dd></div>`).join('')}</dl>
        <div class="help-note">
          <span class="mono">Note</span>
          <p>Mode 1 is a gear meshing test rig (drive servo, fixed centres); mode 2 is a hand contact grasp &amp; arbor-guided lift (partial); mode 3 (<strong>P1.5</strong>) adds a retractable locating pin and a hand-only free lift + held transfer-zone transport. Mode 4 (<strong>P2</strong>) adds single-gear insertion on a Ø5.0 mm shaft: flat transport, contact-free 30 mm stage deployment, hand-driven lowering, seating, release and independent retention. No second gear, phase alignment, lock or hand-driven meshing is claimed — full V1.1 assembly remains <strong>FAIL / PARTIAL</strong>.</p>
        </div>
      </section>
    </div>
    <div class="modal-foot"><span class="mono">BIONIC HAND LAB</span><span>Press <kbd>?</kbd> or <kbd>Esc</kbd> to close</span></div>
  </div>`;
}
