# P3-R4D — Joint Grasp / Release / Reorientation / Transport Path

**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25  
**Status: NOT EXECUTED — blocked by Gate 1.**

## 1. Why no joint path was run

The R4 goal is one continuous physical process: stable grasp → fixture release → in-hand attitude adjustment → free transport to B → phase alignment → hand-driven lower/insert → seat → release → independent hold/meshing. R4-A found no Gate-1 grasp; R4-B has no stable starting state; R4-C found no passive release that preserves a free flat grip. Therefore no continuous trajectory exists to optimise or validate.

Running separate stages in isolation is explicitly not accepted by the task book, and claiming a joint path from a gear supported by the nest/cage would be a false success.

## 2. Stage status

| Stage | Requirement | Status | Evidence |
|---|---|---|---|
| A | Stable 31T grasp, real five-finger contact | **FAIL** | R4-A diametric 0/75; R1 71-candidate screen 0 usable; solid-disc collision limits |
| B | Fixture fully released, gear independently held | **FAIL** | pin2 retract tilt 25–90°; shallow pin sweep 0/5; collar invalid; posts escape; wall wedges |
| C | In-hand attitude reorientation to assembly orientation | **NOT EXECUTABLE** | no Gate-1 grasp; preliminary yaw test gear ejected (90.75°, hand0) |
| D | Free transport to B, no external support, no slip | **NOT EXECUTED** | no grasp/lift to start |
| E | Phase alignment with 17T at 48.000 mm | **NOT EXECUTED** | no gear at B; initial yaw/tilt not tuned in a held state |
| F | Hand-driven lowering/insertion onto shaft B | **NOT EXECUTED** | no gear carried; stage B/shaft B exist as geometry only |
| G | Seating, finger release, independent retention, real meshing | **NOT EXECUTED** | — |
| Gate 5 | P3 20/20 formal, 5/5 faults, P3 UI/video | **NOT RUN / NOT DELIVERED** | R3/R4 not entered |

## 3. Interface gaps / boundary evidence

- B coordinate A=(12.1,68.1), B=(60.1,68.1), 48.000 mm; N2=(48,88), elevated z=50 mm. These were selected for clearance and reach; no alternative layout among 13 produced a usable grasp.
- At the only low-tilt free lift (N2=(26,92), B=(51.4,95.6)), the gear ended (22.6,53.9,70.3) mm — ~50.8 mm from B, 19° tilt; there is no valid transport corridor from that state.
- Any attempt to bridge the gap with a fixture carrying/supporting the gear is prohibited; any claim of insertion without the above is fabricated.

## 4. Conclusion

**R4-D: NOT EXECUTED; Gate 1–4 not met.** No P3-R3 full assembly, no P3 formal 20/20, no P3 5/5 fault study, no P3 UI mode or P3 video. P3-R4 overall verdict: **BLOCKED (C)**.
