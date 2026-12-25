# P1.5 — Fixture Geometry Recovery with a Retractable Locating Pin

**Date:** 2026-12-25 (Asia/Shanghai)  
**Engine:** DeepSeek Harness only · MuJoCo 3.8.1 · Python 3.14  
**Scope authorized by the user:** modify the fixed assembly fixture to use a retractable locating pin. No arm, wrist DOF, second hand, or hand-base movement.

## Verdict

| Scope | Verdict |
|---|---|
| **P1.5 fixture recovery** — verified grasp → real pin retraction → hand-only free lift → free transport hold → 20/20 formal trials | **PASS** |
| Full V1.1 end-to-end hand-only assembly — shaft insertion, second gear, lock, hand-driven meshing | **FAIL / NOT CLAIMED** |

P1.5 proves the mechanism and physical capability it was asked to prove. It does **not** prove shaft insertion, placement/release on a shaft, second-gear assembly, locking, hand-driven transmission, or hardware performance.

---

## 0. At a glance

| P1.5 requirement | Measured result |
|---|---|
| One fixed five-finger hand; no arm/wrist | CRAFT hand, 15 hand actuators; mount unchanged; 0 added arm/wrist DOF |
| Real retracting pin | 30 g body on a Z slide joint; position servo; measured travel **12.015 mm**; pin top **27.98 → 15.985 mm** |
| Pin retracts only after verified grasp | VERIFY_GRASP passes at **3.85 s**; first pin motion **t = 3.92 s** |
| No upward pin lift | Max upward pin force on gear **0.0481 N** (24.3 % of the 0.198 N gear weight), mean **+0.0015 N**; gear never rises during retract, drops **1.36 mm** |
| Pin fully releases bore | Pin top **15.985 mm**; zero pin contacts after release; clearance at release **+6.27 mm**; 0 pin contact in lift window |
| Hand-only free lift | Peak **14.83 mm** at **5.62 s**; verify-window min **11.58 mm**; min pin clearance **13.59 mm**; 24/24 verify frames free of nest, pin and table |
| Free transport to fixed target | Horizontal shift **13.39 mm** (at lift peak 9.95 mm; nest → target); target distance max **3.16 mm** (radius 8 mm); 100 % of hold frames free |
| Stable hold | **1.0 s** verify hold: contact 100 %, min hand force **12.94 N**, max gear speed **0.0009 m/s**, mean lift **12.77 mm** |
| Failure handling | **5/5** injected faults detected; all end in `SAFE_ABORT`; no false success |
| Formal repeatability | **20/20 PASS**, same parameters/controller, no tuning/skips; all 660-frame hashes identical (`d2979c…`) |
| Regression | **59/59 tests pass** (52 P0/P1 + 7 P1.5); P0/P1 runs and media preserved |

---

## 1. Engineering audit before modification

The workspace had no commits (local `git init` only), remote returned 404 at the start, and all changes are uncommitted/untracked. P0/P1 was preserved.

**Original blocker (confirmed):**

- Fixed locating pin, rigidly part of the world body: diameter **4.8 mm**, top z = **28.0 mm**, emerging from a solid pedestal (r = 9.5 mm, top z = 18.0 mm).
- Handling gear: 6061 aluminium, mass **0.0202 kg**, free 6-DOF body, hub bottom at z = **18.0 mm**, bore **5.2 mm** → **0.2 mm** initial radial clearance.
- P0/P1 hand peak lift was **8.55 mm**; gear centre z = 26.55 mm → hub bottom **26.55 mm** versus pin top 28.0 mm → **−1.45 mm** clearance. The pin never left the bore.
- A 147-candidate gait search (round 2) gave 0 free lifts; pin-free passive lugs and recess walls (round 3) jammed or let the gear fall. The hand could not lift the gear clear of a fixed pin.
- Hand reach: fixed base; fingertips can reach the 17T rim but cannot translate the part far. The new design therefore had to combine a physically released part with a true opposing grasp and a reachable fixed transfer zone.

**Existing implementation reused:** CRAFT hand model and 25 collision primitives, 17T gear meshes/inertia, workcell/rig/decor, trajectory/API/UI contract, test client, capture tooling. The P0/P1 meshing and dexterity runs were **not** overwritten or removed.

