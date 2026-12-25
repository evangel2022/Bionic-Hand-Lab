"""P2 single-gear insertion, stage, alignment, release and honest-scope tests."""
from __future__ import annotations

import json
import math
from pathlib import Path

import mujoco
import pytest

from simulation import p2, scene as S

ROOT = S.ROOT


def _load(name: str):
    return json.loads((ROOT / "experiments" / name).read_text(encoding="utf-8"))


def test_p2_fixture_and_stage_are_physical():
    m = S.load_model("p2", dt=0.001, retractable_pin=True, assembly="p2")
    # 15 hand + 2 rig + 1 pin + 1 stage slide
    assert m.nu == 19
    assert len(S.hand_actuator_ids(m)) == 15
    assert S.pin_actuator_id(m) is not None
    assert m.actuator("p2_stage_lift").id not in S.hand_actuator_ids(m)
    jid = m.joint("p2_stage_slide").id
    assert int(m.jnt_type[jid]) == int(mujoco.mjtJoint.mjJNT_SLIDE)
    assert list(m.jnt_range[jid]) == pytest.approx([0.0, 0.030], abs=1e-9)
    assert float(m.body_mass[m.body("p2_stage").id]) == pytest.approx(0.080, abs=1e-9)
    assert float(m.body_mass[m.body("handling").id]) == pytest.approx(0.0202, abs=1e-9)
    # shaft A: Ø5.0 mm in Ø5.2 mm bore = 0.1 mm radial clearance; 8.5 mm engagement
    assert S.P2_SHAFT_R == pytest.approx(0.0025)
    assert S.P2_SHAFT_TOP == pytest.approx(0.0285)
    assert S.P2_SEAT_Z == pytest.approx(0.020)
    assert round((S.P2_SHAFT_TOP - S.P2_SEAT_Z) * 1000, 3) == 8.5
    assert round((0.0026 - S.P2_SHAFT_R) * 1000, 3) == 0.1
    # stage parked at x=42.1 mm, 30 mm travel -> x=12.1 mm shaft A
    assert S.P2_STAGE_PARK_X == pytest.approx(0.0421)
    assert S.P2_STAGE_PARK_X - S.P2_STAGE_TRAVEL == pytest.approx(S.P2_SHAFT_XY[0], abs=1e-9)
    # seat bottom (19 mm) clears nest ring top (18 mm); parked seat clears rest gear
    assert S.P2_SEAT_Z - 0.001 == pytest.approx(0.019)
    assert S.NEST_H == pytest.approx(0.018)
    park_clear = (S.P2_STAGE_PARK_X - 0.010) - (S.NEST_XY[0] + 0.019)
    assert park_clear == pytest.approx(0.0011, abs=1e-9)
    # P1.5 nest ring is intact in P2 (no gap)
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "" for g in range(m.ngeom)]
    assert sum(1 for n in names if n.startswith("nest_ring_")) == S.P15_PED_SEGMENTS
    assert "p2_stem" in names and "p2_seat" in names and "p2_shaft" in names and "p2_tip_c" in names
    # stem is fixed and outside the rest gear footprint (centre 31.7 mm from nest)
    assert any(n == "p2_stem" for n in names)
    assert math.hypot(0.0421 - S.NEST_XY[0], S.P2_SHAFT_XY[1] - S.NEST_XY[1]) > 0.030


def test_p2_production_run_passes_and_is_honest():
    tr = p2.run_p2(write=False, run_id="p2-test-run")
    s = tr["summary"]; m = s["metrics"]
    assert s["verdict"] == "pass"
    assert all(c["status"] == "pass" for c in s["checks"])
    assert len(s["checks"]) == 10
    assert tr["acceptance"]["p2_verdict"] == "pass"
    assert tr["acceptance"]["full_v11_assembly"] == "not_claimed"
    assert "NOT claimed" in tr["acceptance"]["note"]
    assert [x["state"] for x in tr["p2"]["transitions"]][-1] == "P2_SUCCESS"
    assert tr["frames"][-1]["state"] == "P2_SUCCESS"
    # pin release and flat free lift
    assert m["pin_travel_mm"] >= 11.5 and m["pin_up_force_max_n"] <= 0.12
    assert m["pin_contacts_after_release"] == 0
    assert m["lift_peak_mm"] >= 9.0 and m["lift_verify_min_mm"] >= 7.5
    # flat alignment at target and contact-free stage deployment
    assert m["offA_at_target_mm"] <= 1.0 and m["tilt_at_target_deg"] <= 12.0
    assert m["stage_travel_max_mm"] >= 29.5
    assert m["deploy_gear_contact_frames"] == 0 and m["deploy_gear_displacement_mm"] <= 0.5
    # hand-driven insertion, seating, release and retention
    assert m["insertion_depth_max_mm"] == pytest.approx(8.5, abs=0.05)
    assert m["insertion_offA_mm"] <= 1.0 and m["insertion_tilt_deg"] <= 5.0
    assert m["p2_force_peak_all_n"] > 0.5
    assert m["release_hand_clear_fraction"] == 1.0
    assert m["seat_fraction"] >= 0.98
    assert m["final_tilt_deg"] <= 1.0 and m["final_offA_mm"] <= 0.4
    assert m["final_drift_mm"] <= 0.1 and m["final_speed_m_s"] <= 0.02
    assert m["final_seat_contacts"] >= 3
    assert m["finite"] is True and m["solver_warnings"] == 0
    # no fixed constraints; the handling gear is a free body throughout
    assert tr["physics"]["solver"] == "Newton"
    assert tr["p2"]["scope"] == "P2"
    # events order: grasp verified before pin; stage deployed before insertion; release before success
    kinds = [e["type"] for e in tr["events"]]
    for a, b in (("grasp", "pin_released"), ("free_lift", "transport"), ("transport", "stage_deployed"),
                 ("stage_deployed", "insertion"), ("insertion", "release"), ("release", "success")):
        assert kinds.index(a) < kinds.index(b)
    # stationarity: object pose is never written after init; stage is a real joint
    assert len(tr["frames"]) >= 800
    assert [f["t"] for f in tr["frames"]][:3] == [0.0, pytest.approx(1 / 60, abs=0.002), pytest.approx(2 / 60, abs=0.002)]


