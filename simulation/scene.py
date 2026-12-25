"""MuJoCo scene construction for the Bionic Hand Lab P0/P1 verification workcell.

Two experiments share one physical workcell:
  * a fixed-centre 17T -> 31T transmission test rig (left), and
  * a 17T handling gear on a raised locating nest under the CRAFT hand (right).

The model is assembled from the delivered third-party / in-house assets only:
  assets/hand/craft_hand_sim.xml        (derived CRAFT Hand proxies, MIT)
  assets/gears/gear_spec.json + collision/*.stl (in-house parametric involute gears)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "simulation" / "generated"
GEAR_SPEC = json.loads((ROOT / "assets" / "gears" / "gear_spec.json").read_text(encoding="utf-8"))
HAND_POSES = json.loads((ROOT / "assets" / "hand" / "hand_poses.json").read_text(encoding="utf-8"))

# Layout (metres, +Z up, table top z=0)
HAND_MOUNT_POS = (0.0, -0.03, 0.17)
HAND_MOUNT_QUAT = (0.7071068, 0.7071068, 0.0, 0.0)

NEST_XY = (0.012, 0.078)
NEST_PEDESTAL_R = 0.0095
NEST_H = 0.018
NEST_PIN_R = 0.0024
NEST_PIN_TOP = 0.028
HANDLING_Z = 0.025

# P1.5 retractable locating pin (user-authorized fixture modification).
# The pin is a real slide-joint body; it retracts 12 mm downward from its extended
# pose. At full retract its top (z = 16 mm) is 2 mm below the gear hub bottom
# (z = 18 mm), so the bore constraint is physically removed without lifting the gear.
P15_PIN_TRAVEL = 0.012
P15_PIN_HALF_LEN = 0.005
P15_PIN_BODY_Z = NEST_PIN_TOP - P15_PIN_HALF_LEN      # 0.023 m extended
P15_PIN_RETRACTED_Z = P15_PIN_BODY_Z - P15_PIN_TRAVEL  # 0.011 m body centre
P15_PIN_RETRACTED_TOP = P15_PIN_RETRACTED_Z + P15_PIN_HALF_LEN  # 0.016 m
P15_PED_INNER_R = 0.0036   # guide bore >= pin radius 2.4 mm + 1.2 mm radial clearance
P15_PED_OUTER_R = NEST_PEDESTAL_R
P15_PED_SEGMENTS = 16
NON_HAND_ACTUATORS = {"rig_drive_servo", "rig_load_motor", "pin_retract", "p2_stage_lift", "pin2_retract", "p3_stage_lift"}
P2_STAGE_TRAVEL = 0.030
P2_STAGE_PARK_X = 0.0421
P2_RING_GAP = set()

# P1.5 fixed transfer receiver ("target region"): a raised, flat pad on a stem,
# 16.7 mm from the source nest. It only receives the gear at the end of free
# transport; it has no actuator and takes no part in lifting/transport. The pad
# top sits 6 mm above the source nest seat so the gear clears the nest when set
# down; the stem clears the nest pedestal in plan view.
P15_TARGET_XY = (0.0228, 0.0652)
P15_TARGET_TOP = 0.024
P15_TARGET_PAD_R = 0.0120
P15_TARGET_STEM_R = 0.0060
P15_TARGET_REGION_R = 0.0080

# P2 assembly station A (single-gear insertion target). The shaft is fixed and
# passive; a conical funnel and rounded shaft tip provide lead-in. The seat top
# is 6 mm above the source nest, so a held gear (hub bottom ~30.3 mm) clears the
# funnel top (29.0 mm) during horizontal transport and lowers onto the seat.
P2_SHAFT_XY = (0.0121, 0.0681)
P2_SEAT_Z = 0.020
P2_SHAFT_R = 0.0025
P2_SHAFT_TOP = 0.0285
P2_SHAFT_BASE_Z = 0.020

# P3 — second gear (31T) station B exactly 48.000 mm from shaft A, angle 20 deg.
# A elevated second nest (top 43 mm, gear centre 50 mm) lets the 31T gear sit in
# the same hand reach as A without touching the already-seated 17T gear (which
# tops out at z ~34 mm). Pin2 is Ø6.0 mm in the Ø6.2 mm bore (0.1 mm radial).
P3_ANGLE = math.radians(0.0)
P3_SHAFT_B_XY = (P2_SHAFT_XY[0] + 0.048 * math.cos(P3_ANGLE),
                 P2_SHAFT_XY[1] + 0.048 * math.sin(P3_ANGLE))
P3_NEST2_XY = (0.048, 0.088)
P3_NEST2_TOP = 0.043
P3_GEAR2_Z = 0.050
P3_PIN2_R = 0.0029
P3_PIN2_HALF_LEN = 0.0050
P3_PIN2_BODY_Z = 0.048          # extended top 53 mm, retracted top 41 mm
P3_PIN2_TRAVEL = 0.012
P3_PED2_INNER_R = 0.0042
P3_PED2_OUTER_R = 0.0105
P3_PED2_SEGMENTS = 16
P3_SHAFT_R = 0.0030             # Ø6.0 mm in Ø6.2 mm bore
P3_SHAFT_TOP = 0.0285
P3_SEAT_Z = 0.020
P3_STAGE_B_TRAVEL = 0.042
P3_STAGE_B_PARK_X = P3_SHAFT_B_XY[0] + P3_STAGE_B_TRAVEL
P3_GEAR_A_YAW = P3_ANGLE        # line of centres orientation
P3_GEAR2_YAW = 0.0              # initial yaw at nest 2; tuned for mesh phase
P3_GUIDE_CAGE = False           # post cage variant (R2 experiment; superseded by wall arcs)
P3_GUIDE_ANGLES = (-30.0, 0.0, 30.0, 90.0, 150.0, 270.0, 300.0)
P3_GUIDE_RADIUS = 0.0355        # post centre radius; gear tip 33 mm + post 1.5 mm + 1 mm gap
P3_GUIDE_POST_R = 0.0015
P3_GUIDE_WALL = False           # R2 C-wall experiment (superseded in R4 by the low hub collar)
P3_GUIDE_WALL_ARCS = [(-80.0, 50.0)]
P3_GUIDE_WALL_RADIUS = 0.0352   # wall mid-radius; inner edge 34.0 mm = 1.0 mm radial gap
P3_GUIDE_WALL_Z0 = 0.0385
P3_GUIDE_WALL_Z1 = 0.0560
# R4-C passive release interface: a low close-clearance collar around the 31T hub.
# It centres/limits tilt while the hand closes, has NO vertical support beyond the
# nest ring, and the gear lifts vertically out of it; no deep bore pin is needed.
P3_COLLAR = False              # invalid for 31T: collision ring is a solid disc to r=28.5 mm (see R4-A)
P3_COLLAR_INNER_R = 0.0186      # collision ring/web radius 18.06 mm -> 0.54 mm radial clearance
P3_COLLAR_OUTER_R = 0.0204
P3_COLLAR_Z0 = 0.0425
P3_COLLAR_Z1 = 0.0550
P3_COLLAR_SEGMENTS = 32

RIG_A = (-0.180, 0.085)
RIG_B = (-0.132, 0.085)
RIG_Z = 0.030
RIG_BASE_HALF = (0.038, 0.037, 0.010)
RIG_BASE_POS = (-0.156, 0.085, 0.010)
RIG_YAW2 = math.pi - math.pi / 31.0  # 174.193548 deg
RIG_CENTER_DISTANCE = 0.048

# Mass properties: 6061-T6 aluminium (2700 kg/m^3), solid-volume from the visual STL;
# diagonal inertia from a solid disc approximation (r_eff, thickness) - documented in the report.
GEAR_MASS = {"z17": 0.0202, "z31": 0.0456}
GEAR_INERTIA = {
    "z17": (1.4e-6, 1.4e-6, 2.1e-6),
    "z31": (7.3e-6, 7.3e-6, 1.31e-5),
}

# Arm / gesture keyframes (degrees, 15 actuator order)
# Order: index_1,2,3 | middle_1,2,3 | ring_1,2,3 | pinky_1,2,3 | thumb_mcp,thumb_2,thumb_3
GESTURE_INIT = [20.0, 15.0, -80.0, 25.0, 12.0]  # placeholder, replaced by _gesture below


def gesture(a: float, b: float, th: float, t2: float, t3: float, spread: float = 0.0) -> list[float]:
    return [spread, a, b, 0.0, a, b, 0.0, a, b, -spread, a, b, th, t2, t3]


HAND_INIT = gesture(20, 15, -80, 25, 12)
HAND_PRE = gesture(28, 35, -90, 35, 20)
HAND_UNDER = gesture(32, 50, -100, 60, 40)
HAND_LIFT = gesture(12, 65, -110, 60, 45)

CONTACT_GEAR_HANDLING = 'solref="-2500 -40" solimp="0.95 0.99 0.0005 0.5 2" friction="0.4 0.005 0.0001" condim="3"'
CONTACT_GEAR_RIG = 'solref="0.004 1" solimp="0.9 0.95 0.001" friction="0.6 0.005 0.0001" condim="3"'


def _rel(path: Path) -> str:
    """Path relative to simulation/generated, using forward slashes."""
    return ("../../" + path.relative_to(ROOT).as_posix())


def build_xml(mode: str = "meshing", dt: float = 0.001, gravity: float = 9.81,
              handling_solref: str | None = None, retractable_pin: bool = False,
              assembly: str | None = None) -> str:
    """Create the MJCF text for the shared workcell.

    mode is metadata only: both scenes contain the same bodies; the runner decides
    which actuators are driven. It exists so generated files are self-describing.
    """
    GEN.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    add = lines.append
    add(f'<mujoco model="bionic_hand_lab_{mode}">')
    add('  <compiler angle="degree" autolimits="true"/>')
    add('  <include file="../../assets/hand/craft_hand_sim.xml"/>')
    add(f'  <option timestep="{dt}" integrator="implicitfast" solver="Newton" iterations="80" ls_iterations="40" '
        f'tolerance="1e-9" cone="pyramidal" gravity="0 0 {-gravity}"/>')
    add('  <visual>')
    add('    <global offwidth="1600" offheight="1000"/>')
    add('    <quality shadowsize="4096" offsamples="4"/>')
    add('    <map znear="0.001" zfar="5"/>')
    add('  </visual>')
    add('  <asset>')
    _asset_pairs = [("gear_z17", "handling"), ("gear_z17", "rig_drive"), ("gear_z31", "rig_driven")]
    if assembly in ("p3", "p4"):
        _asset_pairs.append(("gear_z31", "handling2"))
    for tag, body in _asset_pairs:
        for pc in GEAR_SPEC["collision"][tag]["pieces"]:
            p = ROOT / pc["stl_path"]
            add(f'    <mesh name="{body}_{pc["id"]}" file="{_rel(p)}"/>')
    add('    <texture name="grid" type="2d" builtin="checker" width="512" height="512" rgb1="0.10 0.12 0.15" rgb2="0.16 0.18 0.22"/>')
    add('    <material name="mat_floor" texture="grid" texrepeat="8 8" reflectance="0.1"/>')
    add('    <material name="mat_steel" rgba="0.58 0.62 0.67 1" metallic="0.9" roughness="0.32"/>')
    add('    <material name="mat_bronze" rgba="0.74 0.52 0.25 1" metallic="0.9" roughness="0.36"/>')
    add('    <material name="mat_dark" rgba="0.10 0.12 0.15 1" metallic="0.6" roughness="0.45"/>')
    add('    <material name="mat_orange" rgba="0.95 0.55 0.22 1" metallic="0.55" roughness="0.35"/>')
    add('  </asset>')
    add('  <worldbody>')
    add('    <light pos="0.25 -0.3 0.65" dir="-0.4 0.45 -1" diffuse="0.9 0.87 0.82" specular="0.6 0.6 0.6" castshadow="true"/>')
    add('    <light pos="-0.35 0.15 0.35" dir="0.6 -0.2 -0.6" diffuse="0.28 0.36 0.5" specular="0.2 0.2 0.2" castshadow="false"/>')
    add('    <geom name="table" type="plane" pos="0 0 0" size="0.8 0.8 0.01" material="mat_floor" '
        'friction="0.8 0.01 0.001" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2"/>')

    # --- handling nest -------------------------------------------------------
    if not retractable_pin:
        add(f'    <geom name="nest_pedestal" type="cylinder" pos="{NEST_XY[0]} {NEST_XY[1]} {NEST_H / 2}" '
            f'size="{NEST_PEDESTAL_R} {NEST_H / 2}" material="mat_dark" friction="0.8 0.01 0.001" '
            'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
        pin_half = (NEST_PIN_TOP - NEST_H) / 2
        add(f'    <geom name="nest_pin" type="cylinder" pos="{NEST_XY[0]} {NEST_XY[1]} {NEST_H + pin_half}" '
            f'size="{NEST_PIN_R} {pin_half}" material="mat_steel" friction="0.35 0.005 0.0001" '
            'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
    else:
        # Annular pedestal: real support ring with a central guide bore through which
        # the pin slides. The gear hub sits on the ring top at z = 18 mm; the bore
        # region (r < 3.6 mm) is open so the pin can travel down to z_top = 16 mm.
        rc = 0.5 * (P15_PED_INNER_R + P15_PED_OUTER_R)
        half_r = 0.5 * (P15_PED_OUTER_R - P15_PED_INNER_R)
        half_t = math.pi * rc / P15_PED_SEGMENTS * 1.03
        half_z = NEST_H / 2
        for k in range(P15_PED_SEGMENTS):
            ang = 2.0 * math.pi * k / P15_PED_SEGMENTS
            cx = NEST_XY[0] + rc * math.cos(ang)
            cy = NEST_XY[1] + rc * math.sin(ang)
            qw, qz = math.cos(ang / 2.0), math.sin(ang / 2.0)
            add(f'    <geom name="nest_ring_{k:02d}" type="box" pos="{cx:.6f} {cy:.6f} {half_z:.6f}" '
                f'quat="{qw:.9f} 0 0 {qz:.9f}" size="{half_r:.6f} {half_t:.6f} {half_z:.6f}" '
                'material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
        # Real retractable pin body: slide joint along Z, limited to [-12 mm, 0].
        add(f'    <body name="locating_pin" pos="{NEST_XY[0]} {NEST_XY[1]} {P15_PIN_BODY_Z}">')
        add(f'      <joint name="pin_slide" type="slide" axis="0 0 1" range="{-P15_PIN_TRAVEL} 0" limited="true" damping="0.15" armature="0.002"/>')
        add('      <inertial pos="0 0 0" mass="0.030" diaginertia="3.2e-7 3.2e-7 8.0e-8"/>')
        add(f'      <geom name="locating_pin_geom" type="cylinder" size="{NEST_PIN_R} {P15_PIN_HALF_LEN}" '
            'material="mat_steel" friction="0.005 0.005 0.0001" priority="1" contype="1" conaffinity="1" '
            'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
        add('    </body>')

        # --- P2 assembly station A (deployable seat + shaft + tapered tip) ---
        # The P2 target lies inside the source nest gear footprint, so a fixed
        # raised shaft would collide while the gear is still on the nest. The
        # stage (arm + seat + shaft) is therefore a separate slide body, deployed
        # only after the hand has lifted the gear to the flat target hold; it is
        # below the gear (shaft top 28.5 vs gear bottom >=28.9 mm) and applies no
        # force to it. The hand then lowers the gear onto the fixed seated position.
        if assembly == "p2":
            ax, ay = P2_SHAFT_XY
            px = P2_STAGE_PARK_X
            # Fixed outer support stem at the parked position (outside the source
            # gear footprint and clear of the fingers).
            add(f'    <geom name="p2_stem" type="cylinder" pos="{px:.6f} {ay:.6f} 0.0090" '
                'size="0.0040 0.0090" material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # Horizontal deployable stage: seat + shaft + stepped tip on a slide.
            # Parked at x=42.1 mm (clear of the 17T gear at rest and of the nest ring)
            # and deployed 30 mm to x=12.1 mm, above the nest ring top (z=18 mm).
            # At deployed, seat top 20 mm / shaft top 28.5 mm sit 0.4+ mm below the
            # flat-held gear (hub bottom ~29 mm); deployment is contact-free and the
            # hand then lowers the gear. No ring gap is needed; P1.5 nest is intact.
            add(f'    <body name="p2_stage" pos="{px:.6f} {ay:.6f} 0">')
            add(f'      <joint name="p2_stage_slide" type="slide" axis="-1 0 0" range="0 {P2_STAGE_TRAVEL}" limited="true" damping="0.8" armature="0.005"/>')
            add('      <inertial pos="0 0 0" mass="0.080" diaginertia="1.6e-5 1.6e-5 6.0e-6"/>')
            add(f'      <geom name="p2_seat" type="cylinder" pos="0 0 {P2_SEAT_Z - 0.0005:.6f}" '
                f'size="0.0100 0.0005" material="mat_steel" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'      <geom name="p2_shaft" type="cylinder" pos="0 0 0.0220" '
                f'size="{P2_SHAFT_R} 0.0020" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            for tag, zc, rr in (("p2_tip_a", 0.0240, 0.0025), ("p2_tip_b", 0.0260, 0.0020), ("p2_tip_c", 0.0271, 0.0014)):
                add(f'      <geom name="{tag}" type="sphere" pos="0 0 {zc:.06f}" '
                    f'size="{rr}" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                    'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add('    </body>')

        # --- P3: shaft A fixed (P2 seat/shaft as-built) + elevated 31T nest2/pin2 + stage B ---
        if assembly in ("p3", "p4"):
            ax, ay = P2_SHAFT_XY
            sx, sy = ax + 0.0140, ay - 0.0090
            # fixed stem + low arm supporting the already-deployed A seat (above nest ring)
            add(f'    <geom name="p3_stem_a" type="cylinder" pos="{sx:.6f} {sy:.6f} 0.0090" '
                'size="0.0040 0.0090" material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            mx, my = 0.5 * (sx + ax), 0.5 * (sy + ay)
            arm_len = math.hypot(ax - sx, ay - sy); arm_ang = math.atan2(ay - sy, ax - sx)
            aq_w, aq_z = math.cos(arm_ang / 2.0), math.sin(arm_ang / 2.0)
            add(f'    <geom name="p3_arm_a" type="box" pos="{mx:.6f} {my:.6f} 0.0185" '
                f'quat="{aq_w:.9f} 0 0 {aq_z:.9f}" size="{0.5 * arm_len + 0.001:.6f} 0.0025 0.0004" '
                'material="mat_dark" friction="0.8 0.01 0.001" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'    <geom name="p3_seat_a" type="cylinder" pos="{ax:.6f} {ay:.6f} {P2_SEAT_Z - 0.0005:.6f}" '
                'size="0.0100 0.0005" material="mat_steel" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'    <geom name="p3_shaft_a" type="cylinder" pos="{ax:.6f} {ay:.6f} 0.0220" '
                f'size="{P2_SHAFT_R} 0.0020" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            for tag, zc, rr in (("p3_tip_a", 0.0240, 0.0025), ("p3_tip_b", 0.0260, 0.0020), ("p3_tip_c", 0.0271, 0.0014)):
                add(f'    <geom name="{tag}" type="sphere" pos="{ax:.6f} {ay:.6f} {zc:.6f}" '
                    f'size="{rr}" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                    'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # elevated nest 2 ring (top 43 mm)
            n2x, n2y = P3_NEST2_XY
            rc = 0.5 * (P3_PED2_INNER_R + P3_PED2_OUTER_R)
            half_r = 0.5 * (P3_PED2_OUTER_R - P3_PED2_INNER_R)
            half_t = math.pi * rc / P3_PED2_SEGMENTS * 1.03
            half_z = P3_NEST2_TOP / 2
            for k in range(P3_PED2_SEGMENTS):
                ang = 2.0 * math.pi * k / P3_PED2_SEGMENTS
                cx = n2x + rc * math.cos(ang); cy = n2y + rc * math.sin(ang)
                qw, qz = math.cos(ang / 2.0), math.sin(ang / 2.0)
                add(f'    <geom name="p3_nest2_ring_{k:02d}" type="box" pos="{cx:.6f} {cy:.6f} {half_z:.6f}" '
                    f'quat="{qw:.9f} 0 0 {qz:.9f}" size="{half_r:.6f} {half_t:.6f} {half_z:.6f}" '
                    'material="mat_dark" friction="0.8 0.01 0.001" '
                    'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # R4-C low close-clearance hub collar: side-only anti-tilt guide, 0.3 mm
            # radial clearance to the 31T hub, no vertical support; the gear lifts out.
            if P3_COLLAR:
                crc = 0.5 * (P3_COLLAR_INNER_R + P3_COLLAR_OUTER_R)
                chr_ = 0.5 * (P3_COLLAR_OUTER_R - P3_COLLAR_INNER_R)
                cht_ = math.pi * crc / P3_COLLAR_SEGMENTS * 1.03
                chz_ = 0.5 * (P3_COLLAR_Z1 - P3_COLLAR_Z0); cmz_ = 0.5 * (P3_COLLAR_Z0 + P3_COLLAR_Z1)
                for k in range(P3_COLLAR_SEGMENTS):
                    ang = 2.0 * math.pi * k / P3_COLLAR_SEGMENTS
                    cx = n2x + crc * math.cos(ang); cy = n2y + crc * math.sin(ang)
                    qw, qz = math.cos(ang / 2.0), math.sin(ang / 2.0)
                    add(f'    <geom name="p3_collar_{k:02d}" type="box" pos="{cx:.6f} {cy:.6f} {cmz_:.6f}" '
                        f'quat="{qw:.9f} 0 0 {qz:.9f}" size="{chr_:.6f} {cht_:.6f} {chz_:.6f}" '
                        'material="mat_steel" friction="0.08 0.01 0.001" contype="1" conaffinity="1" '
                        'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
                # four low radial support tabs under the gear web (top 0.5 mm below gear bottom)
                for k, adeg in enumerate((0.0, 90.0, 180.0, 270.0)):
                    aa = math.radians(adeg); r0 = P3_PED2_OUTER_R + 0.0002; r1 = P3_COLLAR_INNER_R
                    am = 0.5 * (r0 + r1)
                    axx = n2x + am * math.cos(aa); ayy = n2y + am * math.sin(aa)
                    aqw, aqz = math.cos(aa / 2.0), math.sin(aa / 2.0)
                    add(f'    <geom name="p3_collar_arm_{k}" type="box" pos="{axx:.6f} {ayy:.6f} 0.0420" '
                        f'quat="{aqw:.9f} 0 0 {aqz:.9f}" size="{0.5 * (r1 - r0):.6f} 0.0012 0.0005" '
                        'material="mat_steel" friction="0.08 0.01 0.001" contype="1" conaffinity="1" '
                        'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # real second retractable pin (Ø6.0 mm) inside the 31T Ø6.2 mm bore
            add(f'    <body name="locating_pin2" pos="{n2x} {n2y} {P3_PIN2_BODY_Z}">')
            add(f'      <joint name="pin2_slide" type="slide" axis="0 0 1" range="{-P3_PIN2_TRAVEL} 0" limited="true" damping="0.15" armature="0.002"/>')
            add('      <inertial pos="0 0 0" mass="0.040" diaginertia="5.0e-7 5.0e-7 1.0e-7"/>')
            add(f'      <geom name="locating_pin2_geom" type="cylinder" size="{P3_PIN2_R} {P3_PIN2_HALF_LEN}" '
                'material="mat_steel" friction="0.005 0.005 0.0001" priority="1" contype="1" conaffinity="1" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add('    </body>')
            # stage B: parked 42 mm to the right, slides -x to shaft B (48 mm from A)
            bx, by = P3_SHAFT_B_XY; px = P3_STAGE_B_PARK_X
            add(f'    <geom name="p3_stem_b" type="cylinder" pos="{px:.6f} {by:.6f} 0.0090" '
                'size="0.0040 0.0090" material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'    <body name="p3_stage_b" pos="{px:.6f} {by:.6f} 0">')
            add(f'      <joint name="p3_stage_b_slide" type="slide" axis="-1 0 0" range="0 {P3_STAGE_B_TRAVEL}" limited="true" damping="0.8" armature="0.005"/>')
            add('      <inertial pos="0 0 0" mass="0.080" diaginertia="1.6e-5 1.6e-5 6.0e-6"/>')
            add(f'      <geom name="p3_seat_b" type="cylinder" pos="0 0 {P3_SEAT_Z - 0.0005:.6f}" '
                'size="0.0100 0.0005" material="mat_steel" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'      <geom name="p3_shaft_b" type="cylinder" pos="0 0 0.0220" '
                f'size="{P3_SHAFT_R} 0.0020" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            for tag, zc, rr in (("p3_tip_b_a", 0.0240, 0.0030), ("p3_tip_b_b", 0.0262, 0.0023), ("p3_tip_b_c", 0.0269, 0.0016)):
                add(f'      <geom name="{tag}" type="sphere" pos="0 0 {zc:.6f}" '
                    f'size="{rr}" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                    'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add('    </body>')
            # passive anti-tilt guide cage: low radial spider arms (below the gear rim)
            # carry vertical posts around the 31T rim. It only limits lateral/tilt
            # motion until the hand lifts the gear vertically out; it has no actuator,
            # no vertical lift surface and no capture/weld.
            if P3_GUIDE_CAGE:
                for k, angdeg in enumerate(P3_GUIDE_ANGLES):
                    ang = math.radians(angdeg)
                    r0 = P3_PED2_OUTER_R + 0.0003
                    r1 = P3_GUIDE_RADIUS
                    am = 0.5 * (r0 + r1)
                    ax_ = n2x + am * math.cos(ang); ay_ = n2y + am * math.sin(ang)
                    qw_, qz_ = math.cos(ang / 2.0), math.sin(ang / 2.0)
                    add(f'    <geom name="p3_guide_arm_{k}" type="box" pos="{ax_:.6f} {ay_:.6f} 0.0375" '
                        f'quat="{qw_:.9f} 0 0 {qz_:.9f}" size="{0.5 * (r1 - r0):.6f} 0.0012 0.0010" '
                        'material="mat_steel" friction="0.2 0.01 0.001" contype="1" conaffinity="1" '
                        'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
                    px_ = n2x + r1 * math.cos(ang); py_ = n2y + r1 * math.sin(ang)
                    add(f'    <geom name="p3_guide_post_{k}" type="cylinder" pos="{px_:.6f} {py_:.6f} 0.04925" '
                        f'size="{P3_GUIDE_POST_R} 0.01075" material="mat_steel" friction="0.15 0.01 0.001" '
                        'contype="1" conaffinity="1" solref="0.003 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # passive C-shaped anti-tilt wall: tangential boxes around the rim, open on
            # the finger approach side, no vertical support (bottom is 6.5 mm below the
            # 31T tooth bottom at rest). It only blocks lateral slip / tipping while the
            # hand closes and pin2 retracts; the hand lifts the gear vertically out.
            if P3_GUIDE_WALL:
                wm = 0.5 * (P3_GUIDE_WALL_Z0 + P3_GUIDE_WALL_Z1); wh = 0.5 * (P3_GUIDE_WALL_Z1 - P3_GUIDE_WALL_Z0)
                wr = P3_GUIDE_WALL_RADIUS
                for ai, (a0, a1) in enumerate(P3_GUIDE_WALL_ARCS):
                    nseg = max(2, int(round((a1 - a0) / 11.0)))
                    for k in range(nseg):
                        ang = math.radians(a0 + (k + 0.5) * (a1 - a0) / nseg)
                        seg = math.radians((a1 - a0) / nseg)
                        wx = n2x + wr * math.cos(ang); wy = n2y + wr * math.sin(ang)
                        qw_, qz_ = math.cos(ang / 2.0), math.sin(ang / 2.0)
                        add(f'    <geom name="p3_guide_wall_{ai}_{k}" type="box" pos="{wx:.6f} {wy:.6f} {wm:.6f}" '
                            f'quat="{qw_:.9f} 0 0 {qz_:.9f}" size="0.0012 {wr * seg * 0.56:.6f} {wh:.6f}" '
                            'material="mat_steel" friction="0.12 0.01 0.001" contype="1" conaffinity="1" '
                            'solref="0.003 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
    # --- rig plinth / shafts (visual collision support; shafts are represented by the hinges)
    add(f'    <geom name="rig_plinth" type="box" pos="{RIG_BASE_POS[0]} {RIG_BASE_POS[1]} {RIG_BASE_POS[2]}" '
        f'size="{RIG_BASE_HALF[0]} {RIG_BASE_HALF[1]} {RIG_BASE_HALF[2]}" material="mat_dark" '
        'friction="0.7 0.01 0.001" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')

    # --- gear bodies ---------------------------------------------------------
    def add_gear_body(name: str, tag: str, pos, quat, joint: str | None, inertial, contact: str, yaw_rad: float = 0.0, free_joint: str = "handling_free"):
        qw = math.cos(yaw_rad / 2)
        qz = math.sin(yaw_rad / 2)
        add(f'    <body name="{name}" pos="{pos[0]} {pos[1]} {pos[2]}" quat="{qw:.12f} 0 0 {qz:.12f}">')
        if joint:
            add(f'      <joint name="{joint}" type="hinge" axis="0 0 1" pos="0 0 0" limited="false" damping="0.02" armature="0.01"/>')
        else:
            add(f'      <freejoint name="{free_joint}"/>')
        ixx, iyy, izz = inertial
        add(f'      <inertial pos="0 0 0" mass="{GEAR_MASS[tag]}" diaginertia="{ixx:.9g} {iyy:.9g} {izz:.9g}"/>')
        for pc in GEAR_SPEC["collision"][f"gear_{tag}"]["pieces"]:
            px, py, pz = pc["position_in_gear_frame_m"]
            add(f'      <geom name="{name}_{pc["id"]}" type="mesh" mesh="{name}_{pc["id"]}" pos="{px:.9f} {py:.9f} {pz:.9f}" '
                f'contype="2" conaffinity="3" group="4" {contact} '
                f'rgba="{"0.60 0.64 0.68 1" if tag == "z17" else "0.75 0.52 0.25 1"}"/>')
        add('    </body>')

    add_gear_body("rig_drive", "z17", (RIG_A[0], RIG_A[1], RIG_Z), None, "rig_drive_joint", GEAR_INERTIA["z17"], CONTACT_GEAR_RIG, 0.0)
    add_gear_body("rig_driven", "z31", (RIG_B[0], RIG_B[1], RIG_Z), None, "rig_driven_joint", GEAR_INERTIA["z31"], CONTACT_GEAR_RIG, RIG_YAW2)
    if assembly in ("p3", "p4"):
        add_gear_body("handling", "z17", (P2_SHAFT_XY[0], P2_SHAFT_XY[1], 0.027), None, None, GEAR_INERTIA["z17"],
                      handling_solref or CONTACT_GEAR_HANDLING, P3_GEAR_A_YAW)
        add_gear_body("handling2", "z31", (P3_NEST2_XY[0], P3_NEST2_XY[1], P3_GEAR2_Z), None, None, GEAR_INERTIA["z31"],
                      handling_solref or CONTACT_GEAR_HANDLING, P3_GEAR2_YAW, free_joint="handling2_free")
    else:
        add_gear_body("handling", "z17", (NEST_XY[0], NEST_XY[1], HANDLING_Z), None, None, GEAR_INERTIA["z17"],
                      handling_solref or CONTACT_GEAR_HANDLING, 0.0)

    add('  </worldbody>')
    add('  <actuator>')
    add('    <velocity name="rig_drive_servo" joint="rig_drive_joint" kv="0.8" ctrlrange="-1.5 1.5" forcerange="-0.25 0.25" forcelimited="true"/>')
    add('    <motor name="rig_load_motor" joint="rig_driven_joint" gear="1" ctrlrange="-1 1"/>')
    if retractable_pin:
        # Stiff position servo: the pin must not creep under finger loads while extended;
        # it moves only when its ctrl is commanded toward the retracted stop.
        add(f'    <position name="pin_retract" joint="pin_slide" kp="20000" kv="180" ctrlrange="{-P15_PIN_TRAVEL} 0" forcerange="-100 100" forcelimited="true"/>')
    if assembly == "p2":
        add(f'    <position name="p2_stage_lift" joint="p2_stage_slide" kp="3000" kv="40" ctrlrange="0 {P2_STAGE_TRAVEL}" forcerange="-60 60" forcelimited="true"/>')
    if assembly in ("p3", "p4"):
        add(f'    <position name="pin2_retract" joint="pin2_slide" kp="20000" kv="180" ctrlrange="{-P3_PIN2_TRAVEL} 0" forcerange="-100 100" forcelimited="true"/>')
        add(f'    <position name="p3_stage_lift" joint="p3_stage_b_slide" kp="3000" kv="40" ctrlrange="0 {P3_STAGE_B_TRAVEL}" forcerange="-60 60" forcelimited="true"/>')
    add('  </actuator>')
    add('</mujoco>')
    return "\n".join(lines) + "\n"


def write_scene(mode: str = "meshing", dt: float = 0.001, gravity: float = 9.81, **kw) -> Path:
    GEN.mkdir(parents=True, exist_ok=True)
    path = GEN / f"workcell_{mode}.xml"
    path.write_text(build_xml(mode=mode, dt=dt, gravity=gravity, **kw), encoding="utf-8")
    return path


def load_model(mode: str = "meshing", dt: float = 0.001, gravity: float = 9.81, **kw) -> mujoco.MjModel:
    path = write_scene(mode=mode, dt=dt, gravity=gravity, **kw)
    return mujoco.MjModel.from_xml_path(str(path))


def setup_model(m: mujoco.MjModel, kp: float = 3.0, kv: float = 0.2, force: float = 1.2,
                hand_friction: float = 1.3, load_torque: float = 0.025) -> None:
    """Apply control gains and contact/friction settings at runtime."""
    names = {a: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) for a in range(m.nu)}
    rig_names = NON_HAND_ACTUATORS
    hand_ids = [a for a, nm in names.items() if nm not in rig_names]
    for a in hand_ids:
        m.actuator_gainprm[a, 0] = kp
        m.actuator_biasprm[a, 1] = -kp
        m.actuator_biasprm[a, 2] = -kv
        m.actuator_forcerange[a] = [-force, force]
        m.actuator_forcelimited[a] = 1
    # ctrlrange in the hand XML is degree-like metadata; normalise to joint limits in radians.
    for a in hand_ids:
        jid = m.actuator_trnid[a, 0]
        lo, hi = m.jnt_range[jid]
        m.actuator_ctrlrange[a] = [lo, hi]
        m.actuator_ctrllimited[a] = 1
    # contact tuning for the hand proxies
    for g in range(m.ngeom):
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ""
        if nm.startswith("col_"):
            m.geom_friction[g] = [hand_friction, 0.01, 0.001]
            m.geom_condim[g] = 4
        elif nm.startswith("rig_") and ("gear_z" in nm):
            m.geom_friction[g] = [0.6, 0.005, 0.0001]
            m.geom_solref[g] = [0.004, 1.0]
            m.geom_solimp[g] = [0.9, 0.95, 0.001, 0.5, 2.0]


def actuator_ids(m: mujoco.MjModel) -> dict[str, int]:
    return {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a): a for a in range(m.nu)}


def pin2_actuator_id(m: mujoco.MjModel) -> int | None:
    for a in range(m.nu):
        if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) == "pin2_retract":
            return a
    return None


def pin2_qpos_adr(m: mujoco.MjModel) -> int | None:
    for j in range(m.njnt):
        if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) == "pin2_slide":
            return int(m.jnt_qposadr[j])
    return None


def p3_stage_actuator_id(m: mujoco.MjModel) -> int | None:
    for a in range(m.nu):
        if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) == "p3_stage_lift":
            return a
    return None


def p3_stage_qpos_adr(m: mujoco.MjModel) -> int | None:
    for j in range(m.njnt):
        if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) == "p3_stage_b_slide":
            return int(m.jnt_qposadr[j])
    return None


def hand_actuator_slice(m: mujoco.MjModel) -> slice:
    return slice(2, m.nu)


def set_hand_ctrl(m: mujoco.MjModel, d: mujoco.MjData, ctrl_deg: list[float] | np.ndarray) -> None:
    ctrl = np.deg2rad(np.asarray(ctrl_deg, dtype=float))
    names = {a: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) for a in range(m.nu)}
    ids = [a for a, nm in names.items() if nm not in NON_HAND_ACTUATORS]
    d.ctrl[ids] = ctrl


def hand_actuator_ids(m: mujoco.MjModel) -> list[int]:
    """Indices of the 15 hand position actuators (excludes rig and pin actuators)."""
    return [a for a in range(m.nu)
            if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) not in NON_HAND_ACTUATORS]


def pin_actuator_id(m: mujoco.MjModel) -> int | None:
    for a in range(m.nu):
        if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) == "pin_retract":
            return a
    return None


def pin_qpos_adr(m: mujoco.MjModel) -> int | None:
    for j in range(m.njnt):
        if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) == "pin_slide":
            return int(m.jnt_qposadr[j])
    return None


def set_motor(m: mujoco.MjModel, d: mujoco.MjData, speed_rad_s: float, load_torque: float = 0.025) -> None:
    for a in range(m.nu):
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a)
        if nm == "rig_drive_servo":
            d.ctrl[a] = float(speed_rad_s)
        elif nm == "rig_load_motor":
            d.ctrl[a] = float(load_torque)


if __name__ == "__main__":
    for mode in ("meshing", "dexterity"):
        m = load_model(mode)
        print(mode, "nq", m.nq, "nv", m.nv, "nu", m.nu, "ngeom", m.ngeom, "nmesh", m.nmesh,
              "mass", round(float(m.body_mass.sum()), 4))
