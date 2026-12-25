# Experiment Log — 2026-12-25

> **UPDATE 2026-12-25 20:20 (P2–P4):** P2 production run **`p2-20261225-201808`** (`mode=p2`, 14.0 s, 841 frames, 1 ms, pass) is now the latest P2 run; `experiments/p2_geometry.json`, `p2_formal_20.json/.csv` (**20/20**, deterministic), `p2_failures.json` (**5/5**), and `p3_reach_analysis.json` (**analysis only**, NOT ACHIEVED) were added. P3/P4 have no production runs. Historical P0/P1/P1.5 runs below remain unchanged. See [P2_REPORT.md](P2_REPORT.md), [P3_REPORT.md](P3_REPORT.md), [P4_REPORT.md](P4_REPORT.md).

All runs are deterministic for fixed inputs; run IDs embed the local timestamp (Asia/Shanghai, UTC+8). Machine-readable records live under `runs/` and `experiments/`.

## Final recorded runs

| Run ID | Mode | Duration | dt | Frames | Verdict | Headline |
|---|---|---:|---:|---:|---|---|
| `mesh-20261225-132157` | meshing | 11.0 s | 1.0 ms | 661 | pass | Ratio −0.54838874 vs −0.54838710 (0.0003 %) |
| `hand-20261225-132200` | dexterity | 8.0 s | 1.0 ms | 481 | partial | Contact grasp + arbor-guided lift: peak 8.55 mm, hold mean 6.91 mm; free transport not achieved |

Each run directory contains `trajectory.json` (60 Hz frames), `metrics.json` (summary + checks), and `run.log`. The latest copies are `runs/latest_meshing.json` / `runs/latest_dexterity.json`; `runs/index.json` lists them.

## Transmission metrics

| Metric | Value |
|---|---:|
| Theoretical ratio −17/31 | −0.54838710 |
| Measured angle-slope ratio | −0.54838874 |
| Error | 0.0003 % |
| Fit residual RMS | 0.0126° |
| Mean speed, drive / driven (steady) | 0.755 / −0.414 rad/s |
| Contact fraction (60 Hz frames) | 20.27 % |
| On-contact force: median / mean / p90 / p99 / max | 2.01 / 4.12 / 7.54 / 32.13 / 58.74 N |
| Max force time | 3.917 s (impulsive transient) |
| Contact penetration: mean / max (60 Hz) | 0.0002 / 0.0009 mm |
| Solver warnings | 0 |
| Contact-only velocity ratio (diagnostic, not pass metric) | −0.5652 |

## Timestep study (fixed-centre rig, 9 s runs)

| dt | Ratio | Error | Max force | Max penetration | Contact fraction | Warnings |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 ms | −0.54838879 | 0.00031 % | 28.99 N | 0.0013 mm | 22.2 % | 0 |
| 1.0 ms | −0.54839294 | 0.00107 % | 58.74 N | 0.0009 mm | 20.9 % | 0 |
| 2.0 ms | −0.54841053 | 0.00427 % | 29.65 N | 0.0035 mm | 15.7 % | 0 |

Source: `experiments/timestep_study.json`, `.csv`; command `python -m simulation.timestep_study`.

## Hand dexterity metrics

| Metric | Value |
|---|---:|
| First hand–gear contact | 1.284 s |
| Lift > 3 mm | 2.100 s |
| Peak lift | 8.55 mm at 2.367 s |
| Hold window | 2.8–4.2 s |
| Hold mean / min / max lift | 6.91 / 6.39 / 7.80 mm |
| Hold contact fraction | 100 % (84/84 frames) |
| Mean hand contact force during hold | 0.18 N |
| Max hand contact force | 9.90 N |
| Mean hand force while contacting | 3.70 N |
| Incidental yaw excursion | 6.46° max |
| Final seat offset / final lift | 0.141 mm / −0.001 mm |
| Pin clearance at peak lift | −1.45 mm (still engaged) |
| Solver warnings | 0 |

## Commands used

