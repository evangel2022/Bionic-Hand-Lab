"""Verification tests for the Bionic Hand Lab involute spur gear assets.

These tests are asset-level: they read gear_spec.json, the exported STL/GLB
files, the collision study and the MuJoCo smoke result.  They independently
recompute the key geometry relations (they do not merely trust the spec).

Run:
    .venv\\Scripts\\python.exe -m pytest tests/test_gear_geometry.py -v
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "gears"
SPEC_PATH = ASSETS / "gear_spec.json"
STUDY_PATH = ASSETS / "collision_study.json"
SMOKE_PATH = ASSETS / "mujoco_smoke" / "smoke_result.json"

sys.path.insert(0, str(ROOT / "tools"))
import generate_gears as gg  # noqa: E402  (the generator itself is part of the deliverable)

TOL = 1e-6


# --------------------------------------------------------------------------
# fixtures / helpers
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def spec():
    assert SPEC_PATH.exists(), "run tools/generate_gears.py first"
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def study():
    return json.loads(STUDY_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def smoke():
    return json.loads(SMOKE_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def grec(spec):
    return {g["tooth_count"]: g for g in spec["gears"]}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_stl_mm(path: Path) -> trimesh.Trimesh:
    m = trimesh.load(path, force="mesh")  # default processing merges coincident vertices
    m.apply_scale(1000.0)  # metres -> millimetres
    return m


def _glb_json(path: Path) -> dict:
    data = path.read_bytes()
    magic, version, length = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF" and version == 2
    jlen, jtype = struct.unpack("<I4s", data[12:20])
    assert jtype == b"JSON"
    return json.loads(data[20:20 + jlen])


# ==========================================================================
# 1. manifest / files / hashes
# ==========================================================================
def test_manifest_files_exist_and_hashes_match(spec):
    files = spec["files"]
    assert len(files) == spec["total_files"]
    kinds = [f["kind"] for f in files]
    assert kinds.count("visual_stl") == 2
    assert kinds.count("visual_glb") == 2
    assert kinds.count("collision_stl_tooth") == 17 + 31
    assert kinds.count("collision_stl_ring") == 24 + 24
    assert spec["collision_stl_total"] == 96
    paths = {f["path"] for f in files}
    for expected in [
        "assets/gears/gear_z17.stl", "assets/gears/gear_z17.glb",
        "assets/gears/gear_z31.stl", "assets/gears/gear_z31.glb",
        "assets/gears/gear_geometry_verification.png",
        "assets/gears/collision_study.json",
        "assets/gears/mujoco_smoke/gear_pair.xml",
        "assets/gears/mujoco_smoke/gear_pair_loaded.xml",
        "assets/gears/mujoco_smoke/smoke_result.json",
    ]:
        assert expected in paths, f"missing manifest entry {expected}"
    for f in files:
        p = ROOT / f["path"]
        assert p.exists(), f["path"]
        assert p.stat().st_size == f["bytes"], f["path"]
        assert sha256(p) == f["sha256"], f["path"]
    # gear_spec.json must not hash itself
    assert "assets/gears/gear_spec.json" not in paths


def test_no_unlisted_collision_stls(spec):
    actual = {p.name for p in (ASSETS / "collision").glob("*.stl")}
    listed = {Path(f["path"]).name for f in spec["files"] if f["kind"].startswith("collision_stl")}
    assert actual == listed
    assert len(actual) == 96
    assert sum(1 for n in actual if n.startswith("gear_z17_tooth_")) == 17
    assert sum(1 for n in actual if n.startswith("gear_z17_ring_")) == 24
    assert sum(1 for n in actual if n.startswith("gear_z31_tooth_")) == 31
    assert sum(1 for n in actual if n.startswith("gear_z31_ring_")) == 24


# ==========================================================================
# 2. fundamental gear geometry
# ==========================================================================
def test_basic_design_quantities(spec, grec):
    d = spec["design"]
    assert d["module_mm"] == 2.0
    assert d["pressure_angle_deg"] == 20.0
    assert d["addendum_coeff_ha"] == 1.0
    assert d["dedendum_coeff_hf"] == 1.25
    assert d["face_width_mm"] == 10.0
    assert d["tooth_counts"] == {"gear1": 17, "gear2": 31}
    assert d["centre_distance_mm"] == 48.0
    assert d["centre_distance_mm"] == pytest.approx(2.0 * (17 + 31) / 2.0)
    al = math.radians(20.0)
    for z, r, rb, ra, rf, bore in [
        (17, 17.0, 17.0 * math.cos(al), 19.0, 14.5, 5.2),
        (31, 31.0, 31.0 * math.cos(al), 33.0, 28.5, 6.2),
    ]:
        g = grec[z]
        assert g["tooth_count"] == z
        assert g["reference_pitch_radius_mm"] == pytest.approx(r, abs=TOL)
        assert g["pitch_diameter_mm"] == pytest.approx(2 * r, abs=TOL)
        assert g["base_radius_mm"] == pytest.approx(rb, abs=1e-6)
        assert g["base_diameter_mm"] == pytest.approx(2 * rb, abs=1e-6)
        assert g["tip_radius_mm"] == pytest.approx(r + 2.0, abs=TOL)
        assert g["root_radius_mm"] == pytest.approx(r - 2.5, abs=TOL)
        assert g["tip_diameter_mm"] == pytest.approx(2 * (r + 2.0), abs=TOL)
        assert g["root_diameter_mm"] == pytest.approx(2 * (r - 2.5), abs=TOL)
        assert g["base_radius_mm"] < g["reference_pitch_radius_mm"] < g["tip_radius_mm"]
        assert g["root_radius_mm"] < g["base_radius_mm"]
        assert g["bore_diameter_mm"] == bore
        assert g["bore_radius_mm"] == bore / 2.0
        assert g["hub_total_length_mm"] == 14.0
        assert g["hub_z_range_mm"] == [-7.0, 7.0]
        assert g["web_z_range_mm"] == [-1.8, 1.8]
        assert g["tooth_z_range_mm"] == [-5.0, 5.0]
    # centre distance = r1 + r2
    assert grec[17]["reference_pitch_radius_mm"] + grec[31]["reference_pitch_radius_mm"] == pytest.approx(48.0, abs=TOL)
    # tip + root = 19.0 + 28.5 = 47.5 -> 0.5 mm radial clearance; 33 + 14.5 = 47.5
    assert grec[17]["tip_radius_mm"] + grec[31]["root_radius_mm"] == pytest.approx(47.5, abs=TOL)
    assert grec[31]["tip_radius_mm"] + grec[17]["root_radius_mm"] == pytest.approx(47.5, abs=TOL)
    assert d["radial_clearance_mm"] == 0.5


def test_contact_ratio_independent(spec, grec):
    al = math.radians(20.0)
    m = 2.0
    a = 48.0
    ra1, rb1 = grec[17]["tip_radius_mm"], grec[17]["base_radius_mm"]
    ra2, rb2 = grec[31]["tip_radius_mm"], grec[31]["base_radius_mm"]
    pb = math.pi * m * math.cos(al)
    approach = math.sqrt(ra2 ** 2 - rb2 ** 2) - 31.0 * math.sin(al)
    recess = math.sqrt(ra1 ** 2 - rb1 ** 2) - 17.0 * math.sin(al)
    eps = (approach + recess) / pb
    cr = spec["design"]["contact_ratio"]
    assert cr["base_pitch_mm"] == pytest.approx(pb, abs=1e-6)
    assert cr["path_of_approach_mm"] == pytest.approx(approach, abs=1e-6)
    assert cr["path_of_recess_mm"] == pytest.approx(recess, abs=1e-6)
    assert cr["path_of_contact_mm"] == pytest.approx(approach + recess, abs=1e-6)
    assert cr["contact_ratio"] == pytest.approx(eps, abs=1e-6)
    assert 1.5 < eps < 1.7
    # independent closed form
    eps2 = (math.sqrt(ra1 ** 2 - rb1 ** 2) + math.sqrt(ra2 ** 2 - rb2 ** 2) - a * math.sin(al)) / pb
    assert eps2 == pytest.approx(eps, abs=1e-12)


def test_undercut_check(spec, grec):
    zmin = 2.0 / math.sin(math.radians(20.0)) ** 2
    assert zmin == pytest.approx(17.0971, abs=1e-3)
    u17 = grec[17]["undercut_check"]
    u31 = grec[31]["undercut_check"]
    assert u17["z_min_sharp_cutter"] == pytest.approx(zmin, abs=1e-4)
    assert u31["z_min_sharp_cutter"] == pytest.approx(zmin, abs=1e-4)
    assert u17["sharp_cutter_margin_teeth"] < 0  # 17 is nominally just below the sharp-cutter limit
    assert u31["sharp_cutter_margin_teeth"] > 13
    # the generated profile uses a 0.38 m rounded rack tip and starts its involute at the base circle
    assert u17["status"] in ("marginal_but_fillet_clear", "clear")
    assert grec[17]["fillet"]["involute_start_radius_mm"] == pytest.approx(grec[17]["base_radius_mm"], abs=5e-5)
    assert grec[31]["fillet"]["involute_start_radius_mm"] > grec[31]["base_radius_mm"]
    assert grec[17]["fillet"]["cutter_tip_radius_mm"] == pytest.approx(0.76, abs=1e-9)


def test_tooth_thickness_and_backlash(spec, grec, study):
    delta = spec["design"]["flank_thinning_mm_per_flank"]
    assert delta == pytest.approx(0.04, abs=1e-12)
    s_ref = math.pi * 2.0 / 2.0 - 2.0 * delta
    assert s_ref == pytest.approx(3.061592653589793, abs=1e-9)
    for z in (17, 31):
        g = grec[z]
        assert g["tooth_thinning"]["actual_tooth_thickness_at_pitch_mm"] == pytest.approx(s_ref, abs=1e-9)
        assert g["tooth_thickness_mm"]["at_pitch_circle"] == pytest.approx(s_ref, abs=1e-9)
        assert g["tooth_thinning"]["actual_space_width_at_pitch_mm"] == pytest.approx(math.pi * 2.0 - s_ref, abs=1e-9)
        # tip thinner than pitch, root corner thicker than pitch
        assert g["tooth_thickness_mm"]["at_tip"] < s_ref
        assert g["tooth_thickness_mm"]["at_root_corner"] > s_ref
        # half-angle closes consistently: s = 2*psi*r
        assert 2.0 * math.radians(g["tooth_half_angles_deg"]["tip_full"]) * g["tip_radius_mm"] == pytest.approx(
            g["tooth_thickness_mm"]["at_tip"], abs=2e-6)
        assert 2.0 * math.radians(g["tooth_half_angles_deg"]["base"]) * g["base_radius_mm"] == pytest.approx(
            g["tooth_thickness_mm"]["at_base_circle"], abs=2e-5)
    jt = 4.0 * delta
    jn = jt * math.cos(math.radians(20.0))
    assert spec["design"]["backlash"]["circumferential_jt_mm"] == pytest.approx(jt, abs=1e-12)
    assert spec["design"]["backlash"]["normal_jn_mm"] == pytest.approx(jn, abs=1e-6)
    bt = study["backlash_test"]
    assert bt["circumferential_backlash_jt_mm"] == pytest.approx(jt, abs=1e-9)
    assert bt["normal_backlash_jn_mm"] == pytest.approx(jn, abs=1e-6)
    m = bt["gear1_fixed_gear2_rotated"]
    assert m["measured_symmetric_clearance_mm"] == pytest.approx(jn / 2.0, abs=0.006)
    expected_half = math.degrees((jt / 2.0) / 31.0)
    assert m["expected_half_play_deg"] == pytest.approx(expected_half, abs=1e-6)
    assert m["measured_first_contact_delta_deg"] == pytest.approx(expected_half, abs=0.006)
    assert m["measured_total_play_deg"] == pytest.approx(2.0 * expected_half, abs=0.012)
    assert bt["gear2_fixed_gear1_play_deg"] == pytest.approx(math.degrees(jt / 17.0), abs=1e-6)
    # tooth-thickness check against a direct involute evaluation
    for z in (17, 31):
        g = gg.GearDesign(z)
        assert g.s_ref == pytest.approx(s_ref, abs=1e-12)
        for rr in np.linspace(g.r_j + 0.05, g.ra, 7):
            psi = float(g.psi_of(rr))
            alpha_r = math.acos(g.rb / rr)
            expected = g.psi_p + g.inva - (math.tan(alpha_r) - alpha_r)
            assert psi == pytest.approx(expected, abs=1e-12)


# ==========================================================================
# 3. phase contract
# ==========================================================================
def test_phase_contract_formulae(spec):
    pc = spec["phase_contract"]
    assert pc["gear1"]["yaw_rad"] == 0.0
    yaw2 = pc["gear2"]["yaw_rad"]
    assert yaw2 == pytest.approx(math.pi - math.pi / 31.0, abs=1e-12)
    assert pc["gear2"]["yaw_deg"] == pytest.approx(174.19354838709677, abs=1e-9)
    assert pc["gear2"]["yaw_quaternion_wxyz"] == pytest.approx(
        [math.cos(yaw2 / 2.0), 0.0, 0.0, math.sin(yaw2 / 2.0)], abs=1e-9)
    assert pc["placement"]["gear2"]["origin_m"] == [0.048, 0.0, 0.0]
    # general formula: a valley centre lands exactly on pi (toward gear1 at +X)
    for k in range(-3, 4):
        yaw = math.pi - math.pi / 31.0 + 2.0 * math.pi * k / 31.0
        # a valley lands on pi: valley j local centre = (2j+1)*pi/31; with j = -k,
        # world = yaw + (2j+1)*pi/31 = pi
        j = -k
        valley_world = yaw + (2 * j + 1) * math.pi / 31.0
        assert (valley_world - math.pi) % (2.0 * math.pi) == pytest.approx(0.0, abs=1e-12)
        # equivalently pi + (2m+1)pi/Z2 with m = k-1
        assert yaw == pytest.approx(math.pi + (2 * k - 1) * math.pi / 31.0, abs=1e-12)
    # no gear2 tooth centre coincides with pi
    for k in range(31):
        world_tooth = (yaw2 + 2.0 * math.pi * k / 31.0) % (2.0 * math.pi)
        assert abs(world_tooth - math.pi) > 0.05
    # nearest gear2 tooth centres to the line of centres are at pi +- pi/31
    nearest = min(abs(((yaw2 + 2.0 * math.pi * k / 31.0) - math.pi + math.pi) % (2.0 * math.pi) - math.pi)
                  for k in range(31))
    assert nearest == pytest.approx(math.pi / 31.0, abs=1e-12)


def test_phase_geometric_tooth_and_valley(spec, grec):
    """Evaluate the analytic profile at the pitch / tip / root circles on both gears."""
    d1 = gg.GearDesign(17)
    d2 = gg.GearDesign(31)
    yaw2 = spec["phase_contract"]["gear2"]["yaw_rad"]
    # gear1: tooth 0 on +X -> r(0) == tip radius; valley at pi/17 -> root radius
    assert float(d1.r_of_global_angle(0.0)[0]) == pytest.approx(19.0, abs=1e-9)
    assert float(d1.r_of_global_angle(math.pi / 17.0)[0]) == pytest.approx(14.5, abs=1e-9)
    # gear2: local valley 0 at angle pi/31 -> world angle yaw2 + pi/31 = pi
    assert float(d2.r_of_global_angle(math.pi / 31.0)[0]) == pytest.approx(28.5, abs=1e-9)
    ang_world_valley = yaw2 + math.pi / 31.0
    assert ang_world_valley == pytest.approx(math.pi, abs=1e-12)
    # gear2: tooth 0 local 0 -> world yaw2; tooth centres every 2*pi/31
    for k in range(31):
        world = yaw2 + 2.0 * math.pi * k / 31.0
        local = (world - yaw2) % (2.0 * math.pi)
        assert float(d2.r_of_global_angle(local)[0]) == pytest.approx(33.0, abs=1e-9)
    # gear2 at world angle pi (toward gear1) is a valley bottom
    local_at_pi = (math.pi - yaw2) % (2.0 * math.pi)
    assert local_at_pi == pytest.approx(math.pi / 31.0, abs=1e-12)
    assert float(d2.r_of_global_angle(local_at_pi)[0]) == pytest.approx(28.5, abs=1e-9)
    # gear1 at world angle 0 (toward gear2) is a tooth tip
    assert float(d1.r_of_global_angle(0.0)[0]) == pytest.approx(19.0, abs=1e-9)
    # spec stores matching numbers
    assert grec[17]["tooth_half_angles_deg"]["tip_full"] == pytest.approx(1.897916, abs=1e-5)
    assert grec[31]["tooth_half_angles_deg"]["tip_full"] == pytest.approx(1.211434, abs=1e-5)


def test_phase_reduces_to_no_collision_and_correct_nesting(spec, study):
    """End-to-end: true profiles do not collide at the nominal pose / through the cycle."""
    d1 = gg.GearDesign(17)
    d2 = gg.GearDesign(31)
    yaw2 = gg.yaw2_rad(31)
    P1 = gg._rotate2(gg.study_tooth_polygon(d1), 0.0)
    P2 = gg._rotate2(gg.study_tooth_polygon(d2), yaw2) + np.array([48.0, 0.0])
    # symmetric pose: half-backlash clearance on both flanks
    dist = min(gg._polygon_distance(P1, p) for p in
               [gg._rotate2(gg.study_tooth_polygon(d2), yaw2 + 2 * math.pi * k / 31) + np.array([48.0, 0.0])
                for k in range(31)])
    assert dist == pytest.approx(0.075, abs=0.006)
    # exact tooth 0 of gear 1 is the nearest one and sits in gear2's valley 0
    assert dist > 0.0
    # over the full mesh cycle the true profiles remain non-overlapping and close
    assert 0.06 < study["actual_profiles"]["min_clearance_over_cycle_mm"] < 0.08
    assert study["actual_profiles"]["max_clearance_over_cycle_mm"] < 0.09
    # gear2 world tooth 0 is at yaw2, so the valley between tooth 0 and 1 faces gear1
    assert ((yaw2 + 0.5 * 2 * math.pi / 31) % (2 * math.pi)) == pytest.approx(math.pi, abs=1e-12)


# ==========================================================================
# 4. visual meshes (STL & GLB)
# ==========================================================================
def test_visual_stl_watertight_and_dimensions(spec, grec):
    for z, name in [(17, "gear_z17"), (31, "gear_z31")]:
        path = ASSETS / f"{name}.stl"
        raw = trimesh.load(path, force="mesh")
        assert raw.is_watertight, f"{name} STL not watertight"
        assert raw.is_winding_consistent
        assert raw.is_volume
        assert raw.volume > 0
        m = load_stl_mm(path)
        r = np.hypot(m.vertices[:, 0], m.vertices[:, 1])
        g = grec[z]
        assert r.max() == pytest.approx(g["tip_radius_mm"], abs=0.002)
        assert m.vertices[:, 2].min() == pytest.approx(-7.0, abs=1e-6)
        assert m.vertices[:, 2].max() == pytest.approx(+7.0, abs=1e-6)
        # overall envelope is toothed, not a cylinder: many distinct radii from root to tip
        assert r.min() < 3.5 and r.max() > 18.0
        # bore is open: no vertex inside the bore radius
        assert r.min() >= g["bore_radius_mm"] - 1e-6
        assert r.min() == pytest.approx(g["bore_radius_mm"], abs=0.002)
        # STL vertex count matches the spec
        assert len(raw.vertices) == g["visual_mesh"]["total_vertices"]
        assert len(raw.faces) == g["visual_mesh"]["total_faces"]
        assert len(g["visual_mesh"]["shells"]) == (9 if z == 17 else 10)
        # after STL round-trip no coincident distinct vertices remain (clean 2-manifold)
        assert len(np.unique(np.round(np.asarray(m.vertices), 6), axis=0)) == len(m.vertices)


def test_visual_stl_phase_from_mesh_vertices(grec):
    """Recover tooth centres and valley bottoms directly from exported STL vertices."""
    for z, name in [(17, "gear_z17"), (31, "gear_z31")]:
        path = ASSETS / f"{name}.stl"
        m = load_stl_mm(path)
        g = grec[z]
        ra = g["tip_radius_mm"]
        rf = g["root_radius_mm"]
        r = np.hypot(m.vertices[:, 0], m.vertices[:, 1])
        ang = np.arctan2(m.vertices[:, 1], m.vertices[:, 0]) % (2 * math.pi)
        # tip vertices exist only around the tooth centres; recover centres by clustering
        tip = ang[r > ra - 0.002]
        assert len(tip) > 10
        # every tooth centre has at least one tip vertex within 5 mrad
        for k in range(z):
            c = 2 * math.pi * k / z
            d = np.abs((tip - c + math.pi) % (2 * math.pi) - math.pi)
            assert d.min() < 0.005, f"gear_z{z}: no tip vertex at tooth centre {k}"
        # the tooth centre at angle 0 is present in both gears (gear-local convention)
        assert np.abs((tip + math.pi) % (2 * math.pi) - math.pi).min() < 0.005
        # at each valley centre the widest rim material is the root arc (not a tooth)
        for k in range(z):
            c = 2 * math.pi * k / z + math.pi / z
            d = np.abs((ang - c + math.pi) % (2 * math.pi) - math.pi)
            sel = (d < 0.003) & (r > rf - 1e-3)
            assert sel.any(), f"gear_z{z}: no root-arc vertex at valley {k}"
            assert r[sel].max() < rf + 0.03, f"gear_z{z}: material above root at valley {k}"
            assert r[sel].max() == pytest.approx(rf, abs=0.03)
    # After gear2 yaw = pi - pi/31 its local valley 0 maps to world angle pi.
    yaw2 = gg.yaw2_rad(31)
    assert (yaw2 + math.pi / 31.0) == pytest.approx(math.pi, abs=1e-12)


def test_tip_chamfer_and_keyway(spec, grec):
    """Measure the 45 deg tip chamfer and the keyed bore on the exported STL."""
    for z, name in [(17, "gear_z17"), (31, "gear_z31")]:
        g = grec[z]
        m = load_stl_mm(ASSETS / f"{name}.stl")
        v = np.asarray(m.vertices)
        r = np.hypot(v[:, 0], v[:, 1])
        ra = g["tip_radius_mm"]
        edge = ra - 0.45
        top = np.abs(v[:, 2] - 5.0) < 1e-6
        full = np.abs(v[:, 2] - 4.55) < 1e-6
        assert top.any() and full.any()
        assert r[top].max() == pytest.approx(edge, abs=0.002)
        assert r[full].max() == pytest.approx(ra, abs=0.002)
        assert r[top].max() < r[full].max() - 0.4  # real chamfer, not a flat cylinder
        # keyway at +X: the bore back face is at x = bore/2 + KEYWAY_DEPTH = 3.6 / 4.1 mm
        rb = g["bore_radius_mm"]
        back = rb + 1.0
        ksel = (np.abs(v[:, 2]) < 6.6) & (np.abs(v[:, 1]) < 1.15) & (v[:, 0] > rb + 0.05) & (r < back + 0.3)
        assert ksel.any()
        assert v[ksel, 0].max() == pytest.approx(back, abs=0.01)   # keyway back face x = rb + 1.0
        assert r[ksel].max() == pytest.approx(math.hypot(back, 1.0), abs=0.01)  # corner of the keyway
        # a circular bore of radius rb also exists away from the keyway
        away = (v[:, 0] < 0) & (np.abs(v[:, 1]) < 0.8) & (r < rb + 0.3) & (np.abs(v[:, 2]) < 6.6)
        assert away.any()
        assert np.abs(r[away] - rb).min() < 0.002


def test_glb_named_meshes_and_pbr_materials(spec, grec):
    for z, name, mat_key in [(17, "gear_z17", "steel_hardened"), (31, "gear_z31", "bronze_phosphor")]:
        glb = ASSETS / f"{name}.glb"
        j = _glb_json(glb)
        assert j["asset"]["version"] == "2.0"
        mats = j["materials"]
        assert len(mats) == 1
        mat = mats[0]
        pbr = mat["pbrMetallicRoughness"]
        mdef = spec["materials"][mat_key]
        assert mat["name"] == mdef["name"]
        assert mat["name"] in ("Hardened alloy steel (satin, 42CrMo4-like)", "Phosphor bronze CuSn8 (machined, satin)")
        assert pbr["metallicFactor"] == pytest.approx(0.95, abs=1e-9)
        assert pbr["roughnessFactor"] == pytest.approx(0.30 if z == 17 else 0.36, abs=1e-9)
        # trimesh quantises 8-bit baseColorFactor in GLB -> allow 1/255 rounding
        assert pbr["baseColorFactor"][:3] == pytest.approx(mdef["baseColorFactor"][:3], abs=2.0 / 255.0)
        assert len(j["meshes"]) == (9 if z == 17 else 10)
        names = {n["name"] for n in j["nodes"]}
        assert f"{name}_rim" in names
        assert f"{name}_hub" in names
        assert f"{name}_web_inner_collar" in names
        assert f"{name}_web_outer_collar" in names
        for k in range(5 if z == 17 else 6):
            assert f"{name}_spoke_{k:02d}" in names
        # every glTF primitive carries the material and POSITION/NORMAL
        for mesh in j["meshes"]:
            for prim in mesh["primitives"]:
                assert prim["material"] == 0
                assert set(prim["attributes"]) >= {"POSITION", "NORMAL"}
        # trimesh can reload the scene with all named geometries
        scene = trimesh.load(glb)
        assert len(scene.geometry) == (9 if z == 17 else 10)


# ==========================================================================
# 5. convex collision pieces
# ==========================================================================
def test_collision_piece_counts_and_geometry(spec, grec):
    for z in (17, 31):
        g = grec[z]
        col = spec["collision"][f"gear_z{z}"]
        pieces = col["pieces"]
        assert col["piece_count"] == len(pieces) == z + 24
        teeth = [p for p in pieces if p["kind"] == "tooth"]
        rings = [p for p in pieces if p["kind"] == "ring"]
        assert len(teeth) == z and len(rings) == 24
        assert teeth[0]["collision_group"] == f"gear_z{z}_teeth"
        assert rings[0]["collision_group"] == f"gear_z{z}_body"
        assert g["collision_proxies"]["tooth_prisms"] == z
        assert g["collision_proxies"]["ring_sectors"] == 24
        assert g["collision_proxies"]["all_watertight"] is True
        assert g["collision_proxies"]["all_convex"] is True
        for p in pieces:
            stl = ROOT / p["stl_path"]
            assert stl.exists()
            assert sha256(stl) == p["stl_sha256"]
            m = trimesh.load(stl, force="mesh")
            assert m.is_watertight
            assert m.is_winding_consistent
            mm = m.copy()
            mm.apply_scale(1000.0)
            # STL is convex: its convex hull volume equals the mesh volume
            hull = ConvexHull(mm.vertices)
            assert hull.volume == pytest.approx(abs(mm.volume), rel=1e-6)
            assert abs(mm.volume) == pytest.approx(p["volume_mm3"], rel=1e-6)
            assert len(mm.vertices) == p["vertex_count"]
            assert len(mm.vertices) == len(p["convex_hull_vertices_local_m"])
            # vertex recovery: gear-frame hull vertices = local + position
            hv_gear = np.array(p["convex_hull_vertices_gear_m"]) * 1000.0
            hv_local = np.array(p["convex_hull_vertices_local_m"]) * 1000.0
            pos = np.array(p["position_in_gear_frame_m"]) * 1000.0
            assert np.allclose(hv_local + pos, hv_gear, atol=1e-6)
            # STL vertices (after recentring) are the local hull vertices
            vv_sorted = np.sort(mm.vertices, axis=0)
            hv_sorted = np.sort(hv_local, axis=0)
            assert vv_sorted.shape == hv_sorted.shape
            assert np.allclose(vv_sorted, hv_sorted, atol=2e-5)
            r = np.hypot(hv_gear[:, 0], hv_gear[:, 1])
            if p["kind"] == "tooth":
                assert hv_gear[:, 2].min() == pytest.approx(-5.0, abs=1e-6)
                assert hv_gear[:, 2].max() == pytest.approx(+5.0, abs=1e-6)
                assert r.max() == pytest.approx(g["tip_radius_mm"], abs=0.002)
                assert r.min() == pytest.approx(g["root_radius_mm"], abs=0.002)
            else:
                assert hv_gear[:, 2].min() == pytest.approx(-7.0, abs=1e-6)
                assert hv_gear[:, 2].max() == pytest.approx(+7.0, abs=1e-6)
                # open bore: chord inradius equals the nominal bore radius; the
                # polygon corner vertices sit at r = bore_radius / cos(7.5 deg)
                assert r.min() == pytest.approx(g["bore_radius_mm"] / math.cos(math.radians(7.5)), abs=1e-6)
                assert r.max() == pytest.approx(g["root_radius_mm"], abs=1e-6)


def test_collision_ring_sector_tiling_and_bore(spec, grec, study):
    for z in (17, 31):
        g = grec[z]
        col = spec["collision"][f"gear_z{z}"]
        rings = [p for p in col["pieces"] if p["kind"] == "ring"]
        polys = []
        for p in rings:
            hv = np.array(p["convex_hull_vertices_gear_m"]) * 1000.0
            poly = hv[:len(hv) // 2, :2]  # first z-ring
            assert gg._polygon_is_convex_ccw(poly)
            polys.append(poly)
        # adjacent sectors share their radial boundary edges exactly
        max_mis = 0.0
        for i in range(24):
            p = polys[i]
            q = polys[(i + 1) % 24]
            prev = polys[(i - 1) % 24]
            max_mis = max(max_mis,
                          float(np.linalg.norm(p[-1] - q[0])),
                          float(np.linalg.norm(p[1] - prev[-2])))
        assert max_mis < 1e-6, f"ring sectors do not tile: {max_mis} mm"
        # inner chords tangent to the bore circle; outer vertices on the root circle
        for p in polys:
            # p = [inner0, outer..., inner1]; the inner chord joins p[0] and p[-1]
            d = np.linalg.norm(p[-1] - p[0])
            if d > 1e-9:
                # distance from origin to inner chord
                line = p[-1] - p[0]
                dist = abs(p[0][0] * line[1] - p[0][1] * line[0]) / d
                assert dist == pytest.approx(g["bore_radius_mm"], abs=1e-6)
        area = sum(gg._polygon_props(p)["area_mm2"] for p in polys)
        rv = study["ring_sector_validation"][f"gear_z{z}"]
        assert rv["all_convex_ccw"] is True
        assert rv["max_tiling_mismatch_mm"] < 1e-6
        assert rv["inner_inradius_mm"] == pytest.approx(g["bore_radius_mm"], abs=1e-6)
        assert rv["bore_across_flats_mm"] == pytest.approx(g["bore_diameter_mm"], abs=1e-6)
        assert rv["outer_max_radius_mm"] == pytest.approx(g["root_radius_mm"], abs=1e-6)
        assert rv["ring_polygon_area_mm2"] == pytest.approx(area, abs=0.01)
        assert 0.995 < rv["area_ratio"] < 1.0
        assert rv["z_range_mm"] == [-7.0, 7.0]


def test_tooth_hull_preserves_gap_and_does_not_intrude(spec, grec, study):
    """The root-trimmed tooth prism must stay inside the true gap at all radii the mating tip reaches."""
    for z, beta, tip_reach in [(17, 6.0, 15.0), (31, 4.0, 29.0)]:
        g = grec[z]
        assert g["collision_proxies"]["root_trim_deg"] == beta
        col = spec["collision"][f"gear_z{z}"]
        tooth0 = [p for p in col["pieces"] if p["kind"] == "tooth" and p["index"] == 0][0]
        hv = np.array(tooth0["convex_hull_vertices_gear_m"]) * 1000.0
        hp = hv[:len(hv) // 2, :2]
        assert gg._polygon_is_convex_ccw(hp)
        # local tooth centre at 0 for tooth 0; hull root stem ends at +-beta, while the
        # active involute starts at the fillet junction psi_j (> beta)
        ang = np.degrees(np.arctan2(hp[:, 1], hp[:, 0]))
        rad = np.hypot(hp[:, 0], hp[:, 1])
        # the outermost angular point of the hull is the involute junction if it lies
        # outside the root stem, otherwise the root stem corner at +-beta
        assert ang.max() == pytest.approx(
            max(beta, g["tooth_half_angles_deg"]["involute_start_junction"]), abs=1e-4)
        base_ang = ang[np.abs(rad - g["root_radius_mm"]) < 1e-4]
        assert len(base_ang) == 2
        assert np.abs(base_ang).max() == pytest.approx(beta, abs=1e-4)
        design = gg.GearDesign(z)
        rows = [r for r in study["tooth_gap_preservation"]["rows"] if r["gear"] == f"gear_z{z}"]
        for row in rows:
            if row["radius_mm"] >= tip_reach - 0.01:
                # gap half-angle of the hull is >= the true gap half-angle (hull is inscribed / slightly thinner)
                assert row["gap_loss_deg_per_flank"] <= 0.003, row
                assert row["gap_loss_mm_per_flank"] <= 0.004, row
        # explicit check: at the deepest tip reach, hull clearance is not smaller than true clearance
        tip = study["deepest_tip_root_clearance"]["gear2_tip_in_gear1_root" if z == 17 else "gear1_tip_in_gear2_root"]
        assert tip["hull_clearance_per_flank_mm"] >= tip["actual_clearance_per_flank_mm"] - 0.01
        assert tip["hull_clearance_per_flank_mm"] > 0.2
        # root corner is deliberately relieved: hull root stem is narrower than the actual root corner
        rt = study["tooth_gap_preservation"]["root_trim"][f"gear_z{z}"]
        assert rt["root_trim_half_angle_deg"] == beta
        assert rt["root_corner_half_angle_deg"] > beta
        assert rt["uncovered_radial_height_at_trim_angle_mm"] > 0.1
        # documented root relief: z17 is the larger wedge
        if z == 17:
            assert rt["uncovered_radial_height_at_trim_angle_mm"] > 1.0


# ==========================================================================
# 6. collision study
# ==========================================================================
def test_collision_study_headline_results(study):
    s = study["summary"]
    assert study["configuration"]["center_distance_mm"] == 48.0
    assert study["configuration"]["gear2"]["yaw_deg"] == pytest.approx(174.193548387, abs=1e-6)
    # true profiles: symmetric half-backlash clearance, no collisions
    assert 0.06 < study["actual_profiles"]["min_clearance_over_cycle_mm"] < 0.08
    assert 0.07 < study["actual_profiles"]["clearance_at_symmetric_phase_mm"] < 0.08
    assert s["actual_min_clearance_mm"] == study["actual_profiles"]["min_clearance_over_cycle_mm"]
    # final convex decomposition: no penetration, gap ~ half backlash
    assert s["decomposed_hull_penetrating_steps"] == 0
    assert s["decomposed_hull_min_sat_gap_mm"] > 0.05
    assert s["decomposed_hull_min_sat_gap_mm"] == pytest.approx(0.075, abs=0.01)
    assert study["decomposed_convex_proxies"]["penetrating_steps"] == 0
    assert study["decomposed_convex_proxies"]["root_trim_deg"] == {"gear_z17": 6.0, "gear_z31": 4.0}
    # naive full-root hull: false interference at every step
    assert s["full_root_hull_penetrating_steps"] == 360
    assert s["full_root_hull_min_sat_gap_mm"] < -0.2
    assert study["full_root_convex_hulls"]["penetrating_steps"] == 360
    # single hull baseline: R19 + R33 - 48 = 4 mm overlap
    assert s["single_hull_overlap_mm"] == pytest.approx(4.0, abs=1e-9)
    assert study["single_convex_hull_baseline"]["analytical_overlap_mm"] == pytest.approx(4.0, abs=1e-9)
    assert study["single_convex_hull_baseline"]["min_sat_gap_mm"] < -3.0
    # ordering: single hull << full-root hull << trimmed hulls
    assert s["full_root_hull_min_sat_gap_mm"] < s["decomposed_hull_min_sat_gap_mm"]


def test_deepest_tip_root_clearance(study):
    g2_in_1 = study["deepest_tip_root_clearance"]["gear2_tip_in_gear1_root"]
    g1_in_2 = study["deepest_tip_root_clearance"]["gear1_tip_in_gear2_root"]
    assert g2_in_1["geometric_radial_clearance_mm"] == pytest.approx(0.5, abs=1e-9)
    assert g1_in_2["geometric_radial_clearance_mm"] == pytest.approx(0.5, abs=1e-9)
    assert g2_in_1["tip_corner_radius_from_root_centre_mm"] == pytest.approx(15.0236, abs=0.002)
    assert g1_in_2["tip_corner_radius_from_root_centre_mm"] == pytest.approx(29.0172, abs=0.002)
    assert g2_in_1["actual_clearance_per_flank_mm"] == pytest.approx(0.300, abs=0.02)
    assert g1_in_2["actual_clearance_per_flank_mm"] == pytest.approx(0.333, abs=0.02)
    assert g2_in_1["hull_clearance_per_flank_mm"] >= g2_in_1["actual_clearance_per_flank_mm"] - 0.01
    assert g1_in_2["hull_clearance_per_flank_mm"] >= g1_in_2["actual_clearance_per_flank_mm"] - 0.01


def test_ring_validation_and_root_trim(study):
    for z, beta, height in [(17, 6.0, 1.54), (31, 4.0, 0.43)]:
        rv = study["ring_sector_validation"][f"gear_z{z}"]
        assert rv["sector_count"] == 24 and rv["sector_angle_deg"] == 15.0
        assert rv["all_convex_ccw"] is True
        assert rv["max_tiling_mismatch_mm"] < 1e-6
        assert rv["bore_open"] is True
        assert rv["inner_inradius_mm"] == pytest.approx(5.2 / 2 if z == 17 else 6.2 / 2, abs=1e-9)
        assert rv["bore_across_flats_mm"] == pytest.approx(5.2 if z == 17 else 6.2, abs=1e-9)
        assert rv["inner_corner_radius_mm"] == pytest.approx(rv["inner_inradius_mm"] / math.cos(math.radians(7.5)), abs=1e-4)
        assert rv["outer_max_radius_mm"] == pytest.approx(14.5 if z == 17 else 28.5, abs=1e-9)
        assert 0.995 < rv["area_ratio"] < 1.0
        rt = study["tooth_gap_preservation"]["root_trim"][f"gear_z{z}"]
        assert rt["root_trim_half_angle_deg"] == beta
        assert rt["uncovered_radial_height_at_trim_angle_mm"] == pytest.approx(height, abs=0.03)
        assert rt["uncovered_root_angular_range_deg"][0] == beta


# ==========================================================================
# 7. MuJoCo smoke test (if MuJoCo is installed and the smoke ran)
# ==========================================================================
def test_mujoco_smoke(smoke):
    assert smoke["status"] == "pass"
    assert smoke["model_nq"] == 2
    assert smoke["model_ngeom"] == 96
    assert smoke["n_geoms_gear1"] == 41
    assert smoke["n_geoms_gear2"] == 55
    target = -17.0 / 31.0
    exp_lag = smoke["expected_backlash_takeup_lag_deg"]
    assert exp_lag == pytest.approx(0.1479, abs=0.001)
    for key in ("unloaded", "loaded_20mNm"):
        r = smoke["runs"][key]
        assert r["status"] == "pass", key
        assert r["finite_state"] is True
        assert r["transmission_ratio_velocity_mean"] == pytest.approx(target, abs=0.01), key
        assert r["transmission_ratio_q_slope"] == pytest.approx(target, abs=0.01), key
        assert r["measured_lag_deg"] == pytest.approx(exp_lag, abs=0.04), key
        assert r["lag_std_deg"] < 0.05, key
        assert r["ncon_max"] > 0
        assert r["ncon_max"] <= 8
        q1 = np.array(r["trajectory_sample"]["q1_deg"])
        q2 = np.array(r["trajectory_sample"]["q2_deg"])
        assert q1[-1] > 20.0 and q2[-1] < -10.0       # gear2 rotates opposite to gear1
        assert np.all(np.diff(q1) > 0)                 # gear1 driven positive
        assert np.all(np.diff(q2) < 0)                 # gear2 follows negative
    assert smoke["runs"]["loaded_20mNm"]["load_torque_Nm"] == 0.02
    assert smoke["runs"]["unloaded"]["load_torque_Nm"] == 0.0
    # model files and every referenced collision STL exist
    for key in ("model_unloaded", "model_loaded"):
        xml = ROOT / smoke[key]
        assert xml.exists()
        txt = xml.read_text(encoding="utf-8")
        for z in (17, 31):
            assert f"g{z}_tooth_00" in txt
            assert f"g{z}_ring_23" in txt
        import re
        for f in re.findall(r'file="([^"]+)"', txt):
            assert (xml.parent / f).resolve().exists(), f


# ==========================================================================
# 8. determinism of the pure generators
# ==========================================================================
def test_parametric_functions_deterministic():
    d = gg.GearDesign(17)
    a1 = gg.tooth_hull_polygon(d, 6.0)
    a2 = gg.tooth_hull_polygon(d, 6.0)
    assert np.array_equal(a1, a2)
    r1 = gg.ring_sector_polygon(d, 2.6, 5)
    r2 = gg.ring_sector_polygon(d, 2.6, 5)
    assert np.array_equal(r1, r2)
    # a second independent export of one collision piece is byte-identical
    import tempfile
    p = gg.collision_pieces(d, gg.GEAR_CONFIG[17])[0]
    with tempfile.TemporaryDirectory() as td:
        old = gg.COLLISION_DIR
        try:
            gg.COLLISION_DIR = Path(td)
            rec1 = gg.export_collision_piece(dict(p))
            raw1 = (Path(td) / p["filename"]).read_bytes()
            rec2 = gg.export_collision_piece(dict(p))
            raw2 = (Path(td) / p["filename"]).read_bytes()
            assert raw1 == raw2
            assert rec1["stl_sha256"] == rec2["stl_sha256"]
        finally:
            gg.COLLISION_DIR = old
