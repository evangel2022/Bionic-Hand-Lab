# P4 — Hand-Driven Meshing & Transmission After Assembly: Not-Achieved Report

**Author:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Verdict: NOT EXECUTED / NOT ACHIEVED.** P4 requires two gears assembled on fixed shafts 48 mm apart and then driven by the same fixed-base hand. P3 did not produce the two-gear assembly, so P4 could not be run truthfully.

## 1. Requirement

- After two-gear assembly at a = 48.000 mm, the fixed-base CRAFT hand itself must contact the 17T drive gear / drive input and cause real 17T→31T meshing and transmission.
- The drive must be the hand, not a hidden servo; fixed shafts must remain fixed; no belt, magnet, actuator on the gear, teleport, kinematic animation, fixed constraint or forced motion.
- Measure angular ratio, contact/teeth engagement, torque/force, back-drive/resistance, repeatability and failure handling.

## 2. What exists (and what must not be counted as P4)

| Item | Status | Why it is not P4 |
|---|---|---|
| P0/P1 fixed-centre meshing rig (`mode=meshing`) | PASS, preserved | Driven by a **velocity-servo `rig_drive_servo`** on the hinge; `rig_driven` is a hinge body on the rig. It proves the gear pair/teeth at 48 mm, not hand-driven meshing. |
| P1.5 retractable-pin free lift/transfer | PASS, preserved | No shaft insertion, no meshing. |
| P2 single-gear insertion on shaft A | PASS, preserved | One gear only, no second gear, no meshing drive. |
| P3 two-gear assembly | NOT ACHIEVED | No assembled pair to drive. |
| Hand contacting a gear on a shaft and turning it | NOT EXECUTED | No run exists; not even a single-gear hand-driven spin was validated as a P4 step. |

Using the P0/P1 servo-driven ratio as P4 evidence would be a false claim. No such claim is made.

## 3. What would be required

1. Complete P3 (second gear on shaft B 48 mm from A, phase alignment, stable seating).
2. A hand drive grasp that reaches the 17T rim (or a designated drive feature) while both gears are on fixed shafts; verify no arm/wrist/base motion and no extra actuator.
3. Real tooth contact under hand-applied torque/force; measure 17T and 31T angles from body poses, ratio = Δθ31/Δθ17, sign, torque/force at both meshes, slip, tooth interference, load torque/back-drive.
4. 20/20 repeatability, hand-loss/stall/misalignment fault studies, and a real UI P4 mode + video.

## 4. Verdict

**P4: NOT ACHIEVED (not executed).** It is blocked by P3, and the pre-existing servo-driven rig is explicitly excluded from P4 credit. Full V1.1 therefore cannot pass.
