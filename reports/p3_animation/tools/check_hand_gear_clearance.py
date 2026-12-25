"""Geometric diagnostic: real MuJoCo collision geoms vs the preset animation poses.

IMPORTANT: this is NOT a physics run or a P3 acceptance test. It teleports the
31T free body along the preset trajectory in a throw-away MjData only to measure
hand/gear interpenetration with the real collision meshes. The animation itself
never writes gear poses for motion.
"""
import json, math, sys
from pathlib import Path
import numpy as np, mujoco
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from simulation import scene as S

ROOT = Path(__file__).resolve().parents[2]
data = json.loads((ROOT/'animation/evidence/animation_samples_0p25.json').read_text(encoding='utf-8'))
m = S.load_model('p3', dt=0.001, retractable_pin=True, assembly='p3')
S.setup_model(m)
d = mujoco.MjData(m)
parts = [p for p in data['manifest'] if p.get('joint')]
# retract P1.5 pin at A, pin2 and park stage B
q = m.qpos0.copy()
q[:] = 0.0
# let the model's default data initialise then override hand/pins
mujoco.mj_resetData(m, d)
q = d.qpos.copy()
for nm, val in [('pin_slide', -S.P15_PIN_TRAVEL), ('pin2_slide', -S.P3_PIN2_TRAVEL), ('p3_stage_b_slide', 0.0)]:
    j = m.joint(nm); q[m.jnt_qposadr[j.id]] = val
gid = m.body('handling2').id; gid17 = m.body('handling').id
hand_bodies = set()
for p in parts: hand_bodies.add(p['body'])
hand_bodies.add('base')
# hand body names from model (everything that is descendant of hand root not in gears)
for b in range(m.nbody):
    nm = m.body(b).name or ''
    if any(nm.startswith(x) for x in ['index','middle','ring','pinky','thumb','base']): hand_bodies.add(nm)
free_adr = m.jnt_qposadr[m.joint('handling2_free').id]
rows=[]
for s in data['samples']:
    t=s['t']; qq=q.copy()
    # map actuator target -> 20 hand qpos via the same coupling already exported
    for p, v in zip(parts, s['qpos']):
        if p.get('joint'):
            try: j=m.joint(p['joint']); qq[m.jnt_qposadr[j.id]]=math.radians(v)
            except Exception: pass
    # 31T free pose from preset (diagnostic teleport only)
    R = Rot.from_euler('ZXY', [s['gear31']['yaw'], s['gear31']['tiltX'], s['gear31']['tiltY']], degrees=True).as_quat()  # x,y,z,w
    qq[free_adr:free_adr+7] = [*s['gear31']['p'], R[3], R[0], R[1], R[2]]
    d.qpos[:] = qq; d.qvel[:] = 0; mujoco.mj_forward(m, d)
    hg31=[]; hg17=[]; gg=[]; hn=[]; pen=0.0
    for ci in range(d.ncon):
        c=d.contact[ci]; b1=int(m.geom_bodyid[c.geom1]); b2=int(m.geom_bodyid[c.geom2])
        n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
        # classify hand by body-name prefix / manifest bodies
        def ishand(nm): return nm in hand_bodies or any(nm.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
        h1,h2=ishand(n1),ishand(n2)
        if (h1 and b2==gid) or (h2 and b1==gid): hg31.append(float(c.dist)); pen=max(pen,-float(c.dist))
        if (h1 and b2==gid17) or (h2 and b1==gid17): hg17.append(float(c.dist)); pen=max(pen,-float(c.dist))
        if {b1,b2}=={gid,gid17}: gg.append(float(c.dist))
        # hand vs fixed nest/shafts/pin (excluding gear bodies)
        if (h1 and n2.startswith(('p3_','p2_','locating_pin'))) or (h2 and n1.startswith(('p3_','p2_','locating_pin'))): hn.append(float(c.dist))
    rows.append({'t':t,'hand31':len(hg31),'pen31_mm':round(max([0]+[-x for x in hg31])*1000,3),'hand17':len(hg17),'pen17_mm':round(max([0]+[-x for x in hg17])*1000,3),'gear_gear':len(gg),'hand_fixture':len(hn),'seated':s['gear31']['p'][2]<=0.02701})
bad=[r for r in rows if (r['pen31_mm']>0.5 or r['pen17_mm']>0.5)]
print('samples',len(rows),'hand31 contact samples',sum(1 for r in rows if r['hand31']))
print('max pen31 mm',max(r['pen31_mm'] for r in rows),'max pen17 mm',max(r['pen17_mm'] for r in rows))
print('worst31',sorted(rows,key=lambda r:-r['pen31_mm'])[:8])
print('bad>0.5mm',len(bad))
out={'schema':'bhl.p3_animation.penetration_diagnostic.v1','note':'Diagnostic only: preset animation poses teleported into a throw-away MuJoCo data to measure interpenetration with real collision geoms. Not a physics run; not P3 acceptance.','method':'real P3 collision model (no guides/collar), hand qpos from preset poses, 31T free pose from preset trajectory; mj_forward contacts; hand-gear contact penetration = max(0,-dist)','samples':len(rows),'max_hand31_penetration_mm':max(r['pen31_mm'] for r in rows),'max_hand17_penetration_mm':max(r['pen17_mm'] for r in rows),'rows':rows}
(ROOT/'animation/evidence/penetration_diagnostic.json').write_text(json.dumps(out,indent=1),encoding='utf-8')
