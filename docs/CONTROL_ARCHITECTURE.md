# Control Architecture — Task Planner, Guards and Recovery

> **UPDATE 2026-12-25 20:20:** P2 is implemented in [`simulation/p2.py`](../simulation/p2.py) as an 11-state machine (`INITIALIZE` → … → `P2_SUCCESS`, plus `RECOVERY`/`SAFE_ABORT` on guard failure), with measured guards and 5/5 fault detection. P1.5's 11-state machine is unchanged. P3/P4 and a full V1.1 state machine are **not implemented**. See [P2_REPORT.md](P2_REPORT.md) §5, [FAULT_RECOVERY_REPORT.md](FAULT_RECOVERY_REPORT.md), [V1_1_FINAL_ACCEPTANCE.md](V1_1_FINAL_ACCEPTANCE.md).

**Scope:** this document specifies the deterministic control layer for the V1.1 assembly task and describes what is **executed and verified** versus what remains a contract only. It does not upgrade the acceptance verdict: full V1.1 assembly is **FAIL** ([ACCEPTANCE_REPORT.md](ACCEPTANCE_REPORT.md)).

Source: [`simulation/planner.py`](../simulation/planner.py). Outputs: [`experiments/recovery_study.json`](../experiments/recovery_study.json), [`experiments/free_lift_attempt.json`](../experiments/free_lift_attempt.json), [`experiments/experimental_study.json`](../experiments/experimental_study.json).

---

## 1. Why a planner is needed

The brief requires a deterministic state machine with explicit entry conditions, execution, success, timeout, failure and recovery actions for:

`Approach → Grasp → Lift → Reorient → Align → Insert → Mesh → Lock → Verify → Recover → Complete`.

The delivered demonstrations use scripted joint-space trajectories with **physics-feedback checks** evaluated from recorded MuJoCo state. To move beyond a one-off script, the stage contracts and failure transitions are defined in code (`StageSpec`, `GUARDS`, `TaskPlanner`) and validated by tests without adding unexecuted stages to the run results.

---

## 2. Stage contract

All stages carry: id, index, label, execution intent, success condition, timeout, failure condition, recovery action and recovery target. Guards read measured/derived state; missing keys fail closed, so an unexecuted stage can never pass.

| # | Stage | Success guard (measured) | Timeout | Failure → recovery |
|---:|---|---|---:|---|
| 1 | Approach | `pre_grasp_reached` and no unintended contact | 4.0 s | Open, retreat, re-approach |
| 2 | Grasp | stable contact, hold contact ≥ 95 % | 3.0 s | Open, re-descend, re-close |
| 3 | Lift | hub clears pin by **≥ 2 mm** and still held | 2.0 s | Lower, release, re-grasp |
| 4 | Reorient | `|yaw error| ≤ 2°`, still held | 8.0 s | Secure/lower, retry from grasp |
| 5 | Align | `|XY error| ≤ 0.3 mm`, `|yaw error| ≤ 0.5°`, over shaft | 5.0 s | Safe hover, re-measure, retry align |
| 6 | Insert | on shaft, depth ≥ 8 mm, force ≤ 15 N | 8.0 s | Unload, raise 3 mm, re-align, retry |
| 7 | Mesh | 2nd gear seated, centre distance 48.00 ± 0.05 mm, phase ≤ 1.5°, tooth contact | 20.0 s | Raise/remove 2nd gear, re-align, re-insert |
| 8 | Lock | lock engaged and gear retained | 3.0 s | Re-seat and re-actuate lock |
| 9 | Verify | `|ratio error| ≤ 1 %`, hand clear | 15.0 s | Stop drive, inspect mesh/lock, re-verify |
| 10 | Recover | failure recorded and safe state restored | 10.0 s | Safe hold / human intervention |
| 11 | Complete | assembly complete, lock engaged, ratio OK, hand clear | 2.0 s | Re-enter verify or failed stage |

Recovery is a cross-cutting state: on guard failure or timeout, `TaskPlanner.observe()` records the failure, selects the stage's `recover_to`, enters `recover`, and exposes `begin_recovery(recovered, note)` to continue at the retry target or fall back to a safe hold. Recovery itself is never assumed to succeed; the flag is supplied by the caller based on measured state.

