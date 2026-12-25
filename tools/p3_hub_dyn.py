import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
cands=json.load(open('experiments/p3_hub_ik.json',encoding='utf-8'))
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
for _ in range(900): mujoco.mj_step(m,d0)
G.ramp(m,d0,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d0)
q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
print('home',G.stats(m,d0,gid))
res=[]
for i,cd in enumerate(cands):
 cc=np.array(cd['ctrl']); 
 d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
 G.ramp(m,d,ids,cc,1.0)
 for _ in range(500): mujoco.mj_step(m,d)
 s1=G.stats(m,d,gid)
 G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
 for _ in range(500): mujoco.mj_step(m,d)
 s2=G.stats(m,d,gid)
 tg=list(cc)
 for j in (1,4,7,10): tg[j]+=5.0
 for j in (2,5,8,11): tg[j]+=5.0
 tg[14]+=4.0
 G.ramp(m,d,ids,tg,0.8)
 for _ in range(800): mujoco.mj_step(m,d)
 s3=G.stats(m,d,gid)
 ok = s2['hand']>=2 and s2['nest']<=3 and s2['tilt']<=18 and s3['hand']>=2 and s3['nest']==0 and s3['other']==0 and s3['p'][2]>=56 and s3['tilt']<=16
 res.append(dict(i=i,cov=cd['coverage'],ctrl=cd['ctrl'],grasp=s1,after_retract=s2,lift=s3,ok=bool(ok)))
 print(i,'cov',cd['coverage'],'grasp z',s1['p'][2],'tilt',s1['tilt'],'hand',s1['hand'],'| retr z',s2['p'][2],'tilt',s2['tilt'],'hand',s2['hand'],'nest',s2['nest'],'| lift z',s3['p'][2],'tilt',s3['tilt'],'hand',s3['hand'],'nest',s3['nest'],'OK' if ok else '')
json.dump(res,open('experiments/p3_hub_dyn.json','w'),indent=1)
print('OK',sum(1 for r in res if r['ok']))
