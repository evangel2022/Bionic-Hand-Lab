"""P3.1 experimental scene geometry and honest not-achieved guards.

These tests protect the exploratory P3 scaffolding and its boundary claims. They
do NOT assert a P3 capability: no validated 31T grasp, transport, insertion,
phase alignment, seating or 20/20 exists.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import mujoco
import numpy as np
import pytest

from simulation import scene as S

ROOT = S.ROOT


def _load(name: str):
    return json.loads((ROOT / "experiments" / name).read_text(encoding="utf-8"))


def test_p3_experimental_geometry_and_pair_distance():
    m = S.load_model("p3", dt=0.001, retractable_pin=True, assembly="p3")
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "" for g in range(m.ngeom)]
    bodies = {m.body(b).name for b in range(m.nbody)}
    assert {"handling", "handling2", "locating_pin2", "p3_stage_b"} <= bodies
    assert "p2_stage" not in bodies  # P3 uses a fixed A seat/shaft; no stage A
    assert sum(1 for n in names if n.startswith("p3_nest2_ring_")) == S.P3_PED2_SEGMENTS
    # A + 48.000 mm along 0 deg = B; second shaft exactly 48 mm away
    assert math.dist(S.P2_SHAFT_XY, S.P3_SHAFT_B_XY) == pytest.approx(0.048, abs=1e-9)
    assert S.P3_SHAFT_B_XY[0] == pytest.approx(0.0601, abs=1e-5)
    assert S.P3_SHAFT_B_XY[1] == pytest.approx(0.0681, abs=1e-5)
    # 31T: 45.6 g free body; bore 6.2 mm, pin2 5.8 mm -> 0.2 mm radial clearance; 10 mm engagement
    assert float(m.body_mass[m.body("handling2").id]) == pytest.approx(0.0456, abs=1e-9)
    assert float(m.body_mass[m.body("handling").id]) == pytest.approx(0.0202, abs=1e-9)
    assert S.P3_PIN2_R == pytest.approx(0.0029)
    assert round((0.0031 - S.P3_PIN2_R) * 1000, 2) == 0.2
    assert round((S.P3_PIN2_BODY_Z + S.P3_PIN2_HALF_LEN) * 1000, 1) == 53.0
    assert round((S.P3_PIN2_BODY_Z - S.P3_PIN2_HALF_LEN) * 1000, 1) == 43.0
    # elevated nest: gear2 hub bottom 43 mm; gear A top ~34 mm => ~9 mm vertical clearance
    assert S.P3_NEST2_TOP == pytest.approx(0.043)
    assert S.P3_GEAR2_Z == pytest.approx(0.050)
    gear_a_top = 0.027 + 0.007
    gear2_bottom = S.P3_GEAR2_Z - 0.007
    assert gear2_bottom - gear_a_top >= 0.008
    # elevated nest reason: 31T tip radius 33 + 17T tip radius 19 = 52 mm > A-N2 distance
    assert math.dist(S.P2_SHAFT_XY, S.P3_NEST2_XY) < 0.052
    # stage B parked 42 mm right of B, on an X slide; 6.0 mm shaft / 6.2 mm bore / 8.5 mm engagement
    assert S.P3_STAGE_B_PARK_X - S.P3_SHAFT_B_XY[0] == pytest.approx(0.042, abs=1e-9)
    jid = m.joint("p3_stage_b_slide").id
    assert list(m.jnt_range[jid]) == pytest.approx([0.0, 0.042], abs=1e-9)
    assert round(2 * S.P3_SHAFT_R * 1000, 1) == 6.0
    assert round((S.P3_SHAFT_TOP - S.P3_SEAT_Z) * 1000, 1) == 8.5
    # P2 model must remain free of P3 objects and 31T handling body
    m2 = S.load_model("p2", dt=0.001, retractable_pin=True, assembly="p2")
    b2 = {m2.body(b).name for b in range(m2.nbody)}
    assert "handling2" not in b2 and "p3_stage_b" not in b2 and "locating_pin2" not in b2
    assert "p2_stage" in b2
    # R4 final experimental configuration: no guide wall/cage/collar in the default model.
    # (R2/R4 fixture variants remain reproducible via the documented constants/scripts.)
    assert S.P3_GUIDE_WALL is False and S.P3_GUIDE_CAGE is False and S.P3_COLLAR is False
    assert not any(n.startswith(("p3_guide_wall_", "p3_guide_post_", "p3_guide_arm_", "p3_collar_")) for n in names)


def test_p3_experimental_settle_is_stable_but_p3_not_claimed():
    m = S.load_model("p3", dt=0.001, retractable_pin=True, assembly="p3")
    S.setup_model(m)
    d = mujoco.MjData(m)
    ids = S.hand_actuator_ids(m)
    assert len(ids) == 15
    pa = S.pin_actuator_id(m); p2a = S.pin2_actuator_id(m); sb = S.p3_stage_actuator_id(m)
    assert pa is not None and p2a is not None and sb is not None
    S.set_hand_ctrl(m, d, S.HAND_INIT)
    d.ctrl[pa] = -S.P15_PIN_TRAVEL  # P1.5 pin near empty nest must be retracted in P3
    d.ctrl[p2a] = 0.0
    d.ctrl[sb] = 0.0
    S.set_motor(m, d, 0.0, 0.0)
    qa = S.pin_qpos_adr(m)
    d.qpos[qa] = -S.P15_PIN_TRAVEL
    mujoco.mj_forward(m, d)
    for _ in range(1000):
        mujoco.mj_step(m, d)
    ga = m.body("handling").id; gb = m.body("handling2").id
    pa_pos = np.array(d.xpos[ga]); pb_pos = np.array(d.xpos[gb])
    # no ejection at rest: A stays on shaft A; 31T stays on elevated nest2; stage parked
    assert np.linalg.norm(pa_pos[:2] - np.array(S.P2_SHAFT_XY)) < 0.001
    assert abs(pa_pos[2] - 0.027) < 0.001
    assert np.linalg.norm(pb_pos[:2] - np.array(S.P3_NEST2_XY)) < 0.002
    assert abs(pb_pos[2] - S.P3_GEAR2_Z) < 0.0015
    assert float(d.qpos[S.p3_stage_qpos_adr(m)]) < 0.001
    assert np.isfinite(d.qpos).all()
    # at rest the guide wall must not touch or support the 31T gear
    guide_contacts = []
    for ci in range(d.ncon):
        ct = d.contact[ci]
        b1, b2 = int(m.geom_bodyid[ct.geom1]), int(m.geom_bodyid[ct.geom2])
        if gb not in (b1, b2):
            continue
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, ct.geom2 if b1 == gb else ct.geom1) or ""
        if nm.startswith("p3_guide"):
            guide_contacts.append(nm)
    assert guide_contacts == []
    # documented P3 experiments are negative evidence only
    att = _load("p3_scene_attempts.json")
    assert att["status"] == "EXPERIMENTAL_NOT_ACHIEVED" and att["verdict"] == "P3 NOT ACHIEVED"
    assert att["attempts"]["rim_ik_broad_dynamic"]["ok"] == 0
    assert att["attempts"]["hub_ik"]["ok"] == 0
    assert att["scene_support"]["A_B_distance_mm"] == 48.0
    assert "p3_angle_sensitivity" in json.dumps(att) or _load("p3_angle_sensitivity.json")["results"]
    pin = _load("p3_pin2_sensitivity.json")
    assert "cross_process_bistability" in pin
    # server exposes no P3 mode / claim
    from simulation.server import build_meta
    meta = build_meta()
    assert [x["id"] for x in meta["modes"]] == ["meshing", "dexterity", "p15", "p2"]
    assert meta["acceptance"]["verdict"] == "FAIL"
    assert any("P3" in s for s in meta["acceptance"]["not_achieved"])
    # R4 direct collision-geometry finding & BLOCKED evidence
    geo = json.loads((ROOT / "reports" / "p3_r4" / "experiments" / "gear_collision_extents.json").read_text(encoding="utf-8"))
    assert geo["z31"]["ring_global_r_mm"] == [3.13, 28.5]
    assert geo["z31"]["ring_z_mm"] == [-7.0, 7.0]
    assert geo["z31"]["tooth_global_r_mm"] == [28.5, 33.0]
    r4 = json.loads((ROOT / "reports" / "p3_r4" / "experiments" / "r4_summary.json").read_text(encoding="utf-8"))
    assert r4["verdict"] == "P3-R4 BLOCKED (C)"
    assert r4["R4A"]["diametric_candidates"] == 75 and r4["R4A"]["diametric_ok"] == 0
    assert r4["R4A"]["gate1"] == "FAIL" and r4["R4C"]["pin_sweep_ok"] == 0
    assert r4["R4C"]["collar_invalid"]["collar_contact_points"] > 0
    assert r4["R4D"]["status"] == "NOT EXECUTED"
    assert r4["P3R3"]["executed"] is False and r4["P3R3"]["formal_20_20"] == "not run"


def test_p3_r1_r2_evidence_and_blocked_verdict():
    base = ROOT / "reports" / "p3_continuation" / "experiments"
    def j(n): return json.loads((base / n).read_text(encoding="utf-8"))
    r1 = j("r1_summary.json"); th = j("r1_thresholds.json"); ml = j("multi_layout_screen.json")
    fc = j("r2_fixture_comparison.json")
    assert r1["r1_conclusion"] == "INFEASIBLE_WITH_CURRENT_HARDWARE"
    assert r1["workspace"]["samples"] == 15000
    assert r1["dynamic"]["layouts"] == 13 and r1["dynamic"]["candidates_screened"] == 71
    assert len(ml) == 71
    assert r1["dynamic"]["ok_by_loose_criteria"] == 1
    assert r1["dynamic"]["usable_for_assembly"] == 0
    assert th["dynamic_success_criteria"]["guide_contacts_at_lift"] == 0
    assert th["stricter_transportability_for_usable"]["distance_to_B_mm_max"] == 12
    modes = fc["modes"]
    assert set(modes) == {"none", "posts", "cwall"}
    # no passive guide mode gives a free flat lift: guide contacts remain / wedging
    assert len(modes["cwall"]["after_retract"]["guide"]) >= 1
    assert len(modes["cwall"]["lifts"][1]["guide"]) >= 1
    assert modes["none"]["after_retract"]["stats"]["tilt"] > 30
    assert fc["conclusion"].startswith("INFEASIBLE_WITH_CURRENT_HARDWARE")
    # P2 20/20 and 5/5 baseline artifacts remain untouched
    p2 = _load("p2_formal_20.json"); p2f = _load("p2_failures.json")
    assert p2["summary"]["passed"] == 20 and p2["summary"]["all_frames_identical"] is True
    assert p2f["summary"]["all_pass"] is True and p2f["summary"]["total"] == 5
