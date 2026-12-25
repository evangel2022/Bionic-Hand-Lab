import sys, numpy as np, math, mujoco
sys.path.insert(0,'.')
from simulation import scene as S
TH=(-100.,90.,70.)
def gesture(a,b,spread=0.,thumb=TH): return [spread,a,b,0.,a,b,0.,a,b,-spread,a,b,*thumb]
def ramp(m,d,ids,tgt,secs):
 s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp_pin(m,d,pa,target,secs):
 s0=float(d.ctrl[pa]); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[pa]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def tilt(d,gid):
 q=d.xquat[gid]; return 2*math.degrees(math.acos(min(1,abs(float(q[0])))))
for lt in [(18,70),(20,70),(16,70),(22,70),(20,68),(18,68),(16,72),(18,72),(20,72),(22,72),(24,72),(24,76),(22,74),(20,74),(16,68),(14,70)]:
 m=S.load_model('p15',dt=.001,retractable_pin=True); S.setup_model(m); d=mujoco.MjData(m); ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); gid=m.body('handling').id
 S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
 for _ in range(900): mujoco.mj_step(m,d)
 z0=float(d.xpos[gid][2])
 ramp(m,d,ids,S.HAND_PRE,.9); ramp(m,d,ids,S.HAND_UNDER,.9); ramp(m,d,ids,gesture(22,55),.8)
 for _ in range(350): mujoco.mj_step(m,d)
 ramp_pin(m,d,pa,-S.P15_PIN_TRAVEL,.7)
 for _ in range(260): mujoco.mj_step(m,d)
 ramp(m,d,ids,gesture(*lt),.9)
 zs=[]; ts=[]; hcs=[]; ncs=[]
 for k in range(1000):
  mujoco.mj_step(m,d)
  if k%100==99:
   p=np.array(d.xpos[gid]); zs.append((float(p[2])-z0)*1000); ts.append(tilt(d,gid))
   hc=0; nc=0
   for ci in range(d.ncon):
    c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
    if gid not in (b1,b2): continue
    other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
    if nm.startswith('col_'): hc+=1
    elif nm.startswith(('nest_ring','table','locating_pin')): nc+=1
   hcs.append(hc); ncs.append(nc)
 print(f'lift={lt} tiltEnd={ts[-1]:.1f} tiltMin={min(ts):.1f} liftEnd={zs[-1]:.1f} peak={max(zs):.1f} minhc={min(hcs)} maxnc={max(ncs)}')
