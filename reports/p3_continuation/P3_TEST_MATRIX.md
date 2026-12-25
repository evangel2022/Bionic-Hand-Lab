# P3 Test Matrix & Regression Evidence

**Author:** Lei Meng · evangel2022@163.com · 2026-12-25  
**Scope:** P3 continuation (R1/R2) plus protected P0/P1/P1.5/P2 baseline.

## 1. Automated tests

`pytest tests -q` → **67 passed** (20 warnings, all upstream deprecation warnings).

| Suite | Count | What it protects |
|---|---:|---|
| `tests/test_gear_geometry.py` | 21 | Gear tooth counts, radii, phase, contact ratio, determinism, collision gaps |
| `tests/test_hand_structure.py` | 20 | Hand DOF, thumb range, tips, proxies, presets |
| `tests/test_simulation.py` | 6 | Scene structure, rig clearance, historical ratio/lift, honest claims |
| `tests/test_api.py` | 5 | Health, meta, 4 modes (meshing/dexterity/p15/p2), trajectories, assets/runs |
| `tests/test_p15.py` | 7 | P1.5 retractable pin, free lift/transport, 20/20, 5 faults, geometry |
| `tests/test_p2.py` | 5 | P2 fixture/stage, production pass, 20/20, 5 faults, alignment fault, P3 not claimed |
| `tests/test_p3.py` | 3 | P3.1 experimental geometry; current R2 layout (N2=(48,88), B=(60.1,68.1), 0°, 48.000 mm; C-wall; no rest support); R1/R2 evidence & blocked verdict; P2 artifacts untouched |

No P3 production pass is asserted anywhere. `tests/test_p3.py` asserts the negative R1/R2 evidence and that no P3 mode/claim exists in `/api/meta`.

## 2. P3 acceptance matrix

| Requirement | Status | Evidence |
|---|---|---|
| R1 workspace/geometry feasibility | **DONE — INFEASIBLE_WITH_CURRENT_HARDWARE** | 15,000-config map; 96–107 rim centres, 334 hub centres; `r1_summary.json`, figures |
| R1 systematic strategy analysis | **DONE** | R1 report §3: rim, hub, tooth-space, 3/4-pad, encirclement, layouts, heights; 0 usable |
| R1 hierarchical automatic search | **DONE** | 15k kinematic sample → 13 layouts → 71 candidates → MuJoCo dynamic screen; thresholds frozen in `r1_thresholds.json` |
| R2 pose/fixture joint optimisation | **DONE — INFEASIBLE / NOT_READY** | Controlled none/posts/C-wall comparison; no free flat lift |
| Stable five-finger 31T grasp | **FAIL / NOT ACHIEVED** | 0 usable; only loose free hold far from B, 19° |
| Fixture-free lift | **FAIL / NOT ACHIEVED** | no guide mode satisfies guide contacts=0 with flat hand-only hold |
| Free transport to B | **NOT EXECUTED** | no viable grasp/lift |
| Phase alignment / hand-driven insertion / seating / release | **NOT EXECUTED** | R3 not entered |
| Independent retention / real meshing | **NOT EXECUTED** | — |
| P3 formal 20/20 | **NOT RUN** | no pass claim |
| P3 formal 5/5 fault study | **NOT RUN** | R1/R2 failures are diagnostics only |
| P3 UI mode / telemetry / video | **NOT DELIVERED** | four-mode UI unchanged; no fabricated P3 mode |
| P3-R1/R2 reports & evidence | **DELIVERED** | `docs/P3_R1_...`, `P3_R2_...`, `reports/p3_continuation/` |
| P3 verdict | **BLOCKED** | `P3_FINAL_ACCEPTANCE_REPORT.md` |

## 3. Protected baseline regression

| Check | Result |
|---|---|
| P1.5 model/config | unchanged (nq 30 / nu 18; P1.5 tests 7/7) |
| P2 model/config | `assembly="p2"` path unchanged; no P3 guide/wall objects in P2 model |
| P2 production regression | `p2.run_p2(write=False)` → **pass**, frame hash `acee4ddc8204396f9c0a2df9465596df6ffb2400bcbd771e26c7297e8bef44bf`, matches formal artifact |
| P2 formal 20/20 artifact | untouched; `experiments/p2_formal_20.json` SHA-256 `6803c95cef6e6b41f785baf62c48d506a525776bb35777de90ebd3f182b79d68` |
| P2 failures 5/5 artifact | untouched; SHA-256 `58bbfe3db63f00fecf260b9921399de01179aaca3810b26d8ef809754957b4ef` |
| P2 original release zip | unchanged SHA-256 `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a` |
| P0/P1/P1.5 runs & media | untouched; P1.5 20/20/5/5 artifacts retained |
| Four-mode UI | frozen P2 build retained (`web/dist/index.html` `d8652779…`, `index-B4tjb2Vu.js`); no P3 edit |

Full hashes: `reports/p3_continuation/baseline/p2_baseline_hashes.json`; new P3 manifest: `reports/p3_continuation/P3_SHA256_MANIFEST.txt`.
