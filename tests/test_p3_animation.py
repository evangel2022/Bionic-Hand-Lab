"""P3-ANIMATION product guards.

These tests verify the independent preset-animation deliverable and preserve the
distinction from the MuJoCo P1.5/P2 results and the P3-R1..R4 BLOCKED verdict.
They do not claim that the animation is a physics experiment.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from simulation import scene as S

ROOT = S.ROOT
ANIM = ROOT / "animation"
REP = ROOT / "reports" / "p3_animation"


def test_animation_build_and_source_present():
    idx = ANIM / "dist" / "index.html"
    assert idx.exists(), "animation/dist/index.html missing - run the Vite build"
    html = idx.read_text(encoding="utf-8")
    assert "P3-ANIMATION" in html and "/animation/app/" in html
    app_dir = ANIM / "dist" / "app"
    assert any(p.name.startswith("index-") and p.suffix == ".js" for p in app_dir.glob("*"))
    assert any(p.name.startswith("three-") and p.suffix == ".js" for p in app_dir.glob("*"))
    assert (ANIM / "src" / "choreography.js").exists()
    assert (ANIM / "src" / "stage.js").exists()
    assert (ANIM / "src" / "main.js").exists()
    # the choreography timeline must explicitly say it is preset, not physics
    src = (ANIM / "src" / "choreography.js").read_text(encoding="utf-8")
    assert "NOT A PHYSICS EXPERIMENT" in src and "preset-animation" in src


def test_choreography_node_tests_pass():
    r = subprocess.run(
        ["node", "--test", str(ANIM / "tests" / "choreography.test.mjs")],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    assert r.returncode == 0, r.stdout[-1200:] + "\n" + r.stderr[-800:]
    assert "pass 13" in r.stdout and "fail 0" in r.stdout


def test_animation_geometry_penetration_and_baseline_evidence():
    # gear mesh clearance computed from real collision tooth STLs
    mesh = json.loads((ANIM / "evidence" / "gear_mesh_check.json").read_text(encoding="utf-8"))
    g = mesh["animation_samples"]
    assert len(g) >= 10
    assert all(row["minClearanceMm"] > 0 for row in g), "tooth overlap in animation mesh samples"
    assert min(row["minClearanceMm"] for row in g) > 0.05
    assert mesh["reference"]["wrongHalfPitch_y31_5.806deg_minClearanceMm"] < -1.0
    assert mesh["reference"]["correctPhase_y17_0_y31_0_minClearanceMm"] > 0.05
    # MuJoCo collision diagnostic: no gross interpenetration; no hand-17T collision at grasp/approach
    pen = json.loads((ANIM / "evidence" / "penetration_diagnostic.json").read_text(encoding="utf-8"))
    assert pen["samples"] == 289
    assert pen["max_hand31_penetration_mm"] <= 3.0
    assert pen["max_hand17_penetration_mm"] <= 0.6
    rows = pen["rows"]
    assert all(r["hand31"] == 0 and r["hand17"] == 0 for r in rows if r["t"] < 4.0), "hand touches gear before approach"
    assert all(r["hand17"] == 0 for r in rows if 8.75 <= r["t"] <= 12.5), "hand collides with 17T during grasp"
    assert all(r["hand31"] == 0 and r["hand17"] == 0 for r in rows if r["t"] >= 48.0), "hand/gear contact after release"
    # P2 formal + release baseline must remain untouched
    p2zip = ROOT / "release" / "Bionic-Hand-Lab-v0.3.0-p2.zip"
    assert hashlib.sha256(p2zip.read_bytes()).hexdigest() == "f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a"
    r2zip = ROOT / "reports" / "p3_continuation" / "release" / "Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip"
    assert hashlib.sha256(r2zip.read_bytes()).hexdigest() == "ab5732ec08bfbc29087a3c6048b38b33176b783ae0e1d3ce57299e717a63c19a"
    r4zip = ROOT / "reports" / "p3_r4" / "release" / "Bionic-Hand-Lab-v0.3.0-p3r4-blocked.zip"
    assert hashlib.sha256(r4zip.read_bytes()).hexdigest() == "be73ba1391cf20044ecaa8f1f347fd04ff8be95531e40a368ecdc961e8ad9786"


def test_animation_route_and_legacy_surface():
    from fastapi.testclient import TestClient
    from simulation.server import app
    c = TestClient(app)
    r = c.get("/animation/")
    assert r.status_code == 200 and "P3-ANIMATION" in r.text
    r2 = c.get("/")
    assert r2.status_code == 200 and "Bionic Hand Lab" in r2.text
    # legacy four modes remain; no P3 physics mode/claim is introduced
    meta = c.get("/api/meta").json()
    assert [m["id"] for m in meta["modes"]] == ["meshing", "dexterity", "p15", "p2"]
    assert meta["acceptance"]["verdict"] == "FAIL"

    # P3-ANIMATION UI regression evidence (Playwright run separately; must pass)
    ui = json.loads((REP / "ui_regression.json").read_text(encoding="utf-8"))
    assert ui["failed"] == 0 and ui["passed"] >= 45 and ui["total"] == ui["passed"]
    assert ui["consoleErrors"] == []
