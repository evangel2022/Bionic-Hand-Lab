from pathlib import Path
p=Path('simulation/scene.py'); s=p.read_text(encoding='utf-8')
# constants
s=s.replace('P2_STAGE_TRAVEL = 0.018\nP2_STAGE_RETRACTED_Z = -0.018\n','P2_STAGE_TRAVEL = 0.030\nP2_STAGE_PARK_X = 0.0421\nP2_RING_GAP = set()\n')
s=s.replace('P2_RING_GAP = {10, 11, 12, 13, 14}\n','')
s=s.replace('        for k in range(P15_PED_SEGMENTS):\n            if assembly in ("p2", "p3", "p4") and k in P2_RING_GAP:\n                continue\n','        for k in range(P15_PED_SEGMENTS):\n')
i=s.index('        if assembly in ("p2", "p3", "p4"):')
j=s.index('\n    # --- rig plinth', i)
new='''        if assembly in ("p2", "p3", "p4"):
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
            add(f'      <geom name="p2_seat" type="cylinder" pos="0 0 {P2_SEAT_Z - 0.0015:.6f}" '
                f'size="0.0100 0.0015" material="mat_steel" friction="0.8 0.01 0.001" '
                'solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add(f'      <geom name="p2_shaft" type="cylinder" pos="0 0 0.0220" '
                f'size="{P2_SHAFT_R} 0.0020" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            for tag, zc, rr in (("p2_tip_a", 0.0240, 0.0025), ("p2_tip_b", 0.0260, 0.0020), ("p2_tip_c", 0.0271, 0.0014)):
                add(f'      <geom name="{tag}" type="sphere" pos="0 0 {zc:.06f}" '
                    f'size="{rr}" material="mat_steel" friction="0.25 0.01 0.001" priority="1" '
                    'contype="1" conaffinity="1" solref="0.004 1" solimp="0.9 0.98 0.001 0.5 2" group="3"/>')
            add('    </body>')'''
s=s[:i]+new+s[j:]
p.write_text(s,encoding='utf-8'); print('ok', 'P2_STAGE_PARK_X' in s, 'p2_stage' in s)
