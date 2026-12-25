# Git Change Inventory — P2–P4 work (uncommitted)

**Date:** 2026-12-25 (Asia/Shanghai)  
**Author:** Lei Meng · evangel2022@163.com  
**Repository:** `Bionic-Hand-Lab` (working tree)  
**Remote configured:** `https://github.com/evangel2022/Bionic-Hand-Lab.git` (returned HTTP 404 when checked earlier; not published)

## 1. Git state — no commit / tag / push / Release performed

- `git log --oneline` → `fatal: your current branch 'master' does not have any commits yet`
- `git ls-files` → empty (0 tracked files)
- `git status --porcelain` → **17 untracked entries** (top-level directories + root files), no staged/modified tracked files:

```
?? .gitignore
?? LICENSE
?? NOTICE
?? README.md
?? README.zh-CN.md
?? assets/
?? captures/
?? docs/
?? experiments/
?? requirements-video.txt
?? requirements.txt
?? runs/
?? scripts/
?? simulation/
?? tests/
?? tools/
?? web/
```

- No branch switch, reset, rebase, stash, tag, push, remote change or GitHub Release was issued. All work is on disk and uncommitted; publication remains the user's decision.

## 2. P2 changes (relative to the P1.5 working state)

### Modified

| File | Change |
|---|---|
| `simulation/scene.py` | P2 constants + optional `assembly="p2"` fixture: shaft A (12.1, 68.1) mm, seat (top 20 mm), tapered Ø5.0 mm shaft / 1.4→2.0→2.5 mm stepped tip (top 28.5 mm), fixed stem, 80 g horizontal stage on an X slide with position servo; no P2 bodies when `assembly=None`; P1.5 model untouched |
| `simulation/__init__.py` | Version `0.3.0-p2` |
| `simulation/server.py` | Fourth mode `p2`; `meta.p2`; `/api/trajectory?mode=p2`; P2 links/reports; top-level acceptance remains FAIL, headline PARTIAL (P1.5+P2 PASS, P3/P4 not achieved) |
| `tests/test_api.py` | 4 modes; P2 meta/trajectory checks; full V1.1 not claimed |
| `scripts/run_all.ps1` | Adds P2 production/geometry/formal/failures + P3 reach probe |
| `tools/audit_project.py` | P2/P3/P4 docs, P2 data/code/tests, bilingual README/NOTICE/licences; honesty flags |
| `README.md` | Rewritten for P2/PARTIAL status, bilingual link, author, P2 evidence, honest P3/P4 gaps |
| `docs/ACCEPTANCE_REPORT.md` | P1.5 report preserved; top update points to final V1.1 acceptance |
| `docs/CONTROL_ARCHITECTURE.md` | P2 11-state note; P3/P4 not implemented |
| `docs/DATA_CONTRACT.md` | P2 mode/trajectory/frame field extension |
| `docs/EXPERIMENT_LOG.md` | P2 run/study note; historical runs unchanged |
| `docs/VISUAL_QUALITY_REPORT.md` | P2 UI update note |
| `runs/index.json` | Adds P2 production run + keeps historical entries |
| `docs/media/README.md` | P2 media list + SHA-256 |
| `web/src/*`, `web/dist/*`, `web/public/*` | P2 mode, stage/shaft visualisation, telemetry/charts, P2 evidence, rebuilt dist; P0/P1/P1.5 preserved |

### Added

