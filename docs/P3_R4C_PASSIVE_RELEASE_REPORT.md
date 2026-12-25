# P3-R4C — Passive Locating / Release Interface Study

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Status:** R4-C investigated; no passive locating/release interface yields a free, flat hand-only lift. **NOT READY.**

## 1. Candidate interfaces examined

| Interface | Geometry / intent | Result |
|---|---|---|
| **E1 — full pin2 (R1/R2 baseline)** | Ø5.8 mm pin in Ø6.2 bore, 10 mm engagement, 12 mm retract, μ=0.005 | Flat grasps 1.9–4.5° become 30–90° tilt on pin2 retract; gear pushed out or wedged |
| **E2 — shallow pin2** | engagement 2/4/6/8/10 mm, same radius/travel; layout 2 c0 flat grasp | 2 mm: grasp destroyed (gear at (64.48,69.81,32.86) mm, 93.3°); 4 mm: 62.8°/71.7° after close/lift; 6–10 mm: 5.1°/3.1°/1.9° flat grasp but 60.7–60.8° tilt after retract. **No engagement works.** (`pin_engagement_sweep.json`) |
| **E3 — low hub collar (R4-C new idea)** | 32-box collar around r 18.6–20.4 mm, z 42.5–55 mm, 0.54 mm radial clearance, 4 low support tabs; intent: side-only centring, no vertical support, gear lifts out | **Geometrically invalid:** actual 31T collision ring is a solid disc r 3.13–28.5 mm, z ±7 mm. 114 collar contact points across all 32 boxes at rest; gear shifted to y=87.41 mm; all collar contacts persist during close/lift; z unchanged. Abandoned; `r4_collar_invalid.json`, `r4_collar_c0_lift.json` |
| **E4 — 7-post cage** (R2) | 7 posts r 1.5 mm at radius 35.5 mm, z 38.5–60 mm, low radial arms | Gear escapes/rides out: after retract 30.2°, lift 36.6° at (31.11,53.29,61.28) mm, hand force collapses to 0.68 N; 1 guide contact remains |
| **E5 — C-shaped anti-tilt wall** (R2) | 12 tangential boxes at r 35.2 mm, z 38.5–56 mm, arc −80°…+50° | Gear wedges: 5 guide contacts, tilt 37.5°, z stuck at 57.2 mm, hand force ~81 N; fixture supports/blocks the gear |

All tested pins/collars/walls use real collision geoms, real friction and real gravity; no cavity has a hidden weld or fixed constraint.

## 2. Contact sequence analysis

- **Before grasp:** the 31T disc rests on the nest ring (top z=43 mm); pin2 provides lateral location through the bore. The hand can close to a flat contact state (tilt 0.5–4.5° for the best candidates) while the pin is still present.
- **Grasp established:** the hand has 14–20 contact points, but mostly on one side of the rim or 2–3 shallow tooth patches; net lateral force is significant (hand force 30–60 N).
- **Release:** when pin2 is withdrawn, the only lateral constraint is removed. The pads' small, shallow contacts cannot balance the moment; the gear is pushed out or tilts 25–90°. Shallow pins (2–4 mm) weaken initial centring during closing; deeper pins (6–10 mm) do not avoid the moment. A pin cannot both be shallow enough not to bind and deep enough to guide.
- **Post-release:** without a lateral guide the grasp does not stabilise; with a guide (posts/wall/collar) the fixture remains in contact or the gear wedges/supports on it, violating “fixture fully released and not supporting”.

## 3. Geometry root cause (new in R4)

The 31T **collision ring is a solid disc to r=28.5 mm at z ±7 mm**. There is no exposed hub/web surface at which to apply an alternative pinch or low collar. The only side-accessible contact is the 4.5 mm radial tooth band at z 45–55 mm, with 10 mm height. That is why “定位销/夹爪参数” tuning cannot solve the problem: the contact geometry for an anti-tilt moment is not there for this fixed hand/hardware.

## 4. R4-C conclusion

**No passive release interface produced Gate 1.** E3 is invalid by geometry; E2 sweeps fail; E1/E4/E5 already fail. No fixture is allowed to carry the gear and none is frozen for R3/R4-stage assembly. Proceeding to insertion is not justified.
