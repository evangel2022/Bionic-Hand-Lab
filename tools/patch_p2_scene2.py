from pathlib import Path
p=Path('simulation/scene.py'); s=p.read_text(encoding='utf-8')
i=s.index('        if assembly in ("p2", "p3", "p4"):')
j=s.index('\n    # --- rig plinth', i)
new='''        if assembly in ("p2", "p3", "p4"):
            ax, ay = P2_SHAFT_XY
            # fixed outer stem (outside the source-gear footprint)
            sx, sy = ax + 0.0140, ay - 0.0090
            add(f'    <geom name="p2_stem" type="cylinder" pos="{sx:.6f} {sy:.6f} 0.0020" '
                'size="0.0040 0.0020" material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # deployable stage on a vertical slide (qpos 0 = retracted 18 mm,
            # qpos 18 mm = deployed). Retracted: arm top 2 mm, shaft top 10.5 mm,
            # all below the rest gear bottom (18 mm); ring south gap clears it.
            # Deployed: seat top 20 mm, shaft top 28.5 mm, below the held gear
            # bottom (~29 mm). The stage only positions the shaft; the hand lowers
            # the gear. Deployment is verified to apply no contact/force to the gear.
            mx, my = 0.5 * (sx + ax), 0.5 * (sy + ay)
            arm_len = math.hypot(ax - sx, ay - sy)
            arm_ang = math.atan2(ay - sy, ax - sx)
            aq_w, aq_z = math.cos(arm_ang / 2.0), math.sin(arm_ang / 2.0)
            add(f'    <body name="p2_stage" pos="0 0 {P2_STAGE_RETRACTED_Z}">')
            add(f'      <joint name="p2_stage_slide" type="slide" axis="0 0 1" range="0 {P2_STAGE_TRAVEL}" limited="true" damping="0.8" armature="0.005"/>')
            add('      <inertial pos="0 0 0" mass="0.080" diaginertia="1.6e-5 1.6e-5 6.0e-6"/>')
            add(f'      <geom name="p2_arm" type="box" pos="{mx:.6f} {my:.6f} {P2_SEAT_Z - 0.0010:.6f}" '
                f'quat="{aq_w:.9f} 0 0 {aq_z:.9f}" size="{0.5 * arm_len + 0.004:.6f} 0.0030 0.0010" '
                'material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'      <geom name="p2_seat" type="cylinder" pos="{ax:.6f} {ay:.6f} {P2_SEAT_Z - 0.0010:.6f}" '
                f'size="0.0100 0.0010" material="mat_steel" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'      <geom name="p2_shaft" type="cylinder" pos="{ax:.6f} {ay:.6f} 0.0220" '
                f'size="{P2_SHAFT_R} 0.0020" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            for tag, zc, rr in (("p2_tip_a", 0.0240, 0.0025), ("p2_tip_b", 0.0260, 0.0020), ("p2_tip_c", 0.0271, 0.0014)):
                add(f'      <geom name="{tag}" type="sphere" pos="{ax:.6f} {ay:.6f} {zc:.06f}" '
                    f'size="{rr}" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                    'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add('    </body>')'''
s=s[:i]+new+s[j:]
# ensure actuator present once
if 'name="p2_stage_lift"' not in s:
    anchor="    if retractable_pin:\n"
    # append after pin actuator line block
    marker="        add(f'    <position name=\"pin_retract\" joint=\"pin_slide\" kp=\"20000\" kv=\"180\" ctrlrange=\"{-P15_PIN_TRAVEL} 0\" forcerange=\"-100 100\" forcelimited=\"true\"/>')\n"
    add="    if assembly in (\"p2\", \"p3\", \"p4\"):\n        add(f'    <position name=\"p2_stage_lift\" joint=\"p2_stage_slide\" kp=\"3000\" kv=\"40\" ctrlrange=\"0 {P2_STAGE_TRAVEL}\" forcerange=\"-60 60\" forcelimited=\"true\"/>')\n"
    s=s.replace(marker, marker+add, 1)
p.write_text(s,encoding='utf-8'); print('stage actuator present', 'name="p2_stage_lift"' in s)