| Path | Purpose |
|---|---|
| `simulation/p2.py` | P2 11-state production runner / trajectory |
| `simulation/p2_formal.py` | P2 formal 20-trial repeatability |
| `simulation/p2_failures.py` | P2 5 fault-injection cases |
| `simulation/p2_geometry.py` | P2 alignment/insertion/clearance analysis |
| `simulation/p3_reach.py` | P3.0 kinematic reach probe (**analysis only**) |
| `simulation/scene.py` (P3.1, experimental) | `assembly="p3"/"p4"` block: free `handling2` 31T, elevated nest2 + `pin2_retract` (Ø5.8 mm), shaft B at 48.000 mm (20°), 42 mm `p3_stage_lift`; P2/P1.5 XML unchanged (P2 frame hash regression `acee4ddc…` matches formal) |
| `tests/test_p2.py` | 5 P2 tests (fixture/stage, production, formal/failures/geometry, alignment fault, P3 not claimed) |
| `experiments/p2_formal_20.json`, `p2_formal_20.csv` | 20/20, deterministic |
| `experiments/p2_failures.json` | 5/5 detected, SAFE_ABORT |
| `experiments/p2_geometry.json` | shaft/stage geometry, insertion trajectory, clearances |
| `experiments/p3_reach_analysis.json`, `experiments/p3_workspace_pads.npy` | P3 coarse probe and input samples |
| `experiments/p3_grasp_ik.json`, `p3_grasp_search.json`, `p3_hub_ik.json`, `p3_hub_dyn.json`, `p3_scene_attempts.json`, `p3_angle_sensitivity.json`, `p3_pin2_sensitivity.json`, `p3_partial_close.json`; `tools/p3_grasp_ik.py`, `p3_grasp_search.py`, `p3_hub_ik.py`, `p3_hub_dyn.py`, `p3_partial_close.py`, `make_p3_attempts.py`, `make_p3_angle_note.py`, `make_p3_pin2_note.py`; `tests/test_p3.py` | P3.1/P3.2 31T grasp/lift screening: 0 robust grasps; B-angle, pin2, partial-close and cross-process sensitivity; experimental scene only, no P3 run |
| `runs/p2-20261225-201808/` (`trajectory.json`, `metrics.json`, `run.log`), `runs/latest_p2.json` | P2 production run |
| `docs/P2_REPORT.md`, `docs/P3_REPORT.md`, `docs/P4_REPORT.md` | P2 report; P3/P4 not-achieved reports |
| `docs/V1_1_FINAL_ACCEPTANCE.md` | Final PARTIAL verdict, requirement matrix, change inventory |
| `docs/PHYSICS_AUTHENTICITY_REPORT.md`, `docs/FAULT_RECOVERY_REPORT.md`, `docs/ROBUSTNESS_REPORT.md` | Authenticity, fault handling, repeatability |
| `docs/THIRD_PARTY_LICENSES.md`, `NOTICE`, `README.zh-CN.md`, `docs/RELEASE_NOTES_v0.3.0-p2.md`, `docs/GIT_CHANGES.md` | Licences/notices, Chinese README, release notes, this file |
| `tools/capture_p2.cjs`, `tools/encode_p2_video.py`, `tools/make_p2_cards.py`, `tools/patch_p2_*.py`/prototypes under `tools/` | P2 UI capture/cards/video-encode; design/prototype scripts (not production) |
| `docs/media/p2-demo.mp4`, `p2-poster.jpg`, `p2-*.png` | P2 media (see `docs/media/README.md`) |
| `release/Bionic-Hand-Lab-v0.3.0-p2.zip`, `release/README.md`, `release/SHA256SUMS.txt`, root `SHA256SUMS.txt` | Local release candidate + manifests (not uploaded) |

### Preserved, not modified in substance

- `simulation/p15*.py`, `simulation/runner.py`, `simulation/planner.py`, `simulation/timestep_study.py`, `simulation/free_lift_study.py`, `simulation/recovery_study.py`, `simulation/experimental_study.py`, `simulation/analyze_runs.py`; all P0/P1/P1.5 run directories and `latest_meshing/latest_dexterity/latest_p15`; `experiments/p15_*`, historical sweeps/studies; P0/P1/P1.5 screenshots, videos, reports and their hashes. P1.5 production/formal/failure artifacts were **not re-run/replaced**; its 20/20, formal hashes and frozen `0.2.0-p15` capture remain.
- Asset payload under `assets/` (CRAFT hand, gears, Poly Haven, gallery) untouched; gear mass/inertia/collision unchanged.

## 3. What was NOT done

- No P3 implementation (no 31T free body / second nest / pin / shaft B / phase / lock / P3 runs).
- No P4 hand-driven meshing run or state machine.
- No P3/P4/V1.1 UI modes or full V1.1 video.
- No git commit/tag/push/Release; no remote repair/publication.
- No hardware validation.