```powershell
.\.venv\Scripts\python.exe -m simulation.runner
.\.venv\Scripts\python.exe -m simulation.timestep_study
.\.venv\Scripts\python.exe -m simulation.free_lift_study
.\.venv\Scripts\python.exe -m simulation.recovery_study
.\.venv\Scripts\python.exe -m simulation.experimental_study
.\.venv\Scripts\python.exe -m simulation.analyze_runs
.\.venv\Scripts\python.exe -m pytest tests -q
```

## Experimental-mode / robustness studies (round 2)

These studies were added after the initial P0/P1 runs. They do **not** change the production runs, the UI media, or the acceptance verdict. All use the same production controller and full MuJoCo contact.

### Free-lift gait search — `experiments/free_lift_attempt.json`

147 lift-target variants from the production PRE→UNDER state (0.9 s ramp + 0.8 s hold each):

- **0/147** free-lift candidates (definition: ≥1 hand pad contact and hub bottom ≥ pin top).
- Best: centre z 34.0 mm, hub bottom 27.0 mm vs pin top 28.0 mm → **−1.0 mm** clearance, 3 hand contacts, 0.15 N.
- Production run: peak centre z 32.8 mm → −1.45 mm clearance.
- Conclusion: within this fixed-hand gait space, free lift is blocked by contact geometry, not just grip gain.

### Controller-fault detection and recovery — `experiments/recovery_study.json`

Fault injected by detuning all hand servo gains to kp = 0.1 N·m/rad (nominal 3.0). Handling gear remains a free body; no pose writes.

| Phase | Lift peak | Hold mean | Hold contact | Detection / action |
|---|---:|---:|---:|---|
| Attempt 1 (kp 0.1) | 0.038 mm | 0.002 mm | 23.9 % | Planner lift guard fails → timeout at 2.4 s → recover → `grasp` |
| Recovery retry (nominal kp 3.0) | 7.62 mm | 6.83 mm | 100 % | Re-open, re-approach, re-grasp same gear |
| End state | — | — | — | Gear returned to nest within 0.133 mm; finite; 0 warnings |

Scope: controller-gain recovery in the dexterity test only. **Not** full-assembly failure recovery.

### Experimental-mode sweeps — `experiments/experimental_study.json`

**Gear-mesh load sweep** (9 s runs, dt 1 ms):

| Load (mN·m) | Ratio | Error | Max force | Verdict |
|---:|---:|---:|---:|---|
| 10 | −0.548442 | 0.0101 % | 11.7 N | pass |
| 25 | −0.548393 | 0.0011 % | 58.7 N | pass |
| 40 | −0.548396 | 0.0016 % | 31.9 N | pass |

**Hand dexterity sweeps** (all remain `partial` — pin never clears):

| Sweep | Cases | Lift peak range | Hold mean range | Pin clearance range |
|---|---|---|---:|---:|
| Handling gear mass | 20.2 / 35 / 50 / 80 / 150 g | 4.83–8.55 mm | 4.56–6.91 mm | −1.45 to −5.17 mm |
| Hand friction | 0.3 / 0.6 / 1.3 / 1.7 | 7.60–8.63 mm | 6.06–6.94 mm | −2.40 to −1.37 mm |
| Initial gear XY offset | ±1.5 mm (4 directions) | 8.18–8.55 mm | 6.73–6.91 mm | −1.82 to −1.45 mm |

At hand friction 0.3 the result is identical to 0.1/0.2 (7.60 mm), consistent with the gear's 0.4 friction dominating the contact pair. Full rows: `experiments/hand_robustness.csv`, `experiments/meshing_load_sweep.csv`.

### Task planner / state machine

The V1.1 11-stage contract (Approach→…→Complete, with enter/execute/success/timeout/failure/recovery fields) is implemented and tested in [`simulation/planner.py`](../simulation/planner.py) and documented in [CONTROL_ARCHITECTURE.md](CONTROL_ARCHITECTURE.md). Fed the measured dexterity run, it passes approach and grasp and stops at **lift** with a timeout; reorient/align/insert/mesh/lock/verify remain pending. A synthetic successful path validates the transition logic only and is not physical evidence.

### Alternative passive nest probes (round 3) — `experiments/nest_variant_attempt.json`

Exploratory pin-free fixture variants with the same hand sequence:

