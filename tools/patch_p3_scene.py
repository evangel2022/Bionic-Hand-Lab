from pathlib import Path
p=Path('simulation/scene.py'); s=p.read_text(encoding='utf-8')
# constants & non-hand actuators
s=s.replace('NON_HAND_ACTUATORS = {"rig_drive_servo", "rig_load_motor", "pin_retract", "p2_stage_lift"}',
'''NON_HAND_ACTUATORS = {"rig_drive_servo", "rig_load_motor", "pin_retract", "p2_stage_lift", "pin2_retract", "p3_stage_lift"}''')
s=s.replace('P2_SHAFT_BASE_Z = 0.020\n',
'''P2_SHAFT_BASE_Z = 0.020

# P3 — second gear (31T) station B exactly 48.000 mm from shaft A, angle 20 deg.
# A elevated second nest (top 43 mm, gear centre 50 mm) lets the 31T gear sit in
# the same hand reach as A without touching the already-seated 17T gear (which
# tops out at z ~34 mm). Pin2 is Ø6.0 mm in the Ø6.2 mm bore (0.1 mm radial).
P3_ANGLE = math.radians(20.0)
P3_SHAFT_B_XY = (P2_SHAFT_XY[0] + 0.048 * math.cos(P3_ANGLE),
                 P2_SHAFT_XY[1] + 0.048 * math.sin(P3_ANGLE))
P3_NEST2_XY = (0.036, 0.090)
P3_NEST2_TOP = 0.043
P3_GEAR2_Z = 0.050
P3_PIN2_R = 0.0030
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
''')
# add_gear_body signature + free joint
s=s.replace('def add_gear_body(name: str, tag: str, pos, quat, joint: str | None, inertial, contact: str, yaw_rad: float = 0.0):',
            'def add_gear_body(name: str, tag: str, pos, quat, joint: str | None, inertial, contact: str, yaw_rad: float = 0.0, free_joint: str = "handling_free"):')
s=s.replace("        else:\n            add('      <freejoint name=\"handling_free\"/>')",
            "        else:\n            add(f'      <freejoint name=\"{free_joint}\"/>')")
# replace P2 fixture block: change condition & append P3 fixture block
i=s.index('        if assembly in ("p2", "p3", "p4"):')
j=s.index('\n    # --- rig plinth', i)
p2block=s[i:j]
p2block=p2block.replace('        if assembly in ("p2", "p3", "p4"):','        if assembly == "p2":',1)
p3block='''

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
            add('    </body>')'''
s=s[:i]+p2block+p3block+s[j:]
# gear bodies conditional
old='''    add_gear_body("handling", "z17", (NEST_XY[0], NEST_XY[1], HANDLING_Z), None, None, GEAR_INERTIA["z17"],
                  handling_solref or CONTACT_GEAR_HANDLING, 0.0)'''
new='''    if assembly in ("p3", "p4"):
        add_gear_body("handling", "z17", (P2_SHAFT_XY[0], P2_SHAFT_XY[1], 0.027), None, None, GEAR_INERTIA["z17"],
                      handling_solref or CONTACT_GEAR_HANDLING, P3_GEAR_A_YAW)
        add_gear_body("handling2", "z31", (P3_NEST2_XY[0], P3_NEST2_XY[1], P3_GEAR2_Z), None, None, GEAR_INERTIA["z31"],
                      handling_solref or CONTACT_GEAR_HANDLING, P3_GEAR2_YAW, free_joint="handling2_free")
    else:
        add_gear_body("handling", "z17", (NEST_XY[0], NEST_XY[1], HANDLING_Z), None, None, GEAR_INERTIA["z17"],
                      handling_solref or CONTACT_GEAR_HANDLING, 0.0)'''
assert old in s
s=s.replace(old,new,1)
# actuators
s=s.replace('''    if assembly in ("p2", "p3", "p4"):
        add(f'    <position name="p2_stage_lift" joint="p2_stage_slide" kp="3000" kv="40" ctrlrange="0 {P2_STAGE_TRAVEL}" forcerange="-60 60" forcelimited="true"/>')''',
'''    if assembly == "p2":
        add(f'    <position name="p2_stage_lift" joint="p2_stage_slide" kp="3000" kv="40" ctrlrange="0 {P2_STAGE_TRAVEL}" forcerange="-60 60" forcelimited="true"/>')
    if assembly in ("p3", "p4"):
        add(f'    <position name="pin2_retract" joint="pin2_slide" kp="20000" kv="180" ctrlrange="{-P3_PIN2_TRAVEL} 0" forcerange="-100 100" forcelimited="true"/>')
        add(f'    <position name="p3_stage_lift" joint="p3_stage_b_slide" kp="3000" kv="40" ctrlrange="0 {P3_STAGE_B_TRAVEL}" forcerange="-60 60" forcelimited="true"/>')''')
# helper functions before hand_actuator_slice
helpers='''def pin2_actuator_id(m: mujoco.MjModel) -> int | None:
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


'''
s=s.replace('def hand_actuator_slice(m: mujoco.MjModel) -> slice:', helpers+'def hand_actuator_slice(m: mujoco.MjModel) -> slice:')
p.write_text(s,encoding='utf-8'); print('P3 scene patched', 'handling2' in s, 'p3_stage_b' in s)
