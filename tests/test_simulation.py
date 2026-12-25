"""Physics / acceptance-integrity tests for the Bionic Hand Lab P0/P1 workcell."""
from __future__ import annotations

import json
import math

import mujoco
import numpy as np
import pytest

from simulation import scene as S
from simulation import runner
from simulation import planner


def test_workcell_structure():
    m = S.load_model("meshing")
    assert m.nq == 29  # 20 hand + 2 rig hinges + 7 free handling gear
    assert m.nu == 17  # 15 hand + velocity servo + load motor
    assert m.body("handling").id > 0
    assert m.body("rig_drive").id > 0 and m.body("rig_driven").id > 0
    names = {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(m.njnt)}
    assert {"rig_drive_joint", "rig_driven_joint"}.issubset(names)
    assert sum(n.startswith("index_") for n in names) == 4
    assert sum(n.startswith("thumb_") for n in names) == 4


def test_rig_is_clear_of_hand_at_park_pose():
    """Regression: thumb used to graze the 31T rig gear, corrupting contact forces."""
    m = S.load_model("meshing")
    S.setup_model(m)
    d = mujoco.MjData(m)
    S.set_hand_ctrl(m, d, S.HAND_INIT)
    S.set_motor(m, d, 0.0, 0.0)
    mujoco.mj_forward(m, d)
    rig_body_ids = {m.body("rig_drive").id, m.body("rig_driven").id}
    for _ in range(1200):
        mujoco.mj_step(m, d)
        for ci in range(d.ncon):
            c = d.contact[ci]
            b1, b2 = int(m.geom_bodyid[c.geom1]), int(m.geom_bodyid[c.geom2])
            if (b1 in rig_body_ids) != (b2 in rig_body_ids):
                raise AssertionError("rig gear contacted non-rig body: "
                                     f"{mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b1)} vs "
                                     f"{mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b2)}")


def test_transmission_ratio_and_stability():
    traj = runner.run_meshing(dt=0.001, duration=7.5, write=False)
    s = traj["summary"]
    assert s["verdict"] == "pass"
    m = s["metrics"]
    assert abs(m["ratio_measured"] - (-17.0 / 31.0)) / (17.0 / 31.0) * 100 < 0.05
    assert m["ratio_measured"] < 0
    assert m["solver_warnings"] == 0
    assert m["contact_fraction"] > 0.05
    assert len(traj["frames"]) > 400


def test_dexterity_is_honestly_partial():
    traj = runner.run_dexterity(write=False)
    s = traj["summary"]
    assert s["verdict"] == "partial"
    m = s["metrics"]
    assert m["lift_peak_mm"] >= 5.0
    assert m["lift_hold_mean_mm"] >= 5.0
    assert m["hold_contact_fraction"] == 1.0
    assert m["final_seat_offset_mm"] < 2.0
    # truthful limitation: at peak lift the hub is still below the locating-pin top
    assert m["pin_clearance_at_peak_mm"] < 0.0
    checks = {c["id"]: c["status"] for c in s["checks"]}
    assert checks["free_lift"] == "not_achieved"
    assert checks["transport"] == "not_achieved"
    assert traj["acceptance"]["full_v11_assembly"] == "not_claimed"
    assert len(traj["frames"]) > 400
    # The V1.1 task plan must stop at the free-lift guard using measured physics state.
    ev = planner.evaluate_dexterity_run(traj)
    assert ev["reached_stage"] == "recover"
    assert ev["actions"][-1]["state"] == "failed"
    assert ev["actions"][-1]["recover_to"] == "grasp"
    assert "no reorient/align/insert/mesh/lock/verify stage was executed" in ev["honest_conclusion"]
    ids = [s.id for s in planner.FULL_ASSEMBLY_STAGES]
    assert ids == ["approach", "grasp", "lift", "reorient", "align", "insert", "mesh", "lock", "verify", "recover", "complete"]
    for s in planner.FULL_ASSEMBLY_STAGES:
        assert s.execute and s.success and s.failure and s.recover and s.timeout_s > 0


