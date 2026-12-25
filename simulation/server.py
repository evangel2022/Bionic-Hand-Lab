"""Bionic Hand Lab — local FastAPI server.

Start:  .venv\\Scripts\\python.exe -m simulation.server
Open:   http://127.0.0.1:8765
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"
WEB_DIST = ROOT / "web" / "dist"
ANIM_DIST = ROOT / "animation" / "dist"
EXPERIMENTS = ROOT / "experiments"

app = FastAPI(title="Bionic Hand Lab", version=__version__, docs_url="/api/docs", redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

if ASSETS.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS)), name="assets")
if DOCS.exists():
    app.mount("/docs", StaticFiles(directory=str(DOCS)), name="docs")
if WEB_DIST.exists():
    app.mount("/web", StaticFiles(directory=str(WEB_DIST), html=True), name="web-dist")
if ANIM_DIST.exists():
    # P3-ANIMATION is an independent preset-animation product. Additive route only;
    # the four legacy modes, API and P1.5/P2 assets are unchanged.
    app.mount("/animation", StaticFiles(directory=str(ANIM_DIST), html=True), name="animation-dist")


def _load(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def latest(mode: str) -> dict | None:
    return _load(RUNS / f"latest_{mode}.json")


def build_meta() -> dict:
    mesh = latest("meshing")
    dex = latest("dexterity")
    p15tr = latest("p15")
    p2tr = latest("p2")
    study = _load(EXPERIMENTS / "timestep_study.json") or {"rows": []}
    formal = _load(EXPERIMENTS / "p15_formal_20.json") or {}
    failures = _load(EXPERIMENTS / "p15_failures.json") or {}
    geom = _load(EXPERIMENTS / "p15_geometry.json") or {}
    p2formal = _load(EXPERIMENTS / "p2_formal_20.json") or {}
    p2failures = _load(EXPERIMENTS / "p2_failures.json") or {}
    p2geom = _load(EXPERIMENTS / "p2_geometry.json") or {}
    mm = mesh["summary"]["metrics"] if mesh else {}
    dm = dex["summary"]["metrics"] if dex else {}
    pm = p15tr["summary"]["metrics"] if p15tr else {}
    p2m = p2tr["summary"]["metrics"] if p2tr else {}
    p15ok = bool(p15tr and p15tr["summary"]["verdict"] == "pass")
    fs = formal.get("summary", {})
    fl = failures.get("summary", {})
    p15_verdict = "PASS" if p15ok and fs.get("all_20_pass") and fl.get("all_pass") else "FAIL"
    p2ok = bool(p2tr and p2tr["summary"]["verdict"] == "pass")
    p2fs = p2formal.get("summary", {})
    p2fl = p2failures.get("summary", {})
    p2_verdict = "PASS" if p2ok and p2fs.get("all_20_pass") and p2fl.get("all_pass") else "FAIL"

    acceptance = {
        "verdict": "FAIL",
        "scope": "Full V1.1 end-to-end hand-only gear assembly",
        "headline": "P1.5 + P2 PASS; P3/P4 and full V1.1 assembly not achieved",
        "p15_verdict": p15_verdict,
        "p2_verdict": p2_verdict,
        "p2_scope": "P2 single-gear insertion: flat free lift -> shaft alignment -> hand-driven lowering -> seating -> release -> independent retention",
        "p15_scope": "P1.5 fixture geometry recovery: verified grasp -> real pin retraction -> hand-only free lift -> free transport hold",
        "summary": (
            "P0/P1 fixed-centre transmission (ratio "
            f"{mm.get('ratio_measured', float('nan')):.6f}, {mm.get('ratio_error_pct', float('nan')):.4f}% error) and the P0/P1 "
            f"arbor-guided hand lift (peak {dm.get('lift_peak_mm', float('nan')):.1f} mm) remain recorded and unchanged. "
            "P1.5 adds a user-authorized retractable locating pin: after VERIFY_GRASP the pin retracts 12 mm with max upward "
            f"force {pm.get('pin_up_force_max_n', float('nan')):.3f} N; the hand alone lifts the gear to {pm.get('lift_peak_mm', float('nan')):.1f} mm "
            f"and holds it free in the fixed transfer zone (mean {pm.get('lift_hold_mean_mm', float('nan')):.1f} mm, target distance "
            f"<= {pm.get('target_distance_max_mm', float('nan')):.1f} mm, {fs.get('passed', '—')}/{fs.get('total', '—')} formal trials). "
            "P2 extends this to single-gear shaft insertion: a flat grasp carries the gear over shaft A, a 30 mm horizontal stage deploys contact-free, the hand lowers it onto a Ø5.0 mm tapered shaft " 
            f"(8.50 mm engagement, final offA {p2m.get('final_offA_mm', float('nan')):.2f} mm, axis tilt {p2m.get('final_tilt_deg', float('nan')):.2f} deg, hand clear, {p2fs.get('passed', '—')}/{p2fs.get('total', '—')} formal trials). "
            "Second-gear assembly (P3), real hand-driven meshing (P4), locking and full V1.1 remain not achieved."
        ),
        "passed": [
            "P0 professional assets: CRAFT Hand (MIT) + 6 Poly Haven models, workshop HDRI, metal PBR set (CC0) with SHA-256 provenance; 45-item visual gallery.",
            "Parametric 17T/31T involute gears: m=2, α=20°, a=48.000 mm, 96 convex collision pieces, geometric audit and collision study.",
            "CRAFT hand mechanical audit: 20 hinges = 15 active + 5 coupled passive; corrected tip sites and 25 collision primitives; 20/20 structural tests.",
            f"Gear-meshing transmission: ratio {mm.get('ratio_measured', float('nan')):.6f} vs −0.548387 ({mm.get('ratio_error_pct', float('nan')):.4f}% error); opposite rotation; no solver warnings at 1 ms.",
            "Timestep study at 0.5 / 1.0 / 2.0 ms: all stable, ratio error ≤0.005%.",
            f"P0/P1 hand contact grasp + arbor-guided lift: peak {dm.get('lift_peak_mm', float('nan')):.2f} mm, hold mean {dm.get('lift_hold_mean_mm', float('nan')):.2f} mm (preserved historical run; pin did not clear).",
            "P1.5 retractable locating pin: real 30 g body on a Z slide joint, 12 mm travel, top 28 → 16 mm (2 mm below the hub bottom at rest), annular guide bore with 1.2 mm radial clearance.",
            f"P1.5 grasp-gated release: VERIFY_GRASP passes on measured contact/force/lift; pin retracts only afterwards; max upward pin force {pm.get('pin_up_force_max_n', float('nan')):.3f} N and gear rise during retract {pm.get('gear_rise_during_retract_mm', float('nan')):+.2f} mm.",
            f"P1.5 hand-only free lift: peak {pm.get('lift_peak_mm', float('nan')):.2f} mm; free clearance min {pm.get('free_clearance_min_mm', float('nan')):.2f} mm; 0 nest/pin/table contacts in verify window.",
            f"P1.5 free transport: {pm.get('horizontal_offset_at_lift_mm', float('nan')):.1f} mm horizontal shift, target distance max {pm.get('target_distance_max_mm', float('nan')):.2f} mm, hold contact {100 * pm.get('hold_contact_fraction', 0):.0f}%, max gear speed {pm.get('hold_max_gear_speed_m_s', float('nan')):.4f} m/s.",
            f"P1.5 formal repeatability: {fs.get('passed', '—')}/{fs.get('total', '—')} trials pass, identical parameters/controller, all frame hashes identical (deterministic).",
            f"P1.5 failure handling: {fl.get('detected', '—')}/{fl.get('total', '—')} injected faults detected; all exit SAFE_ABORT with no false success (grasp, pin retract, abnormal pin contact, lift, transport grip loss).",
            f"P2 single-gear insertion: P2.5 pin release inherited; flat free lift peak {p2m.get('lift_peak_mm', float('nan')):.2f} mm; target offset {p2m.get('offA_at_target_mm', float('nan')):.2f} mm at tilt {p2m.get('tilt_at_target_deg', float('nan')):.2f} deg.",
            f"P2 alignment/stage: shaft A at (12.1, 68.1) mm, Ø5.0 mm shaft in Ø5.2 mm bore (0.1 mm radial clearance); 30 mm horizontal stage deploys contact-free; gear displacement {p2m.get('deploy_gear_displacement_mm', float('nan')):.2f} mm.",
            f"P2 insertion/seating/release: {p2m.get('insertion_depth_max_mm', float('nan')):.2f} mm engagement; final offA {p2m.get('final_offA_mm', float('nan')):.2f} mm, axis tilt {p2m.get('final_tilt_deg', float('nan')):.2f} deg, hand clear {100*p2m.get('release_hand_clear_fraction', 0):.0f}%, drift {p2m.get('final_drift_mm', float('nan')):.3f} mm over 1.5 s.",
            f"P2 repeatability/faults: {p2fs.get('passed', '—')}/{p2fs.get('total', '—')} formal trials; {p2fl.get('detected', '—')}/{p2fl.get('total', '—')} injected faults detected, all SAFE_ABORT, no false success.",
            "Reproducible local pipeline: deterministic MuJoCo runs → trajectory JSON → Three.js playback; tests and run logs included.",
        ],
        "not_achieved": [
            "P3: second-gear (31T) grasp, transport, phase alignment and insertion at shaft B 48 mm from A — not achieved.",
            "P4: real hand-driven meshing/transmission after two-gear assembly — not achieved; only the independent P0/P1 fixed-centre rig transmission is verified.",
            "Mechanical locking / retention feature.",
            "Hand-driven meshing and transmission: the verified transmission is a fixed-centre test rig with a drive servo.",
            "20/20 full V1.1 assembly repeatability, insertion/lock recovery, and a complete V1.1 assembly demo video.",
            "Any hardware validation; P2 is simulated on a single shaft with a low-friction pin interface and a passive/deployable fixture; no hardware prototype.",
            "Full V1.1 acceptance verdict is FAIL (not PASS / PASS_WITH_RESERVATIONS).",
        ],
        "verdict_definition": "Overall V1.1 §16 is FAIL / PARTIAL milestone: P1.5 and P2 PASS their scopes, but P3 second-gear assembly, P4 hand-driven meshing and full V1.1 chain are not achieved. Final project verdict: PARTIAL.",
        "report_path": "/docs/ACCEPTANCE_REPORT.md",
        "physics_report_path": "/docs/P0_PHYSICS_REPORT.md",
        "p15_report_path": "/docs/P1_5_REPORT.md",
        "evidence": {
            "meshing_run": mesh["run_id"] if mesh else None,
            "dexterity_run": dex["run_id"] if dex else None,
            "p15_run": p15tr["run_id"] if p15tr else None,
            "p2_run": p2tr["run_id"] if p2tr else None,
            "ratio_measured": mm.get("ratio_measured"),
            "ratio_error_pct": mm.get("ratio_error_pct"),
            "lift_peak_mm": dm.get("lift_peak_mm"),
            "lift_hold_mean_mm": dm.get("lift_hold_mean_mm"),
            "p15_lift_peak_mm": pm.get("lift_peak_mm"),
            "p15_hold_mean_mm": pm.get("lift_hold_mean_mm"),
            "p2_insertion_depth_mm": p2m.get("insertion_depth_max_mm"),
            "p2_final_offA_mm": p2m.get("final_offA_mm"),
        },
    }
    experiments = []
    if study.get("rows"):
        experiments.append({
            "name": "Timestep study · fixed-centre gear pair",
            "note": study.get("conclusion", ""),
            "rows": [
                {"dt_ms": r["dt_ms"], "ratio_measured": r["ratio_measured"], "ratio_error_pct": r["ratio_error_pct"],
                 "max_force_n": r["max_contact_force_n"], "penetration_mm": r["max_penetration_mm"],
                 "contact_fraction": r["contact_fraction"], "stable": r["finite"] and r["solver_warnings"] == 0}
                for r in study["rows"]
            ],
        })
    modes = [
        {"id": "meshing", "label": "Transmission Verification", "kicker": "Gear Meshing Test Rig",
         "description": "A velocity-servoed 17T gear drives a free 31T gear on fixed centres 48.000 mm apart. The ratio is estimated from recorded angles, not from commanded values.",
         "verdict": mesh["summary"]["verdict"] if mesh else "pending"},
        {"id": "dexterity", "label": "Hand Dexterity Test", "kicker": "Contact Grasp & Arbor-Guided Lift",
         "description": "Historical P0/P1 run: the CRAFT five-finger hand closes pads around a 17T gear on a fixed pin, lifts it and returns it. The pin never clears; free transport is not achieved. Preserved as recorded evidence.",
         "verdict": dex["summary"]["verdict"] if dex else "pending"},
        {"id": "p15", "label": "P1.5 · Retractable Pin", "kicker": "Fixture Recovery · Free Lift & Transfer",
         "description": "User-authorized fixture change: after a verified thumb-back grasp the locating pin physically retracts 12 mm; the hand alone lifts the gear clear and carries it to the fixed transfer zone for a stable free hold.",
         "verdict": p15tr["summary"]["verdict"] if p15tr else "pending"},
        {"id": "p2", "label": "P2 · Single-Gear Insertion", "kicker": "Alignment · Insertion · Seating · Release",
         "description": "Flat free transport to shaft A, contact-free 30 mm stage deployment, hand-driven lowering onto a Ø5.0 mm tapered shaft (8.5 mm engagement), seating, finger release and independent retention.",
         "verdict": p2tr["summary"]["verdict"] if p2tr else "pending"},
    ]
    p15_meta = {
        "available": p15tr is not None,
        "verdict": p15_verdict,
        "scope": "Retractable locating pin -> hand-only free lift -> free transport hold (no insertion / second gear / lock)",
        "headline": p15tr["summary"]["headline"] if p15tr else "P1.5 run not found",
        "run_id": p15tr["run_id"] if p15tr else None,
        "duration_s": p15tr["duration_s"] if p15tr else None,
        "metrics": pm,
        "checks": p15tr["summary"]["checks"] if p15tr else [],
        "states": p15tr["p15"]["states"] if p15tr else [],
        "transitions": p15tr["p15"]["transitions"] if p15tr else [],
        "fixture": p15tr["p15"]["fixture"] if p15tr else {},
        "target_region": p15tr["acceptance"]["target_region"] if p15tr else None,
        "formal": {"passed": fs.get("passed"), "total": fs.get("total"), "success_rate": fs.get("success_rate"),
                   "all_20_pass": fs.get("all_20_pass"), "all_frames_identical": fs.get("all_frames_identical"),
                   "trials": formal.get("trials", [])},
        "failures": {"summary": fl,
                     "cases": [{"id": c["id"], "label": c["label"], "detected": c["detected"],
                                "terminal_state": c["terminal_state"], "failure_reason": c["failure_reason"],
                                "pin_travel_mm": c["pin_travel_mm"], "pass": c["pass"]}
                               for c in failures.get("cases", [])]},
        "geometry": {"before": geom.get("before_p15"), "after": geom.get("after_p15"),
                     "measured": geom.get("measured_on_production_run"), "hand_vs_fixture_m": geom.get("hand_vs_fixture_min_clearance_m")},
        "video_path": "/docs/media/p15-demo.mp4",
        "poster_path": "/docs/media/p15-poster.jpg",
        "report_path": "/docs/P1_5_REPORT.md",
    }
    p2_meta = {
        "available": p2tr is not None,
        "verdict": p2_verdict,
        "scope": "P2 single-gear precision placement/insertion on shaft A (no second gear, phase, lock or hand-driven meshing)",
        "headline": p2tr["summary"]["headline"] if p2tr else "P2 run not found",
        "run_id": p2tr["run_id"] if p2tr else None,
        "duration_s": p2tr["duration_s"] if p2tr else None,
        "metrics": p2m,
        "checks": p2tr["summary"]["checks"] if p2tr else [],
        "states": p2tr["p2"]["states"] if p2tr else [],
        "transitions": p2tr["p2"]["transitions"] if p2tr else [],
        "fixture": p2tr["p2"]["fixture"] if p2tr else {},
        "stage": p2tr["p2"]["stage"] if p2tr else {},
        "formal": {"passed": p2fs.get("passed"), "total": p2fs.get("total"), "success_rate": p2fs.get("success_rate"),
                   "all_20_pass": p2fs.get("all_20_pass"), "all_frames_identical": p2fs.get("all_frames_identical"),
                   "trials": p2formal.get("trials", [])},
        "failures": {"summary": p2fl, "cases": [{"id": c["id"], "label": c["label"], "detected": c["detected"],
                                                 "terminal_state": c["terminal_state"], "failure_reason": c["failure_reason"],
                                                 "pass": c["pass"]} for c in p2failures.get("cases", [])]},
        "geometry": p2geom.get("measured", {}),
        "video_path": "/docs/media/p2-demo.mp4",
        "poster_path": "/docs/media/p2-poster.jpg",
        "report_path": "/docs/P2_REPORT.md",
    }
    return {
        "app": {"name": "Bionic Hand Lab", "tagline": "Precision Dexterous Gear Assembly", "version": __version__,
                "engine": f"MuJoCo {__import__('mujoco').__version__}", "project": "V1.1 · P2 single-gear insertion (PARTIAL)"},
        "modes": modes,
        "acceptance": acceptance,
        "p15": p15_meta,
        "p2": p2_meta,
        "experiments": experiments,
        "links": [
            {"label": "P2 Demo Video", "href": "/docs/media/p2-demo.mp4"},
            {"label": "P2 Report", "href": "/docs/P2_REPORT.md"},
            {"label": "P1.5 Demo Video", "href": "/docs/media/p15-demo.mp4"},
            {"label": "P1.5 Report", "href": "/docs/P1_5_REPORT.md"},
            {"label": "P0/P1 Demo Video (46.8 s)", "href": "/docs/media/bionic-hand-lab-demo.mp4"},
            {"label": "Acceptance Report", "href": "/docs/ACCEPTANCE_REPORT.md"},
            {"label": "Physics Report", "href": "/docs/P0_PHYSICS_REPORT.md"},
            {"label": "Visual Quality Report", "href": "/docs/VISUAL_QUALITY_REPORT.md"},
            {"label": "Asset Selection", "href": "/docs/ASSET_SELECTION_REPORT.md"},
            {"label": "Gear Geometry Audit", "href": "/docs/GEAR_GEOMETRY_AUDIT.md"},
            {"label": "Asset Gallery", "href": "/assets/gallery/index.html"},
            {"label": "Run index", "href": "/api/runs"},
        ],
        "attribution": "CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven assets (CC0) · gears generated parametrically in-house · MuJoCo 3.8.1",
        "disclaimer": "P1.5 and P2 PASS their scopes (retractable pin, free lift/transport, single-gear insertion/release/retention). P3 second-gear assembly, P4 hand-driven meshing, locking and full V1.1 assembly are NOT achieved — final verdict PARTIAL.",
    }


@app.get("/api/health")
def health() -> dict:
    import mujoco
    return {"ok": True, "mujoco": mujoco.__version__, "version": __version__,
            "runs": {m: bool(latest(m)) for m in ("meshing", "dexterity", "p15", "p2")}}


@app.get("/api/meta")
def meta() -> Any:
    return JSONResponse(build_meta())


@app.get("/api/trajectory")
def trajectory(mode: str = Query("meshing", pattern="^(meshing|dexterity|p15|p2)$")) -> Any:
    traj = latest(mode)
    if traj is None:
        raise HTTPException(status_code=404, detail=f"No recorded trajectory for mode '{mode}'. Run python -m simulation.runner / simulation.p15 / simulation.p2")
    return JSONResponse(traj)


@app.get("/api/runs")
def runs() -> Any:
    idx = _load(RUNS / "index.json")
    if idx is None:
        raise HTTPException(status_code=404, detail="No runs recorded")
    return JSONResponse(idx)


@app.get("/api/acceptance")
def acceptance() -> Any:
    return JSONResponse(build_meta()["acceptance"])


@app.get("/")
def index() -> Any:
    idx = WEB_DIST / "index.html"
    if idx.exists():
        return FileResponse(idx)
    return JSONResponse({
        "message": "Bionic Hand Lab backend is running, but web/dist/index.html is missing. Build the UI with `npm run build` in web/.",
        "api": ["/api/health", "/api/meta", "/api/trajectory?mode=meshing", "/api/trajectory?mode=dexterity", "/api/trajectory?mode=p15"],
    })


@app.get("/{full_path:path}")
def spa_fallback(full_path: str) -> Any:
    if full_path.startswith("api/") or full_path.startswith("assets/") or full_path.startswith("docs/"):
        raise HTTPException(status_code=404)
    candidate = WEB_DIST / full_path
    if candidate.is_file():
        return FileResponse(candidate)
    idx = WEB_DIST / "index.html"
    if idx.exists():
        return FileResponse(idx)
    raise HTTPException(status_code=404, detail="Not found")


def main() -> None:
    import uvicorn
    port = int(os.environ.get("BHL_PORT", "8765"))
    uvicorn.run("simulation.server:app", host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    main()
