"""Record candidate3 ctrl snapshots (grasp/retract/lift) with actual axis tilt."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_ANGLE=0.0; S.P3_SHAFT_B_XY=(A[0]+.048,A[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
C=[2.79,1.15,28.28,0.0,9.31,16.72,0.0,6.94,27.44,0.0,2.04,33.17,-131.23,54.78,54.80]
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id; g17=m.body('handling').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(800): mujoco.mj_step(m,d)
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(500): mujoco.mj_step(m,d)
G.ramp(m,d,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d)
def info():
 w,x,y,z=[float(v) for v in d.xquat[gid]]; tilt=math.degrees(math.acos(max(-1,min(1,1-2*(x*x+y*y))))); yaw=math.degrees(math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))); st=G.stats(m,d,gid)
 return {'p':[round(float(x)*1000,2) for x in d.xpos[gid]],'tilt':round(tilt,2),'yaw':round(yaw,2),'hand':st['hand'],'nest':st['nest'],'pin':st.get('pin'),'qpos_deg':[round(float(x)*180/math.pi,2) for x in d.qpos[:20]]}
out=[{'label':'grasp',**info()}]; print('grasp',out[-1])
G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d)
out.append({'label':'after_retract',**info()}); print('retract',out[-1])
tg=list(C)
for j in (1,4,7,10): tg[j]+=6.0
for j in (2,5,8,11): tg[j]+=5.0
tg[14]+=4.0
G.ramp(m,d,ids,tg,0.8)
for _ in range(800): mujoco.mj_step(m,d)
out.append({'label':'lift',**info()}); print('lift',out[-1])
json.dump(out,open('animation/evidence/c3_physical_snapshots.json','w'),indent=1)
