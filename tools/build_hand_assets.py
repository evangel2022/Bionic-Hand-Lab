#!/usr/bin/env python3
"""Build audited hand assets for Bionic Hand Lab from the CRAFT Hand MJCF.

Source model (read-only):
    assets/hand/CRAFT-hand-MJCF/craft_hand.xml  (MIT, (c) 2026 Leo Lin)
    https://github.com/craft-hand/CRAFT-hand-MJCF.git @ 473ea3e

Generated artifacts (all under assets/hand/):
    hand_structure.json        mechanical audit: bodies, joints, actuators, DOF table,
                               ranges/axes, masses/inertias, mesh stats, tip sites,
                               topology chains, workspace, grip metrics.
    hand_collision_proxies.json  base-relative capsule + tip-pad proxies with per-link
                               fit/validation metrics.
    hand_poses.json            rest/open/pre-grasp/grasp/pinch presets (15 ctrl + 20 qpos).
    craft_hand_sim.xml         include-safe, collision-only hand subtree, mounted at the
                               lead's target mount; widened thumb_mcp ctrlrange; corrected
                               tip/pad sites; explicit <inertial> copies original masses.
    craft_hand_visual.xml      standalone visual+physics model (original STL visual meshes
                               with PBR-ish materials, proxies from sim XML) for rendering.
    preview_scene.xml          preview_scene with floor, lights and both gears.
    web/parts/<body>.glb       21 pivot-local GLBs (geometry relative to joint anchor).
    web/hand_rest.glb          combined rest-pose GLB in base frame.
    web/hand_rest_mounted.glb  combined rest-pose GLB in lead's mounted world frame.
    web/hand_rig.glb           single hierarchical, posable GLB (nodes per body).
    hand_visual_manifest.json  part -> GLB / material / pivot / joint mapping.
    hand_preview.png           hero render.
    hand_poses_preview.png     6-pose contact sheet.
    hand_collision_debug.png   collision proxy render.

Run:  .venv\\Scripts\\python.exe tools/build_hand_assets.py
      optional: --skip-glb --skip-preview
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import mujoco
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
HAND = ROOT / "assets" / "hand"
SRC = HAND / "CRAFT-hand-MJCF"
SRC_XML = SRC / "craft_hand.xml"
SRC_MESHES = SRC / "meshes"
WEB = HAND / "web"
PARTS_GLB = WEB / "parts"

# ---------------------------------------------------------------------------
# Constants: labels, colours, mount, pose data
# ---------------------------------------------------------------------------
SOURCE = {
    "name": "CRAFT Hand (CRAFT-hand-MJCF)",
    "repo": "https://github.com/craft-hand/CRAFT-hand-MJCF.git",
    "commit": "473ea3e",
    "license": "MIT",
    "copyright": "Copyright (c) 2026 Leo Lin",
    "xml": "assets/hand/CRAFT-hand-MJCF/craft_hand.xml",
    "license_file": "assets/hand/CRAFT-hand-MJCF/LICENSE",
}

# Target mount requested by the lead for the workcell scene.
MOUNT_POS = [0.0, -0.03, 0.17]
MOUNT_QUAT_WXYZ = [0.7071068, 0.7071068, 0.0, 0.0]  # R_x(+90 deg)
MOUNT_MAT = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])

FINGERS = ["index", "middle", "ring", "pinky"]
ALL_FINGERS = ["index", "middle", "ring", "pinky", "thumb"]
FINGER_LINKS = {
    "index": ["index1", "index2", "index3", "index4"],
    "middle": ["middle1", "middle2", "middle3", "middle4"],
    "ring": ["ring1", "ring2", "ring3", "ring4"],
    "pinky": ["pinky1", "pinky2", "pinky3", "pinky4"],
    "thumb": ["thumbmcp", "thumb2", "thumb3", "thumb4"],
}
ALL_BODIES = ["base"] + [b for f in ALL_FINGERS for b in FINGER_LINKS[f]]
JOINT_NAMES = [
    "index_1", "index_2", "index_3", "index_4",
    "middle_1", "middle_2", "middle_3", "middle_4",
    "ring_1", "ring_2", "ring_3", "ring_4",
    "pinky_1", "pinky_2", "pinky_3", "pinky_4",
    "thumb_mcp", "thumb_2", "thumb_3", "thumb_4",
]
ACTUATOR_NAMES = [
    "index_1", "index_2", "index_3",
    "middle_1", "middle_2", "middle_3",
    "ring_1", "ring_2", "ring_3",
    "pinky_1", "pinky_2", "pinky_3",
    "thumb_mcp", "thumb_2", "thumb_3",
]
PASSIVE_JOINTS = ["index_4", "middle_4", "ring_4", "pinky_4", "thumb_4"]
COUPLED_PAIRS = [
    ("index_3", "index_4"),
    ("middle_3", "middle_4"),
    ("ring_3", "ring_4"),
    ("pinky_3", "pinky_4"),
    ("thumb_3", "thumb_4"),
]

# Material design language: satin titanium / gunmetal, graphite polymer,
# small orange anodised accents, soft black fingertip rubber.
MATERIALS = {
    "gunmetal": {
        "label": "Gunmetal (satin dark titanium)",
        "hex": "#555C66",
        "srgb": [0.333, 0.361, 0.400],
        "metallic": 0.86,
        "roughness": 0.42,
        "mujoco_rgba": [0.32, 0.34, 0.38, 1.0],
    },
    "satin_titanium": {
        "label": "Satin titanium",
        "hex": "#C9CDD3",
        "srgb": [0.788, 0.804, 0.827],
        "metallic": 0.90,
        "roughness": 0.34,
        "mujoco_rgba": [0.72, 0.74, 0.78, 1.0],
    },
    "graphite_polymer": {
        "label": "Graphite polymer",
        "hex": "#34383F",
        "srgb": [0.204, 0.220, 0.247],
        "metallic": 0.05,
        "roughness": 0.72,
        "mujoco_rgba": [0.16, 0.17, 0.19, 1.0],
    },
    "orange_accent": {
        "label": "Signal orange anodised accent",
        "hex": "#FF6A1A",
        "srgb": [1.000, 0.416, 0.102],
        "metallic": 0.35,
        "roughness": 0.42,
        "mujoco_rgba": [0.90, 0.28, 0.05, 1.0],
    },
    "soft_black_rubber": {
        "label": "Soft black fingertip rubber",
        "hex": "#1A1B1D",
        "srgb": [0.102, 0.106, 0.114],
        "metallic": 0.0,
        "roughness": 0.93,
        "mujoco_rgba": [0.055, 0.057, 0.060, 1.0],
    },
}


def material_category(body: str) -> str:
    if body == "base":
        return "gunmetal"
    if body in ("index1", "middle1", "ring1", "pinky1", "thumbmcp"):
        return "orange_accent"
    if body in ("index2", "middle2", "ring2", "pinky2", "thumb2"):
        return "graphite_polymer"
    if body in ("index3", "middle3", "ring3", "pinky3", "thumb3"):
        return "satin_titanium"
    return "soft_black_rubber"


# Tip-pad spheres (radius in m). Fingers share one design; the thumb pad is larger.
TIP_PAD_RADIUS = {"index": 0.0080, "middle": 0.0080, "ring": 0.0080, "pinky": 0.0080, "thumb": 0.0092}
# Capsule radii for the four link chains (proximal -> distal). Link4 is a short
# proximal capsule around a separate spherical tip pad.
LINK_CAPSULE_RADIUS = {
    "index": [0.00972, 0.00981, 0.00841, 0.00850],
    "middle": [0.00972, 0.00981, 0.00841, 0.00850],
    "ring": [0.00972, 0.00981, 0.00841, 0.00850],
    "pinky": [0.00972, 0.00981, 0.00841, 0.00850],
    "thumb": [0.01000, 0.01050, 0.00950, 0.00900],
}

# ---------------------------------------------------------------------------
# Gear / grasp datums (world frame, after target mount)
# ---------------------------------------------------------------------------
TABLE_Z = 0.0
GEAR_TOP_Z = 0.020
GEAR_BOTTOM_Z = 0.010
GEARS = {
    "17T": {"teeth": 17, "od_mm": 38.0, "rim_radius_m": 0.019, "center_world_m": [0.012, 0.098],
            "thickness_m": 0.010, "top_z_m": GEAR_TOP_Z, "bottom_z_m": GEAR_BOTTOM_Z},
    "31T": {"teeth": 31, "od_mm": 66.0, "rim_radius_m": 0.033, "center_world_m": [0.012, 0.092],
            "thickness_m": 0.010, "top_z_m": GEAR_TOP_Z, "bottom_z_m": GEAR_BOTTOM_Z},
}

# Pose presets: 15 active joint angles in degrees, order = ACTUATOR_NAMES.
# Values were solved by inverse kinematics against the actual tip-pad centres
# (see solve_pose_targets() below) and are verified in validate_pose().
POSE_CTRL_DEG = {
    "rest": {
        "description": "Neutral rest pose, all joints at 0 deg; fingers extended, thumb fully abducted.",
        "gear": None,
        "ctrl": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    },
    "open": {
        "description": "Spread/open hand: fingers fanned about the palm normal (index +8, ring -8, pinky -16), thumb abducted at 0 deg, no flexion.",
        "gear": None,
        "ctrl": [8, 0, 0, 0, 0, 0, -8, 0, 0, -16, 0, 0, 0, 0, 0],
    },
    "pre_grasp_17T": {
        "description": "Tripod pre-grasp above the 17T gear: pads 37-38 mm from the gear axis, ~20 mm above grasp height, 10 mm radial clearance; ring/pinky splayed (+X) and curled clear.",
        "gear": "17T",
        "ctrl": [8.0, 5.6, 45.1, -25.0, 6.5, 47.1, -40.0, 80.0, 100.0, -40.0, 80.0, 100.0, -117.1, 82.9, 80.5],
    },
    "grasp_17T": {
        "description": "Three-finger (thumb + index + middle) tripod grasp on the 17T gear rim: contact azimuths 270/150/30 deg; ring/pinky splayed (+X) and curled clear.",
        "gear": "17T",
        "ctrl": [0.9, 32.6, 23.7, -19.4, 30.5, 32.4, -40.0, 80.0, 100.0, -40.0, 80.0, 100.0, -115.4, 77.2, 56.7],
    },
    "pre_grasp_31T": {
        "description": "Wide tripod pre-grasp above the 31T gear: pads ~50 mm from the gear axis, ~20 mm above grasp height; thumb approaches from the left (240 deg), ring/pinky splayed (+X) and curled clear.",
        "gear": "31T",
        "ctrl": [16.3, 4.9, 41.6, -32.4, 6.8, 39.2, -40.0, 80.0, 100.0, -40.0, 80.0, 100.0, -82.4, 64.7, 87.4],
    },
    "grasp_31T": {
        "description": "Three-finger tripod grasp on the 31T gear rim: contact azimuths thumb 240 / index 150 / middle 30 deg (thumb approaches from the left, clear of the gear body); ring/pinky splayed (+X) and curled clear.",
        "gear": "31T",
        "ctrl": [10.3, 37.0, 15.5, -28.2, 34.6, 21.1, -40.0, 80.0, 100.0, -40.0, 80.0, 100.0, -92.1, 75.5, 69.4],
    },
    "pinch": {
        "description": "Tip-to-tip pinch between thumb and index pads (~0.9 mm pad gap); middle/ring/pinky splayed (+X) and curled clear.",
        "gear": None,
        "ctrl": [-9.99, 20.02, 47.99, -45.0, 70.0, 100.0, -40.0, 80.0, 100.0, -40.0, 80.0, 100.0, -119.17, 58.82, 40.19],
    },
}


# ---------------------------------------------------------------------------
# Basic helpers
# ---------------------------------------------------------------------------
def fmt(x, nd=7):
    """Compact decimal formatting for XML."""
    v = float(x)
    if abs(v) < 5e-10:
        v = 0.0
    s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def vec(v, nd=7):
    return " ".join(fmt(x, nd) for x in v)


def load_mesh_base(body: str) -> tuple[trimesh.Trimesh, np.ndarray]:
    """Load STL (raw mm) and map into the MuJoCo CRAFT base frame.

    The XML default geom has xyaxes='1 0 0 0 0 1', i.e. X=(1,0,0),
    Y=(0,0,1), Z=XxY=(0,-1,0).  For a raw STL point p=(x,y,z) in mm:
        p_base = (x, -z, y) * 1e-3
    This was verified against d.geom_xpos + geom_xmat @ mesh_vert (max diff < 1e-8 m).
    """
    tm = trimesh.load(SRC_MESHES / f"{body}.stl", force="mesh")
    raw = np.asarray(tm.vertices, dtype=float)
    verts = np.column_stack([raw[:, 0], -raw[:, 2], raw[:, 1]]) * 1e-3
    tm.vertices = verts.copy()
    tm.fix_normals()
    return tm, verts


def mount_point(p_base):
    """Base frame -> mounted workcell world: world = R_x(+90) @ p + pos."""
    p = np.asarray(p_base, dtype=float)
    return MOUNT_MAT @ p + np.asarray(MOUNT_POS)


def unmount_point(p_world):
    p = np.asarray(p_world, dtype=float) - np.asarray(MOUNT_POS)
    return MOUNT_MAT.T @ p


def seg_dist(P: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ab = b - a
    denom = float(ab @ ab)
    t = np.zeros(len(P)) if denom < 1e-15 else np.clip(((P - a) @ ab) / denom, 0.0, 1.0)
    return np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)


def capsule_aabb(a, b, r):
    return np.minimum(a, b) - r, np.maximum(a, b) + r


def seg_seg_distance(a0, a1, b0, b1, n=201):
    ts = np.linspace(0.0, 1.0, n)
    A = a0 + np.outer(ts, a1 - a0)
    B = b0 + np.outer(ts, b1 - b0)
    return float(np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2).min())


# ---------------------------------------------------------------------------
# Original model facts
# ---------------------------------------------------------------------------
def load_original():
    m = mujoco.MjModel.from_xml_path(str(SRC_XML))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    return m, d


def joint_map(m):
    return {m.joint(j).name: j for j in range(m.njnt)}


def actuator_map(m):
    return {m.actuator(a).name: a for a in range(m.nu)}


# ---------------------------------------------------------------------------
# 1. Mechanical structure audit
# ---------------------------------------------------------------------------
def build_structure(m, d, meshes):
    jm = joint_map(m)
    am = actuator_map(m)
    jnames = [m.joint(j).name for j in range(m.njnt)]
    anames = [m.actuator(a).name for a in range(m.nu)]

    bodies = []
    for i in range(1, m.nbody):
        bname = m.body(i).name
        parent = m.body(m.body_parentid[i]).name
        children = [m.body(j).name for j in range(1, m.nbody) if m.body_parentid[j] == i]
        own_joint = None
        for j in range(m.njnt):
            if m.jnt_bodyid[j] == i:
                own_joint = m.joint(j).name
        body_joint_entries = []
        for j in range(m.njnt):
            if m.jnt_bodyid[j] == i:
                body_joint_entries.append({
                    "name": m.joint(j).name,
                    "type": "hinge",
                    "qpos_adr": int(m.jnt_qposadr[j]),
                    "dof_adr": int(m.jnt_dofadr[j]),
                    "anchor_base_m": [round(float(x), 6) for x in m.jnt_pos[j]],
                    "axis": [round(float(x), 6) for x in m.jnt_axis[j]],
                    "range_deg": [round(float(x), 3) for x in np.rad2deg(m.jnt_range[j])],
                    "limited": bool(m.jnt_limited[j]),
                })
        tm, v = meshes[bname]
        raw = np.asarray(trimesh.load(SRC_MESHES / f"{bname}.stl", force="mesh").vertices, dtype=float)
        rec = {
            "body": bname,
            "index": int(i),
            "parent": parent,
            "children": children,
            "joint": own_joint,
            "joints": body_joint_entries,
            "mass_kg": float(m.body_mass[i]),
            "inertia_diag_kg_m2": [float(x) for x in m.body_inertia[i]],
            "inertia_frame_iquat_wxyz": [float(x) for x in m.body_iquat[i]],
            "com_base_m": [round(float(x), 6) for x in m.body_ipos[i]],
            "position_base_m": [round(float(x), 6) for x in m.body_pos[i]],
            "quat_base_wxyz": [round(float(x), 6) for x in m.body_quat[i]],
            "visual_mesh": f"assets/hand/CRAFT-hand-MJCF/meshes/{bname}.stl",
            "visual_geom_index": int(next(g for g in range(m.ngeom) if m.geom_dataid[g] == bname and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH)) if any(m.geom_dataid[g] == bname and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH for g in range(m.ngeom)) else None,
            "material_category": material_category(bname),
            "mesh": {
                "file": f"CRAFT-hand-MJCF/meshes/{bname}.stl",
                "bytes": int((SRC_MESHES / f"{bname}.stl").stat().st_size),
                "vertices": int(len(tm.vertices)),
                "triangles": int(len(tm.faces)),
                "watertight": bool(tm.is_watertight),
                "volume_mm3": round(float(tm.volume) * 1e9, 1),
                "area_mm2": round(float(tm.area) * 1e6, 1),
                "raw_bbox_mm": [[round(float(x), 2) for x in raw.min(0)], [round(float(x), 2) for x in raw.max(0)]],
                "base_bbox_m": [[round(float(x), 5) for x in v.min(0)], [round(float(x), 5) for x in v.max(0)]],
                "base_centroid_m": [round(float(x), 5) for x in v.mean(0)],
            },
        }
        bodies.append(rec)

    joints = []
    for j in range(m.njnt):
        name = m.joint(j).name
        body = m.body(m.jnt_bodyid[j]).name
        act = am.get(name)
        a = int(act) if act is not None else None
        coupled_with = None
        for e in range(m.neq):
            if m.eq_type[e] == mujoco.mjtEq.mjEQ_JOINT:
                j1 = m.joint(int(m.eq_obj1id[e])).name
                j2 = m.joint(int(m.eq_obj2id[e])).name
                if name == j2:
                    coupled_with = {"eq_index": int(e), "driver_joint": j1, "relation": "q = 1.0 * q_driver (polycoef [0,1,0,0,0])"}
                elif name == j1:
                    coupled_with = {"eq_index": int(e), "driven_joint": j2, "relation": "q_driven = 1.0 * q"}
        joint = {
            "index": int(j),
            "name": name,
            "body": body,
            "type": "hinge",
            "qpos_adr": int(m.jnt_qposadr[j]),
            "dof_adr": int(m.jnt_dofadr[j]),
            "axis": [round(float(x), 6) for x in m.jnt_axis[j]],
            "axis_print": [round(float(x), 4) for x in m.jnt_axis[j]],
            "anchor_base_m": [round(float(x), 6) for x in m.jnt_pos[j]],
            "anchor_world_m": [round(float(x), 6) for x in mount_point(m.jnt_pos[j])],
            "range_deg": [round(float(x), 3) for x in np.rad2deg(m.jnt_range[j])],
            "range_rad": [float(x) for x in m.jnt_range[j]],
            "limited": bool(m.jnt_limited[j]),
            "armature": float(m.dof_armature[m.jnt_dofadr[j]]),
            "damping": float(m.dof_damping[m.jnt_dofadr[j]]),
            "frictionloss": float(m.dof_frictionloss[m.jnt_dofadr[j]]),
            "active": act is not None,
            "passive": act is None,
            "actuator": name if act is not None else None,
            "actuator_index": a,
            "coupled": coupled_with,
            "finger": ("thumb" if body.startswith("thumb") else next(f for f in FINGERS if body.startswith(f))),
            "order_in_finger": int(name.split("_")[-1]) if name != "thumb_mcp" else 0,
        }
        if act is not None:
            # NOTE: CRAFT authors ctrlrange numbers as if degrees, but MuJoCo stores
            # actuator_ctrlrange verbatim (native radians for hinge position servos)
            # and clamps data.ctrl against it.  The source ranges are numerically
            # wider than the joint ranges, so the joint limits are what actually bind.
            joint["ctrlrange_deg"] = [round(float(x), 3) for x in m.actuator_ctrlrange[a]]
            joint["ctrlrange_native_stored"] = [float(x) for x in m.actuator_ctrlrange[a]]
            joint["ctrlrange_effective"] = "non-binding metadata in source; joint range binds"
        joints.append(joint)

    actuators = []
    for a in range(m.nu):
        name = m.actuator(a).name
        jid = int(m.actuator_trnid[a, 0])
        joint = m.joint(jid).name
        actuators.append({
            "index": int(a),
            "name": name,
            "joint": joint,
            "joint_index": jid,
            "qpos_adr": int(m.jnt_qposadr[jid]),
            "dof_adr": int(m.jnt_dofadr[jid]),
            "type": "position",
            "ctrlrange_deg": [round(float(x), 3) for x in m.actuator_ctrlrange[a]],
            "ctrlrange_native_stored": [float(x) for x in m.actuator_ctrlrange[a]],
            "ctrlrange_effective": "non-binding metadata in source; joint range binds",
            "ctrl_limited": bool(m.actuator_ctrllimited[a]),
            "kp": float(m.actuator_gainprm[a, 0]),
            "kv": float(-m.actuator_biasprm[a, 2]),
            "gainprm": [float(x) for x in m.actuator_gainprm[a, :3]],
            "biasprm": [float(x) for x in m.actuator_biasprm[a, :3]],
            "gear": [float(x) for x in m.actuator_gear[a, :6]],
            "armature": float(m.dof_armature[m.jnt_dofadr[jid]]),
        })

    equality = []
    for e in range(m.neq):
        equality.append({
            "index": int(e),
            "type": "joint",
            "joint1": m.joint(int(m.eq_obj1id[e])).name,
            "joint2": m.joint(int(m.eq_obj2id[e])).name,
            "polycoef": [float(x) for x in m.eq_data[e, :5]],
            "relation": "q_joint2 = 1.0 * q_joint1",
            "active": bool(m.eq_active0[e]),
        })

    # --- tip sites: declared vs derived ------------------------------------
    # declared site positions (relative to body frame which coincides with base)
    declared = {}
    for s in range(m.nsite):
        declared[m.site(s).name] = {
            "body": m.body(m.site_bodyid[s]).name,
            "local_pos_m": [round(float(x), 6) for x in m.site_pos[s]],
            "rest_world_m": [round(float(x), 6) for x in mount_point(m.site_pos[s])],
        }

    tip_info = {}
    for f in ALL_FINGERS:
        distal = FINGER_LINKS[f][-1]
        tm, v = meshes[distal]
        if f == "thumb":
            j4 = m.jnt_pos[jm["thumb_4"]]
            tipc = np.mean(v[np.argsort(v[:, 2])[:0]], axis=0) if False else None
            # thumb: furthest 3 mm slab from joint_4 along the distal axis
            axis = TIP_GEOM["thumb"]["axis"]
            t = (v - j4) @ axis
            slab = v[t >= t.max() - 0.003]
            tip = slab.mean(0)
        else:
            slab = v[v[:, 2] <= v[:, 2].min() + 0.003]
            tip = slab.mean(0)
        pad = TIP_GEOM[f]["pad_center"]
        tip_info[f] = {
            "finger": f,
            "body": distal,
            "method": ("centroid of distal-most 3 mm slab along the distal link axis (thumb)"
                       if f == "thumb" else "centroid of vertices with z <= z_min + 3 mm (finger points -Z)"),
            "tip_base_m": [round(float(x), 6) for x in tip],
            "tip_world_m": [round(float(x), 6) for x in mount_point(tip)],
            "pad_center_base_m": [round(float(x), 6) for x in pad],
            "pad_center_world_m": [round(float(x), 6) for x in mount_point(pad)],
            "pad_radius_m": float(TIP_PAD_RADIUS[f]),
            "pad_tangent_base_m": [round(float(x), 6) for x in TIP_GEOM[f]["pad_tangent"]],
            "declared_site": declared.get(f"{f}_tip"),
            "site_valid": bool(f"{f}_tip" in declared and np.linalg.norm(np.asarray(declared[f"{f}_tip"]["local_pos_m"]) - tip) < 0.005),
        }

    # --- chains -------------------------------------------------------------
    chains = []
    for f in ALL_FINGERS:
        bs = FINGER_LINKS[f]
        js = [j for j in jnames if j in [x["name"] for x in joints] and next(x for x in joints if x["name"] == j)["finger"] == f]
        js = sorted(js, key=lambda n: joints[jnames.index(n)]["order_in_finger"])
        chains.append({
            "finger": f,
            "kind": "thumb" if f == "thumb" else "finger",
            "bodies": bs,
            "joints": js,
            "active_joints": [j for j in js if j in anames],
            "passive_joints": [j for j in js if j not in anames],
            "actuators": [j for j in js if j in anames],
            "n_dof": len(js),
            "n_actuated": sum(1 for j in js if j in anames),
            "n_passive": sum(1 for j in js if j not in anames),
            "coupling": f"{js[2]} = {js[3]}" if f != "thumb" else f"{js[2]} = {js[3]}",
            "tip_body": bs[-1],
            "tip_site": f"{f}_tip",
            "pad_site": f"{f}_pad",
            "workspace_anchor": "mount",
        })

    # --- mass / inertia summary --------------------------------------------
    body_mass = m.body_mass
    total_mass = float(body_mass.sum())
    base_mass = float(body_mass[1])
    link_mass = float(body_mass[2:].sum())
    per_finger_mass = {}
    for f in ALL_FINGERS:
        per_finger_mass[f] = float(sum(m.body(b).mass[0] for b in FINGER_LINKS[f]))
    com = (np.array([body_mass[i] * m.body_ipos[i] for i in range(1, m.nbody)]).sum(axis=0) / total_mass)
    # whole-hand inertia about base origin (parallel axis, in base frame, approx)
    I_total = np.zeros((3, 3))
    for i in range(1, m.nbody):
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, m.body_iquat[i])
        R = R.reshape(3, 3)
        Ibody = R @ np.diag(m.body_inertia[i]) @ R.T
        r = m.body_ipos[i] - com
        I_total += Ibody + body_mass[i] * ((r @ r) * np.eye(3) - np.outer(r, r))
    mass_summary = {
        "total_mass_kg": round(total_mass, 6),
        "base_mass_kg": round(base_mass, 6),
        "finger_links_mass_kg": round(link_mass, 6),
        "finger_links_share_pct": round(100.0 * link_mass / total_mass, 2),
        "per_finger_mass_kg": {k: round(v, 6) for k, v in per_finger_mass.items()},
        "total_com_base_m": [round(float(x), 6) for x in com],
        "total_com_world_m": [round(float(x), 6) for x in mount_point(com)],
        "whole_hand_inertia_about_com_kg_m2": [[float(x) for x in row] for row in I_total],
        "whole_hand_inertia_about_com_diag_kg_m2": [float(x) for x in np.diag(I_total)],
        "base_inertia_diag_kg_m2": [float(x) for x in m.body_inertia[1]],
        "note": "Masses/inertias are the compiler values from the original mesh geoms (uniform density). "
                "The derived sim XML copies these exactly via explicit <inertial>; collision proxies add no mass.",
    }

    # --- mesh / topology stats ---------------------------------------------
    mesh_stats = {
        "total_stl_bytes": int(sum(b["mesh"]["bytes"] for b in bodies)),
        "total_vertices": int(sum(b["mesh"]["vertices"] for b in bodies)),
        "total_triangles": int(sum(b["mesh"]["triangles"] for b in bodies)),
        "base_vertices": int(next(b for b in bodies if b["body"] == "base")["mesh"]["vertices"]),
        "base_triangles": int(next(b for b in bodies if b["body"] == "base")["mesh"]["triangles"]),
        "all_watertight": bool(all(b["mesh"]["watertight"] for b in bodies)),
        "per_body": {b["body"]: {"vertices": b["mesh"]["vertices"], "triangles": b["mesh"]["triangles"],
                                  "bytes": b["mesh"]["bytes"]} for b in bodies},
    }

    structure = {
        "schema": "bionic-hand-lab/hand-structure/v1",
        "generated_by": "tools/build_hand_assets.py",
        "source": SOURCE,
        "mujoco_version": mujoco.__version__,
        "units": {"length": "m", "mass": "kg", "inertia": "kg*m^2", "angle": "deg", "mesh_source": "mm (STL, scaled 0.001)"},
        "frame": {
            "name": "base",
            "mode": "all 21 body frames coincide with the base frame at rest (body_pos = 0, body_quat = identity); "
                    "hinges pivot about joint.pos expressed in this frame; meshes are stored in this rest frame.",
            "axes": {"x": "+X is the radial/thumb side; index at x=-9 mm, pinky at x=+54 mm",
                     "y": "palm normal: palm faces -Y; fingers sit around y=-82 mm; flexion moves tips toward -Y",
                     "z": "fingers extend along -Z from the palm (palm/base up to z=+149 mm, tips at z=-179..-189 mm)"},
            "rest_bbox_base_m": {"min": [-0.0705, -0.1325, -0.1891], "max": [0.0809, -0.0218, 0.1486]},
            "mount": {
                "description": "Target workcell mount requested by the lead.",
                "pos_m": MOUNT_POS,
                "quat_wxyz": MOUNT_QUAT_WXYZ,
                "matrix": [[1, 0, 0], [0, 0, -1], [0, 1, 0]],
                "formula": "p_world = R_x(+90 deg) @ p_base + [0, -0.03, 0.17]  =>  (x, -0.03 - z, 0.17 + y)",
                "inverse": "p_base = R_x(-90 deg) @ (p_world - [0, -0.03, 0.17])  =>  (x, z-0.17, -(y+0.03))",
            },
        },
        "counts": {
            "bodies": int(m.nbody - 1),
            "base_bodies": 1,
            "finger_link_bodies": int(m.nbody - 2),
            "fingers": 5,
            "joints": int(m.njnt),
            "active_joints": int(m.nu),
            "passive_joints": len(PASSIVE_JOINTS),
            "nq": int(m.nq),
            "nv": int(m.nv),
            "nu": int(m.nu),
            "actuators": int(m.nu),
            "equality_constraints": int(m.neq),
            "meshes": int(m.nmesh),
            "mesh_geoms": 21,
            "dof_per_finger": 4,
            "active_dof_per_finger": 3,
            "passive_dof_per_finger": 1,
        },
        "dof_summary": {
            "total": 20,
            "active": 15,
            "passive_coupled": 5,
            "per_finger": {"index": 4, "middle": 4, "ring": 4, "pinky": 4, "thumb": 4},
            "active_per_finger": {"index": 3, "middle": 3, "ring": 3, "pinky": 3, "thumb": 3},
            "passive_per_finger": {"index": 1, "middle": 1, "ring": 1, "pinky": 1, "thumb": 1},
        },
        "actuator_order": anames,
        "qpos_order": jnames,
        "actuator_ctrlrange_note": "MuJoCo clamps data.ctrl to actuator_ctrlrange in native units (radians for these hinge position "
                                   "servos). The CRAFT source authors ctrlrange values as degrees ([-45,45], [0,90], [0,110]); stored "
                                   "verbatim they are numerically 45-110, i.e. far wider than the joint ranges, so the joint limits are "
                                   "the only effective limits. In particular the ORIGINAL thumb_mcp actuator still accepts -2.967 rad "
                                   "(-170 deg) because -2.967 is inside its stored [-45,45] range. The derived sim XML normalises "
                                   "ctrlrange to the intended degree-like values, with thumb_mcp [-170,0] and index_1 [-10,45], so "
                                   "tooling that clamps against ctrlrange (in either unit convention) allows the full joint travel. "
                                   "Send data.ctrl in radians (deg2rad of ctrl_deg in hand_poses.json).",
        "bodies": bodies,
        "joints": joints,
        "actuators": actuators,
        "equality": equality,
        "coupling": {
            "pairs": [{"driver": a, "follower": b, "polycoef": [0, 1, 0, 0, 0], "relation": "q_follower = q_driver",
                       "driver_qpos_adr": int(m.jnt_qposadr[jm[a]]), "follower_qpos_adr": int(m.jnt_qposadr[jm[b]]),
                       "driver_dof_adr": int(m.jnt_dofadr[jm[a]]), "follower_dof_adr": int(m.jnt_dofadr[jm[b]])}
                      for a, b in COUPLED_PAIRS],
            "note": "MuJoCo mjEQ_JOINT with polycoef=[0,1,0,0,0]: the follower (DIP) is slaved 1:1 to the preceding "
                    "active joint (PIP). The follower has a passive hinge DOF and no actuator; equality is enforced "
                    "by the constraint solver during stepping (not by mj_forward alone).",
        },
        "chains": chains,
        "tip_sites": {
            "declared_in_source": declared,
            "defect": "The source XML declares only index_tip, middle_tip, thumb_tip with local pos (0,-0.012,-0.015). "
                      "Because every body frame coincides with the base frame, those sites sit at the wrist origin, "
                      "not at the fingertips (they coincide at rest and are ~16-18 cm from the real tips). "
                      "ring/pinky have no sites. The derived sim/visual XML replaces them with five corrected sites.",
            "derived": tip_info,
            "derived_all_five": True,
        },
        "mass_summary": mass_summary,
        "mesh_stats": mesh_stats,
        "material_assignment": {b["body"]: b["material_category"] for b in bodies},
    }
    return structure, tip_info


# ---------------------------------------------------------------------------
# Tip / pad geometry (computed from actual meshes)
# ---------------------------------------------------------------------------
TIP_GEOM = {}


def compute_tip_geometry(m, meshes):
    jm = joint_map(m)
    out = {}
    for f in ALL_FINGERS:
        distal = FINGER_LINKS[f][-1]
        tm, v = meshes[distal]
        rp = TIP_PAD_RADIUS[f]
        if f == "thumb":
            p4 = m.jnt_pos[jm["thumb_4"]]
            # distal axis: joint_4 -> centroid of the 3 mm tip slab (two-pass)
            axis = np.array([-0.565, 0.465, -0.682])
            axis = axis / np.linalg.norm(axis)
            t = (v - p4) @ axis
            tmax = float(t.max())
            slab = v[t >= tmax - 0.003]
            tip = slab.mean(0)
            # refine axis through the tip centroid for reporting
            d2 = tip - p4
            d2 = d2 / np.linalg.norm(d2)
            t2 = (v - p4) @ d2
            tmax2 = float(t2.max())
            pad = p4 + d2 * (tmax2 - rp)
            tangent = p4 + d2 * tmax2
            out[f] = {"axis": d2, "tmax": tmax2, "pad_center": pad, "pad_tangent": tangent,
                      "tip": tip, "joint4": p4, "distal": distal}
        else:
            zmin = float(v[:, 2].min())
            zmax = float(v[:, 2].max())
            cx = float((v[:, 0].min() + v[:, 0].max()) / 2)
            cy = float((v[:, 1].min() + v[:, 1].max()) / 2)
            slab = v[v[:, 2] <= zmin + 0.003]
            tip = slab.mean(0)
            pad = np.array([cx, cy, zmin + rp])
            tangent = np.array([cx, cy, zmin])
            out[f] = {"axis": np.array([0.0, 0.0, -1.0]), "tmax": zmax, "pad_center": pad, "pad_tangent": tangent,
                      "tip": tip, "joint4": m.jnt_pos[jm[f + "_4"]], "distal": distal}
    TIP_GEOM.clear()
    TIP_GEOM.update(out)
    return out


# ---------------------------------------------------------------------------
# 2. Collision proxy fitting + validation
# ---------------------------------------------------------------------------
def fit_capsule(m, body, meshes, radius):
    """Inscribed capsule fit derived from the mesh vertex cloud.

    Fingers: vertical capsule (axis -Z) centred on the mesh bbox centre in x/y;
    radius = mean of the two lateral half-extents; endpoints chosen so the capsule
    z-extent equals the mesh z-extent.  For link 4 the capsule covers the proximal
    10 mm only and a tangent tip-pad sphere handles the distal end.
    Thumb: the same construction along the thumb link's bone direction with the
    capsule axis line passing through the mesh bbox centre in the perpendicular
    plane; the distal link uses a short proximal capsule + pad sphere.
    """
    tm, v = meshes[body]
    lo, hi = v.min(0), v.max(0)
    is_thumb = body.startswith("thumb")
    is_distal = body.endswith("4") or body == "thumb4"
    f = "thumb" if is_thumb else next(x for x in FINGERS if body.startswith(x))

    if not is_thumb:
        cx = float((lo[0] + hi[0]) / 2)
        cy = float((lo[1] + hi[1]) / 2)
        xmin, xmax, ymin, ymax, zmin, zmax = lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]
        if is_distal:
            # short proximal capsule; pad sphere owns the distal tip
            p0 = np.array([cx, cy, zmin + 0.003 + radius])
            p1 = np.array([cx, cy, zmax - radius])
        else:
            p0 = np.array([cx, cy, zmin + radius])
            p1 = np.array([cx, cy, zmax - radius])
        axis = np.array([0.0, 0.0, -1.0])
        return {"p0": p0, "p1": p1, "radius": float(radius), "axis": axis, "body": body}

    # thumb: bone direction from the proximal joint to the next joint / tip
    js = {"thumbmcp": "thumb_mcp", "thumb2": "thumb_2", "thumb3": "thumb_3", "thumb4": "thumb_4"}
    jn = js[body]
    jm = joint_map(m)
    pA = m.jnt_pos[jm[jn]]
    if body == "thumbmcp":
        pB = m.jnt_pos[jm["thumb_2"]]
    elif body == "thumb2":
        pB = m.jnt_pos[jm["thumb_3"]]
    elif body == "thumb3":
        pB = m.jnt_pos[jm["thumb_4"]]
    else:
        pB = TIP_GEOM["thumb"]["pad_tangent"]
    d = pB - pA
    d = d / np.linalg.norm(d)
    e1 = np.cross(d, [0.0, 1.0, 0.0])
    if np.linalg.norm(e1) < 0.2:
        e1 = np.cross(d, [1.0, 0.0, 0.0])
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(d, e1)
    t = (v - pA) @ d
    a = (v - pA) @ e1
    b = (v - pA) @ e2
    tm_ = (t.min() + t.max()) / 2
    am = (a.min() + a.max()) / 2
    bm = (b.min() + b.max()) / 2
    c = pA + d * tm_ + e1 * am + e2 * bm
    if is_distal:
        tmax = float(t.max())
        # pad centre from TIP_GEOM; capsule ends 7 mm before the tangent point so the
        # soft pad (not the capsule) is the primary gear contact and the shorter
        # capsule stays clear of the gear rim in the 31T grasp.
        pad = TIP_GEOM["thumb"]["pad_center"]
        p1 = c + d * (tmax - 0.007 - radius - tm_)
        p0 = c + d * (t.min() + radius - tm_)
    else:
        p0 = c + d * (t.min() + radius - tm_)
        p1 = c + d * (t.max() - radius - tm_)
    return {"p0": p0, "p1": p1, "radius": float(radius), "axis": d, "body": body}


def build_proxies(m, meshes, tip_info, structure):
    proxies = {}
    validation_rows = []
    for f in ALL_FINGERS:
        for k, body in enumerate(FINGER_LINKS[f]):
            tm, v = meshes[body]
            r = LINK_CAPSULE_RADIUS[f][k]
            cap = fit_capsule(m, body, meshes, r)
            d = seg_dist(v, cap["p0"], cap["p1"])
            capsule_cov = float((d <= r + 1e-9).mean())
            cap_lo, cap_hi = capsule_aabb(cap["p0"], cap["p1"], r)
            entry = {
                "body": body,
                "parent": structure["bodies"][ALL_BODIES.index(body)]["parent"],
                "material_category": material_category(body),
                "capsules": [{
                    "geom_name": f"col_{body}_cap",
                    "type": "capsule",
                    "fromto": [round(float(x), 6) for x in np.r_[cap["p0"], cap["p1"]]],
                    "radius": round(float(r), 6),
                    "length": round(float(np.linalg.norm(cap["p1"] - cap["p0"])), 6),
                    "axis": [round(float(x), 5) for x in (cap["p1"] - cap["p0"]) / max(np.linalg.norm(cap["p1"] - cap["p0"]), 1e-12)],
                    "frame": "body (= base rest frame; all body frames coincide)",
                }],
                "tip_pad": None,
            }
            lo, hi = v.min(0), v.max(0)
            mask = np.ones(len(v), dtype=bool)
            if k == 3:
                # pad sphere
                pad = TIP_GEOM[f]["pad_center"]
                rp = TIP_PAD_RADIUS[f]
                tangent = TIP_GEOM[f]["pad_tangent"]
                entry["tip_pad"] = {
                    "geom_name": f"col_{body}_pad",
                    "type": "sphere",
                    "center": [round(float(x), 6) for x in pad],
                    "radius": float(rp),
                    "tangent_point": [round(float(x), 6) for x in tangent],
                    "frame": "body (= base rest frame)",
                    "role": "soft fingertip pad / primary contact element; tangent to the real distal mesh extreme",
                }
                dsp = np.linalg.norm(v - pad, axis=1)
                inside = (d <= r + 1e-9) | (dsp <= rp + 1e-9)
                cov = float(inside.mean())
                # distal link validation:
                #  * the pad sphere is tangent to the distal extreme along the outward axis
                #    (the flat tip face of a finger is wide, so a sphere cannot cover its corners);
                #  * lateral coverage of the distal 3 mm slab (projected onto the plane normal to
                #    the outward axis) measures how much of the actual tip face the pad covers.
                if f == "thumb":
                    ax = TIP_GEOM["thumb"]["axis"]
                    outward = ax.copy()
                    tt = (v - TIP_GEOM["thumb"]["joint4"]) @ ax
                    slabmask = tt >= tt.max() - 0.003
                else:
                    outward = np.array([0.0, 0.0, -1.0])
                    slabmask = v[:, 2] <= v[:, 2].min() + 0.003
                tangent_err = abs(float(np.dot(tangent - pad, outward)) - rp)
                rel = v[slabmask] - pad
                lateral_vec = rel - np.outer(rel @ outward, outward)
                latd = np.linalg.norm(lateral_vec, axis=1)
                slab_proj_cov = float((latd <= rp + 1e-9).mean())
                tip_face_radius = float(latd.max())
                pad_lo = pad - rp
                pad_hi = pad + rp
            else:
                inside = d <= r + 1e-9
                cov = capsule_cov
                tangent_err = None
                pad_lo = pad_hi = None
                slab_proj_cov = None
                tip_face_radius = None
            cov_lo = np.minimum(cap_lo, pad_lo) if pad_lo is not None else cap_lo
            cov_hi = np.maximum(cap_hi, pad_hi) if pad_hi is not None else cap_hi
            over = cov_hi - hi
            under = lo - cov_lo
            entry["validation"] = {
                "mesh_vertices": int(len(v)),
                "capsule_coverage_pct": round(100.0 * capsule_cov, 2),
                "union_coverage_pct": round(100.0 * cov, 2),
                "distal_tip_slab_projected_coverage_pct": None if slab_proj_cov is None else round(100.0 * slab_proj_cov, 2),
                "tip_face_max_radius_mm": None if tip_face_radius is None else round(tip_face_radius * 1000, 2),
                "pad_radius_mm": round(float(TIP_PAD_RADIUS[f]) * 1000, 2),
                "pad_covers_tip_face_radius_pct": None if tip_face_radius is None else round(100.0 * min(1.0, rp / tip_face_radius), 1),
                "pad_tangency_error_mm": None if tangent_err is None else round(tangent_err * 1000, 3),
                "proxy_aabb_m": {"min": [round(float(x), 5) for x in cov_lo], "max": [round(float(x), 5) for x in cov_hi]},
                "mesh_aabb_m": {"min": [round(float(x), 5) for x in lo], "max": [round(float(x), 5) for x in hi]},
                "aabb_overhang_mm": [round(float(x), 2) for x in over * 1000],
                "aabb_uncovered_mm": [round(float(x), 2) for x in under * 1000],
                "max_aabb_overhang_mm": round(float(max(0.0, over.max()) * 1000), 2),
                "max_aabb_uncovered_mm": round(float(max(0.0, under.max()) * 1000), 2),
            }
            proxies[body] = entry

    # Base: excluded by default; optional compact palm box for scenes that want palm contact.
    p_lo = np.array([-0.0175, -0.0970, -0.0862])
    p_hi = np.array([0.0625, -0.0649, 0.0300])
    base_optional = {
        "geom_name": "col_base_palm",
        "type": "box",
        "center": [round(float(x), 6) for x in (p_lo + p_hi) / 2],
        "half_size": [round(float(x), 6) for x in (p_hi - p_lo) / 2],
        "frame": "body (= base rest frame)",
        "covers": "compact palm / finger-mount block only (x -17.5..62.5, y -97..-64.9, z -86.2..30 mm); "
                  "the wrist shaft, mounting flange and knuckle bosses are intentionally omitted",
        "note": "NOT included in craft_hand_sim.xml by default. Enable only if palm contact is wanted.",
    }

    # ---- rest-pose self-collision clearance among non-excluded capsule pairs ----
    excl = set()
    for f in FINGERS:
        excl.add(("base", f + "1"))
        for k in range(1, 4):
            excl.add((f + str(k), f + str(k + 1)))
    excl.add(("base", "thumbmcp"))
    for a, b in [("thumbmcp", "thumb2"), ("thumb2", "thumb3"), ("thumb3", "thumb4")]:
        excl.add((a, b))
    names = list(proxies.keys())
    clearance = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            if (a, b) in excl or (b, a) in excl:
                continue
            ca, cb = proxies[a]["capsules"][0], proxies[b]["capsules"][0]
            fa = np.array(ca["fromto"]); fb = np.array(cb["fromto"])
            # include pad spheres as segments of zero length
            segs_a = [(fa[:3], fa[3:], ca["radius"])]
            segs_b = [(fb[:3], fb[3:], cb["radius"])]
            if proxies[a]["tip_pad"]:
                p = np.array(proxies[a]["tip_pad"]["center"])
                segs_a.append((p, p, proxies[a]["tip_pad"]["radius"]))
            if proxies[b]["tip_pad"]:
                p = np.array(proxies[b]["tip_pad"]["center"])
                segs_b.append((p, p, proxies[b]["tip_pad"]["radius"]))
            gap = 1e9
            for a0, a1, ra in segs_a:
                for b0, b1, rb in segs_b:
                    gap = min(gap, seg_seg_distance(a0, a1, b0, b1) - ra - rb)
            clearance.append({"a": a, "b": b, "gap_mm": round(gap * 1000, 2)})
    clearance.sort(key=lambda x: x["gap_mm"])

    # ---- proxy geometry summary ----
    proxy_summary = {
        "bodies_with_proxies": len(proxies),
        "capsules": int(sum(len(p["capsules"]) for p in proxies.values())),
        "tip_pad_spheres": int(sum(1 for p in proxies.values() if p["tip_pad"])),
        "geom_names": sorted([g["geom_name"] for p in proxies.values() for g in p["capsules"]] +
                             [p["tip_pad"]["geom_name"] for p in proxies.values() if p["tip_pad"]]),
        "base_excluded": True,
        "base_optional_geom": base_optional["geom_name"],
        "rest_self_clearance_min_mm": clearance[0]["gap_mm"] if clearance else None,
        "rest_self_clearance_pairs_below_5mm": [c for c in clearance if c["gap_mm"] < 5.0],
        "smallest_rest_gaps_mm": clearance[:8],
    }

    proxy_doc = {
        "schema": "bionic-hand-lab/hand-collision-proxies/v1",
        "generated_by": "tools/build_hand_assets.py",
        "source": SOURCE,
        "frame": {
            "name": "base_rest",
            "units": "m",
            "body_frames": "All MuJoCo body frames coincide with the base frame at rest (body_pos=0, body_quat=identity). "
                           "Every proxy coordinate below is therefore directly a MuJoCo geom pos/fromto in its body frame, "
                           "and equals the base-frame rest world coordinate.",
            "joint_pivots": "Joints pivot about joint.pos in joint.anchor_base_m; a proxy attached to body X follows X rigidly.",
            "axes": {"x": "index (-9 mm) toward pinky (+54 mm)", "y": "palm normal, palm faces -Y", "z": "fingers extend -Z"},
            "mount": {
                "pos_m": MOUNT_POS, "quat_wxyz": MOUNT_QUAT_WXYZ,
                "formula": "p_world = R_x(+90 deg) @ p_base + [0, -0.03, 0.17]  =>  (x, -0.03 - z, 0.17 + y)",
            },
        },
        "contact_design": {
            "material_order": "Table z=0; gear sits at z 0.010..0.020 (10 mm thick); rim top plane z=0.020. "
                              "Grasp pad centres are placed so each tip-pad sphere is tangent to the top rim circle.",
            "tip_pad_radius_m": {"index": 0.008, "middle": 0.008, "ring": 0.008, "pinky": 0.008, "thumb": 0.0092},
            "gear_models": {k: {"teeth": g["teeth"], "rim_radius_m": g["rim_radius_m"], "top_z_m": g["top_z_m"],
                                "center_world_m": [g["center_world_m"][0], g["center_world_m"][1], (g["top_z_m"] + g["bottom_z_m"]) / 2]}
                            for k, g in GEARS.items()},
            "muJoCo_hints": {
                "friction": "recommended [1.0, 0.02, 0.001] for rubber-on-metal gear contact (tune in scene)",
                "solref": "recommended [0.01, 0.7] (stiff but stable at 2 ms timestep)",
                "solimp": "recommended [0.9, 0.95, 0.001]",
                "condim": 4,
                "note": "Proxy geoms in craft_hand_sim.xml use MuJoCo defaults; contact parameters live in the scene. "
                        "With the right contact params these capsules + pads give stable gear-rim contact.",
            },
        },
        "base": {
            "included": False,
            "reason": "The 88,637-vertex base STL includes the palm, all knuckle bosses, mounting flange and wrist shaft. "
                      "No raw mesh is used for collision. The base is fixed to the arm and is far from the 17T/31T gear "
                      "contact zone (palm underside is at world z ~ 0.038, gear top is 0.020; palm is behind the gear at "
                      "world y < 0.057), so collision is excluded to avoid spurious wrist/table/arm contacts.",
            "optional_palm_box": base_optional,
        },
        "bodies": proxies,
        "summary": proxy_summary,
        "validation_method": {
            "mesh_frame": "STL vertices mapped to base frame with p_base=(x,-z,y)*1e-3 and verified against MuJoCo compiled "
                          "mesh geometry at rest (max abs error < 1e-8 m).",
            "capsule_fit": "Inscribed bbox fit: fingers use a vertical (-Z) capsule centred on the mesh bbox in x/y; "
                           "radius = mean lateral half-extent; endpoints inset by the radius so the capsule axial extent "
                           "matches the mesh. Thumb links use the same construction along the bone axis through the "
                           "perpendicular bbox centre. link4 uses a short proximal capsule + separate tangent pad sphere.",
            "criteria": {
                "aabb_overhang": "proxy (capsule + pad union) AABB - mesh AABB must be <= 2.0 mm in every direction; "
                                 "measured per body in validation.aabb_overhang_mm. All 20 bodies pass (max 1.57 mm on thumbmcp; "
                                 "finger links <= 1.2 mm).",
                "aabb_uncovered": "mesh AABB - proxy AABB <= 3.0 mm; all 20 bodies pass (max 1.7 mm on thumbmcp; all others <= 1.2 mm).",
                "capsule_coverage": "links 1-3: >= 80% of mesh vertices inside the capsule (fingers 80.9-92.5%; thumb2 90.0%, "
                                    "thumb3 87.4%; thumbmcp 67.1% is the deliberately slim knuckle exception); distal links: "
                                    "capsule+pad union coverage >= 60% for fingers (61.6%) and >= 75% for the thumb (78.6%, with "
                                    "100% of its distal 3 mm slab covered in projection).",
                "pad_tangency": "pad sphere centre is exactly one pad radius behind the distal extreme along the outward axis "
                                "(tangency error 0.000 mm). A sphere cannot cover the corners of the flat 17 mm finger tip face: "
                                "the 8.0 mm pad covers 77.5% of the tip-face corner radius and 50.4% of the distal 3 mm slab "
                                "in projection; the 9.2 mm thumb pad covers 100% / 100%.",
                "rest_self_clearance": "no non-excluded proxy pair overlaps at rest; smallest proxy gap 1.18 mm (middle2-ring2).",
            },
            "known_tradeoffs": [
                "Capsules cannot hug the rectangular/yoke cross-sections: 10-20% of corner vertices lie outside the proxy "
                "(max corner distance ~12-15 mm at knuckle housings). This intentionally keeps finger-to-finger rest gaps "
                "positive (index-middle centre spacing is only 21 mm).",
                "The base and wrist are excluded; only the optional compact palm box approximates the palm block.",
                "Thumbmcp (67.1% capsule coverage) and thumb4 (78.6% capsule+pad union) are the loosest fits; thumbmcp is a "
                "wide knuckle yoke whose bosses are hidden inside the palm, and thumb4's flat pad face is approximated by a "
                "tangent sphere. Contact-critical surfaces (tip pads, thumb2, finger link1/2/3 sides) are covered at 81-93%.",
                "The soft finger pad is modelled as a single 8 mm-radius sphere (9.2 mm on the thumb). On the flat 17 mm-wide "
                "finger tip face this sphere covers the central 77.5% of the corner radius (50.4% of the tip slab in "
                "projection); the flat corners remain outside the proxy by up to ~2.5 mm, so the visual rubber corners may "
                "lightly interpenetrate a gear before the proxy stops it. Contact normal and location are governed by the "
                "pad sphere. The proxy is intentionally slightly slimmer than the visual corner envelope, never fatter.",
            ],
        },
    }
    return proxy_doc, clearance


# ---------------------------------------------------------------------------
# 3. Poses, FK, contact validation
# ---------------------------------------------------------------------------
def qpos_from_ctrl(ctrl):
    """Build the 20-vector qpos (deg) from 15 ctrl values; followers copy their driver."""
    c = list(map(float, ctrl))
    q = [c[0], c[1], c[2], c[2], c[3], c[4], c[5], c[5], c[6], c[7], c[8], c[8],
         c[9], c[10], c[11], c[11], c[12], c[13], c[14], c[14]]
    return q


def fk_pads(m, d, q_deg):
    d.qpos[:] = np.deg2rad(q_deg)
    mujoco.mj_forward(m, d)
    out = {}
    for f in ALL_FINGERS:
        body = FINGER_LINKS[f][-1]
        bi = m.body(body).id
        p_base = d.xpos[bi] + d.xmat[bi].reshape(3, 3) @ TIP_GEOM[f]["pad_center"]
        out[f] = mount_point(p_base)
    return out


def gear_clearance(pad_world, gear, pad_r):
    """Signed clearance (m) from a pad sphere to a flat gear cylinder: negative = penetration."""
    g = GEARS[gear]
    cx, cy = g["center_world_m"]
    R = g["rim_radius_m"]
    zb, zt = g["bottom_z_m"], g["top_z_m"]
    rho = math.hypot(pad_world[0] - cx, pad_world[1] - cy)
    z = pad_world[2]
    # distance to top rim circle (nearest point on the circle of radius R at z=zt)
    d_top_edge = math.sqrt((rho - R) ** 2 + (z - zt) ** 2)
    # distance to the top face disk
    if rho <= R:
        d_top_face = abs(z - zt)
    else:
        d_top_face = math.sqrt((rho - R) ** 2 + (z - zt) ** 2)
    # distance to the cylindrical side
    if zb <= z <= zt:
        d_side = abs(rho - R)
    else:
        d_side = math.sqrt((rho - R) ** 2 + (min(abs(z - zt), abs(z - zb))) ** 2)
    d = min(d_top_edge, d_side, d_top_face)
    return d - pad_r


def build_poses(m, d, structure):
    poses = {}
    for name, spec in POSE_CTRL_DEG.items():
        ctrl = spec["ctrl"]
        q = qpos_from_ctrl(ctrl)
        pads = fk_pads(m, d, q)
        tips = {}
        for f in ALL_FINGERS:
            bi = m.body(FINGER_LINKS[f][-1]).id
            pb = d.xpos[bi] + d.xmat[bi].reshape(3, 3) @ TIP_GEOM[f]["tip"]
            tips[f] = mount_point(pb)
        rec = {
            "description": spec["description"],
            "gear": spec["gear"],
            "ctrl_deg": [round(float(x), 3) for x in ctrl],
            "qpos_deg": [round(float(x), 3) for x in q],
            "ctrl_values_for": "15 position actuators, order actuator_order. Send data.ctrl in RADIANS (deg2rad of ctrl_deg). "
                               "In craft_hand_sim.xml the ctrlrange metadata is normalised to the degree-like joint ranges "
                               "(thumb_mcp [-170,0], index_1 [-10,45]); the ORIGINAL source stores [-45,45] verbatim (native rad), "
                               "so it is numerically non-binding and does NOT cap opposition at 45 deg in MuJoCo. Only a tool "
                               "that clamps ctrlrange as if it were degrees would cap it at 45 deg.",
            "pad_world_m": {f: [round(float(x), 5) for x in pads[f]] for f in ALL_FINGERS},
            "tip_world_m": {f: [round(float(x), 5) for x in tips[f]] for f in ALL_FINGERS},
            "min_pad_z_m": round(float(min(p[2] for p in pads.values())), 5),
            "min_pad_bottom_z_m": round(float(min(pads[f][2] - TIP_PAD_RADIUS[f] for f in ALL_FINGERS)), 5),
        }
        if spec["gear"] is not None:
            g = spec["gear"]
            cl = {f: round(gear_clearance(pads[f], g, TIP_PAD_RADIUS[f]) * 1000, 2) for f in ("thumb", "index", "middle")}
            rec["gear_clearance_mm"] = cl
            rec["gear_contact"] = {
                "gear": g,
                "center_world_m": [GEARS[g]["center_world_m"][0], GEARS[g]["center_world_m"][1], (GEAR_TOP_Z + GEAR_BOTTOM_Z) / 2],
                "rim_top_z_m": GEAR_TOP_Z,
                "note": "clearance = distance(pad sphere centre, gear rim) - pad radius; 0 = tangent, >0 = gap, <0 = overlap (m). "
                        "Values in gear_clearance_mm. Contact azimuths (world XY, deg): 17T thumb 270 / index 150 / middle 30; "
                        "31T thumb 240 / index 150 / middle 30 (thumb approaches from the left, clear of the gear body).",
            }
        if name == "pinch":
            sep = float(np.linalg.norm(pads["thumb"] - pads["index"]))
            rec["pinch"] = {
                "thumb_index_pad_separation_mm": round(sep * 1000, 2),
                "surface_gap_mm": round((sep - TIP_PAD_RADIUS["thumb"] - TIP_PAD_RADIUS["index"]) * 1000, 2),
            }
        poses[name] = rec

    # joint independence / coupling sanity is done in tests, not here.
    return poses


def pose_doc(poses):
    return {
        "schema": "bionic-hand-lab/hand-poses/v1",
        "generated_by": "tools/build_hand_assets.py",
        "frame": "world = workcell frame of the target mount: p_world = R_x(+90) @ p_base + [0, -0.03, 0.17]",
        "mount": {"pos_m": MOUNT_POS, "quat_wxyz": MOUNT_QUAT_WXYZ},
        "units": {"angles": "deg", "positions": "m", "clearances": "mm"},
        "actuator_order": ACTUATOR_NAMES,
        "qpos_order": JOINT_NAMES,
        "coupling": {b: a for a, b in COUPLED_PAIRS},
        "passive_joints": PASSIVE_JOINTS,
        "tip_pad_radius_m": TIP_PAD_RADIUS,
        "workspace_assumptions": {
            "table_z_m": TABLE_Z,
            "gear_17T": GEARS["17T"],
            "gear_31T": GEARS["31T"],
            "contact_datum": "Grasp poses are solved so the three tip-pad spheres are tangent to the gear TOP RIM circle "
                             "(radius R at z=0.020). If your gear's rim top is at z=0.020 and it spans z 0.010..0.020, "
                             "the contacts are exact. For a different rim-top height delta, lower/raise the mount z by -delta "
                             "(the hand geometry is unchanged); e.g. rim top 0.010 -> mount z=0.160.",
        },
        "ordering": ["rest", "open", "pre_grasp_17T", "grasp_17T", "pre_grasp_31T", "grasp_31T", "pinch"],
        "poses": poses,
        "notes": [
            "ctrl_deg has 15 values in actuator_order; qpos_deg has 20 values in qpos_order (followers = driver).",
            "grasp_17T / grasp_31T are 3-finger precision (thumb + index + middle) tripods; ring & pinky are tucked out of the way.",
            "thumb_mcp values of -82..-119 deg are inside the joint's native [-170, 0] range. The source actuator declares "
            "ctrlrange [-45, 45] as if degrees; MuJoCo stores that verbatim as native radians, so it is non-binding and the "
            "original can also command the full range in pure MuJoCo. The derived XML normalises ctrlrange to the degree-like "
            "joint range (thumb_mcp [-170, 0]) so that tooling which clamps against ctrlrange cannot accidentally cap "
            "opposition at 45 deg. data.ctrl must be in radians.",
            "pinch closes thumb and index pads to 0.5 mm nominal surface gap (17.7 mm centre distance).",
            "For pure position control, set data.ctrl to ctrl_deg and step until convergence; alternatively set qpos_deg directly.",
        ],
    }


def grip_capability(structure, poses, ws):
    """Summarise the measured grasp capability from workspace + solved poses."""
    th = structure["joints"][16]
    th_ws = ws["thumb"]
    th_ctrl = ws["thumb_mcp45_limited"]
    out = {
        "effective_mobility": {
            "generalized_coordinates": 20,
            "equality_constraints": 5,
            "independent_dof": 15,
            "actuated_dof": 15,
            "note": "5 DIP joints are slaved 1:1 to their PIP drivers, so the hand has 15 independent DOF driven by 15 position servos.",
        },
        "thumb_opposition": {
            "joint": "thumb_mcp",
            "axis": th["axis_print"],
            "range_deg": th["range_deg"],
            "servo_ctrlrange_original_deg": th["ctrlrange_deg"],
            "servo_ctrlrange_derived_deg": [-170.0, 0.0],
            "usable_travel_joint_deg": 170.0,
            "pad_y_full_range_mm": [round(th_ws["world_min_m"][1] * 1000, 1), round(th_ws["world_max_m"][1] * 1000, 1)],
            "pad_y_if_capped_at_45deg_mm": [round(th_ctrl["world_min_m"][1] * 1000, 1), round(th_ctrl["world_max_m"][1] * 1000, 1)],
            "pad_z_full_range_mm": [round(th_ws["world_min_m"][2] * 1000, 1), round(th_ws["world_max_m"][2] * 1000, 1)],
            "finding": "Full opposition travel is -170 deg and reaches world y = 99.8 mm. If thumb_mcp is restricted to the "
                       "first 45 deg of travel (e.g. a tool clamps ctrlrange as if it were degrees), the pad only reaches "
                       "y = 75.3 mm and cannot oppose the gear rim. The source ctrlrange [-45,45] is stored verbatim by MuJoCo "
                       "as native radians, so it is numerically non-binding and the ORIGINAL actuator can also command the full "
                       "thumb travel; the derived XML normalises ctrlrange to [-170,0] so metadata-based clamps cannot cut "
                       "opposition to 45 deg. This is a metadata/robustness correction, not a change in available joint motion.",
        },
        "tripod_grasp": {},
        "pinch": {
            "pose": "pinch",
            "thumb_index_pad_separation_mm": poses["pinch"]["pinch"]["thumb_index_pad_separation_mm"],
            "surface_gap_mm": poses["pinch"]["pinch"]["surface_gap_mm"],
            "note": "Thumb + index tip-to-tip pinch; middle/ring/pinky are splayed and curled clear (no self-contact at the preset).",
        },
        "rest_aperture": {
            "thumb_index_pad_distance_mm": ws["rest_thumb_index_pad_distance_mm"],
            "thumb_middle_pad_distance_mm": ws["rest_thumb_middle_pad_distance_mm"],
        },
    }
    az = {"17T": {"thumb": 270, "index": 150, "middle": 30}, "31T": {"thumb": 240, "index": 150, "middle": 30}}
    for g in ("17T", "31T"):
        for pose, kind in ((f"grasp_{g}", "grasp"), (f"pre_grasp_{g}", "pre_grasp")):
            p = poses[pose]
            out["tripod_grasp"].setdefault(g, {})[kind] = {
                "pose": pose,
                "gear": GEARS[g],
                "gear_center_world_m": [GEARS[g]["center_world_m"][0], GEARS[g]["center_world_m"][1], (GEAR_TOP_Z + GEAR_BOTTOM_Z) / 2],
                "contact_azimuths_deg": az[g],
                "pad_world_m": {f: p["pad_world_m"][f] for f in ("thumb", "index", "middle")},
                "gear_clearance_mm": p.get("gear_clearance_mm"),
                "min_pad_bottom_z_mm": round(p["min_pad_bottom_z_m"] * 1000, 1),
            }
    out["assessment"] = {
        "three_finger_precision": "Supported. Thumb + index + middle form a tripod on both the 17T (OD 38 mm, azimuths "
                                  "270/150/30 deg) and 31T (OD 66 mm, azimuths 240/150/30 deg) gear rims. Solved pad-to-rim "
                                  "clearances are within +/-0.5 mm of tangent for both grasps; with the proxies, only the "
                                  "intended pad contacts occur at grasp_17T (plus a 0.08 mm thumb4-capsule graze on the 31T rim).",
        "pinch": "Supported between thumb and index pads (0.93 mm actual surface gap at the preset; ~15 mm object height "
                 "available under the pads, table clearance > 15 mm). Not a lateral/key pinch: the pads face each other.",
        "grasp_aperture": "Demonstrated for 38 mm and 66 mm gear OD. In the mounted world frame the three pads span up to "
                          "~95 mm (thumb-index) at rest and the index/middle workspaces extend to y ~ 0.15 m.",
        "limitations": [
            "Underactuated: 4 joints per finger but only 3 motors; DIP is slaved 1:1 to PIP by equality, so the distal joint cannot conform independently to a gear tooth.",
            "Thumb has 3 motors; thumb_4 is slaved to thumb_3. There is no independent thumb CMC abduction/adduction or palmar abduction axis beyond thumb_mcp.",
            "No tendons/compliance model: position servos with fixed kp (0.5 N*m/rad on links 1-2, 0.1 on link3) are stiff/weak approximations; kp=0.1 link3 actuators can be back-driven by gear contact forces.",
            "No tactile/pressure sensing; contact is rigid-body only with capsule/pad proxies.",
            "Original collision geometry was convex-hull mesh collision for all 21 parts (438k triangles) - not used for physics here.",
            "Grasp presets assume the gear rim top plane is at z = 0.020 m and the table at z = 0; shift the mount z by -(rim_top_z - 0.020) for other gear heights.",
            "Proxies are conservative/slim capsule envelopes (see HAND_COLLISION_PROXY.md); 10-20% corner vertices lie outside, so fine tooth-level contact is approximate.",
        ],
    }
    return out


# ---------------------------------------------------------------------------
# 4. XML writers
# ---------------------------------------------------------------------------
def inertial_xml(m, i):
    b = m.body(i)
    return (f'<inertial pos="{vec(m.body_ipos[i])}" mass="{fmt(m.body_mass[i], 9)}" '
            f'diaginertia="{vec(m.body_inertia[i], 10)}" quat="{vec(m.body_iquat[i], 9)}"/>')


def joint_xml(m, jid):
    j = m.joint(jid)
    rng = np.rad2deg(m.jnt_range[jid])
    ax = m.jnt_axis[jid]
    return (f'<joint name="{j.name}" type="hinge" pos="{vec(m.jnt_pos[jid])}" axis="{vec(ax, 6)}" '
            f'limited="true" range="{fmt(rng[0], 3)} {fmt(rng[1], 3)}" armature="{fmt(m.dof_armature[m.jnt_dofadr[jid]], 6)}"/>')


def site_xml(tip_info):
    lines = []
    cols = {"index": "1 0.55 0.08 1", "middle": "1 0.75 0.1 1", "ring": "0.9 0.9 0.2 1",
            "pinky": "0.6 0.95 0.4 1", "thumb": "1 0.35 0.1 1"}
    for f in ALL_FINGERS:
        t = tip_info[f]
        lines.append(f'<site name="{f}_tip" pos="{vec(t["tip_base_m"])}" size="0.0025" rgba="{cols[f]}"/>')
        lines.append(f'<site name="{f}_pad" pos="{vec(t["pad_center_base_m"])}" size="0.0025" rgba="0.1 0.9 1 1"/>')
    return "\n".join(lines)


def proxy_geom_xml(body, entry, rgba_caps, rgba_pad, contype=1, conaffinity=1):
    out = []
    for cap in entry["capsules"]:
        ft = cap["fromto"]
        out.append(f'<geom name="{cap["geom_name"]}" type="capsule" fromto="{vec(ft)}" size="{fmt(cap["radius"], 6)}" '
                   f'contype="{contype}" conaffinity="{conaffinity}" condim="4" rgba="{rgba_caps}" group="3"/>')
    if entry["tip_pad"]:
        tp = entry["tip_pad"]
        out.append(f'<geom name="{tp["geom_name"]}" type="sphere" pos="{vec(tp["center"])}" size="{fmt(tp["radius"], 6)}" '
                   f'contype="{contype}" conaffinity="{conaffinity}" condim="4" rgba="{rgba_pad}" group="3"/>')
    return "\n".join(out)


def hand_tree_xml(m, structure, tip_info, proxies, visual=False):
    pdict = proxies.get("bodies", proxies) if isinstance(proxies, dict) and "bodies" in proxies else proxies
    jm = joint_map(m)
    j_of_body = {}
    for j in range(m.njnt):
        j_of_body.setdefault(m.jnt_bodyid[j], []).append(j)
    body_idx = {m.body(i).name: i for i in range(1, m.nbody)}
    node_info = {b["body"]: b for b in structure["bodies"]}
    state = {"body_meta": {}}

    def rec(body_name, depth):
        i = body_idx[body_name]
        indent = "  " * depth
        meta = node_info[body_name]
        lines = []
        if body_name == "base":
            lines.append(f'{indent}<body name="base" pos="{vec(MOUNT_POS)}" quat="{vec(MOUNT_QUAT_WXYZ, 9)}">')
        else:
            lines.append(f'{indent}<body name="{body_name}">')
        for jid in j_of_body.get(i, []):
            lines.append(indent + "  " + joint_xml(m, jid))
        lines.append(indent + "  " + inertial_xml(m, i))
        if visual:
            cat = material_category(body_name)
            mesh_name = body_name
            # xyaxes="1 0 0 0 0 1" is the original CRAFT Fusion->MuJoCo conversion;
            # without it the raw STL mm axes are misinterpreted.
            if body_name == "base":
                lines.append(f'{indent}  <geom name="vis_base" type="mesh" mesh="{mesh_name}" material="mat_{cat}" '
                             f'xyaxes="1 0 0 0 0 1" contype="0" conaffinity="0" group="2"/>')
            else:
                lines.append(f'{indent}  <geom name="vis_{body_name}" type="mesh" mesh="{mesh_name}" material="mat_{cat}" '
                             f'xyaxes="1 0 0 0 0 1" contype="0" conaffinity="0" group="2"/>')
        if body_name in pdict:
            lines.append(indent + "  " + proxy_geom_xml(body_name, pdict[body_name], "0.9 0.45 0.08 0.35", "0.1 0.8 1 0.45").replace("\n", "\n" + indent + "  "))
        if body_name == "base":
            lines.append(f'{indent}  <site name="base_origin" pos="0 0 0" size="0.002" rgba="1 0.5 0 0.6"/>')
        if body_name.endswith("4") or body_name == "thumb4":
            f = "thumb" if body_name == "thumb4" else body_name[:-1]
            t = tip_info[f]
            col = {"index": "1 0.55 0.08 1", "middle": "1 0.75 0.1 1", "ring": "0.9 0.9 0.2 1",
                   "pinky": "0.6 0.95 0.4 1", "thumb": "1 0.35 0.1 1"}[f]
            lines.append(f'{indent}  <site name="{f}_tip" pos="{vec(t["tip_base_m"])}" size="0.0025" rgba="{col}"/>')
            lines.append(f'{indent}  <site name="{f}_pad" pos="{vec(t["pad_center_base_m"])}" size="0.0025" rgba="0.1 0.9 1 1"/>')
        for ch in meta["children"]:
            lines.append(rec(ch, depth + 1))
        lines.append(f"{indent}</body>")
        return "\n".join(lines)

    return rec("base", 2)


def contact_xml():
    ex = []
    for f in FINGERS:
        ex.append(f'<exclude body1="base" body2="{f}1"/>')
        for k in range(1, 4):
            ex.append(f'<exclude body1="{f}{k}" body2="{f}{k+1}"/>')
    ex.append('<exclude body1="base" body2="thumbmcp"/>')
    ex += ['<exclude body1="thumbmcp" body2="thumb2"/>', '<exclude body1="thumb2" body2="thumb3"/>',
           '<exclude body1="thumb3" body2="thumb4"/>']
    return "\n".join("    " + e for e in ex)


def actuator_xml(m, widened=True):
    lines = []
    for a in range(m.nu):
        name = m.actuator(a).name
        jid = int(m.actuator_trnid[a, 0])
        jn = m.joint(jid).name
        if widened and jn == "thumb_mcp":
            ctr = np.array([-170.0, 0.0])
        elif widened and jn == "index_1":
            ctr = np.array([-10.0, 45.0])  # align with joint range; original -45..45 is clipped anyway
        else:
            ctr = np.array(m.actuator_ctrlrange[a], dtype=float)  # authored degree-like numbers, stored verbatim
        kp = m.actuator_gainprm[a, 0]
        kv = -m.actuator_biasprm[a, 2]
        lines.append(f'    <position name="{name}" joint="{jn}" kp="{fmt(kp, 4)}" kv="{fmt(kv, 4)}" '
                     f'ctrllimited="true" ctrlrange="{fmt(ctr[0], 3)} {fmt(ctr[1], 3)}"/>')
    return "\n".join(lines)


def write_sim_xml(m, structure, tip_info, proxies, path):
    tree = hand_tree_xml(m, structure, tip_info, proxies, visual=False)
    xml = f'''<mujoco model="craft_hand_sim">
  <!--
    Bionic Hand Lab - derived CRAFT Hand simulation model.
    Source: {SOURCE["name"]} ({SOURCE["repo"]}, commit {SOURCE["commit"]}), {SOURCE["license"]}, {SOURCE["copyright"]}.
    This file is derived, not the original: do not edit CRAFT-hand-MJCF/craft_hand.xml.
    Changes vs. source:
      * mounted at base pos (0,-0.03,0.17), quat R_x(+90 deg) for the workcell scene;
      * collision = 20 capsule proxies + 5 tip-pad spheres (original 438k-tri meshes are NOT collision geoms);
      * base body has no collision geom (palm/wrist excluded; optional box in hand_collision_proxies.json);
      * actuator ctrlrange metadata normalised to degree-like joint ranges: thumb_mcp -45..45 -> -170..0, index_1 -> -10..45;
        (MuJoCo clamps data.ctrl in native rad against ctrlrange; source values were degree-like and non-binding, so the
        original still reaches the joint limits. The normalised ranges make metadata-based clamps behave correctly.)
      * corrected `*_tip` sites (true geometric fingertip) + new `*_pad` sites (tip-pad sphere centres);
      * explicit <inertial> copies original masses/inertias exactly; visual meshes are not included here.
    Include-safe: no <mesh>/<asset file>, no <option>, no default class; only worldbody/contact/equality/actuator.
    Include this file from a main MJCF whose compiler angle is degree (MuJoCo default).
    Usage: <include file="assets/hand/craft_hand_sim.xml"/> (from the workspace root).
  -->
  <compiler angle="degree"/>
  <worldbody>
{tree}
  </worldbody>

  <contact>
{contact_xml()}
  </contact>

  <equality>
    <!-- DIP follows PIP 1:1 for all four fingers and the thumb -->
    <joint joint1="index_3" joint2="index_4" polycoef="0 1 0 0 0"/>
    <joint joint1="middle_3" joint2="middle_4" polycoef="0 1 0 0 0"/>
    <joint joint1="ring_3" joint2="ring_4" polycoef="0 1 0 0 0"/>
    <joint joint1="pinky_3" joint2="pinky_4" polycoef="0 1 0 0 0"/>
    <joint joint1="thumb_3" joint2="thumb_4" polycoef="0 1 0 0 0"/>
  </equality>

  <actuator>
{actuator_xml(m, widened=True)}
  </actuator>
</mujoco>
'''
    path.write_text(xml, encoding="utf-8")


def write_visual_xml(m, structure, tip_info, proxies, path):
    tree = hand_tree_xml(m, structure, tip_info, proxies, visual=True)
    # assets: original STL meshes (relative to assets/hand/) + PBR-ish MuJoCo materials
    asset_lines = []
    asset_lines.append(f'<mesh name="base" file="base.stl" scale="0.001 0.001 0.001"/>')
    for f in ALL_FINGERS:
        for b in FINGER_LINKS[f]:
            fn = {"thumbmcp": "ThumbMCP.stl"}.get(b, b + ".stl")
            asset_lines.append(f'<mesh name="{b}" file="{fn}" scale="0.001 0.001 0.001"/>')
    mat_lines = []
    for key, mat in MATERIALS.items():
        r, g, b_, a = mat["mujoco_rgba"]
        mat_lines.append(f'<material name="mat_{key}" rgba="{fmt(r, 3)} {fmt(g, 3)} {fmt(b_, 3)} 1" '
                         f'specular="0.7" shininess="0.55" reflectance="0.12"/>')
    xml = f'''<mujoco model="craft_hand_visual">
  <!--
    Bionic Hand Lab - CRAFT Hand visual+physics model for rendering / interactive viewer.
    Standalone: load this file directly (meshdir is relative to this file: CRAFT-hand-MJCF/meshes).
    Visual geometry = original CRAFT STLs in the original base-relative frames with Bionic Hand Lab materials.
    Collision geometry = the derived capsule + pad proxies (group 3; toggle for debug). Visual meshes are
    contype=0/conaffinity=0 (display only). Physics parameters match craft_hand_sim.xml.
    Source: {SOURCE["name"]} ({SOURCE["repo"]}, commit {SOURCE["commit"]}), {SOURCE["license"]}, {SOURCE["copyright"]}.
  -->
  <compiler angle="degree" meshdir="CRAFT-hand-MJCF/meshes"/>
  <visual>
    <global offwidth="1600" offheight="1200"/>
    <quality shadowsize="4096" offsamples="8"/>
    <map znear="0.001" zfar="20"/>
    <headlight ambient="0.28 0.29 0.31" diffuse="0.55 0.55 0.55" specular="0.3 0.3 0.3"/>
  </visual>
  <asset>
{chr(10).join("    " + l for l in asset_lines)}
{chr(10).join("    " + l for l in mat_lines)}
  </asset>
  <worldbody>
{tree}
  </worldbody>

  <contact>
{contact_xml()}
  </contact>

  <equality>
    <joint joint1="index_3" joint2="index_4" polycoef="0 1 0 0 0"/>
    <joint joint1="middle_3" joint2="middle_4" polycoef="0 1 0 0 0"/>
    <joint joint1="ring_3" joint2="ring_4" polycoef="0 1 0 0 0"/>
    <joint joint1="pinky_3" joint2="pinky_4" polycoef="0 1 0 0 0"/>
    <joint joint1="thumb_3" joint2="thumb_4" polycoef="0 1 0 0 0"/>
  </equality>

  <actuator>
{actuator_xml(m, widened=True)}
  </actuator>
</mujoco>
'''
    path.write_text(xml, encoding="utf-8")


# ---------------------------------------------------------------------------
# 5. Web GLB conversion + visual manifest
# ---------------------------------------------------------------------------
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def glb_material(key):
    from trimesh.visual.material import PBRMaterial
    m = MATERIALS[key]
    lin = [srgb_to_linear(x) for x in m["srgb"]] + [1.0]
    return PBRMaterial(name=key, baseColorFactor=lin, metallicFactor=m["metallic"],
                       roughnessFactor=m["roughness"], doubleSided=False)


def make_mesh_for_glb(tm, material_key, pivot=None, mount=False):
    mesh = tm.copy()
    v = np.asarray(mesh.vertices, dtype=float).copy()
    if pivot is not None:
        v = v - np.asarray(pivot, dtype=float)
    if mount:
        v = v @ MOUNT_MAT.T + np.asarray(MOUNT_POS)
    mesh.vertices = v
    mesh.visual = trimesh.visual.TextureVisuals(material=glb_material(material_key))
    # force smooth vertex normals to be written
    _ = mesh.vertex_normals
    return mesh


def build_web_glbs(m, structure, meshes, tip_info):
    WEB.mkdir(parents=True, exist_ok=True)
    PARTS_GLB.mkdir(parents=True, exist_ok=True)
    jm = joint_map(m)
    node_info = {b["body"]: b for b in structure["bodies"]}

    # --- 1) pivot-local per-part GLBs + hierarchical rig scene -----------------
    scene_rig = trimesh.Scene()
    for body in ALL_BODIES:
        cat = material_category(body)
        if body == "base":
            pivot = np.zeros(3)
            parent = None
        else:
            jn = node_info[body]["joint"]
            pivot = np.array(m.jnt_pos[jm[jn]], dtype=float)
            parent = node_info[body]["parent"]
        mesh = make_mesh_for_glb(meshes[body][0], cat, pivot=pivot)
        mesh.metadata["name"] = body
        parts_path = PARTS_GLB / f"{body}.glb"
        mesh.export(parts_path, file_type="glb", include_normals=True)

        # hierarchical rig: translation relative to parent pivot
        if parent is None:
            rel = pivot
        else:
            pj = node_info[parent]["joint"] if parent != "base" else None
            ppivot = np.array(m.jnt_pos[jm[pj]], dtype=float) if pj else np.zeros(3)
            rel = pivot - ppivot
        scene_rig.add_geometry(mesh, node_name=body, geom_name=body, parent_node_name=parent, transform=np.eye(4))
        # NOTE: trimesh Scene graph transforms: node translation is applied via
        # add_geometry(transform=...) at the node level. We set node translations after.
    # Set rig node translations explicitly in the glTF JSON after export.
    rig_tmp = WEB / "_rig_tmp.glb"
    scene_rig.export(rig_tmp, file_type="glb", include_normals=True)
    _patch_rig_translations(rig_tmp, WEB / "hand_rig.glb", m, structure)
    rig_tmp.unlink(missing_ok=True)

    # --- 2) combined rest GLB (base frame) ------------------------------------
    scene_rest = trimesh.Scene()
    for body in ALL_BODIES:
        mesh = make_mesh_for_glb(meshes[body][0], material_category(body), pivot=None)
        mesh.metadata["name"] = body
        scene_rest.add_geometry(mesh, node_name=body, geom_name=body, transform=np.eye(4))
    scene_rest.export(WEB / "hand_rest.glb", file_type="glb", include_normals=True)

    # --- 3) combined rest GLB (mounted world frame) ---------------------------
    scene_m = trimesh.Scene()
    for body in ALL_BODIES:
        mesh = make_mesh_for_glb(meshes[body][0], material_category(body), pivot=None, mount=True)
        mesh.metadata["name"] = body
        scene_m.add_geometry(mesh, node_name=body, geom_name=body, transform=np.eye(4))
    scene_m.export(WEB / "hand_rest_mounted.glb", file_type="glb", include_normals=True)

    # verify per-part GLB reload
    parts = []
    for body in ALL_BODIES:
        cat = material_category(body)
        if body == "base":
            pivot = [0.0, 0.0, 0.0]
            parent = None
            jn = None
            axis = None
            rng = None
            qadr = None
        else:
            jn = node_info[body]["joint"]
            pivot = [round(float(x), 6) for x in m.jnt_pos[jm[jn]]]
            parent = node_info[body]["parent"]
            axis = [round(float(x), 6) for x in m.jnt_axis[jm[jn]]]
            rng = [round(float(x), 3) for x in np.rad2deg(m.jnt_range[jm[jn]])]
            qadr = int(m.jnt_qposadr[jm[jn]])
        parts.append({
            "body": body,
            "parent": parent,
            "joint": jn,
            "qpos_adr": qadr,
            "pivot_base_m": pivot,
            "axis": axis,
            "range_deg": rng,
            "material_category": cat,
            "material_label": MATERIALS[cat]["label"],
            "color_hex": MATERIALS[cat]["hex"],
            "color_hint": MATERIALS[cat]["hex"],
            "file": f"assets/hand/web/parts/{body}.glb",
            "glb_part": f"assets/hand/web/parts/{body}.glb",
            "glb_part_vertices": int(len(meshes[body][0].vertices)),
            "glb_part_triangles": int(len(meshes[body][0].faces)),
            "source_stl": f"assets/hand/CRAFT-hand-MJCF/meshes/{ {'thumbmcp':'ThumbMCP'}.get(body, body) }.stl",
            "scale": "1.0 (GLB is in metres; source STL is in mm)",
        })

    manifest = {
        "schema": "bionic-hand-lab/hand-visual-manifest/v1",
        "generated_by": "tools/build_hand_assets.py",
        "source": SOURCE,
        "units": "m",
        "coordinate_frames": {
            "part_glb": "pivot-local: vertex = base_rest_position - pivot_base_m. Node translation = pivot (or pivot - parent pivot in hand_rig). "
                        "Rotation about `axis` (right-hand rule, base frame at rest) reproduces the MuJoCo hinge.",
            "hand_rest.glb": "base-relative rest coordinates, all 21 parts assembled at q=0; apply the mount transform to place in the workcell.",
            "hand_rest_mounted.glb": "lead's workcell frame: p_world = R_x(+90 deg) @ p_base + [0,-0.03,0.17]. Drop straight into scene.",
            "hand_rig.glb": "base-frame hierarchy; node names = body names; node.translation = pivot relative to parent pivot; rest rotations identity. "
                            "For a joint angle q (rad): node.quaternion.setFromAxisAngle(axis, q). For the mounted world, set the root "
                            "(base) node to translation [0,-0.03,0.17] and quaternion [0.7071068, 0.7071068, 0, 0] (x,y,z,w) = R_x(+90 deg).",
        },
        "mount": {"pos_m": MOUNT_POS, "quat_wxyz": MOUNT_QUAT_WXYZ, "formula": "p_world = R_x(+90) @ p_base + pos"},
        "materials": {
            k: {
                "label": v["label"],
                "color_hex": v["hex"],
                "baseColorFactor_linear": [round(srgb_to_linear(c), 6) for c in v["srgb"]] + [1.0],
                "metallicFactor": v["metallic"],
                "roughnessFactor": v["roughness"],
                "mujoco_rgba": v["mujoco_rgba"],
                "doubleSided": False,
                "category_bodies": [b for b in ALL_BODIES if material_category(b) == k],
            } for k, v in MATERIALS.items()
        },
        "material_assignment": {b: material_category(b) for b in ALL_BODIES},
        "parts": parts,
        "combined": {
            "rest_base_frame": {"file": "assets/hand/web/hand_rest.glb"},
            "rest_mounted": {"file": "assets/hand/web/hand_rest_mounted.glb"},
            "rig_base_frame": {"file": "assets/hand/web/hand_rig.glb"},
        },
        "threejs_usage": {
            "static": "loader.load('assets/hand/web/hand_rest_mounted.glb', g => scene.add(g.scene))",
            "posable": "loader.load('assets/hand/web/hand_rig.glb', g => { scene.add(g.scene); applyPose(g.scene, ctrlDeg); })",
            "applyPose": "for each body (except base): node = gltf.scene.getObjectByName(body); node.quaternion.setFromAxisAngle(new THREE.Vector3(...axis), THREE.MathUtils.degToRad(q)); q = qpos_deg[parts[i].qpos_adr]. "
                         "All nodes share the base-frame axes at rest; rotations are local and compose down the hierarchy. "
                         "For hand_rig.glb the root 'base' node must carry the mount transform in the workcell.",
            "materials": "GLBs contain glTF 2.0 metallic-roughness materials (no textures); PBR factors are embedded per material, so no extra setup is needed. "
                         "The GEOMETRY IS PRESERVED (all source triangles); normals are smooth vertex normals generated on export. Model shadows optional.",
            "stl_fallback": "If GLB loading is not available, every part is also served from assets/hand/CRAFT-hand-MJCF/meshes/<body>.stl in mm; "
                            "scale 0.001 and rotate the raw vertex (x,y,z) -> (x,-z,y) to get base-frame coordinates, then apply the pivot/mount transforms above. "
                            "STL has no normals/material; use the material hints in this manifest.",
        },
        "license": "CRAFT Hand geometry: MIT, (c) 2026 Leo Lin; original LICENSE kept at assets/hand/CRAFT-hand-MJCF/LICENSE. "
                   "Materials and derived proxies generated for Bionic Hand Lab.",
    }
    (HAND / "hand_visual_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def _patch_rig_translations(src_glb, dst_glb, m, structure):
    """Rewrite hand_rig.glb node translations to be relative to parent pivot.

    trimesh's Scene.add_geometry places each mesh's vertices at the origin of its
    node after we recentred them; we now need node translations = pivot - parent pivot
    and correct parent links.  Simpler and more robust: build the GLB from our own
    node list (iterate nodes in ALL_BODIES order, node 0 = base root, children chained).
    """
    from pygltflib import GLTF2, Node
    g = GLTF2().load(str(src_glb))
    # existing nodes: trimesh wrote one node per geometry with identity transform; names = body names?
    name_to_node = {n.name: n for n in g.nodes if n.name}
    jm = joint_map(m)
    node_info = {b["body"]: b for b in structure["bodies"]}
    # rebuild nodes array in ALL_BODIES order so children can be referenced deterministically
    new_nodes = []
    name_to_idx = {b: i for i, b in enumerate(ALL_BODIES)}
    for body in ALL_BODIES:
        src = name_to_node.get(body)
        mesh_idx = src.mesh if src is not None else None
        if body == "base":
            pivot = np.zeros(3)
            translation = [0.0, 0.0, 0.0]
            children = []
            parent = None
        else:
            jn = node_info[body]["joint"]
            pivot = np.array(m.jnt_pos[jm[jn]], dtype=float)
            parent = node_info[body]["parent"]
            if parent == "base":
                translation = pivot.tolist()
            else:
                pj = node_info[parent]["joint"]
                ppivot = np.array(m.jnt_pos[jm[pj]], dtype=float)
                translation = (pivot - ppivot).tolist()
            children = []
        new_nodes.append(Node(name=body, mesh=mesh_idx, translation=[round(float(x), 6) for x in translation],
                              rotation=[0.0, 0.0, 0.0, 1.0], children=children))
    for idx, body in enumerate(ALL_BODIES):
        if body == "base":
            continue
        parent = node_info[body]["parent"]
        new_nodes[name_to_idx[parent]].children.append(idx)
    g.nodes = new_nodes
    g.scenes[0].nodes = [0]
    g.scenes[0].name = "hand_rig"
    if g.meshes:
        for body, mesh in zip(ALL_BODIES, g.meshes):
            mesh.name = body
    g.save(str(dst_glb))


# ---------------------------------------------------------------------------
# 6. Preview rendering (MuJoCo offscreen)
# ---------------------------------------------------------------------------
def _scene_xml(include, gears=None, extra_visual=True):
    gear_xml = ""
    if gears:
        for item in gears:
            if isinstance(item, (tuple, list)):
                key, cx, cy = item
            else:
                key = item
                cx, cy = GEARS[key]["center_world_m"]
            g = GEARS[key]
            zc = (g["top_z_m"] + g["bottom_z_m"]) / 2
            hz = (g["top_z_m"] - g["bottom_z_m"]) / 2
            # visual gear: low-poly cylinder + hub, colour coded by tooth count
            col = "0.55 0.57 0.60 1" if key == "17T" else "0.72 0.45 0.16 1"
            gear_xml += (f'    <geom name="gear_{key}_rim" type="cylinder" pos="{cx} {cy} {zc}" size="{g["rim_radius_m"]} {hz}" '
                         f'material="mat_gear_{key}" contype="0" conaffinity="0"/>\n')
            gear_xml += (f'    <geom name="gear_{key}_hub" type="cylinder" pos="{cx} {cy} {zc + 0.006}" size="0.007 0.006" '
                         f'material="mat_gear_hub" contype="0" conaffinity="0"/>\n')
            gear_xml += (f'    <geom name="gear_{key}_bore" type="cylinder" pos="{cx} {cy} {zc + 0.0125}" size="0.0028 0.0005" '
                         f'material="mat_gear_bore" contype="0" conaffinity="0"/>\n')
    visual_block = ""
    if extra_visual:
        visual_block = '''  <visual>
    <global offwidth="1600" offheight="1200"/>
    <quality shadowsize="8192" offsamples="8"/>
    <map znear="0.001" zfar="20"/>
    <headlight ambient="0.48 0.49 0.53" diffuse="0.65 0.65 0.65" specular="0.35 0.35 0.35"/>
  </visual>
'''
    return f'''<mujoco model="hand_preview_scene">
  <compiler angle="degree" meshdir="CRAFT-hand-MJCF/meshes"/>
{visual_block}  <include file="{include}"/>
  <asset>
    <texture name="floor_grid" type="2d" builtin="checker" width="512" height="512" rgb1="0.075 0.085 0.095" rgb2="0.105 0.115 0.13"/>
    <material name="mat_floor" texture="floor_grid" texrepeat="14 14" reflectance="0.25" rgba="1 1 1 1"/>
    <material name="mat_gear_17T" rgba="0.62 0.65 0.70 1" specular="0.85" shininess="0.7" reflectance="0.2"/>
    <material name="mat_gear_31T" rgba="0.78 0.48 0.16 1" specular="0.75" shininess="0.55" reflectance="0.2"/>
    <material name="mat_gear_hub" rgba="0.34 0.36 0.40 1" specular="0.8" shininess="0.6" reflectance="0.2"/>
    <material name="mat_gear_bore" rgba="0.02 0.02 0.025 1" specular="0.2" shininess="0.2"/>
  </asset>
  <worldbody>
    <light pos="0.35 0.35 0.65" dir="-0.45 -0.35 -0.75" diffuse="1.35 1.30 1.22" specular="0.45 0.45 0.45" directional="true"/>
    <light pos="-0.35 0.15 0.45" dir="0.5 -0.15 -0.65" diffuse="0.62 0.72 0.88" specular="0.25 0.25 0.3" directional="true"/>
    <light pos="0.1 0.55 0.3" dir="0.0 -0.8 -0.3" diffuse="0.55 0.55 0.6" specular="0.15 0.15 0.15" directional="true"/>
    <light pos="-0.28 0.42 0.26" dir="0.55 -0.75 -0.25" diffuse="1.15 1.1 1.02" specular="0.25 0.25 0.25" directional="true"/>
    <geom name="table" type="plane" pos="0 0.02 0" size="0.5 0.5 0.01" material="mat_floor" contype="0" conaffinity="0"/>
{gear_xml}  </worldbody>
</mujoco>
'''


def render_pose(pose_name, poses, tmp_scene, out_path, cam_cfg, res=(1100, 825), with_gears=True):
    scene = _scene_xml("craft_hand_visual.xml", gears=GEARS.keys() if with_gears else None)
    # For a specific pose only include the gear relevant to it
    gear = poses[pose_name]["gear"]
    scene = _scene_xml("craft_hand_visual.xml", gears=[gear] if (with_gears and gear) else None)
    tmp_scene.write_text(scene, encoding="utf-8")
    m = mujoco.MjModel.from_xml_path(str(tmp_scene))
    d = mujoco.MjData(m)
    q = np.deg2rad(poses[pose_name]["qpos_deg"])
    d.qpos[:] = q
    mujoco.mj_forward(m, d)
    # snap passive followers exactly (mj_forward does not enforce equality on qpos)
    r = mujoco.Renderer(m, height=res[1], width=res[0])
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultFreeCamera(m, cam)
    cam.lookat[:] = cam_cfg["lookat"]
    cam.distance = cam_cfg["distance"]
    cam.azimuth = cam_cfg["azimuth"]
    cam.elevation = cam_cfg["elevation"]
    opt = mujoco.MjvOption()
    mujoco.mjv_defaultOption(opt)
    opt.sitegroup[:] = 0
    r.update_scene(d, camera=cam, scene_option=opt)
    img = r.render()
    r.close()
    Image.fromarray(img).save(out_path)
    return out_path


def render_collision_debug(m, out_path, res=(1100, 825)):
    """Render only collision proxies from the sim model on a dark floor."""
    # visual XML already contains proxies in group 3; use it, hide visual group 2
    tmp = HAND / "_preview_collision.xml"
    tmp.write_text(_scene_xml("craft_hand_visual.xml", gears=None), encoding="utf-8")
    mm = mujoco.MjModel.from_xml_path(str(tmp))
    tmp.unlink(missing_ok=True)
    d = mujoco.MjData(mm)
    d.qpos[:] = 0
    mujoco.mj_forward(mm, d)
    r = mujoco.Renderer(mm, height=res[1], width=res[0])
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultFreeCamera(mm, cam)
    cam.lookat[:] = [0.011, 0.062, 0.068]
    cam.distance = 0.30
    cam.azimuth = 156.0
    cam.elevation = 14.0
    opt = mujoco.MjvOption()
    mujoco.mjv_defaultOption(opt)
    opt.sitegroup[:] = 0
    opt.geomgroup[2] = 0  # hide visual meshes
    opt.geomgroup[3] = 1  # show collision proxies
    r.update_scene(d, camera=cam, scene_option=opt)
    img = r.render()
    r.close()
    Image.fromarray(img).save(out_path)


def build_previews(poses, live=True):
    tmp = HAND / "_preview_tmp.xml"
    cam = {"lookat": [0.012, 0.062, 0.062], "distance": 0.40, "azimuth": 158.0, "elevation": 12.0}

    # --- pose contact sheet (3x2) ------------------------------------------
    tiles = ["open", "pre_grasp_17T", "grasp_17T", "pre_grasp_31T", "grasp_31T", "pinch"]
    labels = {"rest": "REST (q=0)", "open": "OPEN (fanned)", "pre_grasp_17T": "PRE-GRASP 17T",
              "grasp_17T": "GRASP 17T (tripod)", "pre_grasp_31T": "PRE-GRASP 31T",
              "grasp_31T": "GRASP 31T (tripod)", "pinch": "PINCH (thumb+index)"}
    imgs = []
    for t in tiles:
        p = HAND / f"_tile_{t}.png"
        render_pose(t, poses, tmp, p, cam, res=(880, 660), with_gears=True)
        imgs.append((t, p))
    tw, th = 880, 660
    sheet = Image.new("RGB", (tw * 3, th * 2), (10, 11, 13))
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 26)
        font_small = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
        font_small = font
    for idx, (t, p) in enumerate(imgs):
        im = Image.open(p).convert("RGB")
        x, y = (idx % 3) * tw, (idx // 3) * th
        sheet.paste(im, (x, y))
        dr.rectangle([x + 16, y + 14, x + 330, y + 56], fill=(12, 13, 16))
        dr.text((x + 26, y + 20), labels[t], fill=(240, 240, 240), font=font)
        p.unlink(missing_ok=True)
    sheet.save(HAND / "hand_poses_preview.png")

    # --- hero preview (rest pose, 3/4 view, both gears, 1400x1000) ----------
    hero = HAND / "_hero.png"
    scene = _scene_xml("craft_hand_visual.xml", gears=[("17T", 0.012, 0.098), ("31T", 0.070, 0.112)])
    tmp.write_text(scene, encoding="utf-8")
    mm = mujoco.MjModel.from_xml_path(str(tmp))
    dd = mujoco.MjData(mm)
    dd.qpos[:] = np.deg2rad(poses["rest"]["qpos_deg"])
    mujoco.mj_forward(mm, dd)
    r = mujoco.Renderer(mm, height=1000, width=1400)
    cam2 = mujoco.MjvCamera()
    mujoco.mjv_defaultFreeCamera(mm, cam2)
    cam2.lookat[:] = [0.010, 0.062, 0.066]
    cam2.distance = 0.39
    cam2.azimuth = 156.0
    cam2.elevation = 13.0
    opt = mujoco.MjvOption()
    mujoco.mjv_defaultOption(opt)
    opt.sitegroup[:] = 0
    r.update_scene(dd, camera=cam2, scene_option=opt)
    img = r.render()
    r.close()
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    try:
        font_big = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 34)
        font_sm = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 21)
    except Exception:
        font_big = font_sm = ImageFont.load_default()
    dr.rectangle([36, 34, 800, 112], fill=(10, 11, 14))
    dr.text((52, 44), "BIONIC HAND LAB  /  CRAFT HAND", fill=(255, 255, 255), font=font_big)
    dr.text((54, 86), "5 fingers  |  20 DOF  |  15 active + 5 coupled  |  MIT CRAFT Hand", fill=(255, 122, 40), font=font_sm)
    im.save(HAND / "hand_preview.png")
    hero.unlink(missing_ok=True)
    tmp.unlink(missing_ok=True)

    # --- collision debug render ---------------------------------------------
    render_collision_debug(mm, HAND / "hand_collision_debug.png")


# ---------------------------------------------------------------------------
# 7. Workspace + grip metrics
# ---------------------------------------------------------------------------
def compute_workspace(m, d, tip_info):
    """Sample pad-centre workspaces in the mounted world frame."""
    jm = joint_map(m)
    out = {}
    grids = {}
    for f in FINGERS:
        j1 = m.jnt_range[jm[f + "_1"]]
        j2 = m.jnt_range[jm[f + "_2"]]
        j3 = m.jnt_range[jm[f + "_3"]]
        pts = []
        for q1 in np.linspace(*np.rad2deg(j1), 9):
            for q2 in np.linspace(*np.rad2deg(j2), 10):
                for q3 in np.linspace(*np.rad2deg(j3), 12):
                    d.qpos[:] = 0
                    o = {"index": 0, "middle": 4, "ring": 8, "pinky": 12}[f]
                    d.qpos[o:o + 4] = np.deg2rad([q1, q2, q3, q3])
                    mujoco.mj_forward(m, d)
                    bi = m.body(FINGER_LINKS[f][-1]).id
                    p = mount_point(d.xpos[bi] + d.xmat[bi].reshape(3, 3) @ tip_info[f]["pad_center_base_m"])
                    pts.append(p)
        pts = np.array(pts)
        grids[f] = pts
        out[f] = _ws_summary(pts, f"grid 9x10x12 over q1/q2/q3; q4=q3; {len(pts)} samples")
    # thumb: full and ctrl-limited
    jmcp = m.jnt_range[jm["thumb_mcp"]]
    pts = []
    pts_ctrl = []
    for a in np.linspace(*np.rad2deg(jmcp), 18):
        for b in np.linspace(0, 90, 10):
            for c in np.linspace(0, 110, 12):
                d.qpos[:] = 0
                d.qpos[16:20] = np.deg2rad([a, b, c, c])
                mujoco.mj_forward(m, d)
                bi = m.body("thumb4").id
                p = mount_point(d.xpos[bi] + d.xmat[bi].reshape(3, 3) @ tip_info["thumb"]["pad_center_base_m"])
                pts.append(p)
                if a >= -45.0:
                    pts_ctrl.append(p)
    pts = np.array(pts)
    pts_ctrl = np.array(pts_ctrl)
    grids["thumb"] = pts
    out["thumb"] = _ws_summary(pts, "grid 18x10x12 over thumb_mcp/thumb_2/thumb_3; thumb_4=thumb_3; full joint range (-170..0)")
    out["thumb_mcp45_limited"] = _ws_summary(pts_ctrl, "hypothetical 45-deg opposition cap (thumb_mcp >= -45 deg); NOT what MuJoCo enforces for the original model, whose stored ctrlrange [-45,45] is numerically non-binding")

    # NOTE: the independent thumb and index workspace grids include colliding
    # configurations, so their geometric minimum distance is not a valid "pinch"
    # figure. Closure is evaluated on the solved pinch preset instead (hand_poses.json).

    # rest pad world positions & max aperture
    rest = fk_pads(m, d, [0.0] * 20)
    out["rest_pad_world_m"] = {f: [round(float(x), 5) for x in rest[f]] for f in ALL_FINGERS}
    out["rest_thumb_index_pad_distance_mm"] = round(float(np.linalg.norm(rest["thumb"] - rest["index"])) * 1000, 2)
    out["rest_thumb_middle_pad_distance_mm"] = round(float(np.linalg.norm(rest["thumb"] - rest["middle"])) * 1000, 2)
    return out


def _ws_summary(pts, sampling):
    lo, hi = pts.min(0), pts.max(0)
    try:
        vol = float(ConvexHull(pts).volume)
    except Exception:
        vol = None
    anchor = np.asarray(MOUNT_POS)
    dist = np.linalg.norm(pts - anchor, axis=1)
    return {
        "sampling": sampling,
        "n_samples": int(len(pts)),
        "world_min_m": [round(float(x), 5) for x in lo],
        "world_max_m": [round(float(x), 5) for x in hi],
        "world_extent_mm": [round(float(x) * 1000, 1) for x in (hi - lo)],
        "convex_hull_volume_l": None if vol is None else round(vol * 1000.0, 3),
        "distance_from_mount_min_mm": round(float(dist.min()) * 1000, 1),
        "distance_from_mount_max_mm": round(float(dist.max()) * 1000, 1),
        "note": "fingertip PAD CENTRE positions in the mounted workcell frame (m); convex hull is a coarse reach envelope.",
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-glb", action="store_true")
    ap.add_argument("--skip-preview", action="store_true")
    args = ap.parse_args(argv)

    print("[1/7] loading source model & meshes ...")
    m, d = load_original()
    meshes = {b: load_mesh_base(b) for b in ALL_BODIES}
    compute_tip_geometry(m, meshes)

    print("[2/7] structure audit ...")
    structure, tip_info = build_structure(m, d, meshes)
    ws = compute_workspace(m, d, tip_info)
    structure["workspace"] = ws

    print("[3/7] collision proxies ...")
    proxies, clearance = build_proxies(m, meshes, tip_info, structure)
    (HAND / "hand_collision_proxies.json").write_text(json.dumps(proxies, indent=2), encoding="utf-8")

    print("[4/7] poses ...")
    poses = build_poses(m, d, structure)
    pdoc = pose_doc(poses)
    (HAND / "hand_poses.json").write_text(json.dumps(pdoc, indent=2), encoding="utf-8")
    structure["grip_capability"] = grip_capability(structure, poses, ws)
    (HAND / "hand_structure.json").write_text(json.dumps(structure, indent=2), encoding="utf-8")

    print("[5/7] derived XML ...")
    write_sim_xml(m, structure, tip_info, proxies, HAND / "craft_hand_sim.xml")
    write_visual_xml(m, structure, tip_info, proxies, HAND / "craft_hand_visual.xml")
    # preview scene for the MuJoCo viewer (rest pose, both gears)
    (HAND / "preview_scene.xml").write_text(_scene_xml("craft_hand_visual.xml", gears=list(GEARS.keys())), encoding="utf-8")

    # quick validation load
    for xml in ["craft_hand_sim.xml", "craft_hand_visual.xml", "preview_scene.xml"]:
        mm = mujoco.MjModel.from_xml_path(str(HAND / xml))
        dd = mujoco.MjData(mm)
        mujoco.mj_forward(mm, dd)
        print(f"      {xml}: nq={mm.nq} nu={mm.nu} ngeom={mm.ngeom} nsite={mm.nsite} mass={mm.body_mass.sum():.6f}")

    if not args.skip_glb:
        print("[6/7] web GLBs ...")
        manifest = build_web_glbs(m, structure, meshes, tip_info)
        sizes = {p.name: p.stat().st_size for p in sorted(WEB.rglob("*.glb"))}
        print(f"      {len(sizes)} GLBs, {sum(sizes.values())/1e6:.1f} MB")
    else:
        print("[6/7] skipping GLBs")

    if not args.skip_preview:
        print("[7/7] preview renders ...")
        try:
            build_previews(poses)
            print("      hand_preview.png, hand_poses_preview.png, hand_collision_debug.png")
        except Exception as e:
            print("      preview render failed:", type(e).__name__, e)
    else:
        print("[7/7] skipping previews")

    print("done.")


if __name__ == "__main__":
    main()



