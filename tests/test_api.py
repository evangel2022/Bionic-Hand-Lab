"""API / artifact contract tests (FastAPI TestClient; no running server needed)."""
from __future__ import annotations

from fastapi.testclient import TestClient

from simulation.server import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True and j["mujoco"] == "3.8.1"
    assert j["runs"]["meshing"] and j["runs"]["dexterity"] and j["runs"]["p15"] and j["runs"]["p2"]


def test_meta_honest_acceptance():
    r = client.get("/api/meta")
    assert r.status_code == 200
    j = r.json()
    assert j["acceptance"]["verdict"] == "FAIL"
    assert j["acceptance"]["p15_verdict"] == "PASS"
    assert len(j["modes"]) == 4
    assert {m["id"] for m in j["modes"]} == {"meshing", "dexterity", "p15", "p2"}
    assert j["acceptance"]["not_achieved"]
    assert "not achieved" in j["acceptance"]["headline"].lower()
    assert j["experiments"] and len(j["experiments"][0]["rows"]) == 3
    assert any(l["href"].endswith("ACCEPTANCE_REPORT.md") for l in j["links"])
    p = j["p15"]
    assert p["verdict"] == "PASS" and p["available"] is True
    assert p["formal"]["passed"] == 20 and p["formal"]["total"] == 20 and p["formal"]["all_20_pass"] is True
    assert p["failures"]["summary"]["all_pass"] is True and p["failures"]["summary"]["total"] == 5
    assert len(p["checks"]) >= 10 and len(p["states"]) == 11
    assert p["report_path"].endswith("P1_5_REPORT.md")
    assert j["modes"][2]["verdict"] == "pass"
    p2 = j["p2"]
    assert j["acceptance"]["p2_verdict"] == "PASS"
    assert p2["verdict"] == "PASS" and p2["available"] is True
    assert p2["formal"]["passed"] == 20 and p2["formal"]["total"] == 20 and p2["formal"]["all_20_pass"] is True
    assert p2["failures"]["summary"]["all_pass"] is True and p2["failures"]["summary"]["total"] == 5
    assert len(p2["checks"]) == 10 and len(p2["states"]) == 11
    assert p2["report_path"].endswith("P2_REPORT.md")
    assert j["modes"][3]["verdict"] == "pass"
    # full V1.1 is still not claimed
    assert "P3" in " ".join(j["acceptance"]["not_achieved"])


def test_trajectories_contract():
    for mode, verdict in (("meshing", "pass"), ("dexterity", "partial"), ("p15", "pass"), ("p2", "pass")):
        r = client.get("/api/trajectory", params={"mode": mode})
        assert r.status_code == 200
        t = r.json()
        assert t["schema"] == "bhl.trajectory.v1"
        assert t["mode"] == mode
        assert t["summary"]["verdict"] == verdict
        assert len(t["frames"]) > 400
        assert len(t["stages"]) >= 4
        assert t["camera_presets"]
        f0 = t["frames"][0]
        assert len(f0["hand_qpos"]) == 20
        assert set(f0["gears"]) == {"rig_drive", "rig_driven", "handling"}
        for g in f0["gears"].values():
            assert len(g["p"]) == 3 and len(g["q"]) == 4
        assert "metrics" in f0 and "lift_mm" in f0["metrics"]
        # 60 fps-ish sampling
        ts = [f["t"] for f in t["frames"]]
        assert ts[0] == 0.0 and ts[-1] <= t["duration_s"] + 1e-6
        assert 50 <= len(t["frames"]) / t["duration_s"] <= 70
        if mode == "p15":
            assert len(t["stages"]) == 11
            assert t["p15"]["fixture"]["pin_travel_mm"] == 12.0
            assert t["frames"][-1]["state"] == "P1.5_SUCCESS"
            assert t["acceptance"]["full_v11_assembly"] == "not_claimed"
            assert "pin" in t["frames"][0] and "pin_clearance_mm" in t["frames"][0]
        if mode == "p2":
            assert len(t["stages"]) == 11
            assert t["frames"][-1]["state"] == "P2_SUCCESS"
            assert t["acceptance"]["p2_verdict"] == "pass"
            assert t["acceptance"]["full_v11_assembly"] == "not_claimed"
            assert "stage" in t["frames"][0] and "insertion_depth_mm" in t["frames"][0]
            assert t["p2"]["fixture"]["top_z_mm"] == 28.5
            assert t["frames"][-1]["seated"] is True and t["frames"][-1]["hand_ncon"] == 0


def test_assets_and_runs_served():
    r = client.get("/assets/manifest.json")
    assert r.status_code == 200 and r.json()["schema"]
    r = client.get("/assets/gears/gear_z17.glb")
    assert r.status_code == 200 and len(r.content) > 500_000
    r = client.get("/assets/hand/web/hand_rig.glb")
    assert r.status_code == 200 and len(r.content) > 5_000_000
    r = client.get("/api/runs")
    assert r.status_code == 200 and len(r.json()["runs"]) >= 3


def test_invalid_mode_rejected():
    r = client.get("/api/trajectory", params={"mode": "assembly"})
    assert r.status_code == 422