- **Tapered hub lugs** (3–4 sloped capsules, r=2.2 mm): lift only 3.91–4.41 mm; gear jams on lugs (12–20 nest contacts at end), only 1 hand contact. No free lift.
- **Low annular recess wall** (12 tangent boxes): heights 1.8–2.2 mm let the gear perch/fall (0 hand-contact frames in hold); heights 2.3–3.0 mm cap lift at 2.81–2.97 mm with wall contact and 1–4 hand contacts at end. No clean free-lift frames.
- Production scene, runs, UI and media are unchanged. The blocker is geometric: with a fixed hand and passive nest the gear is either pushed off or remains fixture-supported.

## P1.5 — retractable locating pin (user-authorized fixture change)

Commands:

```powershell
.\.venv\Scripts\python.exe -m simulation.p15
.\.venv\Scripts\python.exe -m simulation.p15_geometry
.\.venv\Scripts\python.exe -m simulation.p15_formal
.\.venv\Scripts\python.exe -m simulation.p15_failures
.\.venv\Scripts\python.exe -m pytest tests -q
```

Production run **`p15-20261225-184825`** (661 frames, 11.0 s, 0 warnings): pin travel **12.015 mm** (top 28.0 → 15.985 mm), pin-up force max **0.0481 N** (mean +0.0015 N), gear rise during retract **0.00 mm** vs start (drops 1.36 mm), zero pin contacts after release, free-lift peak **14.83 mm** at 5.62 s, min lift-verify pin clearance **13.59 mm**, 24/24 free verify frames, target hold 1.0 s at 100 % contact / min hand force 12.94 N / max speed 0.0009 m/s / target error ≤3.16 mm, horizontal offset **13.39 mm**.

20 formal trials (`simulation.p15_formal`): **20/20 PASS**, identical parameters/controller, all 661-frame trajectories identical (SHA-256 `d2979c8388…`). Not a robustness claim.

5 fault cases (`simulation.p15_failures`): grasp failure (kp 0.1) → `GRASP_VERIFY_FAILED`, pin never commanded (travel 0.015 mm); pin command lost → `PIN_RELEASE_VERIFY_FAILED` (travel 0.038 mm); pin friction μ 0.25 → `ABNORMAL_PIN_CONTACT` (0.173 N up); lift force collapse → `FREE_LIFT_VERIFY_FAILED`; transport force collapse → `TRANSPORT_GRIP_LOST` at 8.47 s (gear falls to table). All 5 → SAFE_ABORT, no false success.

Geometry (`simulation.p15_geometry`): bore/pin radial clearance 0.2 mm; guide-bore radial clearance 1.2 mm; pin retracted span z 6–16 mm; hub bottom at rest 18 mm → 2 mm axial margin; pin at release clearance +6.27 mm; hand–fixture min distance 6.6–8.2 mm. Full report: [P1_5_REPORT.md](P1_5_REPORT.md).

## Excluded exploratory runs

Early exploratory runs used the rig at x = −0.120 / −0.072 m. At that placement the parked CRAFT thumb contacted the 31T rig gear, contaminating contact-force data. Those runs were removed from the final tree; the rig was moved to x = −0.180 / −0.132 m and `test_rig_is_clear_of_hand_at_park_pose` guards the regression. Ratio results from those runs are superseded by the final run above.

## Reproducibility notes

- Deterministic inputs: fixed initial qpos, no RNG, fixed timestep, no wall-clock dependence in the physics.
- **Repeat check (2026-12-25):** rerunning both experiments with `write=False` reproduced every reported headline metric exactly (0.0 difference): ratio −0.54838874, max force 58.738 N, contact fraction 0.20272, lift peak 8.55 mm, hold mean 6.907 mm, final seat offset 0.141 mm. This is a determinism check on fixed inputs, not a generalisation claim.
- Run IDs and `created_at` timestamps differ between invocations; numeric outputs should match to numerical precision.
- The Three.js UI reads the **latest** run via `/api/trajectory?mode=...`; rerunning `simulation.runner` updates it.
- Offline CSV export: `experiments/timestep_study.csv`; JSON per-run metrics under `runs/<id>/metrics.json`. The trajectory JSON is the full 60 Hz export.
