"""R4-B preliminary: can differential finger motion rotate the 31T yaw? (gear still on nest; not Gate2)."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
A=S.P2_SHAFT_XY; S.P3_NEST2_XY=(0.048,0.088); S.P3_ANGLE=0.0; S.P3_SHAFT_B_XY=(A[0]+.048,A[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
def yaw(d,gid):
 q=d.xquat[gid]; return math.degrees(math.atan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]*q[2]+q[3]*q[3])))
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); q2=S.pin2_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=-S.P3_PIN2_TRAVEL; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; d.qpos[q2]=-S.P3_PIN2_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(900): mujoco.mj_step(m,d)
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d)
G.ramp(m,d,ids,C,1.0)
for _ in range(600): mujoco.mj_step(m,d)
s0=G.stats(m,d,gid); y0=yaw(d,gid); print('grasp on nest',s0,'yaw',round(y0,2))
q0=d.qpos.copy(); v0=d.qvel.copy(); c0=d.ctrl.copy(); t0=float(d.time)
res=[]
tests=[]
# differential ring/pinky/index a/b/spread; plus thumb t2/t3
for idx,name in [(0,'spread'),(1,'idx_a'),(2,'idx_b'),(4,'mid_a'),(5,'mid_b'),(7,'ring_a'),(8,'ring_b'),(10,'pinky_a'),(11,'pinky_b'),(12,'mcp'),(13,'t2'),(14,'t3')]:
 for dv in (-12,12):
  tg=list(C); tg[idx]+=dv; tests.append((f'{name}{dv:+d}',tg))
for name,tg in tests:
 d2=mujoco.MjData(m); d2.qpos[:]=q0; d2.qvel[:]=v0; d2.ctrl[:]=c0; d2.time=t0; mujoco.mj_forward(m,d2)
 G.ramp(m,d2,ids,tg,0.8)
 for _ in range(700): mujoco.mj_step(m,d2)
 s=G.stats(m,d2,gid); dy=yaw(d2,gid)-y0
 res.append({'name':name,'ctrl':[round(float(x),2) for x in tg],'stats':s,'yaw_deg':round(yaw(d2,gid),2),'dyaw_deg':round(dy,2),'dyaw_norm':round((dy+180)%360-180,2)})
 # wrap
res.sort(key=lambda r:-abs(r['dyaw_norm']))
for r in res[:8]: print(r['name'],'->',r['stats']['p'],'tilt',r['stats']['tilt'],'hand',r['stats']['hand'],'nest',r['stats']['nest'],'dyaw',r['dyaw_norm'])
json.dump({'note':'gear still supported by nest ring; not Gate2 independent reorientation','y0_deg':round(y0,2),'grasp':s0,'results':res},open('reports/p3_r4/experiments/r4b_yaw_prelim.json','w'),indent=1)