---

## 3. What is actually executed

### 3.1 Fixed-centre gear meshing

The transmission run is driven by a velocity-servo test rig. It is **not** the full assembly planner: the gears are on ideal hinges, and no hand grasp/insertion is involved. Success is checked from recorded angles, contact and solver state (ratio angle-slope within 1 %, negative sign, contact present, no warnings, finite state).

### 3.2 Hand dexterity run through the V1.1 planner

`evaluate_dexterity_run()` feeds the measured dexterity metrics into the full plan:

- **Approach** — passes: first contact at 1.284 s (< 4.0 s).
- **Grasp** — passes: contact fraction 1.00 during the 1.4 s hold, stable contact, finite.
- **Lift** — **fails**: measured hub clearance at peak is **−1.45 mm** (pin top 28.0 mm vs hub bottom 26.55 mm), below the ≥ 2 mm guard and past the 2.0 s attempt window. The planner records `timeout`, enters `recover`, and returns `recover_to = "grasp"`.
- **Reorient, Align, Insert, Mesh, Lock, Verify, Complete** — remain `pending`; no data exists and no claim is made.

This is the intended honest outcome and is asserted in `tests/test_simulation.py::test_dexterity_is_honestly_partial`.

---

## 4. Failure detection and controller recovery study

[`simulation/recovery_study.py`](../simulation/recovery_study.py) injects a **controller fault**: all 15 hand servo gains are detuned to `kp = 0.1 N·m/rad` (nominal 3.0). The handling gear stays a free body; no pose writes.

| Phase | Result |
|---|---|
| Attempt 1 (kp 0.1) | Real lift failure: peak 0.038 mm, hold mean 0.002 mm, hold contact fraction 0.239, pin clearance −9.96 mm |
| Detection | Planner `lift` guard fails → timeout at 2.4 s, enters `recover`, `recover_to = grasp` |
| Recovery action | Restore nominal gains (kp 3.0), re-open, re-approach, re-grasp the same gear |
| Attempt 2 (nominal) | Peak 7.62 mm, hold mean 6.83 mm, hold contact fraction 1.00, final seat offset 0.133 mm |
| Recovery outcome | `recovered` → continue at `grasp`; gear returned to nest |

**Scope limits:** this is recovery of a *controller-gain fault in the dexterity grasp/lift test*. It is **not** full-assembly failure recovery. There is no insertion, second-gear, lock or hand-driven meshing stage to recover, and object drops are not recovered in free space.

---

## 5. Free-lift blocker study

[`simulation/free_lift_study.py`](../simulation/free_lift_study.py) tested **147 lift-target variants** (symmetric and asymmetric finger/thumb combinations) from the same PRE→UNDER state on the production nest.

- **0/147** candidates produce a free lift (≥ 1 hand contact and hub bottom ≥ pin top).
- Best centre z = **34.0 mm** (hub bottom 27.0 mm vs pin top 28.0 mm → clearance **−1.0 mm**), with 3 hand contacts and 0.15 N total force.
- Production run: peak centre z = 32.8 mm (lift 8.55 mm nominal, pin clearance −1.45 mm).

This supports the conclusion that the free-lift blocker is not merely insufficient grip gain: within the explored fixed-hand gait space, the fingertips cannot get under the rim enough to clear the pin while maintaining a secure hold. A different fixture/hand geometry or an added wrist/arm DOF (which the current brief forbids) would be required; this needs a design decision before implementing insertion.

### 5.1 Alternative passive nest geometries (round 3)

Two pin-free fixture ideas were probed in MuJoCo with the same hand sequence (`experiments/nest_variant_attempt.json`):

