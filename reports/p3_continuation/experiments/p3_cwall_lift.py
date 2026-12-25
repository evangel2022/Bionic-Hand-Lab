import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
def guide(m,d,gid):
 out=set()
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2 if b1==gid else c.geom1) or ''
  if nm.startswith('p3_guide'): out.add(nm)
 return sorted(out)
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
for _ in range(900): mujoco.mj_step(m,d0)
G.ramp(m,d0,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d0)
G.ramp(m,d0,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d0)
G.ramp1(m,d0,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d0)
print('retr',G.stats(m,d0,gid),'guide',len(guide(m,d0,gid)))
q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
res=[]
tgts=[]
for label,da,db,t3,spr in [('a+10 b+20',10,20,4,0),('a+5 b+15',5,15,4,0),('a+15 b+25',15,25,4,0),('a+20 b+20',20,20,4,0),('a+0 b+25',0,25,4,0),('a+10 b+10',10,10,4,0),('a+10 b+20 t3+12',10,20,12,0),('a+10 b+20 spr+15',10,20,4,15),('a+10 b+20 spr-15',10,20,4,-15),('t3+12',0,0,12,0),('a+20 b+30',20,30,4,0)]:
 tg=list(C)
 for j in (1,4,7,10): tg[j]+=da
 for j in (2,5,8,11): tg[j]+=db
 tg[14]+=t3
 if spr: tg[0]+=spr; tg[9]-=spr
 tgts.append((label,tg))
for label,tg in tgts:
 d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
 G.ramp(m,d,ids,tg,0.9)
 for _ in range(900): mujoco.mj_step(m,d)
 s=G.stats(m,d,gid); gs=guide(m,d,gid)
 print(label,'->',s['p'],'tilt',s['tilt'],'hand',s['hand'],'nest',s['nest'],'guide',len(gs),gs[:4])
 res.append(dict(label=label,ctrl=tg,lift=s,guide=gs))
json.dump({'C':C,'results':res,'layout':'N2=(48,88), B=0deg, C-wall arcs -80..50'},open('reports/p3_continuation/experiments/cwall_lift_search.json','w'),indent=1)
