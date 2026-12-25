import sys, math, numpy as np, mujoco, time
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_full_proto as P
from simulation import scene as S
m=S.load_model('p2',dt=.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); sa=m.actuator('p2_stage_lift').id; sqa=m.jnt_qposadr[m.joint('p2_stage_slide').id]; gid=m.body('handling').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0; d.ctrl[sa]=0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
for _ in range(900): mujoco.mj_step(m,d)
P.ramp(m,d,ids,S.HAND_PRE,.9); P.ramp(m,d,ids,S.HAND_UNDER,.9); P.ramp(m,d,ids,P.gesture(22,55),.8)
for _ in range(350): mujoco.mj_step(m,d)
P.ramp1(m,d,pa,-S.P15_PIN_TRAVEL,.7)
for _ in range(260): mujoco.mj_step(m,d)
P.ramp(m,d,ids,P.FLATC,.9)
for _ in range(700): mujoco.mj_step(m,d)
tv=list(P.FLATC); tv[1]=42.0; P.ramp(m,d,ids,tv,.8)
for _ in range(700): mujoco.mj_step(m,d)
print('before deploy stage q',round(float(d.qpos[sqa])*1000,2),'gear',np.round(np.array(d.xpos[gid])*1000,2))
P.ramp1(m,d,sa,S.P2_STAGE_TRAVEL,.45)
for _ in range(250): mujoco.mj_step(m,d)
print('after deploy stage q',round(float(d.qpos[sqa])*1000,2),'actF',round(float(d.actuator_force[sa]),1),'ctrl',round(float(d.ctrl[sa])*1000,1))
for ci in range(d.ncon):
 c=d.contact[ci]; n1=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''; n2=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
 if n1.startswith('p2_') or n2.startswith('p2_'):
  print('contact',n1,n2,'dist',round(float(c.dist)*1000,2),'pos',np.round(np.array(c.pos)*1000,1))
