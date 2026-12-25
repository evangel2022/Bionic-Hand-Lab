# P3-R4B — In-hand Attitude Reorientation: NOT ACHIEVED / NOT EXECUTABLE

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Status:** No Gate-1 stable grasp exists → no compliant in-hand reorientation could be studied. A preliminary yaw-perturbation test was attempted with the gear still nest-supported and failed even to retain the gear.

## 1. Requirement

After a stable grasp and fixture release, use real differential finger motion to change gear attitude (tilt/yaw) toward the assembly pose, with no object-pose writes and no external fixture support.

## 2. Why no compliant R4-B experiment exists

- R4-A / R1 / R2: no 31T grasp survived pin2 release with a free, flat, hand-only hold. After pin2 retraction, flat grasps tilted 25–90°; the only free lift with tilt≤20° was 50.8 mm from B at 19° and not repeatable.
- Without Gate 1, any reorientation would have to start from a nest-supported gear, which violates “fixture fully released / no external support” for Gate 2.

## 3. Preliminary test (diagnostic only; NOT Gate 2)

`tools/p3r4_yaw_prelim.py` → `reports/p3_r4/experiments/r4b_yaw_prelim.json`.

Setup: layout 2 c0 grip, N2=(48,88), B=(60.1,68.1); pin2 **retracted from start**, no collar/wall (to see if the hand could hold the gear on the open nest while applying a yaw perturbation).

- Settle + open HOME + close to the flat-grasp target (1.0 s + 0.6 s hold):
  gear at **(60.97, 62.96, 32.86) mm**, tilt **90.75°**, hand contacts **0**, nest 0 — the gear was ejected during closing when no pin/collar constrained it.
- No yaw perturbation target could be applied to a held gear; the 24 differential finger targets all started from this failed state, yielding no meaningful yaw change.

This is a direct demonstration that the flat-close grasp requires the pin/guide and does not hold the 31T on its own; consequently there is no starting state for in-hand reorientation.

## 4. What would be required

1. First obtain a free, flat, hand-only 31T grasp (Gate 1) — not achieved in R1/R2/R4-A.
2. Then apply controlled differential finger motions and measure yaw/roll/pitch, slip and contact loss over a continuous trajectory.
3. Verify the target assembly attitude (vertical axis, height and phase) without fixture support, then hand off to transport/insertion.

## 5. Conclusion

**R4-B: NOT ACHIEVED / NOT EXECUTABLE.** No compliant in-hand reorientation data exists. No object-pose writes or forced yaw were used. Gate 2 fails by precondition (Gate 1 not met).
