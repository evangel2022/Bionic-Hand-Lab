"""R2: lift-target search from caged flat grasp (layout2 c0, N2=(48,88))."""
import sys, math, time, json
import numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
def guide_names(m,d,gid):
 out=set()
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2 if b1==gid else c.geom1) or ''
  if nm.startswith('p3_guide'): out.add(nm)
 return out
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
for _ in range(900): mujoco.mj_step(m,d0)
G.ramp(m,d0,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d0)
print('home',G.stats(m,d0,gid),'guide',guide_names(m,d0,gid))
G.ramp(m,d0,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d0)
print('grasp',G.stats(m,d0,gid),'guide',guide_names(m,d0,gid))
G.ramp1(m,d0,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d0)
print('retr',G.stats(m,d0,gid),'guide',guide_names(m,d0,gid))
q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
rng=np.random.default_rng(777); trials=[]
# structured variations: uniform a/b/thumb increments and individual finger changes
for da in (-10,-5,0,5,10):
 for db in (4,8,12,16,20):
  tg=list(C)
  for j in (1,4,7,10): tg[j]+=da
  for j in (2,5,8,11): tg[j]+=db
  tg[14]+=4.0
  trials.append((f'a{da:+d} b{db:+d}',tg))
for idx,name in [(1,'idx_a'),(2,'idx_b'),(4,'mid_a'),(5,'mid_b'),(7,'ring_a'),(8,'ring_b'),(10,'pinky_a'),(11,'pinky_b'),(12,'mcp'),(13,'t2'),(14,'t3')]:
 for d in (-12,-6,6,12):
  tg=list(C); tg[idx]+=d; trials.append((f'{name}{d:+d}',tg))
res=[]
for ni,(name,tg) in enumerate(trials):
 d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
 G.ramp(m,d,ids,tg,0.8)
 for _ in range(800): mujoco.mj_step(m,d)
 s=G.stats(m,d,gid); gs=guide_names(m,d,gid)
 res.append(dict(name=name,ctrl=[round(float(x),2) for x in tg],lift=s,guide=sorted(gs)))
 if s['p'][2]>=54 or (len(gs)==0 and s['hand']>=3): print(name,'pos',s['p'],'tilt',s['tilt'],'hand',s['hand'],'nest',s['nest'],'guide',len(gs))
res.sort(key=lambda r:(-r['lift']['p'][2],len(r['guide'])))
print('TOP by z:')
for r in res[:10]: print(r['name'],r['lift']['p'],'tilt',r['lift']['tilt'],'hand',r['lift']['hand'],'nest',r['lift']['nest'],'guide',len(r['guide']))
json.dump({'C':C,'results':res},open('reports/p3_continuation/experiments/cage_lift_search.json','w'),indent=1)