**Files changed/added (P1.5):** `simulation/scene.py` (P1.5 fixture branch), `simulation/p15.py`, `simulation/p15_formal.py`, `simulation/p15_failures.py`, `simulation/p15_geometry.py`, `simulation/server.py`, `simulation/__init__.py`, `tests/test_p15.py`, `tests/test_api.py`, `web/` (new P1.5 mode — see web README), `docs/P1_5_REPORT.md`, updated README/acceptance/experiment log/media, new `experiments/p15_*`, `runs/latest_p15.json` + run directory, `tools/capture_p15.cjs`.

---

## 2. Retractable pin design and geometry

### 2.1 Mechanism

- **Pin:** single steel cylinder, radius **2.4 mm**, length **10 mm**, mass **30 g**, on a real 1-DOF **slide joint** (`pin_slide`, axis +Z, range −12…0 mm), driven by a stiff **position servo** (`pin_retract`, kp 20000 N/m, kv 180 N·s/m, force limit 100 N). Extended: body z = 23.0 mm → top **28.0 mm**. Retracted: body z = 11.0 mm → top **16.0 mm**, bottom **6.0 mm** (6 mm above the table).
- **Pedestal:** solid cylinder replaced by a **16-box annular guide ring**, inner radius **3.6 mm**, outer radius **9.5 mm**, top z = **18.0 mm**. The ring supports the gear hub bottom and leaves a real central guide bore through which the pin travels. Guide radial clearance = **3.6 − 2.4 = 1.2 mm**.
- **Pin interface:** priority-1 contact on the pin, friction **μ = 0.005** (PTFE / linear-bearing-like low-friction locating interface). Gear mass, inertia, geometry, friction (μ = 0.4) and collision meshes are **unchanged**; hand pads remain μ = 1.3 and pedestal ring μ = 0.8.
- **Target region:** fixed, unactuated transfer zone above the workcell at **(0.021, 0.070) m**, radius **8 mm**, gear-centre z range **30–41 mm**. It is a marked held-transfer region, **not** a physical receiver or shaft.

No hand-base motion, wrist, arm, second hand, added hand DOF, object teleport, fixed grasp constraint, driving of the gear, or pin removal is used. The pin is never "deleted": it is a physical body at a physically lower pose.

### 2.2 Before / after geometry

| Quantity | P0/P1 fixed pin | P1.5 retractable pin |
|---|---|---|
| Pin top z | 28.0 mm (fixed) | 28.0 mm extended → **15.985 mm retracted** (12.015 mm travel) |
| Gear bore / pin | 5.2 mm / 4.8 mm → 0.2 mm radial clearance | unchanged (0.2 mm) |
| Guide bore | none; solid pedestal; pin cannot move | 7.2 mm ID; **1.2 mm radial clearance** around 4.8 mm pin |
| Pin engagement above hub bottom at rest | **10.0 mm** (z 18→28) | extended 10.0 mm; retracted: pin top **2.0 mm below** hub bottom at rest; span z **6–16 mm** |
| Hub bottom at release | n/a | **22.26 mm** (gear held **4.26 mm** above seat) → pin clearance **+6.27 mm** |
| Hand free-lift peak | 8.55 mm; **−1.45 mm** pin clearance | **14.83 mm**; min lift-window pin clearance **13.59 mm** |
| Hand vs fixture min distance | — | **6.6–8.2 mm** (grasp, retract, lift, target hold replay) |
| Gear free after release | No | Yes: 0 pin, 0 nest, 0 table contacts across 24/24 lift-verify frames |

### 2.3 Why the pin cannot push the gear upward

The pin is a vertical cylinder inside the bore; normal contact forces are radial/horizontal. Only friction has a vertical component. During retraction the pin moves **downward**; measured upward force on the gear peaks at **0.0481 N** (24.3 % of the 0.198 N gear weight), with mean **+0.0015 N**. Measured gear lift never exceeds the pre-retract value: it starts at **5.62 mm** (hand holding on the pin), stays ≤5.62 mm, and falls to **4.26 mm** as the pin clears, i.e. **−1.36 mm** drop and **0.00 mm** rise versus the retract-start sample. The retract guard aborts if upward force exceeds **0.12 N** or gear rises >**0.5 mm**; the high-friction fault test (μ = 0.25) triggers it at **0.173 N** and aborts.

---

## 3. State machine and control logic

Implemented in `simulation/p15.py` and mirrored as data in the trajectory/UI:

