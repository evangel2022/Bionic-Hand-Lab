import sys, numpy as np, mujoco, math
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
print('geom guide',sum(1 for g in range(m.ngeom) if (mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,g) or '').startswith('p3_guide')))
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(900): mujoco.mj_step(m,d)
def cg(m,d):
 out=set(); gid=m.body('handling2').id
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2 if b1==gid else c.geom1)
  if nm and nm.startswith('p3_guide'): out.add(nm)
 return out
print('after settle guide contacts',cg(m,d),'gear',np.round(np.array(d.xpos[gid])*1000,2))
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d)
print('home',G.stats(m,d,gid),'guide',cg(m,d))
G.ramp(m,d,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d)
print('grasp',G.stats(m,d,gid),'guide',cg(m,d))
G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d)
print('retr',G.stats(m,d,gid),'guide',cg(m,d))
tg=list(C)
for j in (1,4,7,10): tg[j]+=6.0
for j in (2,5,8,11): tg[j]+=5.5
tg[14]+=4.0
G.ramp(m,d,ids,tg,0.8)
for _ in range(800): mujoco.mj_step(m,d)
print('lift',G.stats(m,d,gid),'guide',cg(m,d))
