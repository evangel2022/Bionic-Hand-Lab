import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
A=S.P2_SHAFT_XY; S.P3_NEST2_XY=(0.048,0.088); S.P3_ANGLE=0.0; S.P3_SHAFT_B_XY=(A[0]+.048,A[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(900): mujoco.mj_step(m,d)
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d)
G.ramp(m,d,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d)
p=np.array(d.xpos[gid]); print('gear',np.round(p*1000,2),'tilt',G.stats(m,d,gid)['tilt'])
angs={}
for ci in range(d.ncon):
 ct=d.contact[ci]; b1,b2=int(m.geom_bodyid[ct.geom1]),int(m.geom_bodyid[ct.geom2])
 if gid not in (b1,b2): continue
 other=ct.geom2 if b1==gid else ct.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
 pos=np.array(ct.pos); dx=pos[0]-p[0]; dy=pos[1]-p[1]; ang=math.degrees(math.atan2(dy,dx)); r=math.hypot(dx,dy)*1000
 angs.setdefault(nm,[]).append((round(ang,1),round(r,1),round(pos[2]*1000,1)))
for nm,vals in angs.items(): print(nm,vals[:4])
# also all pad centers angles
for nm in ['col_index4_pad','col_middle4_pad','col_ring4_pad','col_pinky4_pad','col_thumb4_pad']:
 g=m.geom(nm).id; q=d.geom_xpos[g]; print(nm,'ang',round(math.degrees(math.atan2(q[1]-p[1],q[0]-p[0])),1),'r',round(math.hypot(q[0]-p[0],q[1]-p[1])*1000,1),'z',round(q[2]*1000,1))
