# Fault Detection, Recovery & Safe-Exit Report

**Author:** Lei Meng · evangel2022@163.com · 2026-12-25

## 1. P1.5 (preserved)

`experiments/p15_failures.json`: 5/5 injected fault cases detected, all ended in RECOVERY/SAFE_ABORT, no false success; P1.5 formal 20/20. See `P1_5_REPORT.md` and `CONTROL_ARCHITECTURE.md`.

## 2. P2 fault study — 5/5 detected

`simulation/p2_failures.py` → `experiments/p2_failures.json`. Faults only alter controller/model parameters (gain, force limit, omitted transport command); object state is never written. Every faulty run must fail a real guard and end in `SAFE_ABORT`; none counts as formal success.

| ID | Fault | Expected code | Actual result | Terminal | Key measured guard values |
|---|---|---|---|---|---|
| `grasp_failure` | Hand kp = 0.1 | `P2_GRASP_VERIFY_FAILED` | detected | SAFE_ABORT | pin travel 0.00 mm; retract command never sent |
| `alignment_failure` | Transport index extension omitted | `P2_TRANSPORT_ALIGNMENT_FAILED` | detected | SAFE_ABORT | offA 2.94 mm > 1.0 mm; stage 0.25 mm (not deployed); no insertion |
| `stage_deploy_failure` | Stage force limit 3 mN | `P2_STAGE_DEPLOY_FAILED` | detected | SAFE_ABORT | stage travel 2.2 mm (< 29.5 mm); 0 gear contacts; no insertion |
| `lift_failure` | Hand force limit collapses at free lift | `P2_FREE_LIFT_VERIFY_FAILED` | detected | SAFE_ABORT | lift/tilt/free guard fails after pin release |
| `insertion_failure` | Hand force limit collapses at insertion | `P2_INSERTION_VERIFY_FAILED` | detected | SAFE_ABORT | insertion depth/axis/contact guard fails; no release/success |

Summary: **total 5 · detected 5 · SAFE_ABORT 5 · pass 5 · false success 0.**

## 3. Recovery / guard policy

- Verify-before-act: grasp is verified before the pin is commanded; alignment and contact-free stage deployment are verified before lowering; insertion is verified before release; release/retention is verified before P2_SUCCESS.
- On any guard failure: transition to `RECOVERY` (0.45 s hold) → `SAFE_ABORT`; record the reason, measured values, and stop; no success label.
- A fault-injection run cannot reach P2_SUCCESS. The stage-jam case stops before insertion; the alignment case stops before deployment; the insertion-slip case stops after deployment but before release.
- Not implemented: automatic retry/re-grasp after a P2 fault. P1.5 historical gain-fault retry study is preserved, but P2 has no retry policy; this is a stated limitation.
- P3/P4 have no fault studies because no P3/P4 implementation exists.

## 4. Verification

`tests/test_p2.py::test_p2_alignment_fault_is_detected_before_insertion` re-runs the transport-short fault and checks `SAFE_ABORT`, offA > 1 mm, stage not deployed, hand not released. Artifact test checks all 5 failure records. See `ROBUSTNESS_REPORT.md` for formal repeatability.