`IDLE → APPROACH → GRASP → VERIFY_GRASP → RETRACT_LOCATING_PIN → VERIFY_PIN_RELEASE → LIFT → VERIFY_FREE_CLEARANCE → FREE_TRANSPORT → VERIFY_TRANSPORT → P1.5_SUCCESS`

Failure branches: `RECOVERY` (grasp/lift/transport guard failures) and direct/terminal `SAFE_ABORT` (pin release/abnormal pin contact). Every verification guard is computed from recorded MuJoCo state/contact forces, not from commands.

| Gate | Pass condition (measured) |
|---|---|
| VERIFY_GRASP (3.50–3.85 s) | hand contacts ≥3 throughout; mean hand force ≥1.0 N; mean lift ≥2.0 mm; pin still extended (|qpos| ≤0.6 mm; pin top within 0.5 mm of 28.0 mm) |
| RETRACT (3.85–4.55 ramp, 4.55–4.81 hold) | pin command only after VERIFY_GRASP; abort if pin upward force >0.12 N or gear rise >0.5 mm |
| VERIFY_PIN_RELEASE (4.81–4.96 s) | travel ≥11.5 mm; 0 pin contacts; no upward gear rise; gear drop ≤3.5 mm; hand contacts ≥3; hand force ≥1 N |
| VERIFY_FREE_CLEARANCE (6.16–6.56 s) | hand contacts ≥3; lift ≥6 mm; pin clearance ≥2 mm; 0 nest/pin/table contacts; mean hand force ≥1 N |
| FREE_TRANSPORT (6.56–9.41 s) | hand contacts ≥1, hand force ≥0.3 N, lift ≥3 mm, 0 nest/pin/table contacts throughout |
| VERIFY_TRANSPORT (9.41–10.41 s) | target XY error ≤7 mm; z in 30–41 mm; hand contacts ≥3; hand force ≥1 N; lift ≥7 mm; pin clearance ≥2 mm; gear speed ≤0.08 m/s; 0 fixture contacts |

**Grasp gesture:** finger targets `(a,b) = (22°, 55°)` with thumb **(−100°, 90°, 70°)** — the thumb is brought around to the **back** of the rim, opposing the ring/middle finger pinch; this is what makes the grasp survive pin removal. Initial lift target `(12°, 84°)`, then ring-only transport targets `(a,b) = (20,90) → (18,90) → (18,94)`, holding the other fingers/thumb. All joints are ordinary hand position servos; no object pose is written.

---

## 4. Production run results

Run **`p15-20261225-184825`** (the value in `runs/latest_p15.json`): 661 frames at 60 Hz, 11.0 s, 0 solver warnings, finite state.

| Stage | Time | What happens |
|---|---|---|
| IDLE | 0–0.9 s | settle; pin extended 28.0 mm; gear on nest |
| APPROACH | 0.9–2.7 s | PRE → UNDER; first hand–gear contact **2.184 s** |
| GRASP | 2.7–3.5 s | thumb-back opposing grasp; gear lifted on pin to **5.62 mm** while pin still engaged |
| VERIFY_GRASP | 3.5–3.85 s | 100 % contact frames; **3.01 N** mean hand force; pin extended; **pin retract enabled at 3.85 s** |
| RETRACT_LOCATING_PIN | 3.85–4.81 s | pin travels **12.015 mm**; pin leaves bore; gear drops **1.36 mm**, never rises |
| VERIFY_PIN_RELEASE | 4.81–4.96 s | pin top **15.985 mm**; 0 pin contacts; hand still holds gear at **4.26 mm** lift |
| LIFT | 4.96–5.86 s ramp; hold → 6.16 s | hand alone lifts gear; peak **14.83 mm at 5.62 s** |
| VERIFY_FREE_CLEARANCE | 6.16–6.56 s | 24/24 frames free of nest/pin/table; min lift **11.58 mm**; min pin clearance **13.59 mm** |
| FREE_TRANSPORT | 6.56–9.41 s | ring/thumb gait moves gear **13.4 mm** from the nest; no fixture contact |
| VERIFY_TRANSPORT | 9.41–10.41 s | 1.0 s stable hold: contact 100 %, min hand force **12.94 N**, max speed **0.0009 m/s**, target error max **3.16 mm** |
| P1.5_SUCCESS | 10.41–11.0 s | final free hold; gear centre **(20.48, 67.67, 37.26) mm**; 15 hand contacts; pin clearance **14.29 mm** |

### 4.1 Pin retraction force/contact analysis

