# Physics & Geometry Authenticity Review — P2

**Author:** Lei Meng · evangel2022@163.com · 2026-12-25  
**Scope:** P2 single-gear insertion; P1.5/P0 preserved. **P3/P4 not reviewed as achieved because they do not exist.**

## 1. What is simulated

- Engine: MuJoCo 3.8.1, gravity 9.81 m/s², implicitfast integrator, Newton solver, 80 iterations, pyramidal friction cone, dt = 1 ms, output 60 Hz.
- Hand: original CRAFT five-finger, 15 position actuators, fixed base, 20 hand qpos. No arm, wrist, second hand, or base motion.
- Handling gear: 17T involute gear, mass 0.0202 kg, free 6-DOF `freejoint`, unchanged collision meshes (96 convex pieces across the gear set). The gear is **not** constrained, welded, attached, or kinematically animated.
- Support: table plane, P1.5 nest ring (16 boxes, top z = 18 mm), real 30 g retractable pin on a Z slide (servo, friction 0.005, priority 1, 12 mm travel).
- **P2 additions:** a fixed stem, and an 80 g stage body on a real X slide (`p2_stage_slide`, 0–30 mm) carrying a real seat cylinder (Ø20 mm, top z = 20 mm), a Ø5.0 mm shaft cylinder (z 20–24 mm), and three stepped spherical lead-in geoms (r 1.4/2.0/2.5 mm, top z = 28.5 mm). A position servo drives the stage; the stage carries no gear and has no gear attachment.
- Gear bore: Ø5.2 mm → radial clearance (5.2 − 5.0)/2 = 0.1 mm at the shaft shank; the tip is narrower for lead-in.

## 2. Non-cheat checks

| Concern | Check / evidence |
|---|---|
| Teleport / pose writes | `simulation/p2.py` never writes gear `qpos`/`qvel` after initialisation. Gear pose comes from `mj_step`. |
| Fixed grasp constraint / weld / attachment | None. Gear is free; hand contact forces are read from `mj_contactForce`; release is followed by hand contact 0 for 100 % of a 1.5 s window. |
| Hidden arm/wrist or second hand | Actuators: 15 hand + `rig_drive_servo` + `rig_load_motor` (idle rig, not driven) + pin + stage. In P2 the rig servos receive 0 and never touch the gear. `hand_actuator_ids` excludes all non-hand actuators. |
| Fixture carries or pushes the gear | Stage is parked at x = 42.1 mm until t = 7.91 s, then deployed while the gear is held 0.4–0.6 mm above it. Measured during deployment: **0 gear-contact frames**, gear displacement 0.22 mm (hand jitter). The hand alone lowers the gear 9 mm to the seat. |
| Fixture lifts the gear | Pin: max upward force 0.0507 N = 25.6 % of weight; gear rise −0.138 mm (drops, does not lift). Stage: no contact. |
| Fake insertion depth | Insertion depth = clamp(shaft top 28.5 mm − measured gear hub bottom, 0, 8.5 mm). It reaches 8.50 mm when the hub bottom ≈ 20.0 mm on the seat. Independent of any command variable. |
| Forced seating | Gear settles under gravity/finger release; final seat support is a real contact (120 seat contacts, P2 force 0.202 N ≈ weight 0.198 N), tilt 0.00°, offA 0.07 mm. No snap. |
| Hidden spring/damping | Gear hinge/free joint has no springs; no external forces except gravity and contacts. Stage slide has damping 0.8 and armature 0.006; pin slide damping 0.15, armature 0.002. Disclosed. |
| Solver stability | 0 bad-qacc/bad-qvel warnings, finite qpos/qvel, 1 ms step. |

## 3. Geometry consistency

- `P2_SHAFT_XY = (0.0121, 0.0681)` m; `P2_STAGE_PARK_X = 0.0421`; travel 0.030 → deployed shaft x = 0.0121 (asserted in tests).
- Seat bottom z = 19.0 mm, 1 mm above nest ring top 18.0 mm; stage travels above the ring without contact.
- Parked seat nearest edge x = 32.1 mm vs rest gear tip x = 31.0 mm → 1.1 mm clearance; parked stem is 31.7 mm from nest centre, outside the gear and ring.
- `hand` vs `stage` min clearances (mj_geomDistance): 5.6 mm at target, 5.1 mm deployed, 1.8 mm at insertion, 11.6 mm released — all positive; no hand–fixture contact.
- P1.5 nest ring remains 16/16 boxes in P2; P1.5 model (`assembly=None`) is untouched by P2 constants (no stage/shaft bodies generated).
- Gear mass/inertia and collision meshes are unchanged from P0/P1.

## 4. Model limitations / assumptions (honest reserves)

- The stage is an **active fixture** (small X-slide), not a purely passive block. It is disclosed in the P2 report; its function is limited to positioning the shaft/seat while the gear is held clear. A stricter “fixed shaft at all times” reading would require a different fixture and is a valid reservation.
- The flat P2 grasp differs from P1.5's tilted carry; both are contact grasps on the 17T gear, but “same grasp” is not claimed.
- μ = 0.005 on the pin, μ = 0.25 on shaft/tip, μ = 0.8 on seat and hand pads are simulation parameters; no hardware identification.
- Standard compliant-contact penetration (~0.1 mm at the seat; hub bottom 19.90 vs seat top 20.00 mm) is accepted, not a rigid stop.
- No P3/P4 physics: no 31T free body, no second shaft/nest/pin, no phase/lock, no hand-driven mesh.
- The P3 reach probe is kinematic sampling only (coarse, 6000 configurations, pad centres), not a dynamics proof.

## 5. Verdict

P2 is a **real contact-driven insertion and release** within the stated fixture rules, with no object-state cheats. It is **not** full V1.1; P3/P4 authenticity cannot be claimed because they were not built.
