# P3-R2 — Grasp + Passive Fixture Joint Optimisation

**Project:** Bionic Hand Lab · P3 continuation  
**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Precondition:** R1 (`P3_R1_GRASP_FEASIBILITY_REPORT.md`) concluded `INFEASIBLE_WITH_CURRENT_HARDWARE` for an unaided 31T grasp at the required 48 mm layout. Per the task book, R2 may still explore passive fixture geometry; this report records that work.  
**R2 conclusion:** **`INFEASIBLE_WITH_CURRENT_HARDWARE` / `NOT_READY`**. No rigid grasp strategy was frozen; **R3 was not entered**.

---

## 1. R2.1 — initial-pose / grasp-pose optimisation

The R1 workspace map was evaluated at z-centre 45 mm and 50 mm, and 13 (N2, B) layouts were constructed with clearances:

- N2 ≥29.5 mm from A (ring outer 10.5 mm clears the seated 17T tip radius 19 mm);
- N2–B ≥20.5 mm (nest ring + stage-B seat radius);
- A–B exactly 48.000 mm, B angle 0–38°;
- 31T hub bottom at z=43 mm (elevated nest) to clear the seated 17T top (~34 mm);
- pin2 Ø5.8 mm in Ø6.2 mm bore, 10 mm engagement, 12 mm travel, μ=0.005; guide bore 1.2+ mm radial clearance.

Across 13 layouts × 71 IK-ranked candidates (R1), no reliable transportable grasp existed. The most instructive flat-grasp candidate was **layout 2 c0** at N2=(48,88) mm, B=(60.10,68.10) mm (A–B 48.000 mm, 0°): joint target

```
[31.96, 0.19, 58.42,  0.0, -9.67, 67.91,  0.0, 5.41, 70.48,  0.0, 3.83, 63.93,  -122.51, 65.41, 66.91]
```

It closes to a flat grasp (tilt 1.9°, 19 hand contacts, pad/ring/pinky/thumb contacts) but on pin2 retraction the gear is squeezed out to (63.9, 79.5, 52.0) mm and tilts 61.5°; the subsequent lift is 70.1° and not hand-only. This candidate was used as the controlled test bed for passive fixture variants.

**Why not simply tune pin2 or close fraction?** Earlier P3.1/P3.2 evidence (preserved in `reports/p3_continuation/experiments/prev_*`):

- pin2 r=2.7 / 2.8 / 2.9 mm and 4 vs 10 mm engagement: no stable flat lift (grasp tilts 8.8–36.7°);
- partial close 45–100 % before pin2 retract: no fraction gave a free flat lift;
- changing only B angle 20°→3° or restarting the process changed the same grip's lift from 11.8° to 25–31° tilt;
- none meets the “repeatable, fixture-free, low-tilt” requirement.

## 2. R2.2 — passive fixture variants tested

All variants are **passive** (no actuator, no capture/weld, no vertical lift surface). They were evaluated in scene `simulation/scene.py` (`assembly="p3"` only; P2/P1.5 models unchanged).

### 2.1 Post cage (first variant)

- 7 vertical steel posts, r=1.5 mm, centre radius 35.5 mm (gear tip 33 mm + post 1.5 mm + 1.0 mm radial gap), height z=38.5–60.0 mm, at angles −30°, 0°, 30°, 90°, 150°, 270°, 300°; radial spider arms from the nest ring to each post at z≈36.5–38.5 mm (below the 31T rim at rest).
- Intent: limit lateral slip/tilt while the hand closes and pin2 retracts; gear should lift vertically out; no vertical support.
- Observed (earlier high-arm build, z 43–60): arms at z=43 touched/supported the gear (guide contacts), so the arms were lowered to z 36.5–38.5. Final controlled run (`r2_fixture_comparison.json`, mode `posts`): grasp 4.25°, **after pin2 retract gear at (34.33, 62.06, 59.99) mm, tilt 30.24°, 1 guide contact**; lift (31.11, 53.29, 61.28) mm, tilt 36.62°, 1 guide contact. The gear rides/escapes the open gaps and ends 30–37° tilted, far from B.

### 2.2 C-shaped anti-tilt wall (second variant)

