# P3 — Two-Gear Assembly at 48 mm: Analysis & Not-Achieved Report

**Author:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Verdict: NOT ACHIEVED (FAIL as a P3 milestone).** P3 implementation, second gear, second shaft B, phase alignment, locking and 20/20 two-gear assembly were **not** completed. This report records the geometry, the reach probe and the concrete missing work; it does not claim partial credit as P3 success.

## 1. Target (from the V1.1 brief)

- bring the **31T gear** into the same fixed-base hand workcell;
- a **second fixed shaft B exactly 48.000 mm** from shaft A;
- grasp from a second loading nest / retractable pin (or equivalent), free lift, transport, align, insert, seat and release **both** gears;
- adjust 17T/31T relative **phase** so the teeth mesh at the 48 mm centre distance;
- keep the first gear in place during second-gear assembly; no arm, wrist, base motion or second hand.

P2 satisfies the first half for **one** 17T gear on shaft A = (12.1, 68.1) mm. P3 is the remaining two-gear problem.

## 2. Why P3 is not a small copy of P2

| Constraint | P2 (17T, single gear) | P3 (31T second gear) |
|---|---|---|
| Gear | 17T, Ø38 mm tip, 20.2 g, Ø5.2 mm bore | 31T, **Ø66 mm tip**, **45.6 g** (2.26×), **Ø6.2 mm bore** |
| Target | shaft A at 9.9 mm from the source nest | shaft B must be **48 mm** from A |
| Flat transport | ends at (12.05, 68.06) mm, ~10 mm from its nest | A second gear must reach a point 48 mm from A — the P2 flat transport region does not extend there |
| Pin / nest | existing P1.5 Ø4.8 mm pin, 16-box ring | needs a new Ø6.0 mm-class pin, wider ring/nest for the Ø19 mm hub, second slide/actuator |
| Grasp | thumb-back flat pinch validated only on 17T | 31T needs pads on a ~41 mm contact radius; 31T surround postures are not the P2 grasp |
| Phase | no meshing in P2 | 17T/31T tooth phase at a = 48.000 mm; any yaw error or shaft tilt causes tooth interference |
| First gear retention | first gear seated at A | must stay seated and unperturbed while gear 2 is transported/inserted 48 mm away; no lock exists |

## 3. P3.0 kinematic reach probe (analysis only)

`simulation/p3_reach.py` → `experiments/p3_reach_analysis.json`; **status `ANALYSIS_ONLY_NOT_IMPLEMENTED`**, verdict `NOT ACHIEVED`.

- Input: 6000 random hand configurations sampled by `tools/p20_workspace.py`; pad centre positions saved in `captures/p15_workspace_pads.npy`.
- Method: candidate shaft B centres on the **48.000 mm circle** around A, every 10° (36 candidates). A 31T centre is counted as surroundable only if ≥ 3 pads lie in the 38–46 mm contact annulus (|Δz| ≤ 8 mm) and their angular coverage exceeds 0.55, at z = 30/36/42 mm. Candidate must also lie inside the sampled hand XY region.
- **Result: 0 / 36 candidates** satisfy the coarse surround + region test.
- This is a **coarse kinematic probe** (random sampling, pad centres only, no IK, no contact/force validation). It is evidence that a P3 layout needs a new, validated grasp/nest/hand region — **not** a mathematical impossibility proof for the whole hand.

### 3.1 Implication

- A 48 mm second shaft cannot simply reuse the P2 flat-carry landing region. Building P3 would require an independent design cycle: search for a 31T surround grasp and a second nest near B; build a second retractable pin and widened nest; validate free lift/transport/insert; design a phase/lock feature (or a hand/wrist phase-adjustment sequence); then run 20 formal + fault trials.
- The lead did **not** have a validated 31T grasp, second nest, second pin, second shaft, phase mechanism or two-gear run; so P3 remains **NOT ACHIEVED**. No P3 mode, screenshots, video or 20/20 claim were fabricated.

## 4. What does not exist as a validated capability (explicit list)