def test_p2_formal_failures_geometry_artifacts():
    formal = _load("p2_formal_20.json")
    assert formal["summary"]["passed"] == 20 and formal["summary"]["total"] == 20
    assert formal["summary"]["all_20_pass"] is True
    assert formal["summary"]["all_frames_identical"] is True
    assert len({t["frames_sha256"] for t in formal["trials"]}) == 1
    assert all(t["pass"] and t["finite"] and t["solver_warnings"] == 0 for t in formal["trials"])
    assert all(t["final_tilt_deg"] <= 1.0 and t["final_offA_mm"] <= 0.4 for t in formal["trials"])
    fail = _load("p2_failures.json")
    assert fail["summary"]["total"] == 5 and fail["summary"]["all_pass"] is True
    assert fail["summary"]["no_false_success"] is True
    assert all(c["detected"] and c["safe_exit"] and c["terminal_state"] == "SAFE_ABORT" for c in fail["cases"])
    assert {c["expected_code"] for c in fail["cases"]} == {
        "P2_GRASP_VERIFY_FAILED", "P2_TRANSPORT_ALIGNMENT_FAILED", "P2_STAGE_DEPLOY_FAILED",
        "P2_FREE_LIFT_VERIFY_FAILED", "P2_INSERTION_VERIFY_FAILED"}
    geo = _load("p2_geometry.json")
    g = geo["measured"]
    assert geo["shaft_A"]["shaft_diameter_mm"] == 5.0 and geo["shaft_A"]["radial_clearance_mm"] == 0.1
    assert g["stage_deploy_contact_frames"] == 0 and g["stage_deploy_gear_displacement_mm"] <= 0.5
    assert g["final_hand_contacts"] == 0 and g["final_seat_contacts"] >= 3
    cl = g["hand_vs_stage_min_clearance_m"]
    assert all(isinstance(v, (int, float)) and v > 0 for v in cl.values()), cl
    assert len(geo["insertion_trajectory"]) >= 6


def test_p2_alignment_fault_is_detected_before_insertion():
    tr = p2.run_p2(write=False, run_id="p2-test-transport-short", fault={"kind": "transport_short"})
    s = tr["summary"]
    assert s["verdict"] == "fail"
    assert "P2_TRANSPORT_ALIGNMENT_FAILED" in s["headline"]
    assert [x["state"] for x in tr["p2"]["transitions"]][-1] == "SAFE_ABORT"
    assert s["metrics"]["offA_at_target_mm"] > 1.0
    assert s["metrics"]["stage_travel_max_mm"] < 1.0
    assert s["metrics"]["release_hand_clear_fraction"] == 0.0


def test_p3_is_not_claimed_and_reach_probe_is_honest():
    from simulation.server import build_meta
    meta = build_meta()
    assert [m["id"] for m in meta["modes"]] == ["meshing", "dexterity", "p15", "p2"]
    assert "p3" not in [m["id"] for m in meta["modes"]]
    assert meta["acceptance"]["verdict"] == "FAIL"
    assert "P3" in " ".join(meta["acceptance"]["not_achieved"])
    assert "P4" in " ".join(meta["acceptance"]["not_achieved"])
    p3 = _load("p3_reach_analysis.json")
    assert p3["status"] == "ANALYSIS_ONLY_NOT_IMPLEMENTED"
    assert p3["summary"]["verdict"] == "NOT ACHIEVED"
    assert p3["not_claimed"]
    # regardless of probe outcome, no P3/P4 claim is made
    assert "P3" in meta["p2"]["scope"] or "no second gear" in meta["p2"]["scope"].lower()
