"""P3.2: close 31T grip only partially, retract pin2 while gear is still flat, then close fully and lift."""
import sys, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
base=[17.9,15.2,45.8,0.0,9.9,53.2,0.0,19.6,43.8,0.0,6.8,54.5,-137.7,78.8,93.5]
lift=list(base)
for j in (1,4,7,10): lift[j]+=6.0
for j in (2,5,8,11): lift[j]+=5.0
lift[14]+=4.0
def ramp_from(m,d,ids,tgt0,frac,secs):
 tgt=np.deg2rad(np.asarray(tgt0,float)); s0=d.ctrl[ids].copy()
 # start current ctrl (should be HOME); target = HOME + (C2-HOME)*frac
 tgt=np.deg2rad(np.asarray(G.HOME,float)+(np.asarray(tgt0,float)-np.asarray(G.HOME,float))*frac)
 n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(tgt-s0)*e; mujoco.mj_step(m,d)
import math
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
for _ in range(900): mujoco.mj_step(m,d0)
G.ramp(m,d0,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d0)
q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
print('home',G.stats(m,d0,gid))
out=[]
for frac in (0.45,0.6,0.7,0.8,0.9,1.0):
 d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
 ramp_from(m,d,ids,base,frac,0.9)
 for _ in range(250): mujoco.mj_step(m,d)
 sp=G.stats(m,d,gid)
 G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
 for _ in range(500): mujoco.mj_step(m,d)
 sr=G.stats(m,d,gid)
 G.ramp(m,d,ids,base,0.5)
 for _ in range(350): mujoco.mj_step(m,d)
 sf=G.stats(m,d,gid)
 G.ramp(m,d,ids,lift,0.8)
 for _ in range(800): mujoco.mj_step(m,d)
 sl=G.stats(m,d,gid)
 out.append(dict(frac=frac,partial=sp,after_retract=sr,full=sf,lift=sl))
 print('frac',frac,'| partial',sp['p'],'tilt',sp['tilt'],'hand',sp['hand'],'pin',sp['pin'],'up',sp['up'],'| retr',sr['p'],'tilt',sr['tilt'],'hand',sr['hand'],'nest',sr['nest'],'| full',sf['p'],'tilt',sf['tilt'],'| lift',sl['p'],'tilt',sl['tilt'],'hand',sl['hand'],'nest',sl['nest'])
json.dump(out,open('experiments/p3_partial_close.json','w'),indent=1)