- No **validated** 31T grasp, flat lift, transport, insertion or release. A P3.1 **experimental** scene now contains a free `handling2` 31T body, an elevated nest2 with a second retractable pin, shaft B at 48 mm, and stage B, but no robust grasp/lift was found and no P3 production run exists.
- No validated second-gear seating, independent retention, phase alignment, lock or two-gear meshing state.
- No 17T/31T phase adjustment, no keyed/locking feature, no mesh-contact test after two-gear assembly.
- No P3 formal 20, no P3 failure study, no P3 UI mode, no P3 video.

## 5. Honest verdict

**P3: FAIL / NOT ACHIEVED.** The P2 result is preserved and counted separately; it does not imply P3. See `V1_1_FINAL_ACCEPTANCE.md` and `P4_REPORT.md`.

---

## 6. P3.1 experimental scene & 31T grasp attempts (goal round 1, evening 2026-12-25)

These are **exploratory results**, not a P3 pass. Full machine-readable record: `experiments/p3_scene_attempts.json`, plus `p3_grasp_ik.json`, `p3_grasp_search.json`, `p3_hub_ik.json`, `p3_hub_dyn.json`.

### 6.1 Geometry added for the experiment

| Element | Value |
|---|---|
| Shaft A | (12.1, 68.1) mm, 17T gear A seated at z = 27 mm (hub bottom 20 mm); fixed P2-style A seat/shaft; P1.5 pin initially retracted; **no** stage A in P3 |
| Shaft B | (57.204, 84.516) mm = A + 48.000 mm at **20.0°**; Ø6.0 mm shaft (top 28.5 mm) in 31T Ø6.2 mm bore (0.1 mm radial), seat top 20 mm, engagement 8.5 mm |
| Stage B | 80 g horizontal X-slide, parked at x = 99.204 mm, **42 mm** travel to B; seat top 20 mm, shaft/tip top 28.5 mm |
| Nest 2 | (36.0, 90.0) mm, **elevated**: ring top 43 mm, 31T gear centre z = 50 mm |
| Pin 2 | Ø5.8 mm (r = 2.9 mm) real slide-joint body, 12 mm travel, extended top 53 mm, retracted top 41 mm, μ = 0.005, priority 1, 40 g |
| Free 31T | `handling2`, 45.6 g, free 6-DOF joint, 31T collision meshes; rest yaw 0 initially (phase not tuned) |

**Why the elevated nest:** any reachable 31T-centre location is ≲ 46 mm from A, while the 17T+31T tip radii sum is 52 mm. In the same z-plane the 31T would geometrically overlap the already-seated 17T. Raising nest 2 puts gear2's lowest point at z ≈ 43 mm, ~9 mm above gear A's top (~34 mm), so the large gear can be approached in the same hand workspace without touching A before insertion.

The P3 experimental block is enabled only with `assembly="p3"`/`"p4"`; **P2 and P1.5 models are unchanged** (P2 regression frames hash `acee4ddc…` still matches the formal 20/20 artifact; P1.5 nq/nu unchanged).

### 6.2 Grasp screening results

Initial state after settling is stable: gear A stays at (12.1, 68.1, 27.0) mm; gear2 rests on nest2 at (36.0, 90.0, 50.0) mm with pin2 in the bore; no ejection. A hand "home" pose `open_low` (a=0, b=10, thumb −100/20/20) gives 0 hand–gear2 contacts; a home pose was needed because the default INIT pose already touches the 31T (7 contacts) and sweeping PRE/UNDER knocks it.

| Attempt | Samples / candidates | Dynamic result |
|---|---|---|
| Rim grasp IK, strict (≥3 pads in 36–46 mm annulus, |Δz| ≤ 10 mm, coverage ≥ 0.55) | 30,000 samples → only **2** postures (middle/pinky/thumb, low-curl open hand) | Tilt 13–22°; pin2 retract jammed/ejected or large tilt (up to ~85°); not robust |
| Rim grasp IK broad + dynamic screen (coverage ≥ 0.40, 2+ non-thumb pads; home → close → pin2 retract → curl lift) | 12,000 samples → **7** IK candidates + 2 direct candidates; all 9 dynamically screened | **0/9** met all criteria. One single run (candidate C2) reached after-retract z 51.73 mm / tilt 9.41° and lift z 59.70 mm / tilt 10.86° / 12 hand contacts / 0 nest contacts; **replication failed**: after-retract z 57.19 mm / tilt 30.68°, lift z 60.88 mm / tilt 25.11°. Not accepted as validated. |
| Hub pinch IK (≥2 opposing pads around 13–23 mm hub annulus, coverage ≥ 0.40) | 25,000 samples → 16 postures, mostly ring/pinky + thumb | **0/16** dynamically met lift/free/tilt criteria; grasp tilts 7–34°; several dropped/ejected after pin2 retract. |

