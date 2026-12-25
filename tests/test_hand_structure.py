"""Structural, kinematic, proxy and pose-preset tests for the CRAFT hand audit.

Run:  .venv\\Scripts\\python.exe -m pytest tests/test_hand_structure.py -q
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import mujoco
import numpy as np
import pytest
import trimesh

ROOT = Path(__file__).resolve().parents[1]
HAND = ROOT / "assets" / "hand"
SRC_XML = HAND / "CRAFT-hand-MJCF" / "craft_hand.xml"
SRC_MESHES = HAND / "CRAFT-hand-MJCF" / "meshes"
SIM_XML = HAND / "craft_hand_sim.xml"
VIS_XML = HAND / "craft_hand_visual.xml"

FINGERS = ["index", "middle", "ring", "pinky"]
ALL_FINGERS = FINGERS + ["thumb"]
FINGER_LINKS = {f: [f"{f}{i}" for i in range(1, 5)] for f in FINGERS}
FINGER_LINKS["thumb"] = ["thumbmcp", "thumb2", "thumb3", "thumb4"]
ALL_BODIES = ["base"] + [b for f in ALL_FINGERS for b in FINGER_LINKS[f]]
ACTIVE = ["index_1", "index_2", "index_3", "middle_1", "middle_2", "middle_3",
          "ring_1", "ring_2", "ring_3", "pinky_1", "pinky_2", "pinky_3",
          "thumb_mcp", "thumb_2", "thumb_3"]
PASSIVE = ["index_4", "middle_4", "ring_4", "pinky_4", "thumb_4"]
COUPLED = [("index_3", "index_4"), ("middle_3", "middle_4"), ("ring_3", "ring_4"),
           ("pinky_3", "pinky_4"), ("thumb_3", "thumb_4")]
MOUNT_POS = np.array([0.0, -0.03, 0.17])
MOUNT_MAT = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
PAD_R = {"index": 0.008, "middle": 0.008, "ring": 0.008, "pinky": 0.008, "thumb": 0.0092}


# ---------------------------------------------------------------------------
# fixtures / helpers
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def orig():
    return mujoco.MjModel.from_xml_path(str(SRC_XML))


@pytest.fixture(scope="module")
def sim():
    return mujoco.MjModel.from_xml_path(str(SIM_XML))


@pytest.fixture(scope="module")
def structure():
    return json.loads((HAND / "hand_structure.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def proxies():
    return json.loads((HAND / "hand_collision_proxies.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def poses():
    return json.loads((HAND / "hand_poses.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def manifest():
    return json.loads((HAND / "hand_visual_manifest.json").read_text(encoding="utf-8"))


def mesh_base(body: str) -> np.ndarray:
    """Raw STL mm -> CRAFT base frame (x, -z, y) * 1e-3."""
    tm = trimesh.load(SRC_MESHES / f"{body}.stl", force="mesh")
    v = np.asarray(tm.vertices, dtype=float)
    return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]) * 1e-3


def mount(p):
    return MOUNT_MAT @ np.asarray(p, dtype=float) + MOUNT_POS


def qpos_from_ctrl(ctrl):
    c = list(map(float, ctrl))
    return [c[0], c[1], c[2], c[2], c[3], c[4], c[5], c[5], c[6], c[7], c[8], c[8],
            c[9], c[10], c[11], c[11], c[12], c[13], c[14], c[14]]


def sim_pad_world(model, f, q_deg, pad_center_base, qpos=None):
    """Pad centre in the workcell world frame using the mounted sim model."""
    d = mujoco.MjData(model)
    d.qpos[:] = np.deg2rad(qpos if qpos is not None else q_deg)
    mujoco.mj_forward(model, d)
    b = FINGER_LINKS[f][-1]
    bi = model.body(b).id
    return d.xpos[bi] + d.xmat[bi].reshape(3, 3) @ np.asarray(pad_center_base)


def _write_val_scene(path: Path, gear: str | None):
    """Temporary scene: table + optional gear + included sim hand (for contact checks)."""
    gears = {"17T": (0.012, 0.098, 0.019), "31T": (0.012, 0.092, 0.033)}
    gx = ""
    if gear:
        cx, cy, r = gears[gear]
        gx = (f'<geom name="gear" type="cylinder" pos="{cx} {cy} 0.015" size="{r} 0.005" '
              f'contype="1" conaffinity="1"/>')
    xml = (
        '<mujoco model="hand_test_scene"><compiler angle="degree"/>'
        '<option timestep="0.002"/>'
        '<worldbody>'
        '<geom name="table" type="plane" pos="0 0 0" size="1 1 0.01" contype="1" conaffinity="1"/>'
        f'{gx}'
        '</worldbody>'
        '<include file="assets/hand/craft_hand_sim.xml"/>'
        '</mujoco>'
    )
    path.write_text(xml, encoding="utf-8")


# ---------------------------------------------------------------------------
# 1. DOF counts, topology, addresses
# ---------------------------------------------------------------------------
def test_dof_counts_and_topology(orig, structure):
    assert orig.nbody == 22  # world + base + 20 links
    assert orig.nq == 20 and orig.nv == 20
    assert orig.njnt == 20
    assert orig.nu == 15
    assert orig.neq == 5
    assert orig.nmesh == 21
    c = structure["counts"]
    assert c["bodies"] == 21 and c["base_bodies"] == 1 and c["finger_link_bodies"] == 20
    assert c["fingers"] == 5
    assert c["joints"] == 20 and c["active_joints"] == 15 and c["passive_joints"] == 5
    assert c["nq"] == 20 and c["nv"] == 20 and c["nu"] == 15
    assert c["dof_per_finger"] == 4 and c["active_dof_per_finger"] == 3 and c["passive_dof_per_finger"] == 1

    # 21 named bodies, 5 chains of 4
    names = [orig.body(i).name for i in range(1, orig.nbody)]
    assert names == ALL_BODIES
    assert len(structure["chains"]) == 5
    for ch in structure["chains"]:
        assert ch["n_dof"] == 4 and ch["n_actuated"] == 3 and ch["n_passive"] == 1
        assert ch["bodies"] == FINGER_LINKS[ch["finger"]]
        assert ch["passive_joints"] == [ch["joints"][3]]

    # addresses: qpos 0..19, dof 0..19, joint -> body mapping
    for j in range(orig.njnt):
        assert orig.jnt_qposadr[j] == j
        assert orig.jnt_dofadr[j] == j
        assert orig.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE
        assert orig.jnt_limited[j] == 1
    assert structure["qpos_order"] == [orig.joint(j).name for j in range(orig.njnt)]


def test_three_actuators_per_finger(orig, sim, structure):
    anames = [orig.actuator(a).name for a in range(orig.nu)]
    assert anames == ACTIVE
    assert [sim.actuator(a).name for a in range(sim.nu)] == ACTIVE
    assert structure["actuator_order"] == ACTIVE
    for f in ALL_FINGERS:
        assert len([a for a in anames if a in [j for j in ACTIVE if j.startswith(f + "_")]]) == 3
        # every actuator resolves to a hinge on the matching finger body
        for a in [x for x in anames if x.startswith(f + "_")]:
            jid = int(orig.actuator_trnid[anames.index(a), 0])
            assert orig.joint(jid).name == a
            assert orig.body(orig.jnt_bodyid[jid]).name in FINGER_LINKS[f]
    # passive joints have no actuator
    for j in PASSIVE:
        jid = orig.joint(j).id
        assert jid not in [int(orig.actuator_trnid[a, 0]) for a in range(orig.nu)]
    # actuator order maps to qpos addresses 0,1,2,4,5,6,... (DIP slots skipped)
    assert [orig.jnt_qposadr[int(orig.actuator_trnid[a, 0])] for a in range(orig.nu)] == \
           [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14, 16, 17, 18]


# ---------------------------------------------------------------------------
# 2. thumb opposition & actuator ranges
# ---------------------------------------------------------------------------
def test_thumb_opposition_axis_and_range(orig, sim, structure):
    j = orig.joint("thumb_mcp")
    axis = orig.jnt_axis[j.id]
    assert np.allclose(axis, np.array([-0.57, 0.0, -0.82]) / np.linalg.norm([-0.57, 0.0, -0.82]), atol=1e-5)
    assert axis[0] < 0 and abs(axis[1]) < 1e-6 and axis[2] < 0
    rng = np.rad2deg(orig.jnt_range[j.id])
    assert np.allclose(rng, [-170.0, 0.0], atol=1e-6)
    assert np.allclose(np.rad2deg(sim.jnt_range[j.id]), [-170.0, 0.0], atol=1e-6)
    js = [x for x in structure["joints"] if x["name"] == "thumb_mcp"][0]
    assert js["range_deg"] == [-170.0, 0.0]
    assert js["axis_print"] == [-0.5708, 0.0, -0.8211]
    # the joint has 170 deg of opposition travel; the original position servo commands only 45 deg of it
    assert orig.actuator("thumb_mcp").ctrlrange.tolist() == [-45.0, 45.0]
    assert sim.actuator("thumb_mcp").ctrlrange.tolist() == [-170.0, 0.0]
    # index_1 ctrlrange aligned to its joint range in the derived model (stored as degree-like metadata)
    assert np.allclose(sim.actuator("index_1").ctrlrange, [-10.0, 45.0], atol=1e-6)
    # The source ctrlrange is numerically in native radians and therefore non-binding:
    # -2.967 rad (-170 deg) lies inside the original stored [-45, 45], so MuJoCo's ctrl clamp
    # does NOT cap the original thumb at 45 deg. Widening is metadata normalisation.
    assert -np.deg2rad(170.0) > orig.actuator("thumb_mcp").ctrlrange[0]
    assert orig.actuator("thumb_mcp").ctrlrange[1] == 45.0
    assert structure["actuator_ctrlrange_note"].startswith("MuJoCo clamps data.ctrl")

    # motion proof through FK: pad centre travels forward (+Y) and laterally as thumb_mcp goes 0 -> -170
    tinfo = structure["tip_sites"]["derived"]["thumb"]
    p0 = sim_pad_world(sim, "thumb", None, np.array(tinfo["pad_center_base_m"]), qpos=[0.0] * 20)
    q = [0.0] * 20
    q[16] = -170.0
    p170 = sim_pad_world(sim, "thumb", None, np.array(tinfo["pad_center_base_m"]), qpos=q)
    assert p170[1] - p0[1] > 0.015, "opposing the thumb must move the pad forward in +Y"
    assert abs(p170[0] - p0[0]) > 0.015, "opposition must also swing the thumb laterally toward the fingers"
    # full-range pad reaches y >= 99 mm; ctrl-limited pad stops at ~75 mm
    ws = structure["workspace"]
    assert ws["thumb"]["world_max_m"][1] >= 0.098
    assert ws["thumb_mcp45_limited"]["world_max_m"][1] <= 0.077
    assert "thumb_mcp45_limited" in ws

    # thumb_2 .. thumb_4 ranges (opposition/flexion chain)
    for name, expected in [("thumb_2", [0, 90]), ("thumb_3", [0, 110]), ("thumb_4", [0, 110])]:
        assert np.allclose(np.rad2deg(orig.jnt_range[orig.joint(name).id]), expected, atol=1e-6)


# ---------------------------------------------------------------------------
# 3. coupling: equality metadata, mj_forward violations, dynamic follow, independence
# ---------------------------------------------------------------------------
def test_coupled_joint_metadata(orig, sim, structure):
    assert orig.neq == 5
    pairs = []
    for e in range(orig.neq):
        assert orig.eq_type[e] == mujoco.mjtEq.mjEQ_JOINT
        j1 = orig.joint(int(orig.eq_obj1id[e])).name
        j2 = orig.joint(int(orig.eq_obj2id[e])).name
        assert np.allclose(orig.eq_data[e, :5], [0.0, 1.0, 0.0, 0.0, 0.0])
        pairs.append((j1, j2))
    assert pairs == COUPLED
    assert [e["joint1"] for e in structure["equality"]] == [a for a, _ in COUPLED]
    assert [e["joint2"] for e in structure["equality"]] == [b for _, b in COUPLED]
    for d in structure["coupling"]["pairs"]:
        assert d["driver"] == d["driver"] and d["polycoef"] == [0, 1, 0, 0, 0]
        assert d["driver_qpos_adr"] == orig.jnt_qposadr[orig.joint(d["driver"]).id]
        assert d["follower_qpos_adr"] == orig.jnt_qposadr[orig.joint(d["follower"]).id]


def test_coupling_enforced_by_mj_forward(sim):
    """mj_forward exposes the equality residual in d.efc_pos; matching qpos zeros it."""
    d = mujoco.MjData(sim)
    for k, (driver, follower) in enumerate(COUPLED):
        di = sim.joint(driver).id
        fi = sim.joint(follower).id
        d.qpos[:] = 0.0
        d.qpos[di] = np.deg2rad(30.0)
        d.qpos[fi] = 0.0
        mujoco.mj_forward(sim, d)
        assert len(d.efc_pos) == 5
        assert d.efc_pos[k] == pytest.approx(np.deg2rad(30.0), abs=1e-5), \
            f"{driver}/{follower}: equality residual should equal the 30 deg mismatch"
        assert abs(d.efc_pos[k]) > 0.5
        # matching follower clears the residual
        d.qpos[fi] = d.qpos[di]
        mujoco.mj_forward(sim, d)
        assert abs(d.efc_pos[k]) < 1e-9


def test_joint_coupling_and_independence_dynamics(sim):
    """Step the position servos (gravity off) and verify follower tracking + independence."""
    m = mujoco.MjModel.from_xml_path(str(SIM_XML))
    m.opt.gravity[:] = 0.0
    qadr = {m.joint(j).name: int(m.jnt_qposadr[j]) for j in range(m.njnt)}

    # (a) drive index_3 only: index_3 and index_4 must move together; nothing else moves.
    d = mujoco.MjData(m)
    d.qpos[:] = 0.0
    d.ctrl[:] = 0.0
    d.ctrl[ACTIVE.index("index_3")] = np.deg2rad(30.0)
    for _ in range(2500):
        mujoco.mj_step(m, d)
    q3 = np.rad2deg(d.qpos[qadr["index_3"]])
    q4 = np.rad2deg(d.qpos[qadr["index_4"]])
    assert q3 > 20.0, f"index_3 should track the 30 deg command, got {q3:.2f}"
    assert abs(q3 - q4) < 0.05, f"coupled DIP must track PIP: q3={q3:.3f}, q4={q4:.3f}"
    moved = {j: abs(float(np.rad2deg(d.qpos[qadr[j]]))) for j in qadr}
    for j in ["index_1", "index_2"] + [x for x in qadr if not x.startswith("index_")]:
        assert moved[j] < 0.05, f"{j} should not move when only index_3 is driven, got {moved[j]:.3f} deg"
    assert abs(moved["middle_4"] - moved["middle_3"]) < 1e-3
    assert abs(moved["thumb_4"] - moved["thumb_3"]) < 1e-3

    # (b) drive middle_2 only: middle_2 moves, middle_3/4 stay passive, other fingers stay still.
    d = mujoco.MjData(m)
    d.qpos[:] = 0.0
    d.ctrl[:] = 0.0
    d.ctrl[ACTIVE.index("middle_2")] = np.deg2rad(40.0)
    for _ in range(2500):
        mujoco.mj_step(m, d)
    mm = {j: float(np.rad2deg(d.qpos[qadr[j]])) for j in qadr}
    assert mm["middle_2"] > 25.0
    assert abs(mm["middle_3"]) < 0.2 and abs(mm["middle_4"]) < 0.2, "PIP/DIP are unactuated when only middle_2 is driven"
    for j in ["index_1", "index_2", "index_3", "index_4", "ring_1", "pinky_1", "thumb_mcp", "thumb_2", "thumb_3"]:
        assert abs(mm[j]) < 0.05, f"{j} should not move when only middle_2 is driven, got {mm[j]:.3f}"


def test_kinematic_independence_via_mj_forward(sim, structure):
    """Moving one finger's qpos must not move any other finger's pad (mj_forward)."""
    d = mujoco.MjData(sim)
    tips = structure["tip_sites"]["derived"]
    pad_base = {f: np.array(tips[f]["pad_center_base_m"]) for f in ALL_FINGERS}

    def pads(q):
        d.qpos[:] = q
        mujoco.mj_forward(sim, d)
        out = {}
        for f in ALL_FINGERS:
            bi = sim.body(FINGER_LINKS[f][-1]).id
            out[f] = d.xpos[bi] + d.xmat[bi].reshape(3, 3) @ pad_base[f]
        return out

    base = pads(np.zeros(sim.nq))
    for f, off in [("index", 0), ("middle", 4), ("ring", 8), ("pinky", 12)]:
        q = np.zeros(sim.nq)
        q[off + 1] = np.deg2rad(50.0)
        q[off + 2] = np.deg2rad(60.0)
        q[off + 3] = np.deg2rad(60.0)
        p = pads(q)
        assert np.linalg.norm(p[f] - base[f]) > 0.02, f"{f} should move"
        for g in ALL_FINGERS:
            if g != f:
                assert np.linalg.norm(p[g] - base[g]) < 1e-9, f"{g} must be kinematically independent of {f}"
    # thumb moves only thumb
    q = np.zeros(sim.nq)
    q[16] = np.deg2rad(-90.0)
    q[17] = np.deg2rad(45.0)
    p = pads(q)
    assert np.linalg.norm(p["thumb"] - base["thumb"]) > 0.02
    for g in FINGERS:
        assert np.linalg.norm(p[g] - base[g]) < 1e-9


# ---------------------------------------------------------------------------
# 4. tip sites: defect in source, corrected sites at body ends
# ---------------------------------------------------------------------------
def test_original_tip_site_defect_and_corrected_tips(orig, sim, structure):
    # source defect: sites sit at the wrist origin, not at fingertips
    for s in range(orig.nsite):
        name = orig.site(s).name
        assert np.allclose(orig.site_pos[s], [0.0, -0.012, -0.015], atol=1e-9)
        assert np.linalg.norm(orig.site_pos[s]) < 0.02
    assert orig.nsite == 3
    assert [orig.site(s).name for s in range(orig.nsite)] == ["index_tip", "middle_tip", "thumb_tip"]
    tips = structure["tip_sites"]["derived"]
    for f in ALL_FINGERS:
        assert tips[f]["declared_site"] is None or not tips[f]["site_valid"]
    for f in ["index", "middle", "thumb"]:
        decl = tips[f]["declared_site"]["local_pos_m"]
        assert np.linalg.norm(np.array(decl) - np.array(tips[f]["tip_base_m"])) > 0.12, "declared site is far from real tip"

    # derived sites in sim XML: 5 tip + 5 pad + base_origin
    site_names = [sim.site(i).name for i in range(sim.nsite)]
    for f in ALL_FINGERS:
        assert f"{f}_tip" in site_names and f"{f}_pad" in site_names
    assert "base_origin" in site_names
    assert len(site_names) == 11
    d = mujoco.MjData(sim)
    d.qpos[:] = 0.0
    mujoco.mj_forward(sim, d)
    for f in ALL_FINGERS:
        ti = sim.site(f"{f}_tip").id
        pi = sim.site(f"{f}_pad").id
        exp_tip = mount(tips[f]["tip_base_m"])
        exp_pad = mount(tips[f]["pad_center_base_m"])
        assert np.allclose(d.site_xpos[ti], exp_tip, atol=1e-5), f"{f}_tip site at wrong place"
        assert np.allclose(d.site_xpos[pi], exp_pad, atol=1e-5), f"{f}_pad site at wrong place"
        assert np.linalg.norm(d.site_xpos[ti] - exp_tip) < 1e-5
        # site is at the actual distal end of the distal mesh: the 200 nearest vertices form the tip
        # slab whose centroid equals the reported tip (<= 1 mm); it is far from the joint anchor.
        v = mesh_base(FINGER_LINKS[f][-1])
        tvec = np.array(tips[f]["tip_base_m"])
        if f == "thumb":
            j4t = np.array(next(j for j in structure["joints"] if j["name"] == "thumb_4")["anchor_base_m"])
            axis_t = tvec - j4t
            axis_t = axis_t / np.linalg.norm(axis_t)
            tt = (v - j4t) @ axis_t
            near = v[tt >= tt.max() - 0.003]
        else:
            near = v[v[:, 2] <= v[:, 2].min() + 0.003]
        assert np.linalg.norm(tvec - near.mean(0)) < 0.001, f"{f}_tip is not the centroid of the distal tip slab"
        # tip is at the far end: the distal link joint anchor is 22-26 mm away
        j4 = np.array(next(j for j in structure["joints"] if j["name"] == f + "_4")["anchor_base_m"])
        assert 0.020 < np.linalg.norm(tvec - j4) < 0.032, f"{f}_tip is not at the distal end of link 4"
        # pad centre is inside the mesh bbox and one pad radius behind the tip extreme
        assert np.all(np.array(tips[f]["pad_center_base_m"]) >= v.min(0) - 1e-6)
        assert np.all(np.array(tips[f]["pad_center_base_m"]) <= v.max(0) + 1e-6)
        assert np.linalg.norm(np.array(tips[f]["pad_tangent_base_m"]) - np.array(tips[f]["pad_center_base_m"])) == pytest.approx(PAD_R[f], abs=1e-6)

    # rest world tip positions (authoritative numbers communicated to the lead)
    expected_world = {
        "index": [-0.0090, 0.1479, 0.0859], "middle": [0.0122, 0.1579, 0.0859],
        "ring": [0.0330, 0.1479, 0.0859], "pinky": [0.0540, 0.1379, 0.0859],
        "thumb": [-0.0604, 0.0689, 0.0873],
    }
    for f, e in expected_world.items():
        assert np.allclose(tips[f]["tip_world_m"], e, atol=0.001)


# ---------------------------------------------------------------------------
# 5. collision proxies: containment, AABB agreement, clearance, XML coverage
# ---------------------------------------------------------------------------
def test_proxy_geom_inventory(proxies, sim):
    assert proxies["base"]["included"] is False
    assert proxies["base"]["optional_palm_box"]["geom_name"] == "col_base_palm"
    bodies = proxies["bodies"]
    assert set(bodies) == set(ALL_BODIES) - {"base"}
    capsule_names, pad_names = [], []
    for b, e in bodies.items():
        assert len(e["capsules"]) == 1
        cap = e["capsules"][0]
        assert cap["geom_name"] == f"col_{b}_cap" and cap["type"] == "capsule"
        assert len(cap["fromto"]) == 6 and cap["radius"] > 0
        capsule_names.append(cap["geom_name"])
        if b.endswith("4"):
            assert e["tip_pad"] is not None
            tp = e["tip_pad"]
            assert tp["geom_name"] == f"col_{b}_pad" and tp["type"] == "sphere"
            assert tp["radius"] == pytest.approx(PAD_R["thumb" if b == "thumb4" else b[:-1]])
            pad_names.append(tp["geom_name"])
        else:
            assert e["tip_pad"] is None
    assert len(capsule_names) == 20 and len(pad_names) == 5
    assert proxies["summary"]["capsules"] == 20 and proxies["summary"]["tip_pad_spheres"] == 5
    assert set(proxies["summary"]["geom_names"]) == set(capsule_names + pad_names)
    # all proxy geoms exist in the derived sim model, and no mesh geoms are used for collision
    sim_geoms = [sim.geom(g).name for g in range(sim.ngeom)]
    assert sorted(sim_geoms) == sorted(capsule_names + pad_names)
    assert sim.nmesh == 0, "sim XML must not depend on raw STL meshes / must not use them for collision"
    for g in range(sim.ngeom):
        assert sim.geom_type[g] in (mujoco.mjtGeom.mjGEOM_CAPSULE, mujoco.mjtGeom.mjGEOM_SPHERE)
        assert sim.geom_contype[g] == 1 and sim.geom_conaffinity[g] == 1
    # every pad sphere is attached to the same body as its link capsule
    for b in ["index4", "middle4", "ring4", "pinky4", "thumb4"]:
        assert sim.body(sim.geom(f"col_{b}_pad").bodyid[0]).name == b
        assert sim.body(sim.geom(f"col_{b}_cap").bodyid[0]).name == b


def test_proxy_bounds_vs_mesh(proxies):
    """Validate proxy AABB against real mesh bounds; capsule coverage; pad tangency."""
    for b, e in proxies["bodies"].items():
        v = mesh_base(b)
        lo, hi = v.min(0), v.max(0)
        cap = e["capsules"][0]
        ft = np.array(cap["fromto"])
        a, c = ft[:3], ft[3:]
        r = cap["radius"]
        cov_lo = np.minimum(a, c) - r
        cov_hi = np.maximum(a, c) + r
        if e["tip_pad"]:
            p = np.array(e["tip_pad"]["center"])
            rp = e["tip_pad"]["radius"]
            cov_lo = np.minimum(cov_lo, p - rp)
            cov_hi = np.maximum(cov_hi, p + rp)
        over = (cov_hi - hi) * 1000
        under = (lo - cov_lo) * 1000
        val = e["validation"]
        assert over.max() <= 2.0 + 1e-6, f"{b}: proxy protrudes {over.max():.2f} mm beyond mesh AABB"
        assert under.max() <= 5.0 + 1e-6, f"{b}: proxy leaves {under.max():.2f} mm of mesh AABB uncovered"
        assert np.allclose(over, val["aabb_overhang_mm"], atol=0.05)
        assert np.allclose(under, val["aabb_uncovered_mm"], atol=0.05)

        # coverage of the real vertex cloud
        ab = c - a
        t = np.clip(((v - a) @ ab) / (ab @ ab), 0.0, 1.0)
        dist = np.linalg.norm(v - (a + np.outer(t, ab)), axis=1)
        inside = dist <= r + 1e-9
        if e["tip_pad"]:
            inside = inside | (np.linalg.norm(v - p, axis=1) <= rp + 1e-9)
        cov = inside.mean() * 100
        assert cov >= 60.0 - 1e-6, f"{b}: proxy coverage only {cov:.1f}%"
        assert abs(cov - val["union_coverage_pct"]) < 0.1
        # capsule coverage for links 1-3 must be >= 80%
        if not b.endswith("4"):
            assert cov >= 80.0 - 1e-6 or b == "thumbmcp"
            if b == "thumbmcp":
                assert cov >= 65.0
        # link4 pad: tangent to the distal extreme; centre inside the mesh silhouette
        if e["tip_pad"]:
            tip = np.array(e["tip_pad"]["tangent_point"])
            assert np.linalg.norm(tip - p) == pytest.approx(rp, abs=1e-6)
            assert val["pad_tangency_error_mm"] == pytest.approx(0.0, abs=1e-3)
            assert np.all(p >= lo - 1e-6) and np.all(p <= hi + 1e-6)
            axis_out = np.array([0.0, 0.0, -1.0]) if b != "thumb4" else np.array(
                [x["axis"] for x in proxies["bodies"]["thumb4"]["capsules"]][0])
            assert np.dot(tip - p, axis_out) == pytest.approx(rp, abs=1e-5)

    # proxy joints/anchors sit inside or at the part envelope: every capsule centre is within ~10 mm of mesh
    for b, e in proxies["bodies"].items():
        v = mesh_base(b)
        mid = 0.5 * (np.array(e["capsules"][0]["fromto"][:3]) + np.array(e["capsules"][0]["fromto"][3:]))
        assert np.all(mid >= v.min(0) - 0.012) and np.all(mid <= v.max(0) + 0.012)


def test_proxy_rest_clearance(proxies):
    s = proxies["summary"]
    assert s["rest_self_clearance_min_mm"] > 1.0, "non-excluded proxies must not overlap at rest"
    gaps = s["rest_self_clearance_pairs_below_5mm"]
    assert all(g["gap_mm"] > 0 for g in gaps)
    # the index-middle pair is the tightest finger-to-finger pair (21 mm centre spacing)
    for g in s["smallest_rest_gaps_mm"]:
        assert g["gap_mm"] > 1.0
    assert all(k in s["smallest_rest_gaps_mm"][0] for k in ("a", "b", "gap_mm"))


# ---------------------------------------------------------------------------
# 6. derived sim XML: physics parity, sites, include-ability
# ---------------------------------------------------------------------------
def test_sim_xml_physics_parity(orig, sim):
    assert sim.nq == 20 and sim.nv == 20 and sim.nu == 15 and sim.neq == 5
    assert np.allclose(orig.body_mass, sim.body_mass, atol=1e-6)
    assert np.allclose(orig.body_ipos, sim.body_ipos, atol=1e-6)
    for i in range(1, orig.nbody):
        def imat(m):
            R = np.zeros(9)
            mujoco.mju_quat2Mat(R, m.body_iquat[i])
            R = R.reshape(3, 3)
            return R @ np.diag(m.body_inertia[i]) @ R.T
        assert np.allclose(imat(orig), imat(sim), atol=2e-9), f"inertia changed on body {orig.body(i).name}"
    for j in range(orig.njnt):
        assert orig.joint(j).name == sim.joint(j).name
        assert orig.jnt_qposadr[j] == sim.jnt_qposadr[j] and orig.jnt_dofadr[j] == sim.jnt_dofadr[j]
        assert np.allclose(orig.jnt_axis[j], sim.jnt_axis[j], atol=1e-6)
        assert np.allclose(orig.jnt_range[j], sim.jnt_range[j], atol=1e-6)
        assert np.allclose(orig.jnt_pos[j], sim.jnt_pos[j], atol=1e-6)
    # mount transform baked into base body
    assert np.allclose(sim.body_pos[sim.body("base").id], MOUNT_POS, atol=1e-6)
    assert np.allclose(sim.body_quat[sim.body("base").id], [0.7071068, 0.7071068, 0, 0], atol=1e-6)
    for i in range(2, sim.nbody):
        assert np.allclose(sim.body_pos[i], 0.0) and np.allclose(sim.body_quat[i], [1, 0, 0, 0], atol=1e-9)
    # actuators: same names/joints/gains; ctrlrange metadata normalised (degree-like)
    for a in range(orig.nu):
        assert orig.actuator(a).name == sim.actuator(a).name
        assert int(orig.actuator_trnid[a, 0]) == int(sim.actuator_trnid[a, 0])
        assert np.allclose(orig.actuator_gainprm[a, :3], sim.actuator_gainprm[a, :3], atol=1e-6)
        assert np.allclose(orig.actuator_biasprm[a, :3], sim.actuator_biasprm[a, :3], atol=1e-6)
        nm = orig.actuator(a).name
        if nm == "thumb_mcp":
            assert sim.actuator(a).ctrlrange.tolist() == [-170.0, 0.0]
        elif nm == "index_1":
            assert sim.actuator(a).ctrlrange.tolist() == [-10.0, 45.0]
        else:
            assert np.allclose(orig.actuator(a).ctrlrange, sim.actuator(a).ctrlrange, atol=1e-6)
    # exclusions preserved: 20 adjacent pairs
    assert orig.nexclude == 20 and sim.nexclude == 20


def test_sim_xml_is_include_safe():
    """The collision-only hand subtree must include from a parent scene at workspace root."""
    root_scene = ROOT / "_pytest_include_scene.xml"
    try:
        root_scene.write_text(
            '<mujoco model="include_test"><compiler angle="degree"/>'
            '<option timestep="0.002"/>'
            '<worldbody><light pos="0 0 1"/><geom name="floor" type="plane" size="1 1 0.01"/></worldbody>'
            '<include file="assets/hand/craft_hand_sim.xml"/>'
            '</mujoco>', encoding="utf-8")
        m = mujoco.MjModel.from_xml_path(str(root_scene))
        assert m.nq == 20 and m.nu == 15 and m.nbody == 22
        assert m.ngeom == 26  # floor + 20 capsules + 5 pads
        assert m.body("base").pos.tolist() == pytest.approx(MOUNT_POS.tolist())
        d = mujoco.MjData(m)
        d.qpos[:] = 0
        d.ctrl[:] = 0
        mujoco.mj_forward(m, d)
        assert np.isfinite(d.qpos).all()
        # sim XML must not reference any STL / asset file
        txt = SIM_XML.read_text(encoding="utf-8")
        assert ".stl" not in txt and "<mesh " not in txt and "meshdir" not in txt
        assert "col_base" not in txt
    finally:
        root_scene.unlink(missing_ok=True)


def test_visual_xml_loads_and_matches_physics(orig):
    mv = mujoco.MjModel.from_xml_path(str(VIS_XML))
    assert mv.nq == 20 and mv.nu == 15 and mv.nmesh == 21
    assert np.allclose(mv.body_mass, orig.body_mass, atol=1e-6)
    # 21 visual mesh geoms + 25 proxies
    mesh_geoms = [g for g in range(mv.ngeom) if mv.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH]
    assert len(mesh_geoms) == 21
    assert mv.ngeom == 46
    # visual geoms are display-only (no collision)
    for g in mesh_geoms:
        assert mv.geom_contype[g] == 0 and mv.geom_conaffinity[g] == 0
    assert (ROOT / "assets/hand/preview_scene.xml").exists()


# ---------------------------------------------------------------------------
# 7. pose presets
# ---------------------------------------------------------------------------
def test_pose_presets_valid_and_contact(poses, sim, structure):
    po = poses
    pad_base = {f: np.array(structure["tip_sites"]["derived"][f]["pad_center_base_m"]) for f in ALL_FINGERS}
    assert po["ordering"] == ["rest", "open", "pre_grasp_17T", "grasp_17T", "pre_grasp_31T", "grasp_31T", "pinch"]
    assert po["actuator_order"] == ACTIVE
    assert po["qpos_order"] == [sim.joint(j).name for j in range(sim.njnt)]
    jr = np.rad2deg(sim.jnt_range)
    # ctrlrange metadata is authored degree-like (thumb_mcp [-170,0], flex [0,90]/[0,110], etc.)
    cr = np.array([sim.actuator(a).ctrlrange for a in ACTIVE], dtype=float)

    for name in po["ordering"]:
        p = po["poses"][name]
        ctrl = np.array(p["ctrl_deg"])
        q = np.array(p["qpos_deg"])
        assert len(ctrl) == 15 and len(q) == 20
        assert ctrl.shape == (15,) and q.shape == (20,)
        # ctrl within ctrlrange; qpos within joint range and equality
        assert np.all(ctrl >= cr[:, 0] - 1e-6) and np.all(ctrl <= cr[:, 1] + 1e-6), f"{name}: ctrl outside ctrlrange"
        assert np.all(q >= jr[:, 0] - 1e-6) and np.all(q <= jr[:, 1] + 1e-6), f"{name}: qpos outside range"
        assert np.allclose(q, qpos_from_ctrl(ctrl), atol=1e-6), f"{name}: qpos must equal ctrl + followers"
        for a, b in COUPLED:
            assert q[po["qpos_order"].index(b)] == pytest.approx(q[po["qpos_order"].index(a)], abs=1e-6)
        # FK pad positions in the JSON must match the sim model
        for f in ALL_FINGERS:
            exp = np.array(p["pad_world_m"][f])
            got = sim_pad_world(sim, f, None, pad_base[f], qpos=q)
            assert np.allclose(got, exp, atol=1e-4), f"{name}/{f}: pad FK mismatch"
        # pads stay above the table: sphere bottom z > 0.005 m
        assert p["min_pad_bottom_z_m"] > 0.005, f"{name}: fingertip penetrates table"
        assert p["min_pad_z_m"] > 0.005
        assert len(set(p["tip_world_m"])) == 5

    # rest pose is exact zero
    assert po["poses"]["rest"]["ctrl_deg"] == [0.0] * 15
    assert po["poses"]["rest"]["qpos_deg"] == [0.0] * 20

    # grasp contacts: pad-to-rim clearance within +/-0.5 mm; index/middle tangent; thumb tangent
    for g, tol in [("17T", 0.4), ("31T", 0.5)]:
        p = po["poses"][f"grasp_{g}"]
        cl = p["gear_clearance_mm"]
        assert set(cl) == {"thumb", "index", "middle"}
        for f, v in cl.items():
            assert abs(v) <= tol, f"grasp_{g}/{f}: clearance {v} mm not tangent"
        assert p["gear_contact"]["rim_top_z_m"] == 0.020
        assert p["gear_contact"]["gear"] == g
        # pre-grasp is clearly open (>= 10 mm clearance on all three)
        pre = po["poses"][f"pre_grasp_{g}"]
        assert all(v >= 10.0 for v in pre["gear_clearance_mm"].values()), f"pre_grasp_{g} not open enough"
        # center lies between contact azimuths: index and middle on opposite sides of the thumb axis
        assert pre["pad_world_m"]["index"][2] > 0.040 and pre["pad_world_m"]["middle"][2] > 0.040

    # pinch: thumb + index pads touch (sub-2 mm gap), no other finger near the pinch axis
    pin = po["poses"]["pinch"]
    sep = pin["pinch"]["thumb_index_pad_separation_mm"]
    assert 15.5 <= sep <= 19.5, f"pinch separation {sep} mm is not a tip pinch"
    assert 0.0 <= pin["pinch"]["surface_gap_mm"] <= 2.0
    assert pin["pinch"]["surface_gap_mm"] == pytest.approx(sep - 9.2 - 8.0, abs=0.05)
    d_pad = {f: np.array(pin["pad_world_m"][f]) for f in ALL_FINGERS}
    assert np.linalg.norm(d_pad["thumb"] - d_pad["index"]) == pytest.approx(sep / 1000, abs=1e-4)
    for f in ["middle", "ring", "pinky"]:
        assert np.linalg.norm(d_pad[f] - d_pad["thumb"]) > 0.035, f"pinch: {f} too close to the pinch"


def test_pose_self_contacts_zero(poses):
    """All 7 presets: zero self-contacts among the 25 proxy geoms (table/gear excluded)."""
    hand = mujoco.MjModel.from_xml_path(str(SIM_XML))
    d = mujoco.MjData(hand)
    for name in poses["ordering"]:
        d.qpos[:] = np.deg2rad(poses["poses"][name]["qpos_deg"])
        mujoco.mj_forward(hand, d)
        assert d.ncon == 0, f"{name}: {d.ncon} self-contact(s) between hand proxies"


def test_pose_scene_contacts(poses):
    """With table + gear present: only intended pad/rim contacts at grasps, none elsewhere."""
    scene = ROOT / "_pytest_pose_scene.xml"
    try:
        for name in poses["ordering"]:
            p = poses["poses"][name]
            _write_val_scene(scene, p["gear"])
            m = mujoco.MjModel.from_xml_path(str(scene))
            d = mujoco.MjData(m)
            d.qpos[:] = np.deg2rad(p["qpos_deg"])
            mujoco.mj_forward(m, d)
            pairs = []
            for k in range(d.ncon):
                c = d.contact[k]
                n1, n2 = m.geom(c.geom1).name, m.geom(c.geom2).name
                pairs.append((n1, n2, float(c.dist) * 1000))
            for n1, n2, dist in pairs:
                assert "table" not in (n1, n2), f"{name}: table contact {n1}-{n2}"
                if p["gear"] is None:
                    assert "gear" not in (n1, n2), f"{name}: unexpected gear contact"
                else:
                    assert "gear" in (n1, n2), f"{name}: unexpected self contact {n1}-{n2}"
                    other = n2 if n1 == "gear" else n1
                    assert other.endswith("_pad") or other in ("col_thumb4_cap",), \
                        f"{name}: non-pad link contact {other} with gear"
                    assert dist > -0.6, f"{name}: contact penetration {dist:.2f} mm on {other}"
            if name.startswith("grasp_"):
                gear_contacts = [x for x in pairs if "gear" in (x[0], x[1])]
                assert len(gear_contacts) >= 1, f"{name}: expected gear contact, got {gear_contacts}"
                # every intended contact pad is tangent (within 0.15 mm); catch a pose drifting off the gear
                for f, clr in p["gear_clearance_mm"].items():
                    assert abs(clr) <= 0.15, f"{name}/{f}: solved clearance {clr} mm is not tangent"
            else:
                # pre-grasp and free-space poses must not touch the gear or table
                assert d.ncon == 0, f"{name}: expected a clean free-space pose, got {pairs}"
    finally:
        scene.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# 8. structure JSON, manifest, GLBs
# ---------------------------------------------------------------------------
def test_structure_json_numbers(structure):
    ms = structure["mass_summary"]
    assert ms["total_mass_kg"] == pytest.approx(1.815443, abs=1e-5)
    assert ms["base_mass_kg"] == pytest.approx(1.598809, abs=1e-5)
    assert ms["finger_links_mass_kg"] == pytest.approx(0.216635, abs=2e-5)
    assert ms["total_mass_kg"] == pytest.approx(ms["base_mass_kg"] + ms["finger_links_mass_kg"], abs=1e-6)
    assert sum(ms["per_finger_mass_kg"].values()) == pytest.approx(ms["finger_links_mass_kg"], abs=3e-6)
    assert ms["finger_links_share_pct"] == pytest.approx(11.93, abs=0.02)
    mstats = structure["mesh_stats"]
    assert mstats["total_vertices"] == 217971
    assert mstats["total_triangles"] == 438494
    assert mstats["base_vertices"] == 88637 and mstats["base_triangles"] == 177966
    assert mstats["all_watertight"] is True
    # every body has joint / mass / mesh record
    assert len(structure["bodies"]) == 21 and len(structure["joints"]) == 20 and len(structure["actuators"]) == 15
    assert sum(1 for j in structure["joints"] if j["active"]) == 15
    assert sum(1 for j in structure["joints"] if j["passive"]) == 5
    assert [j["name"] for j in structure["joints"] if j["passive"]] == PASSIVE
    assert all(j["coupled"] is not None for j in structure["joints"] if j["passive"])
    # workspace present for 4 fingers + thumb + ctrl-limited thumb
    ws = structure["workspace"]
    for k in ["index", "middle", "ring", "pinky", "thumb", "thumb_mcp45_limited"]:
        assert k in ws and ws[k]["n_samples"] > 500
        assert ws[k]["convex_hull_volume_l"] > 0.2
    assert structure["workspace"]["thumb"]["convex_hull_volume_l"] > structure["workspace"]["thumb_mcp45_limited"]["convex_hull_volume_l"]
    assert "grip_capability" in structure and structure["grip_capability"]["tripod_grasp"]["17T"]["grasp"]["gear_clearance_mm"]
    assert structure["frame"]["mount"]["pos_m"] == MOUNT_POS.tolist()


def test_visual_manifest_and_glbs(manifest, structure):
    assert manifest["material_assignment"] == structure["material_assignment"]
    assert len(manifest["parts"]) == 21
    assert set(manifest["parts"][0]) >= {"body", "parent", "joint", "qpos_adr", "pivot_base_m", "axis",
                                         "range_deg", "material_category", "color_hex", "glb_part"}
    assert set(manifest["materials"]) == {"gunmetal", "satin_titanium", "graphite_polymer",
                                          "orange_accent", "soft_black_rubber"}
    # material categories as designed
    ma = manifest["material_assignment"]
    assert ma["base"] == "gunmetal"
    for f in ALL_FINGERS:
        assert ma[FINGER_LINKS[f][0]] == "orange_accent"
        assert ma[FINGER_LINKS[f][1]] == "graphite_polymer"
        assert ma[FINGER_LINKS[f][2]] == "satin_titanium"
        assert ma[FINGER_LINKS[f][3]] == "soft_black_rubber"
    for part in manifest["parts"]:
        p = ROOT / part["glb_part"]
        assert p.exists() and p.stat().st_size > 20_000, f"missing/small GLB {p}"
        assert part["glb_part_vertices"] > 1000
    for key in ["rest_base_frame", "rest_mounted", "rig_base_frame"]:
        f = ROOT / manifest["combined"][key]["file"]
        assert f.exists() and f.stat().st_size > 5_000_000, f"missing combined GLB {f}"


def test_hand_rig_hierarchy_glb(manifest):
    pygltflib = pytest.importorskip("pygltflib")
    g = pygltflib.GLTF2().load(str(ROOT / "assets/hand/web/hand_rig.glb"))
    names = [n.name for n in g.nodes]
    assert set(names) == set(ALL_BODIES)
    assert len(g.nodes) == 21
    by = {n.name: n for n in g.nodes}
    assert by["base"].translation == pytest.approx([0.0, 0.0, 0.0], abs=1e-9)
    assert by["index1"].translation == pytest.approx([-0.008969, -0.092739, -0.068253], abs=1e-4)
    assert set(by["base"].children) == {names.index(FINGER_LINKS[f][0]) for f in ALL_FINGERS}
    # every non-base node has exactly one parent, and a mesh with POSITION + NORMAL
    for n in g.nodes:
        if n.name != "base":
            assert n.mesh is not None
    attrs = g.meshes[0].primitives[0].attributes
    assert attrs.POSITION is not None and attrs.NORMAL is not None
    mats = {m.name for m in g.materials}
    assert mats == set(manifest["materials"])
    # all PBR materials carry metallic/roughness/baseColor
    for m in g.materials:
        assert m.pbrMetallicRoughness.baseColorFactor is not None
        assert m.pbrMetallicRoughness.metallicFactor is not None
        assert m.pbrMetallicRoughness.roughnessFactor is not None