- **Tapered hub locating lugs** (3 or 4 sloped capsules around the hub, radius 2.2 mm, bottom centre radius 9.9 mm → top 12.5 mm; pin removed): the gear lifts only **3.91–4.41 mm**, jams on the lugs (12–20 nest contacts at the end), and ends with only 1 hand contact. No free lift.
- **Low annular recess wall** around the hub (12 tangent boxes; top at 18+h mm): walls below 2.3 mm let the gear perch/fall off (0 hand-contact frames in hold); walls 2.3–3.0 mm cap the lift at **2.81–2.97 mm**, tilt the gear against the wall top and leave only 1–4 hand contacts at the end. No clean free-lift frame was found.

These probes did not change the production scene, recorded runs or UI. They strengthen the conclusion that the blocker is geometric: with this fixed hand and a passive nest, the gear is either pushed off the nest or remains fixture-supported; it cannot be cleanly lifted free. A fixture/hand redesign (or a wrist DOF, currently forbidden) is required before transport/insertion can be attempted.

---

## 6. Experimental-mode sweeps

[`simulation/experimental_study.py`](../simulation/experimental_study.py) runs perturbation sweeps for the verified experiments only:

- **Mesh load** 10 / 25 / 40 mN·m: all pass; ratio −0.548442 / −0.548393 / −0.548396 (errors 0.0101 / 0.0011 / 0.0016 %); max force 11.7 / 58.7 / 31.9 N.
- **Handling gear mass** 20.2 / 35 / 50 / 80 / 150 g: all still grasp and lift 4.83–8.55 mm; pin never clears (clearance −1.37 to −5.17 mm).
- **Hand friction** 0.3 / 0.6 / 1.3 / 1.7: all lift 7.60–8.63 mm; at 0.3 the contact is partly dominated by the gear's 0.4 friction.
- **Initial handling-gear XY offset** ±1.5 mm: locating pin recentres the part; lift 8.18–8.55 mm.
- **Controller-gain fault** (recovery study above): fails at kp 0.1 and recovers at nominal gains.

All hand cases remain `partial` (arbor-guided); no assembly robustness is claimed. Results: [`experiments/experimental_study.json`](../experiments/experimental_study.json), [`hand_robustness.csv`](../experiments/hand_robustness.csv), [`meshing_load_sweep.csv`](../experiments/meshing_load_sweep.csv).

---

## 7. What is still required for a real assembly state machine

1. Physical motion primitives and perception for free lift, reorient, align, insert, second gear and lock.
2. Closed-loop guards wired to live controller feedback (contact forces, object pose, bore/shaft relative pose), not only offline trajectory metrics.
3. A real recovery implementation: retract/re-grasp/realign inside one continuous run, with bounded retries, object-loss detection and a safe-hold policy.
4. Failure-recovery validation across seeds/perturbations and a full-assembly repeatability study.

---

## 8. P1.5 retractable-pin state machine (added after user authorization)

After the user authorized a fixture change, the free-lift blocker in §5 was resolved by a **physically retracting locating pin** rather than by adding a wrist/arm. The P1.5 controller is a separate, executed state machine in [`simulation/p15.py`](../simulation/p15.py):

`IDLE → APPROACH → GRASP → VERIFY_GRASP → RETRACT_LOCATING_PIN → VERIFY_PIN_RELEASE → LIFT → VERIFY_FREE_CLEARANCE → FREE_TRANSPORT → VERIFY_TRANSPORT → P1.5_SUCCESS`, with `RECOVERY` and `SAFE_ABORT` failure branches.

- The pin (`pin_slide`, 12 mm travel) is commanded to retract **only after VERIFY_GRASP** passes on measured hand contact/force/lift and pin extension (3.85 s; first pin motion 3.92 s).
- Retraction is monitored against an upward-force guard (0.12 N) and a gear-rise guard (0.5 mm); measured max upward pin force 0.0481 N, gear rise 0.00 mm.
- Free lift/free transport/hold guards use hand contacts, hand force, lift, pin clearance, nest/pin/table contact, target distance and gear speed. See [P1_5_REPORT.md](P1_5_REPORT.md) for measurements and limits.

The earlier 11-stage V1.1 assembly contract in this document remains a plan/contract for insertion → mesh → lock → verify → complete; those stages are still **not executed**. P1.5 does not upgrade the full V1.1 verdict.