| Quantity | Value |
|---|---:|
| Retract window | 3.85–4.96 s (68 sampled frames) |
| Pin travel / final top | 12.015 mm / 15.985 mm |
| Frames with pin–gear contact | 12 / 68 (contact ends as pin clears) |
| Max pin force norm | 1.452 N |
| Max upward pin force on gear | **0.0481 N** (24.3 % of gear weight) |
| Mean upward pin force | **+0.0015 N** |
| Gear rise during retract | **0.00 mm** vs retract-start; **−0.12 mm** vs pre-window mean; drops **1.36 mm** |
| Pin contacts after release / during lift verify | **0** / **0** |

The pin is not a lift actuator: its peak upward friction component is under a quarter of the gear weight, the net mean is essentially zero, and the gear descends while the pin retracts. The low friction is a design requirement of the sliding interface (μ = 0.005), not a change to gear properties.

### 4.2 Free-lift and transport contact state

| Window | Hand contacts | Hand force | Nest | Pin | Table | Lift | Pin clearance |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lift verify min/mean | 15 (min across hold) | — | 0 | 0 | 0 | **11.58 mm min** | **13.59 mm min** |
| Target hold | 15 min | **12.94 N min** | 0 | 0 | 0 | **12.77 mm mean** | 14.29 mm final |

**What “free transport” means here:** the gear leaves the source nest support, is carried horizontally **13.39 mm** from the nest centre to the fixed transfer zone, is held **12.3–12.8 mm above its seat** with no nest/pin/table contact, and remains in a 1.0 s stable free hold. It is **not** released, set down, inserted, or transferred to a shaft. The target-zone hold is a controlled held state.

---

## 5. Formal 20-trial repeatability

`simulation/p15_formal.py` → [`experiments/p15_formal_20.json`](../experiments/p15_formal_20.json), `.csv`.

- 20 independent fresh MuJoCo runs; **identical parameters, controller, gestures and timing**; no tuning, no skipped trials, no selected subset.
- Result: **20/20 PASS** (100 %). Every trial: pin travel 12.015 mm, pin up-force ≤0.0481 N, lift peak 14.83 mm, target error ≤3.16 mm, hold contact 100 %, finite, 0 warnings.
- All 20 frame sequences are byte-identical (SHA-256 `d2979c83886e716a8e593da3849ad12bb4fbcbc9c2b6879d91db08a6529b55f8` for the 661-frame JSON). This is deterministic fixed-input repeatability, not statistical robustness.
- Failed trials: **0**. (If any had failed, they would be listed in the JSON; none were removed.)

---

## 6. Failure detection and safe exit

`simulation/p15_failures.py` → [`experiments/p15_failures.json`](../experiments/p15_failures.json). Faults alter model/controller parameters only; no object pose is written; none count as formal successes.

| Scenario | Injected fault | Detection (measured) | Terminal state | Key outcome |
|---|---|---|---|---|
| Grasp failure | hand kp → 0.1 | `GRASP_VERIFY_FAILED`; contact/lift below guard | RECOVERY → SAFE_ABORT | pin travel **0.015 mm**; retract command **never sent**; gear stays at (12.0, 78.0, 25.0) mm |
| Pin retract failure | retract command channel dead; pin servo holds | `PIN_RELEASE_VERIFY_FAILED`; stroke guard not met | SAFE_ABORT | pin travel **0.038 mm**; pin remains extended; no LIFT state |
| Abnormal pin contact | pin μ → 0.25 (priority) | `ABNORMAL_PIN_CONTACT`; upward force **0.173 N > 0.12 N** | SAFE_ABORT at retract | detected mid-retract; no lift/transport |
| Lift failure / grip lost | hand force limit collapses at LIFT start | `FREE_LIFT_VERIFY_FAILED` | RECOVERY → SAFE_ABORT | pin released correctly; lift verify fails; no transport |
| Transport grip loss | hand force limit collapses at transport start | `TRANSPORT_GRIP_LOST at t=8.47 s` (hand_ncon 6, lift 6.5 mm) | RECOVERY → SAFE_ABORT | aborts; gear drops to table (z = 7.0 mm); **not** counted as success |

Summary: **5/5 detected, 5/5 end in `SAFE_ABORT` (three via `RECOVERY`), 0 false successes**. Safe exit means no further lift/transport is commanded and state/data are preserved; in the transport-loss fault the freestanding gear falls to the table and is not recovered — this is not an insertion/lock recovery.