def test_timestep_study_all_stable():
    p = S.ROOT / "experiments" / "timestep_study.json"
    assert p.exists(), "run python -m simulation.timestep_study first"
    import json
    doc = json.loads(p.read_text(encoding="utf-8"))
    rows = {r["dt_ms"]: r for r in doc["rows"]}
    assert {0.5, 1.0, 2.0}.issubset(rows)
    for dt_ms, r in rows.items():
        assert r["finite"] and r["solver_warnings"] == 0
        assert abs(r["ratio_measured"] - (-17.0 / 31.0)) / (17.0 / 31.0) * 100 < 0.05
    exp = S.ROOT / "experiments" / "experimental_study.json"
    assert exp.exists(), "run python -m simulation.experimental_study first"
    ed = json.loads(exp.read_text(encoding="utf-8"))
    assert len(ed["meshing_load_sweep"]) == 3
    assert all(r["verdict"] == "pass" for r in ed["meshing_load_sweep"])
    assert len(ed["hand_sweeps"]) >= 13
    assert all(r["verdict"] == "partial" for r in ed["hand_sweeps"])
    assert all(r["pin_clearance_at_peak_mm"] < 0 for r in ed["hand_sweeps"])
    fl = S.ROOT / "experiments" / "free_lift_attempt.json"
    assert fl.exists(), "run python -m simulation.free_lift_study first"
    fld = json.loads(fl.read_text(encoding="utf-8"))
    assert fld["summary"]["free_lift_candidates"] == 0
    assert fld["summary"]["best_pin_clearance_mm"] < 0


def test_full_assembly_is_not_falsely_claimed():
    """Acceptance integrity: no artifact may advertise a full hand-only assembly as passed."""
    traj = runner.run_meshing(dt=0.001, duration=5.5, write=False)
    assert traj["acceptance"]["full_v11_assembly"] == "not_claimed"
    assert "not claim hand-only assembly" in traj["acceptance"]["note"]
    traj = runner.run_dexterity(write=False)
    assert traj["acceptance"]["full_v11_assembly"] == "not_claimed"
    assert "No free lift, shaft insertion" in traj["acceptance"]["note"]
    # Controller-fault recovery is demonstrated only for the dexterity grasp/lift test.
    rec_path = S.ROOT / "experiments" / "recovery_study.json"
    assert rec_path.exists(), "run python -m simulation.recovery_study first"
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    assert rec["detection"]["failed"] is True
    assert rec["detection"]["planner_action"]["code"] == "timeout"
    assert rec["recovery_action"]["state"] == "recovered"
    assert rec["attempt_1"]["lift_peak_mm"] < 1.0
    assert rec["recovery"]["lift_hold_mean_mm"] >= 5.0
    assert rec["recovery"]["hold_contact_fraction"] >= 0.9
    assert "NOT full-assembly failure recovery" in rec["scope_note"]
    # Synthetic guards verify transition logic only; they are not physical evidence.
    m = {"pre_grasp_reached": True, "unintended_contact": False, "stable_contact": True,
         "hold_contact_fraction": 1.0, "pin_clearance_mm": 3.0, "still_held": True,
         "yaw_target_deg": 30.0, "yaw_error_deg": 0.5, "over_shaft": True, "xy_error_mm": 0.1,
         "insert_depth_mm": 9.0, "insert_force_n": 5.0, "on_shaft": True, "second_gear_seated": True,
         "center_distance_mm": 48.01, "tooth_contact": True, "phase_error_deg": 0.4,
         "lock_engaged": True, "gear_retained": True, "ratio_measured": -0.5484,
         "ratio_error_pct": 0.01, "hand_clear": True, "recovered": True, "assembly_complete": True,
         "ratio_ok": True}
    pl = planner.TaskPlanner(); pl.start()
    seen = []
    for _ in range(len(planner.FULL_ASSEMBLY_STAGES)):
        stage = pl.current
        action = pl.observe(stage, m, 0.5)
        seen.append(stage)
        assert action["state"] == "passed"
        if not action.get("go_to"):
            break
        pl.current = action["go_to"]; pl.state[pl.current].status = "active"
    assert seen == [s.id for s in planner.FULL_ASSEMBLY_STAGES]
    assert pl.current == "complete"
