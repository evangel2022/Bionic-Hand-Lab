"""Search custom free-lift targets (ring/thumb, optional other fingers) for low gear tilt."""
import sys, numpy as np, math, mujoco, time
sys.path.insert(0,'.')
from simulation import scene as S
TH=(-100.,90.,70.)
def gesture(a,b,spread=0.,thumb=TH): return [spread,a,b,0.,a,b,0.,a,b,-spread,a,b,*thumb]
def ramp(m,d,ids,tgt,secs):
 s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def rmpin(m,d,pa,target,secs):
 s0=float(d.ctrl[pa]); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[pa]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def fam(m,d):
 gid=m.body('handling').id; o={'hand':0,'pin':0,'nest':0,'p2':0,'table':0,'handF':0.0}
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
  f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); F=float(np.linalg.norm(f[:3]))
  if nm.startswith('col_'): o['hand']+=1; o['handF']+=F
  elif nm.startswith('p2_'): o['p2']+=1
  elif nm.startswith('locating_pin'): o['pin']+=1
  elif nm.startswith(('nest_ring','nest_pedestal','nest_pin')): o['nest']+=1
  elif nm=='table': o['table']+=1
 return o
def tilt(d,gid):
 q=d.xquat[gid]; return 2*math.degrees(math.acos(min(1,abs(float(q[0])))))
def post_retract_snapshot():
 m=S.load_model('p2',dt=.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m); ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); gid=m.body('handling').id
 S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
 for _ in range(900): mujoco.mj_step(m,d)
 z0=float(d.xpos[gid][2])
 ramp(m,d,ids,S.HAND_PRE,.9); ramp(m,d,ids,S.HAND_UNDER,.9); ramp(m,d,ids,gesture(22,55),.8)
 for _ in range(350): mujoco.mj_step(m,d)
 rmpin(m,d,pa,-S.P15_PIN_TRAVEL,.7)
 for _ in range(260): mujoco.mj_step(m,d)
 p=np.array(d.xpos[gid]); print('post-retract',np.round(p*1000,2),'tilt',round(tilt(d,gid),1),'lift',round((p[2]-z0)*1000,2),'fam',fam(m,d))
 return m,d,ids,gid,d.qpos.copy(),d.qvel.copy(),d.ctrl.copy(),float(d.time),z0
def run_c(m,d,ids,gid,q,v,c,t,z0,target,ramp_s=.9,hold_s=.9):
 dd=mujoco.MjData(m); dd.qpos[:]=q; dd.qvel[:]=v; dd.ctrl[:]=c; dd.time=t; mujoco.mj_forward(m,dd)
 ramp(m,dd,ids,target,ramp_s)
 for _ in range(int(hold_s/m.opt.timestep)): mujoco.mj_step(m,dd)
 f=fam(m,dd); p=np.array(dd.xpos[gid]); return dict(end=[round(float(x)*1000,2) for x in p],z=round(float(p[2])*1000,2),tilt=round(tilt(dd,gid),1),lift=round((float(p[2])-z0)*1000,2),hand=f['hand'],F=round(f['handF'],2),p2=f['p2'],nest=f['nest'],pin=f['pin'],table=f['table'],target=[round(float(x),1) for x in target])
if __name__=='__main__':
 t0=time.time(); m,d,ids,gid,q,v,c,t,z0=post_retract_snapshot(); rng=np.random.default_rng(11); res=[]
 for i in range(320):
  spread=float(rng.uniform(-15,15)); ra=float(rng.uniform(8,34)); rb=float(rng.uniform(50,92)); mcp=float(rng.uniform(-115,-85)); t2=float(rng.uniform(74,90)); t3=float(rng.uniform(50,92))
  # optionally vary other fingers modestly
  tg=gesture(ra,rb,spread=spread,thumb=(mcp,t2,t3))
  if rng.random()<0.5:
   for j in (1,4,10):
    tg[j]=float(np.clip(tg[j]+rng.uniform(-10,10),0,110))
  try:
   r=run_c(m,d,ids,gid,q,v,c,t,z0,tg); r['i']=i; res.append(r)
  except Exception as e: pass
 ok=[r for r in res if r['hand']>=8 and r['lift']>=6.5 and r['nest']==0 and r['pin']==0 and r['table']==0 and r['p2']==0]
 ok.sort(key=lambda r:r['tilt'])
 print('free held candidates',len(ok),'of',len(res))
 for r in ok[:20]: print('tilt',r['tilt'],'lift',r['lift'],'hand',r['hand'],'F',r['F'],'end',r['end'],'target',r['target'])
 print('wall',round(time.time()-t0,1))