---

## 7. Automated tests and regression

| Suite | Tests | Result |
|---|---:|---|
| `tests/test_gear_geometry.py` | 21 | pass |
| `tests/test_hand_structure.py` | 20 | pass |
| `tests/test_simulation.py` | 6 | pass |
| `tests/test_api.py` | 5 | pass (updated for third mode + P1.5 meta/trajectory) |
| `tests/test_p15.py` (new) | 7 | pass |
| **Total** | **59** | **59 passed** |

`tests/test_p15.py` covers: real slide-joint pin/actuator/body mass; annular guide pedestal & clearances; unchanged gear mass; grasp-before-retract ordering; production pass with no pin lift and free clearance; formal 20 file; 5 failure cases; grasp failure never commands pin; pin failure never lifts; geometry report matches the physics run.

The P0/P1 gear-meshing and historical arbor-guided lift runs, screenshots and 46.8 s video are preserved; their acceptance remains `partial` / `PASS` as recorded. API contract now exposes three modes (`meshing`, `dexterity`, `p15`).

---

## 8. Limits, scope and what is NOT verified

1. **No insertion / second gear / lock / hand-driven meshing.** P1.5 ends in a stable free hold in the transfer zone. There is no shaft, no placement/release, no second gear and no transmission driven by the hand. Full V1.1 remains **FAIL**.
2. **Transport range is modest.** The gear centre moves **13.39 mm** from the nest (target zone is 8 mm radius at 16.7 mm from the nest centre). The gear is held 12–13 mm above its seat and its footprint still overhangs the nest, but it has **zero** contact with nest/pin/table. A larger transfer requires a different hand posture/mechanism; it is not claimed.
3. **Pin friction is a design parameter.** μ = 0.005 (PTFE / linear-bearing-like) is required for the measured low drag. With the higher-friction fault (μ = 0.25) the retract guard aborts. A physical prototype must provide a comparable low-friction guide/coating; no hardware was built or measured.
4. **Pin actuator is a stiff servo** (kp 20000 N/m, 100 N limit, 30 g pin) that holds extension against finger loads. A real lead-screw/latch must be sized and validated; back-drive, backlash, and failure modes are not hardware-tested.
5. **Deterministic 20/20 is fixed-input repeatability.** All 20 trials produce identical trajectories; no random seeds, initial offsets, noise or parameter distributions were varied in the formal set. Robustness to fixture tolerances and object pose variation is not claimed.
6. **No hardware validation.** All results are MuJoCo simulation with simplified collision proxies (25 hand primitives, convex gear pieces, annular ring boxes). No force/torque sensors or real CRAFT hand were used.
7. **Gear properties unchanged** (mass/inertia/geometry/friction); the low friction is applied only at the pin contact through MuJoCo contact priority. Pin contact friction is between the pin and the gear's actual collision meshes.
8. **Safe abort is not full recovery.** Some failures end with the part on the nest or table; no insertion/lock failure-recovery study exists.
9. **Full V1.1 verdict remains FAIL.** P1.5 PASS does not upgrade the missing assembly stages.

---

## 9. Reproduce

```powershell
cd Bionic-Hand-Lab
.\.venv\Scripts\python.exe -m simulation.p15           # production run -> runs/latest_p15.json
.\.venv\Scripts\python.exe -m simulation.p15_geometry  # experiments/p15_geometry.json
.\.venv\Scripts\python.exe -m simulation.p15_formal    # experiments/p15_formal_20.json (20 trials)
.\.venv\Scripts\python.exe -m simulation.p15_failures  # experiments/p15_failures.json
.\.venv\Scripts\python.exe -m pytest tests -q         # 59 tests
.\.venv\Scripts\python.exe -m simulation.server       # http://127.0.0.1:8765
```

Key evidence: [`runs/latest_p15.json`](../runs/latest_p15.json) · [`experiments/p15_formal_20.json`](../experiments/p15_formal_20.json) · [`experiments/p15_failures.json`](../experiments/p15_failures.json) · [`experiments/p15_geometry.json`](../experiments/p15_geometry.json) · [`docs/CONTROL_ARCHITECTURE.md`](CONTROL_ARCHITECTURE.md) · `docs/media/p15-demo.mp4` · UI mode `P1.5 · Retractable Pin`.

---

## 10. P1.5 acceptance checklist

