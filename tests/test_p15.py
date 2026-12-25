"""P1.5 retractable locating pin, free lift, free transport and fault handling tests."""
from __future__ import annotations

import json
import math
from pathlib import Path

import mujoco
import pytest

from simulation import p15, scene as S

ROOT = S.ROOT


def _load(name: str):
    return json.loads((ROOT / "experiments" / name).read_text(encoding="utf-8"))


def test_p15_fixture_geometry_is_physical():
    m = S.load_model("p15", dt=0.001, retractable_pin=True)
    assert m.nu == 18  # 15 hand + 2 rig + 1 pin
    assert len(S.hand_actuator_ids(m)) == 15
    assert S.pin_actuator_id(m) is not None
    adr = S.pin_qpos_adr(m)
    assert adr is not None
    jid = m.joint("pin_slide").id
    assert int(m.jnt_type[jid]) == int(mujoco.mjtJoint.mjJNT_SLIDE)
    assert list(m.jnt_range[jid]) == pytest.approx([-0.012, 0.0], abs=1e-9)
    assert int(m.body("locating_pin").id) != 0  # real body, not a world geom
    assert float(m.body_mass[m.body("locating_pin").id]) == pytest.approx(0.030, abs=1e-9)
    # pin cylinder is on the pin body and has a low-friction priority contact
    gid = m.geom("locating_pin_geom").id
    assert int(m.geom_bodyid[gid]) == int(m.body("locating_pin").id)
    assert float(m.geom_friction[gid][0]) == pytest.approx(0.005, abs=1e-6)
    assert int(m.geom_priority[gid]) == 1
    # annular guide pedestal replaced the solid pedestal; no static nest_pin
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "" for g in range(m.ngeom)]
    assert "nest_pin" not in names
    assert "nest_pedestal" not in names
    assert sum(1 for n in names if n.startswith("nest_ring_")) == S.P15_PED_SEGMENTS
    # gear mass / inertia unchanged from P0/P1
    assert float(m.body_mass[m.body("handling").id]) == pytest.approx(0.0202, abs=1e-9)
    # geometry: 12 mm pin travel, 2 mm axial margin at rest, 1.2 mm guide clearance
    assert S.P15_PIN_TRAVEL == pytest.approx(0.012)
    assert S.NEST_PIN_TOP - S.P15_PIN_RETRACTED_TOP == pytest.approx(0.012)
    assert (S.HANDLING_Z - 0.007) - S.P15_PIN_RETRACTED_TOP == pytest.approx(0.002, abs=1e-9)
    assert S.P15_PED_INNER_R - S.NEST_PIN_R == pytest.approx(0.0012, abs=1e-9)
    assert 0.0026 - S.NEST_PIN_R == pytest.approx(0.0002, abs=1e-9)
    # pin never collides with the table at full retract
    assert S.P15_PIN_RETRACTED_Z - S.P15_PIN_HALF_LEN > 0.005


def test_p15_production_run_passes_and_is_honest():
    tr = p15.run_p15(write=False, run_id="p15-test-run")
    s = tr["summary"]
    m = s["metrics"]
    assert s["verdict"] == "pass"
    assert all(c["status"] == "pass" for c in s["checks"])
    assert tr["acceptance"]["p15_verdict"] == "pass"
    assert tr["acceptance"]["full_v11_assembly"] == "not_claimed"
    assert "NOT claimed" in tr["acceptance"]["note"]
    assert tr["p15"]["fixture"]["pin_friction_mu"] == 0.005
    assert tr["p15"]["fixture"]["gear_bore_diameter_mm"] == 5.2
    # grasp is verified before pin motion; pin fully retracts below the hub
    ev = tr["events"]
    grasp_ev = next(e for e in ev if e["label"].startswith("VERIFY_GRASP"))
    assert "PASS" in grasp_ev["label"]
    first_pin_motion = next(f["t"] for f in tr["frames"] if f["pin"]["travel_mm"] > 0.3)
    assert first_pin_motion > grasp_ev["t"] + 0.03
    assert m["pin_travel_mm"] >= 11.5
    assert m["pin_top_min_mm"] <= 16.1
    assert m["pin_contacts_after_release"] == 0
    # pin must not lift or drag the gear upward
    assert m["pin_up_force_max_n"] <= 0.12
    assert m["gear_rise_during_retract_mm"] <= 0.5
    # free hand-only lift and stable free hold in target region
    assert m["lift_peak_mm"] >= 10.0
    assert m["free_clearance_min_mm"] >= 2.0
    assert m["hold_contact_fraction"] == 1.0
    assert m["hold_free_fraction"] == 1.0
    assert m["hold_min_hand_force_n"] >= 1.0
    assert m["hold_max_gear_speed_m_s"] <= 0.08
    assert m["target_distance_max_mm"] <= 8.0
    assert m["horizontal_offset_at_lift_mm"] >= 8.0
    assert m["finite"] and m["solver_warnings"] == 0
    # state machine reached every state in order
    path = [x["state"] for x in tr["p15"]["transitions"]]
    expected = ["IDLE", "APPROACH", "GRASP", "VERIFY_GRASP", "RETRACT_LOCATING_PIN", "VERIFY_PIN_RELEASE",
                "LIFT", "VERIFY_FREE_CLEARANCE", "FREE_TRANSPORT", "VERIFY_TRANSPORT", "P1.5_SUCCESS"]
    assert path == expected
    # explicit scope honesty: no insertion is claimed in check text / acceptance
    assert "no insertion" in tr["acceptance"]["stage_scope"].lower()
    assert tr["frames"][-1]["state"] == "P1.5_SUCCESS"
    assert tr["frames"][-1]["nest_ncon"] == 0 and tr["frames"][-1]["pin_ncon"] == 0 and tr["frames"][-1]["table_ncon"] == 0