- Tangential steel wall boxes (12 segments) at mid-radius 35.2 mm, inner edge 34.0 mm (1.0 mm radial gap), thickness 2.4 mm, z=38.5–56.0 mm, covering −80°…+50° around N2; open on the finger approach side. No vertical support (bottom 6.5 mm below the 31T tooth bottom at rest); no actuator.
- Intent: block the eastward escape/tilt seen without a guide while leaving the ring/pinky approach angle open.
- Observed (`r2_fixture_comparison.json`, mode `cwall`): grasp 11.33°; after pin2 retract gear at (48.78, 87.09, 57.18) mm, **tilt 37.51°, 5 guide contacts**; a strong lift target cannot move it (still z=57.18–57.20, 37.5°, 5 guide contacts). The gear wedges against the wall and is supported by the fixture, violating the requirement that the fixture must fully release after grasp and must not support the gear.

### 2.3 Controlled comparison (layout2 c0, N2=(48,88), B=(60.1,68.1), 0°)

Source: `reports/p3_continuation/experiments/r2_fixture_comparison.json`; figure `reports/p3_continuation/figures/fixture_comparison.png`.

| Guide mode | Grasp tilt | After pin2 retract | Lift target (+6° a, +5.5° b, +4° thumb) | Guide contacts | Verdict |
|---|---:|---|---|---:|---|
| none | 1.9° | (62.61,79.11,53.68), **60.69°**, hand17 / nest5 | (63.56,73.50,49.33), 69.62°, hand15 / nest5 | 0 | gear pushed out / tilted; not free |
| posts (7) | 4.25° | (34.33,62.06,59.99), 30.24°, hand12 / nest0 | (31.11,53.29,61.28), 36.62°, hand5, F=0.68 N | 1 at retract/lift | gear rides out/escapes; nearly dropped; far from B |
| C-wall (−80…50°) | 11.33° | (48.78,87.09,57.18), 37.51°, hand33, F=80.3 N / nest6 | (48.79,87.06,57.20), 37.52°, hand33, F=81.4 N / nest6 | 5 at retract/lift | gear wedged; fixture supports/blocks it |

Additional post-cage lift-target search (69 targets, `cage_lift_search.json`): best lift tilt was 30.4° (z 62.18 mm, (32.29,56.84) mm, 1 guide contact); the highest z was 65.75 mm at 41.1° tilt, still with guide contact. C-wall lift search (11 targets, `cwall_lift_search.json`): all stayed wedged at 37.5° / z≈57.2 mm with 5 guide contacts.

## 3. R2.3 — success criteria and outcome

Pre-frozen R2/R1 screening criteria (`r1_thresholds.json`): after pin2 retract hand≥3, nest≤5, tilt≤25°; free lift hand≥3, nest=0, other fixture=0, z≥56 mm, tilt≤20°, **guide contacts=0**; stricter transportability tilt≤15° and within 12 mm of B. No threshold was relaxed.

**No variant achieved a free, flat, hand-only lift**:

- without a guide the flat grasp loses the gear on pin2 retract (60.7° tilt);
- post cage reduces tilt only while the gear remains in contact with the cage/posts; it then escapes at 30–37° and ends far from B;
- C-wall reduces escape but wedges/supports the gear, with 5 guide contacts and no lift;
- “guide contacts = 0 at lift” is never satisfied together with hand-only hold and low tilt.

The compliant passive-fixture route therefore fails the core P3 requirement: **after grasp confirmation the fixture must fully release and must not support the gear during free lift/carry**. A fixture that keeps the gear upright by contact either supports it (not free) or blocks its vertical exit; releasing it returns us to the unstable unaided grasp.

## 4. R2 conclusion

**`INFEASIBLE_WITH_CURRENT_HARDWARE` / `NOT_READY`.** No grasp strategy is frozen for R3; no P3 production run, 20/20, P3 fault study or P3 UI mode is generated. Per the task book, R3 formal assembly is **not entered**.

Residual uncertainty: a different passive geometry (slotted sleeve with dedicated finger channels), a different 31T handling concept (e.g. grasp at a different feature), or relaxed hardware (larger hand aperture, wrist/arm, second hand) was not exhausted. These are future options, not achieved results.

## 5. Files

- `reports/p3_continuation/experiments/r2_fixture_comparison.json`, `cage_lift_search.json`, `cwall_lift_search.json`, `multi_layout_screen.json`
- `reports/p3_continuation/figures/fixture_comparison.png`
- scripts: `tools/p3r2_fixture_compare.py`, `p3_cage_lift_search.py`, `p3_cwall_lift.py`, `p3r1_figures.py`
- current scene: `simulation/scene.py` `assembly="p3"` block: N2=(48,88), B=(60.1,68.1) at 0°, C-wall enabled (`P3_GUIDE_WALL=True`), post cage disabled (`P3_GUIDE_CAGE=False`); **P2/P1.5 paths unchanged**.
