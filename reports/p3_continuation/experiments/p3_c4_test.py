import sys, numpy as np, mujoco, math
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C4=[17.65,12.83,26.88,0.0,9.57,20.19,0.0,14.32,33.12,0.0,2.34,36.81,-133.76,74.16,61.66]
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(900): mujoco.mj_step(m,d)
print('B',[round(v*1000,2) for v in S.P3_SHAFT_B_XY],'N2',[round(v*1000,1) for v in S.P3_NEST2_XY],'dB',round(math.dist(S.P3_SHAFT_B_XY,S.P3_NEST2_XY)*1000,1))
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d)
print('home',G.stats(m,d,gid))
G.ramp(m,d,ids,C4,1.0)
for _ in range(500): mujoco.mj_step(m,d)
print('grasp',G.stats(m,d,gid))
G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d)
print('retr',G.stats(m,d,gid))
tg=list(C4)
for j in (1,4,7,10): tg[j]+=6.0
for j in (2,5,8,11): tg[j]+=5.0
tg[14]+=4.0
G.ramp(m,d,ids,tg,0.8)
for _ in range(800): mujoco.mj_step(m,d)
print('lift',G.stats(m,d,gid))
q=d.xquat[gid]; print('yaw',round(math.degrees(math.atan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]*q[2]+q[3]*q[3]))),2))