def test_p15_formal_20_trials_are_recorded():
    doc = _load("p15_formal_20.json")
    assert doc["summary"]["total"] == 20
    assert doc["summary"]["passed"] == 20
    assert doc["summary"]["all_20_pass"] is True
    assert doc["summary"]["success_rate"] == 1.0
    assert len(doc["trials"]) == 20
    assert all(t["pass"] and t["verdict"] == "pass" for t in doc["trials"])
    assert all(t["checks_all_pass"] and t["finite"] and t["solver_warnings"] == 0 for t in doc["trials"])
    assert all(t["pin_travel_mm"] >= 11.5 and t["gear_rise_during_retract_mm"] <= 0.5 for t in doc["trials"])
    assert all(t["pin_up_force_max_n"] <= 0.12 for t in doc["trials"])
    assert all(t["hold_contact_fraction"] == 1.0 and t["target_distance_max_mm"] <= 8.0 for t in doc["trials"])
    assert doc["summary"]["unique_frame_hashes"] == 1  # deterministic, same parameters
    assert (ROOT / "experiments" / "p15_formal_20.csv").exists()


def test_p15_failure_cases_detect_and_exit_safely():
    doc = _load("p15_failures.json")
    assert doc["summary"]["total"] == 5
    assert doc["summary"]["all_pass"] is True
    assert all(c["pass"] and c["detected"] and c["safe_exit"] and c["no_false_success"] for c in doc["cases"])
    assert all(c["terminal_state"] == "SAFE_ABORT" and c["verdict"] == "fail" for c in doc["cases"])
    by_id = {c["id"]: c for c in doc["cases"]}
    assert by_id["grasp_failure"]["pin_travel_mm"] < 0.5
    assert by_id["grasp_failure"]["retract_command_sent"] is False
    assert "NEVER commanded" in by_id["grasp_failure"]["failure_reason"]
    assert by_id["pin_retract_failure"]["pin_travel_mm"] < 0.5
    assert "PIN_RELEASE_VERIFY_FAILED" in by_id["pin_retract_failure"]["failure_reason"]
    assert "ABNORMAL_PIN_CONTACT" in by_id["abnormal_pin_contact"]["failure_reason"]
    assert "FREE_LIFT_VERIFY_FAILED" in by_id["lift_failure"]["failure_reason"]
    assert "TRANSPORT_GRIP_LOST" in by_id["transport_grip_loss"]["failure_reason"]
    assert "RECOVERY" in by_id["lift_failure"]["state_path"]
    assert "RECOVERY" in by_id["transport_grip_loss"]["state_path"]


def test_p15_grasp_failure_never_commands_pin():
    tr = p15.run_p15(write=False, run_id="p15-test-grasp-failure", fault={"kind": "grasp_low_gain", "kp": 0.1})
    assert tr["summary"]["verdict"] == "fail"
    assert tr["frames"][-1]["state"] == "SAFE_ABORT"
    assert min(f["pin"]["ctrl_mm"] for f in tr["frames"]) == pytest.approx(0.0, abs=1e-6)
    assert max(f["pin"]["travel_mm"] for f in tr["frames"]) < 0.5
    assert all(f["state"] != "LIFT" for f in tr["frames"])
    assert "GRASP_VERIFY_FAILED" in tr["summary"]["headline"]


def test_p15_pin_retract_failure_does_not_lift():
    tr = p15.run_p15(write=False, run_id="p15-test-pin-failure", fault={"kind": "pin_command_lost"})
    assert tr["summary"]["verdict"] == "fail"
    assert tr["frames"][-1]["state"] == "SAFE_ABORT"
    assert tr["summary"]["metrics"]["pin_travel_mm"] < 0.5
    assert "PIN_RELEASE_VERIFY_FAILED" in tr["summary"]["headline"]
    path = [x["state"] for x in tr["p15"]["transitions"]]
    assert "VERIFY_PIN_RELEASE" in path and "LIFT" not in path


def test_p15_geometry_report_matches_physical_run():
    g = _load("p15_geometry.json")
    assert g["source_run"].startswith("p15-")
    b, a, m = g["before_p15"], g["after_p15"], g["measured_on_production_run"]
    assert b["p0_p1_pin_clearance_at_peak_mm"] == pytest.approx(-1.45, abs=0.01)
    assert a["initial_radial_clearance_bore_minus_pin_mm"] == pytest.approx(0.2, abs=1e-6)
    assert a["pin_guide_radial_clearance_mm"] == pytest.approx(1.2, abs=1e-6)
    assert a["pin_top_retracted_mm"] == pytest.approx(16.0, abs=1e-6)
    assert a["pin_top_below_hub_bottom_at_rest_mm"] == pytest.approx(2.0, abs=1e-6)
    assert a["pin_retracted_span_z_mm"] == pytest.approx([6.0, 16.0], abs=1e-6)
    assert m["pin_travel_measured_mm"] >= 11.5
    assert m["pin_up_force_max_n"] <= 0.12
    assert m["pin_up_force_max_fraction_of_weight"] <= 0.25
    assert m["gear_rise_during_retract_mm"] <= 0.5
    assert m["pin_clearance_at_release_mm"] >= 2.0
    assert m["final_fixture_contacts"] == {"nest": 0, "pin": 0, "table": 0}
    assert m["final_hand_contacts"] >= 3
    clear = g["hand_vs_fixture_min_clearance_m"]
    assert all(isinstance(v, (int, float)) and v > 0.003 for v in clear.values()), clear