Observed failure modes: 31T rim/hub grasps are at the edge of the CRAFT hand's fixed workspace; finger closing tips the 31T (tilt 8–30°), and pin2 retraction with 0.2 mm radial clearance then binds or kicks the gear; the heavy Ø66 mm gear (45.6 g) is far less forgiving than the 17T (20.2 g). No reliable free lift or flat hold was obtained.

**Sensitivity check (B at 3°):** because the best 20°-layout lift landed at (53.66, 70.29, 60.26) mm — 14 mm behind B at (57.20, 84.52) — shaft B was temporarily moved to 3° = (60.034, 70.612) mm (still exactly 48.000 mm from A) so the natural lift would be ~6.4 mm from B. No grasp target or sequence changed, yet the same C2 grip now lifted to (20.85, 75.19, 60.82) mm with tilt 25.45° and 39 hand contacts instead of (53.66, 70.29, 60.26) mm / 11.76° / 12 contacts. The 31T grasp is therefore **chaotic/sensitive to tiny unrelated model changes** (only gear A yaw and shaft/stage B coordinates changed); no robustness. The scene was reverted to 20°; recorded in `experiments/p3_angle_sensitivity.json`.

**Pin2 clearance/engagement check & cross-process bistability:** changing pin2 to r=2.7 mm (0.5 mm radial clearance) or a short 4 mm engagement did not give a flat grasp (grasp tilts 8.8–36.7°, lift tilts 23–25°; `experiments/p3_pin2_sensitivity.json`). After restoring the original r=2.9 mm / 10 mm pin2 and the 20° layout, a **fresh process** produced the *other* C2 outcome — grasp tilt 7.98°, after-retract z 57.19 mm / tilt 30.68°, lift z 60.88 mm / tilt 25.11° — versus the previously repeatable 13.3° → 9.41° → 11.76° / z 60.26 mm in another process. The same constants yield two outcome basins across fresh startups. This is **not reliable enough for P3 (let alone 20/20)** and is reported as a grasp-stability/workspace-boundary failure, not a P3 success.

**Partial-close before pin2 retract (P3.2 idea):** in the bad basin the hand lifts the gear ~6.4 mm up the pin while closing (pin up-force ≈ 10.8 N), so a slower/partial close was tried: close only 45–90 % toward C2, retract pin2, then close fully and lift (`experiments/p3_partial_close.json`). Result: **no** fraction produced a free flat lift. Partial close at 0.45–0.7 left only 4–11 hand contacts; after retract the gear tilted 17–32°, and the later full close/lift either tilted 32–46° or dropped the gear (0.7, 0.8 cases). At 0.9–1.0 the same pin-jam/25–37° tilt problem returned. This confirms that neither closing speed nor pin2 clearance fixes the 31T grasp within this fixture.

### 6.3 What this means

- P3.1 adds **scene scaffolding and negative grasp evidence only**. There is no transport from N2 to B, no lowering into mesh, no phase alignment, no seating/release/retention of gear 2, no 20/20 and no fault study.
- The experimental `p3` scene is not wired into the server/UI, not used by P2/P1.5, and does not change any verdict.
- **P3 remains NOT ACHIEVED.** If continued: first find a repeatable flat 31T grasp/lift (more systematic IK/dynamic search, perhaps a different pad pattern or a small passive nest-side guide), then solve pin2 release without tilt, 21.9 mm transport to B, 32.7 mm lowering into a 48 mm mesh with tooth phase, gear-A retention, lock, 20/20 and faults — then P4.
