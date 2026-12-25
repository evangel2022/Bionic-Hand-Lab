"""R4-C: sweep pin2 engagement (2/4/6/8/10 mm) with layout2 c0 flat grasp; no guide."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
A=S.P2_SHAFT_XY
S.P3_NEST2_XY=(0.048,0.088); S.P3_ANGLE=0.0; S.P3_SHAFT_B_XY=(A[0]+.048,A[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
res=[]
for engage in (0.002,0.004,0.006,0.008,0.010):
 top=0.043+engage; S.P3_PIN2_BODY_Z=top-S.P3_PIN2_HALF_LEN
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
 S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
 for _ in range(900): mujoco.mj_step(m,d0)
 G.ramp(m,d0,ids,G.HOME,1.0)
 for _ in range(600): mujoco.mj_step(m,d0)
 G.ramp(m,d0,ids,C,1.0)
 for _ in range(500): mujoco.mj_step(m,d0)
 s1=G.stats(m,d0,gid)
 G.ramp1(m,d0,p2a,-S.P3_PIN2_TRAVEL,0.8)
 for _ in range(500): mujoco.mj_step(m,d0)
 s2=G.stats(m,d0,gid)
 tg=list(C)
 for j in (1,4,7,10): tg[j]+=6.0
 for j in (2,5,8,11): tg[j]+=5.0
 tg[14]+=4.0
 G.ramp(m,d0,ids,tg,0.9)
 for _ in range(900): mujoco.mj_step(m,d0)
 s3=G.stats(m,d0,gid)
 ok=(s3['nest']==0 and s3['hand']>=3 and s3['p'][2]>=56 and s3['tilt']<=20)
 rec=dict(engagement_mm=engage*1000,pin_top_mm=round(top*1000,2),grasp=s1,after_retract=s2,lift=s3,ok=bool(ok)); res.append(rec)
 print('eng',engage*1000,'| g',s1['p'],'t',s1['tilt'],'h',s1['hand'],'up',s1['up'],'| r',s2['p'],'t',s2['tilt'],'h',s2['hand'],'n',s2['nest'],'| l',s3['p'],'t',s3['tilt'],'h',s3['hand'],'n',s3['nest'],'OK' if ok else '')
json.dump(res,open('reports/p3_r4/experiments/pin_engagement_sweep.json','w'),indent=1)
