"""P2 insertion prototype: flat lift (FLATC) + index transport to A, transfer to fixture model, release/lower."""
import sys, math, numpy as np, mujoco, time
sys.path.insert(0,'.')
from simulation import scene as S
TH=(-100.,90.,70.)
FLATC=[9.2,27.5,69.5, 0.0,19.4,69.5, 0.0,27.7,69.5, -9.2,21.9,69.5, -88.7,82.7,78.7]
def gesture(a,b,spread=0.,thumb=TH): return [spread,a,b,0.,a,b,0.,a,b,-spread,a,b,*thumb]
def ramp(m,d,ids,tgt,secs):
 s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def rmpin(m,d,pa,target,secs):
 s0=float(d.ctrl[pa]); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[pa]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def classify(m,d):
 gid=m.body('handling').id; o={'hand':0,'pin':0,'nest':0,'p2':0,'table':0,'handF':0.0,'p2F':0.0,'p2names':set(),'hand_p2':0,'hand_p2names':set()}
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  n1=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''; n2=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
  f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); F=float(np.linalg.norm(f[:3]))
  if (n1.startswith('col_') and n2.startswith('p2_')) or (n2.startswith('col_') and n1.startswith('p2_')):
   o['hand_p2']+=1; o['hand_p2names'].add(n1+'/'+n2)
  if gid not in (b1,b2): continue
  other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
  if nm.startswith('col_'): o['hand']+=1; o['handF']+=F
  elif nm.startswith('p2_'): o['p2']+=1; o['p2F']+=F; o['p2names'].add(nm)
  elif nm.startswith('locating_pin'): o['pin']+=1
  elif nm.startswith(('nest_ring','nest_pedestal','nest_pin')): o['nest']+=1
  elif nm=='table': o['table']+=1
 return o
def tilt(d,gid):
 w,x,y,z=[float(v) for v in d.xquat[gid]]
 Rzz=1-2*(x*x+y*y)
 return math.degrees(math.acos(max(-1.0,min(1.0,Rzz))))

def run_to_target():
 m=S.load_model('p15',dt=.001,retractable_pin=True); S.setup_model(m); d=mujoco.MjData(m); ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); gid=m.body('handling').id
 S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
 for _ in range(900): mujoco.mj_step(m,d)
 z0=float(d.xpos[gid][2]); p0=np.array(d.xpos[gid][:2])
 ramp(m,d,ids,S.HAND_PRE,.9); ramp(m,d,ids,S.HAND_UNDER,.9); ramp(m,d,ids,gesture(22,55),.8)
 for _ in range(350): mujoco.mj_step(m,d)
 rmpin(m,d,pa,-S.P15_PIN_TRAVEL,.7)
 for _ in range(260): mujoco.mj_step(m,d)
 ramp(m,d,ids,FLATC,.9)
 for _ in range(700): mujoco.mj_step(m,d)
 tv=list(FLATC); tv[1]=42.0
 ramp(m,d,ids,tv,.6)
 free=0; tot=0; minhc=99
 for k in range(900):
  mujoco.mj_step(m,d)
  if k%20==0:
   c=classify(m,d) if False else None
   f=classify(m,d); p=np.array(d.xpos[gid]);
   if f['hand'] and f['nest']==0 and f['pin']==0: free+=1
   tot+=1; minhc=min(minhc,f['hand'])
 c=classify(m,d); p=np.array(d.xpos[gid]); print('P15 TARGET pos',np.round(p*1000,2),'tilt',round(tilt(d,gid),1),'lift',round((float(p[2])-z0)*1000,1),'free',free,'/',tot,'minhc',minhc,'c',c)
 return m,d,ids,pa,gid,z0,p0,tv

def lower_after_transfer(m15,d15,ids15,pa15,gid15,tgt,ramp_s=1.2,hold_s=1.5,label=''):
 # load p2 model with static raised stage; copy full state
 m=S.load_model('p2',dt=.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m)
 # same actuator ordering? hand ids should match; copy qpos/qvel/ctrl/time
 d.qpos[:]=d15.qpos; d.qvel[:]=d15.qvel; d.ctrl[:]=d15.ctrl; d.time=float(d15.time); mujoco.mj_forward(m,d)
 ids=S.hand_actuator_ids(m); gid=m.body('handling').id; z0=float(d.xpos[gid][2])-0.0
 c0=classify(m,d); p0=np.array(d.xpos[gid]); print(f'[{label}] transferred: pos',np.round(p0*1000,2),'tilt',round(tilt(d,gid),1),'c',c0)
 # ramp hand to target tgt
 ramp(m,d,ids,tgt,ramp_s)
 rows=[]; first_p2=None
 for k in range(int(hold_s/m.opt.timestep)):
  mujoco.mj_step(m,d)
  c=classify(m,d)
  if first_p2 is None and c['p2']>0: first_p2=round(float(d.time),2)
  if k%100==99 or k==int(hold_s/m.opt.timestep)-1:
   p=np.array(d.xpos[gid]); rows.append((round(float(d.time),2),[round(float(v)*1000,2) for v in p],round(tilt(d,gid),1),c['hand'],c['p2'],sorted(c['p2names']),c['nest'],c['table']))
 c=classify(m,d); p=np.array(d.xpos[gid]); ax,ay=S.P2_SHAFT_XY; off=math.hypot(p[0]-ax,p[1]-ay)*1000
 print(f'[{label}] final',np.round(p*1000,2),'offA',round(off,2),'tilt',round(tilt(d,gid),1),'p2',c['p2'],sorted(c['p2names']),'hand',c['hand'],'nest',c['nest'],'table',c['table'],'firstP2',first_p2)
 for r in rows[-4:]: print('   ',r)

if __name__=='__main__':
 t0=time.time(); m15,d15,ids,pa,gid,z0,p0,tv=run_to_target()
 for label,tgt in [('INIT',S.HAND_INIT),('PRE',S.HAND_PRE),('UNDER',S.HAND_UNDER)]:
  try: lower_after_transfer(m15,d15,ids,pa,gid,tgt,ramp_s=1.2,hold_s=1.8,label=label)
  except Exception as e: print('ERR',label,repr(e))
 print('wall',round(time.time()-t0,1))
