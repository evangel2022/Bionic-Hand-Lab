# P3 Failure Analysis — 31T Grasp / Fixture / Transport Boundary

**Author:** Lei Meng · evangel2022@163.com · 2026-12-25

This is a diagnostic analysis of R1/R2 failures. It is **not** a P3 formal fault study (R3 was not executed; no 5/5 P3 formal fault claim).

## 1. Primary failure: pin2 retract destabilises the 31T grasp

- A flat 31T grasp is achievable geometrically: e.g. layout 2 c0 (N2=(48,88), B=(60.1,68.1)) closes at tilt 1.9°, 19 hand contacts, and is stable while the pin2 is still in the bore.
- When pin2 retracts 12 mm, the gear is squeezed off the nest: without a guide it ends at (62.61,79.11,53.68) mm, tilt **60.69°**, hand17/nest5; with the original C2 grip (earlier N2=(36,90)) a "good" and a "bad" outcome basin were observed across processes (lift tilt 11.8° vs 25–31°).
- Cause: the fingers close on the Ø66 mm rim at a few points, producing a net lateral force/moment on a 45.6 g gear; the pin/bore constraint is the only lateral guide before lift. Once pin2 is removed, the grip does not provide enough opposing contact (often 3 pads, coverage 0.35–0.58) to hold the gear flat. The 31T is at the edge of the fixed hand's reachable workspace; pads contact the rim with poor opposition and limited joint margin.
- Fixes tried and failed: pin2 radius 2.7/2.8/2.9 mm (0.5/0.3/0.2 mm radial clearance), engagement 4 vs 10 mm, partial close 45–100 % before retract, closing directly from an open `HOME` vs PRE/UNDER, B angle 20°→3° (same grip diverged), head-on multi-layout screening.

## 2. Secondary failure: free lift carries the gear away from B

- In 13 layouts × 71 dynamic candidates, 12 produced a lift with nest=0 and hand≥3, but only **one** had lift tilt ≤20° (19.04°) — at (22.58,53.86,70.29) mm, ≈50.8 mm from its B (51.42,95.63). Most free lifts tilted 40–100°.
- With the gear carried that far from B at 19° tilt, there is no validated path to transport to B, align 48 mm mesh phase, lower onto shaft B, seat and release. The hand's reachable transport region and the two-shaft 48 mm layout conflict for the Ø66 mm gear.

## 3. Fixture failures (R2)

- **Post cage:** 7 posts (r 1.5 mm, radius 35.5 mm, z 38.5–60 mm) plus low spider arms. With arms at z=43 mm the posts/arms contacted/supported the gear (guide contacts still present at lift; no clean vertical exit). Lowered arms fixed the rest contact but the gear rode out of the open gaps and ended at 30.2° (retract) / 36.6° (lift), hand force collapsing to 0.68 N; 1 guide contact remained. It is not a free, flat hold.
- **C-wall:** C-shaped wall (−80°…+50°, z 38.5–56 mm) blocked escape and kept the gear near N2, but the gear wedged against the wall: 5 guide contacts, tilt 37.5°, z 57.2 mm, hand forces ~80 N; lift targets could not move it. A fixture that supports/wedges the gear violates the requirement that it fully releases after grasp and never supports free lift/carry.
- Underlying conflict: a rigid passive guide can stop lateral slip/tilt only by remaining in contact; it cannot both provide that support and be fully released while the gear is still at N2. A passive guide that must release before free lift therefore has to leave a stable unaided grasp — which R1 did not find. An actively retractable guide would be an extra actuator and beyond the tested passive scope.

## 4. Prior-round sensitivity findings (archived)

- Same restored constants/C2 grip: grasp tilt 13.3° → after-retract 9.41° → lift 11.76° in one process; a fresh process gave 7.98° → 30.68° → 25.11°. Two outcome basins for identical model/targets.
- Changing only B angle 20°→3° changed the lift from (53.66,70.29,60.26) mm / 11.76° to (20.85,75.19,60.82) mm / 25.45°.
- Conclusion: 31T grasp is chaotic/sensitive; a single nominal success is not a repeatable grasp and cannot support P3 20/20.

## 5. What is not yet ruled out

- A fundamentally different 31T grasp feature/trajectory (not rim pads or hub pinch), a slotted sleeve with dedicated finger channels, or a different N2/B pair beyond the 13 examined layouts.
- Relaxing fixed-hand hardware: larger-aperture hand, wrist/arm, second hand, or a fixture with an actively retractable guide (additional actuator, currently outside the allowed scope).
- Hardware experiments are not available; all conclusions are simulation-based.

**Verdict:** P3 **BLOCKED**; full V1.1 **FAIL**; project **PARTIAL**. No formal P3 fault study was run; the failures above are development diagnostics, not 5/5 acceptance.
