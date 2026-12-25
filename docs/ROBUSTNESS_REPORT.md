# Robustness, Repeatability & Sensitivity Report (P2)

**Author:** Lei Meng · evangel2022@163.com · 2026-12-25

## 1. Formal 20-trial repeatability — PASS 20/20

`simulation/p2_formal.py` → `experiments/p2_formal_20.json` / `.csv`.

- 20 fresh, independent MuJoCo runs; identical model, parameters, state machine, controller and timing; no tuning, skipping or selection.
- **20/20 PASS**; **all 20 frame sets byte-identical** (1 unique SHA-256).
- Every trial: insertion depth 8.50 mm, final offA 0.07 mm, axis tilt 0.00°, hand clear 100 %, seat 98.9 % of release window, drift 0.000 mm, 0 solver warnings.
- Wall time 90 s; each run 14.0 s simulated, 841 frames at 60 Hz.

## 2. Determinism

- Fixed dt = 1 ms, fixed integration order, no random seeds in the production/formal runner.
- `p2_formal_20.json` records per-trial frame SHA-256; unique hash count 1 confirms deterministic replay.
- P1.5 formal determinism is preserved (separate frozen artifact).

## 3. Guard margins (production run)

| Guard | Threshold | Measured | Margin |
|---|---|---|---|
| Pin travel | ≥ 11.5 mm | 12.015 mm | +0.515 mm |
| Pin up force | ≤ 0.12 N | 0.0507 N | 58 % below limit |
| Pin contacts after release | 0 | 0 | — |
| Free-lift verify min | ≥ 7.5 mm | 11.156 mm | +3.66 mm |
| Free-lift tilt | ≤ 18° | 10.0° max | 8° below limit |
| Transport offA | ≤ 1.0 mm | 0.062 mm | 0.94 mm |
| Transport tilt | ≤ 12° | 7.95° | 4.05° |
| Stage travel | ≥ 29.5 mm | 30.038 mm | +0.538 mm |
| Stage gear contacts | 0 | 0 | — |
| Stage gear displacement | ≤ 0.5 mm | 0.223 mm | 0.28 mm |
| Insertion depth | ≥ 5.0 mm | 8.50 mm | +3.5 mm |
| Insertion offA | ≤ 1.2 mm | 0.25 mm | 0.95 mm |
| Insertion tilt | ≤ 8° | 2.27° | 5.7° |
| Release hand clear | = 100 % | 100 % | — |
| Seat fraction | ≥ 98 % | 98.9 % | +0.9 pp |
| Final tilt | ≤ 1° | 0.00° | 1° |
| Final offA | ≤ 0.4 mm | 0.067 mm | 0.33 mm |
| Final drift | ≤ 0.1 mm | 0.000 mm | 0.1 mm |

## 4. Sensitivity / robustness scope — honest limits

- **Implemented and tested:** 5 fault classes (grasp, transport/alignment, stage deploy, free lift, insertion) → all detected and SAFE_ABORT.
- **Not implemented:** systematic P2 parameter sweeps (e.g., pin friction, shaft clearance, stage speed, gear mass/inertia, initial offset, dt) and P2 automatic retry. The earlier P0/P1 studies (load, mass, hand friction, initial offset, dt contrast) remain historical and must not be read as P2 validation.
- **Not implemented:** P3/P4 repeatability, perturbations or failure studies (no P3/P4 system).
- **Key fragility:** the flat grasp was found by search and is sensitive to exact finger targets; the state machine guards lift/tilt/alignment, but there is no closed-loop grasp-force controller. A real hardware deployment would need force feedback and broader robustness testing.
- P2 fault-injection runs are deterministic and parameter-based; they are not a statistical Monte-Carlo robustness study.

## 5. Verdict

P2 repeatability is **20/20 deterministic**, with structured fault detection **5/5**. Robustness is sufficient for a simulation milestone, not for hardware or full V1.1 assembly.
