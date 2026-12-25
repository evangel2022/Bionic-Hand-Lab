import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
rows=json.load(open('animation/evidence/static_grasp_search.json')); r=rows[3]
# set qpos from recorded c3
for i,v in enumerate(r['qpos_deg']): d.qpos[i]=math.radians(v)
# gear31 at recorded pose: quaternion from search run not saved; set from recorded? static_grasp_search saved only stats/qpos; use flat at N2 z=50 (tilt ~1.14, yaw unknown). Use qpos free joint default? set pos N2, quat approx from earlier run unknown; use identity yaw; small.
adr=m.jnt_qposadr[m.joint('handling2_free').id]; d.qpos[adr:adr+3]=[nx,ny,0.050]; d.qpos[adr+3:adr+7]=[1,0,0,0]
for nm,val in [('pin_slide',-S.P15_PIN_TRAVEL),('pin2_slide',0.0),('p3_stage_b_slide',0.0)]:
 j=m.joint(nm); d.qpos[m.jnt_qposadr[j.id]]=val
d.qvel[:]=0; mujoco.mj_forward(m,d)
gid=m.body('handling2').id; g17=m.body('handling').id
cnt={'h31':0,'h17':0}; maxp={'h31':0,'h17':0}
for ci in range(d.ncon):
 c=d.contact[ci]; b1=int(m.geom_bodyid[c.geom1]); b2=int(m.geom_bodyid[c.geom2]); n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
 h1=any(n1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(n2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
 if gid in (b1,b2) and (h1 or h2): cnt['h31']+=1; maxp['h31']=max(maxp['h31'],-float(c.dist))
 if g17 in (b1,b2) and (h1 or h2): cnt['h17']+=1; maxp['h17']=max(maxp['h17'],-float(c.dist))
print('c3 static contacts',cnt,'max pen mm',{k:round(v*1000,2) for k,v in maxp.items()})
