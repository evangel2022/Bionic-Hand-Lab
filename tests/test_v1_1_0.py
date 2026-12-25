"""Bionic Hand Lab v1.1.0 showcase release guards.

Product/release invariants only. The P1.5/P2 physics results and P3-R1..R4
BLOCKED research record remain authoritative (and are preserved separately).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

from simulation import scene as S

ROOT = S.ROOT
REP = ROOT / "reports" / "v1_1_0"
DOCS = ROOT / "docs"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def test_v1_1_docs_media_and_preserved_artifacts():
    for name in [
        "V1_1_0_ACCEPTANCE_REPORT.md", "V1_1_0_CHANGELOG.md", "V1_1_0_INSTALL_AND_USER_GUIDE.md",
        "V1_1_0_TECHNICAL_NOTES.md", "V1_1_0_TEST_REPORT.md", "V1_1_0_LICENSE_AUDIT.md",
        "V1_1_0_VIDEO_SCRIPT.md", "THIRD_PARTY_LICENSES.md",
    ]:
        assert (DOCS / name).exists() and (DOCS / name).stat().st_size > 500, name
    vm = json.loads((REP / "video" / "video_manifest.json").read_text(encoding="utf-8"))
    v = ROOT / vm["file"]
    assert v.exists()
    assert (vm["width"], vm["height"], vm["fps"], vm["duration_s"]) == (1920, 1080, 30, 79.0)
    assert _sha(v) == vm["sha256"] and v.stat().st_size == vm["bytes"]
    assert _sha(ROOT / "docs/media/p3-animation-v1.1.0.mp4") == vm["sha256"]
    for lang in ("en", "zh"):
        srt = ROOT / f"docs/media/p3-animation-v1.1.0-{lang}.srt"
        assert srt.exists() and "-->" in srt.read_text(encoding="utf-8")
    for name in ["p3-animation-v1.1.0-poster.png", "v1_1_0_hero.png", "v1_1_0_grasp.png", "v1_1_0_mesh.png", "v1_1_0_promo_final.png"]:
        assert (ROOT / "docs/media" / name).stat().st_size > 100_000, name
    # v1.1.0 screenshots: 12 product stages + 6 promo + about, 1920x1080
    man = json.loads((REP / "screenshot_manifest.json").read_text(encoding="utf-8"))
    assert man["width"] == 1920 and man["height"] == 1080 and len(man["shots"]) >= 18
    assert all((ROOT / s["file"]).exists() for s in man["shots"])
    # historical artifacts untouched
    assert _sha(ROOT / "docs/media/p3-animation-demo.mp4") == "477b67192c85f9568fe2327cd5ed105db73cebc402217a891ce19742aa1fc7b4"
    assert _sha(ROOT / "reports/p3_animation/release/Bionic-Hand-Lab-P3-Animation-v1.0.0.zip") == "b623ef7fe40281e5b52e5988f7dc9c0633867b63bb9f61b6376533aefb38a340"
    assert _sha(ROOT / "release/Bionic-Hand-Lab-v0.3.0-p2.zip") == "f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a"
    assert _sha(ROOT / "reports/p3_continuation/release/Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip") == "ab5732ec08bfbc29087a3c6048b38b33176b783ae0e1d3ce57299e717a63c19a"
    assert _sha(ROOT / "reports/p3_r4/release/Bionic-Hand-Lab-v0.3.0-p3r4-blocked.zip") == "be73ba1391cf20044ecaa8f1f347fd04ff8be95531e40a368ecdc961e8ad9786"


def test_v1_1_node_suites_pass():
    r = subprocess.run(
        ["node", "--test", "animation/tests/choreography.test.mjs", "animation/tests/v1_1.test.mjs"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
    )
    assert r.returncode == 0, r.stdout[-1500:] + "\n" + r.stderr[-800:]
    assert "pass 20" in r.stdout and "fail 0" in r.stdout


def test_v1_1_ui_regression_60_passed_and_media():
    ui = json.loads((REP / "ui" / "ui_regression.json").read_text(encoding="utf-8"))
    assert ui["failed"] == 0 and ui["total"] == ui["passed"] and ui["passed"] >= 60, (ui["passed"], ui["total"], ui["failed"])
    assert ui["consoleErrors"] == []
    names = {r["name"] for r in ui["results"]}
    for needle in ["cinema", "dispose", "long-run", "1920×1080", "asset failure", "retry", "refresh"]:
        assert any(needle in n for n in names), needle
    # screenshots from the UI run + 1920 product shots
    assert (REP / "ui" / "screenshots" / "ui_1920x1080_lower_mesh.png").exists()
    assert (REP / "screenshots" / "ui_12_final_product.png").exists()


def test_v1_1_collision_improvement_and_physics_evidence():
    pen = json.loads((ROOT / "animation/evidence/penetration_diagnostic.json").read_text(encoding="utf-8"))
    assert pen["samples"] == 289
    assert pen["max_hand31_penetration_mm"] <= 2.86
    assert pen["max_hand17_penetration_mm"] <= 0.05, pen["max_hand17_penetration_mm"]
    assert all(r["pen17_mm"] <= 0.05 for r in pen["rows"])
    assert all(r["hand31"] == 0 and r["hand17"] == 0 for r in pen["rows"] if r["t"] >= 48.0)
    mesh = json.loads((ROOT / "animation/evidence/gear_mesh_check.json").read_text(encoding="utf-8"))
    assert all(r["minClearanceMm"] > 0.05 for r in mesh["animation_samples"])
    assert mesh["reference"]["wrongHalfPitch_y31_5.806deg_minClearanceMm"] < -1.0
    # P2 formal artifacts unchanged
    assert _sha(ROOT / "experiments/p2_formal_20.json") == "6803c95cef6e6b41f785baf62c48d506a525776bb35777de90ebd3f182b79d68"
    assert _sha(ROOT / "experiments/p2_failures.json") == "58bbfe3db63f00fecf260b9921399de01179aaca3810b26d8ef809754957b4ef"


def test_v1_1_consumer_release_package_and_service():
    zp = ROOT / "release" / "Bionic-Hand-Lab-v1.1.0.zip"
    assert zp.exists(), "v1.1.0 release zip missing"
    sha_file = ROOT / "release" / "Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt"
    assert sha_file.exists()
    lines = [l for l in sha_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert any(l.split()[0] == _sha(zp) and "Bionic-Hand-Lab-v1.1.0.zip" in l for l in lines)
    with zipfile.ZipFile(zp) as z:
        names = z.namelist()
        assert z.testzip() is None
        assert not any("/.venv/" in n or "/node_modules/" in n or "/reports/" in n or "/video_frames/" in n or "/tests/" in n or "/.git/" in n for n in names)
        for needle in ["README.md", "README.zh-CN.md", "LICENSE", "NOTICE", "scripts/quickstart.ps1", "animation/dist/index.html",
                       "web/dist/index.html", "simulation/server.py", "docs/media/p3-animation-v1.1.0.mp4",
                       "docs/V1_1_0_ACCEPTANCE_REPORT.md", "assets/gears/gear_z31.glb", "SHA256SUMS.txt"]:
            assert any(n.endswith(needle) for n in names), needle
        # no old release archives or caches in consumer package
        assert not any(n.endswith(".zip") and "SHA" not in n for n in names)
    from fastapi.testclient import TestClient
    from simulation.server import app
    c = TestClient(app)
    a = c.get("/animation/")
    assert a.status_code == 200 and "v1.1.0" in a.text and "P3-ANIMATION" in a.text
    r = c.get("/")
    assert r.status_code == 200 and "Bionic Hand Lab" in r.text
    meta = c.get("/api/meta").json()
    assert [m["id"] for m in meta["modes"]] == ["meshing", "dexterity", "p15", "p2"]
    assert meta["acceptance"]["verdict"] == "FAIL"
    assert c.get("/docs/V1_1_0_ACCEPTANCE_REPORT.md").status_code == 200
