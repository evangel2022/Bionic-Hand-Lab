from pathlib import Path
p=Path('simulation/scene.py'); s=p.read_text(encoding='utf-8')
i=s.index('        if assembly in ("p2", "p3", "p4"):')
j=s.index('\n    # --- rig plinth', i)
new='''        if assembly in ("p2", "p3", "p4"):
            ax, ay = P2_SHAFT_XY
            # support stem offset to the right/rear so it clears nest and fingers
            sx, sy = ax + 0.0140, ay - 0.0090
            add(f'    <geom name="p2_stem" type="cylinder" pos="{sx:.6f} {sy:.6f} 0.0020" '
                'size="0.0040 0.0020" material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            # low fixed stage: all parts below the gear rest bottom (z=18 mm); the
            # nest ring has a south gap to clear the arm/seat (P2_RING_GAP).
            mx, my = 0.5 * (sx + ax), 0.5 * (sy + ay)
            arm_len = math.hypot(ax - sx, ay - sy)
            arm_ang = math.atan2(ay - sy, ax - sx)
            aq_w, aq_z = math.cos(arm_ang / 2.0), math.sin(arm_ang / 2.0)
            add(f'    <geom name="p2_arm" type="box" pos="{mx:.6f} {my:.6f} {P2_SEAT_Z - 0.0010:.6f}" '
                f'quat="{aq_w:.9f} 0 0 {aq_z:.9f}" size="{0.5 * arm_len + 0.004:.6f} 0.0030 0.0010" '
                'material="mat_dark" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'    <geom name="p2_seat" type="cylinder" pos="{ax:.6f} {ay:.6f} {P2_SEAT_Z - 0.0010:.6f}" '
                f'size="0.0100 0.0010" material="mat_steel" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'    <geom name="p2_shaft" type="cylinder" pos="{ax:.6f} {ay:.6f} 0.00775" '
                f'size="{P2_SHAFT_R} 0.00375" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            for tag, zc, rr in (("p2_tip_a", 0.0115, 0.0025), ("p2_tip_b", 0.0140, 0.0020), ("p2_tip_c", 0.0161, 0.0014)):
                add(f'    <geom name="{tag}" type="sphere" pos="{ax:.6f} {ay:.6f} {zc:.6f}" '
                    f'size="{rr}" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                    'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')'''
s=s[:i]+new+s[j:]
# remove stage actuator line if present
s=s.replace("    if assembly in (\"p2\", \"p3\", \"p4\"):\n        add(f'    <position name=\"p2_stage_lift\" joint=\"p2_stage_slide\" kp=\"3000\" kv=\"40\" ctrlrange=\"0 {P2_STAGE_TRAVEL}\" forcerange=\"-60 60\" forcelimited=\"true\"/>')\n","")
p.write_text(s,encoding='utf-8'); print('replaced; pause P2_STAGE_TRAVEL refs?', 'p2_stage_lift' in s)
