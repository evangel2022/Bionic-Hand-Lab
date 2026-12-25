"""Record C2 physical snapshots (qpos + gear pose) at grasp/retract/lift to inform animation poses."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090; ang=0.0
S.P3_NEST2_XY=(nx,ny); S.P3_ANGLE=math.radians(ang); S.P3_SHAFT_B_XY=(A[0]+.048,A[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
C=[17.9,15.2,45.8,0.0,9.9,53.2,0.0,19.6,43.8,0.0,6.8,54.5,-137.7,78.8,93.5]
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(800): mujoco.mj_step(m,d)
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(500): mujoco.mj_step(m,d)
G.ramp(m,d,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d)
def snap(label):
 q=[round(float(x)*180/math.pi,2) for x in d.qpos[:20]]; p=[round(float(x)*1000,2) for x in d.xpos[gid]]; qx=[round(float(x),5) for x in d.xquat[gid]]; st=G.stats(m,d,gid)
 # euler ZXY approx from quat: tilt magnitude = 2*acos(|w|)
 print(label,'p',p,'tilt',round(st['tilt'],2),'hand',st['hand'],'nest',st['nest'],'pin',st.get('pin'),'up',round(st.get('up',0),2),'qpos',q)
 return {'label':label,'qpos_deg':q,'gear_p_mm':p,'gear_quat_wxyz':qx,'stats':st}
out=[snap('grasp')]
# retract pin with hand holding C2 (hold ctrl)
G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d)
out.append(snap('after_retract'))
# curl lift
tg=list(C)
for j in (1,4,7,10): tg[j]+=6.0
for j in (2,5,8,11): tg[j]+=5.0
tg[14]+=4.0
G.ramp(m,d,ids,tg,0.8)
for _ in range(800): mujoco.mj_step(m,d)
out.append(snap('lift'))
json.dump(out,open('animation/evidence/c2_physical_snapshots.json','w'),indent=1)