| Criterion | Status | Evidence |
|---|---|---|
| Keep one fixed five-finger hand, no arm/wrist | PASS | 15 hand actuators; mount unchanged; 0 added DOF |
| Real physical pin release | PASS | slide joint; 12.015 mm travel; top 15.985 mm |
| No pin lift / no upward-driven motion | PASS | up force max 0.0481 N (0.24× weight); gear rise 0.00 mm; drops 1.36 mm |
| Real finger contact grasp | PASS | 100 % contact in 3.5–3.85 s; mean 3.01 N; thumb-back opposing grasp |
| Pin retract only after grasp | PASS | VERIFY_GRASP 3.85 s; first pin motion 3.92 s |
| Hand-only lift | PASS | peak 14.83 mm; 24/24 free verify frames; min pin clearance 13.59 mm |
| Fully clear of tray and pin | PASS | 0 nest/pin/table contacts in lift verify and hold |
| Free transport to target | PASS | 13.39 mm horizontal shift; target error ≤3.16 mm; 100 % free hold |
| Stable hold after transport | PASS | 1.0 s; 100 % contact; min force 12.94 N; speed ≤0.0009 m/s |
| Pose from MuJoCo | PASS | free 6-DOF gear; frames recorded from MjData; no qpos writes |
| Failure detection / safe exit | PASS | 5/5 faults detected; all SAFE_ABORT; no false success |
| 20/20 formal trials | PASS | 20/20; identical parameters/controller; all frame hashes identical |
| P0/P1 regression | PASS | 52 P0/P1 + 7 P1.5 = 59 tests pass; old runs/media preserved |
| Shaft insertion / second gear / lock / hand-driven meshing | NOT CLAIMED | outside P1.5; full V1.1 FAIL |

---

## 11. Git state before/after and change inventory

**Git:** local repository on `master`, **no commits before and no commits after**, no tags, no push, no GitHub Release; remote was never used for this round (initial remote check returned 404). All files remain untracked/uncommitted by design; no existing user changes were stashed, reset, overwritten or cleaned. `git log` reports “your current branch 'master' does not have any commits yet”; `git status` shows the whole project as untracked.

**Added / changed in P1.5 (all local):**

- Simulation: `simulation/p15.py` (P1.5 sequence, 11-state machine, trajectory/metrics), `simulation/p15_formal.py`, `simulation/p15_failures.py`, `simulation/p15_geometry.py`; `simulation/scene.py` (P1.5 retractable-pin + annular guide-ring branch; default P0/P1 branches unchanged); `simulation/server.py` (third mode, meta.p15, acceptance addendum), `simulation/__init__.py` (0.2.0-p15).
- Tests: `tests/test_p15.py` (7 new), `tests/test_api.py` (updated for three modes/P1.5 meta; 5 tests).
- Data: `runs/latest_p15.json` + `runs/p15-20261225-184825/`, `runs/index.json`; `experiments/p15_geometry.json`, `experiments/p15_formal_20.json`/.csv, `experiments/p15_failures.json`.
- UI (`web/` only): `src/{data,scene,chart,main,modals,styles,layout,mock}.js`, `tools/{screenshots,mock-server}.mjs`, `web/README.md`, new screenshots `web/screenshots/p15-*`; rebuilt `web/dist` (frozen 19:03:08; index hash `38ca5fc9…`).
- Media: `docs/media/p15-*.png` (16), `p15-demo.mp4` (47.8 s), `p15-poster.jpg`; `docs/media/README.md`.
- Docs: `docs/P1_5_REPORT.md` (new), `docs/ACCEPTANCE_REPORT.md`, `README.md`, `docs/CONTROL_ARCHITECTURE.md`, `docs/EXPERIMENT_LOG.md`, `docs/DATA_CONTRACT.md`, `docs/P0_PHYSICS_REPORT.md` (test-count note), `docs/VISUAL_QUALITY_REPORT.md`.
- Tools: `tools/capture_p15.cjs`, `tools/make_p15_cards.py`, `tools/encode_p15_video.py`; `tools/audit_project.py`, `scripts/run_all.ps1`; `captures/cards_p15/`, `captures/p15_video_capture.log` (frames removed after encode).
- Preserved untouched: CRAFT source/assets, gears, Poly Haven assets, P0/P1 production runs, P0/P1 screenshots and 46.8 s video, P0/P1 reports' historical results and old tests' intent.
