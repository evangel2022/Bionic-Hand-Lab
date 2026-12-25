"""P3 31T grasp search: kinematic candidates at N2 -> dynamic grasp / pin2 retract / lift screening."""
import sys, math, time, json
import numpy as np, mujoco
sys.path.insert(0,'.')
from simulation import scene as S
HOME=[0,0,10, 0,0,10, 0,0,10, 0,0,10, -100,20,20]
C1=[23.5,9.7,51.0, 0.0,7.5,46.3, 0.0,1.3,58.1, 0.0,5.3,56.9, -122.6,89.8,84.8]
C2=[17.9,15.2,45.8, 0.0,9.9,53.2, 0.0,19.6,43.8, 0.0,6.8,54.5, -137.7,78.8,93.5]
def ctrl_q(c): return np.array([c[0],c[1],c[2],c[2], 0,c[4],c[5],c[5], 0,c[7],c[8],c[8], -c[0],c[10],c[11],c[11], c[12],c[13],c[14],c[14]],float)
def ramp(m,d,ids,tgt,secs):
 s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp1(m,d,a,target,secs):
 s0=float(d.ctrl[a]); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[a]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def stats(m,d,gid):
 p=np.array(d.xpos[gid]); tilt=2*math.degrees(math.acos(min(1,abs(float(d.xquat[gid][0])))))
 hc=0; pc=0; nc=0; tc=0; up=0.0; F=0.0
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
  f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); fw=np.array(c.frame,dtype=float).reshape(3,3).T@f[:3]
  if b1==gid: fw=-fw
  if nm.startswith('col_'): hc+=1; F+=float(np.linalg.norm(fw))
  elif nm.startswith('locating_pin2'): pc+=1; up+=float(fw[2])
  elif nm.startswith('p3_nest2'): nc+=1
  elif nm=='table' or nm.startswith(('p3_seat_b','p3_shaft_b','p3_tip_b_','p3_seat_a','p3_shaft_a','p3_tip_a','p3_tip_c','p3_tip_b_')): tc+=1
 return dict(p=[round(float(v)*1000,2) for v in p],tilt=round(tilt,2),hand=hc,F=round(F,2),pin=pc,up=round(up,3),nest=nc,other=tc)

def skim_candidates():
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); d=mujoco.MjData(m)
 pad_names=['col_index4_pad','col_middle4_pad','col_ring4_pad','col_pinky4_pad','col_thumb4_pad']; pids=[m.geom(n).id for n in pad_names]
 rng=np.random.default_rng(2027); cx,cy,cz=0.036,0.090,0.050; out=[]
 N=12000; t0=time.time()
 for i in range(N):
  c=np.zeros(15); sp=float(rng.uniform(-22,22)); a=float(rng.uniform(0,42)); b=float(rng.uniform(30,96))
  c[0]=sp; c[1]=a; c[2]=b
  c[4]=a+float(rng.uniform(-8,8)); c[5]=b+float(rng.uniform(-8,8))
  c[7]=a+float(rng.uniform(-10,8)); c[8]=b+float(rng.uniform(-10,8))
  c[10]=a+float(rng.uniform(-8,8)); c[11]=b+float(rng.uniform(-8,8))
  c[12]=float(rng.uniform(-145,-70)); c[13]=float(rng.uniform(40,92)); c[14]=float(rng.uniform(30,100))
  d.qpos[:20]=np.deg2rad(ctrl_q(c)); mujoco.mj_forward(m,d); pads=np.array([d.geom_xpos[g] for g in pids]); rel=pads-np.array([cx,cy,cz]); dist=np.linalg.norm(rel,axis=1); contact=(dist>=0.036)&(dist<=0.046)&(np.abs(rel[:,2])<=0.010); cnt=int(contact.sum())
  if cnt<3: continue
  idx=np.where(contact)[0]; ang=np.sort(np.arctan2(rel[idx,1],rel[idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi)
  if cov<0.40: continue
  # require pads on both left/right sides (angular span) and at least 2 non-thumb pads
  if len(set(idx)&{0,1,2,3})<2: continue
  out.append((float(cov),cnt,c.copy()))
 out.sort(key=lambda t:-t[0]); print('ik candidates',len(out),'wall',round(time.time()-t0,1))
 res=[(1.0,3,np.array(C1)),(0.99,3,np.array(C2))]+[(c,np.array(c),) for c,_,cc in []]
 cands=[(1.0,np.array(C1)),(0.99,np.array(C2))]+[(c,np.array(cc)) for c,_,cc in out[:30]]
 return cands

def main():
 cands=skim_candidates()
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m)
 S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
 for _ in range(900): mujoco.mj_step(m,d0)
 ramp(m,d0,ids,HOME,1.0)
 for _ in range(600): mujoco.mj_step(m,d0)
 gid=m.body('handling2').id; print('home',stats(m,d0,gid))
 q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
 print('base time',t0)
 results=[]
 for ci,(cov,cc) in enumerate(cands):
  d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
  ramp(m,d,ids,cc,1.0)
  for _ in range(500): mujoco.mj_step(m,d)
  s1=stats(m,d,gid)
  # pin2 retract
  ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
  for _ in range(500): mujoco.mj_step(m,d)
  s2=stats(m,d,gid)
  # lift: curl fingers +6/+5 and thumb t3+4
  tg=list(cc)
  for j in (1,4,7,10): tg[j]+=6.0
  for j in (2,5,8,11): tg[j]+=5.0
  tg[14]+=4.0
  ramp(m,d,ids,tg,0.8)
  for _ in range(800): mujoco.mj_step(m,d)
  s3=stats(m,d,gid)
  ok = s2['hand']>=3 and s2['nest']<=3 and s2['tilt']<=12 and s3['hand']>=3 and s3['nest']==0 and s3['other']==0 and s3['p'][2]>=56 and s3['tilt']<=16
  results.append(dict(i=ci,cov=round(float(cov),2),ctrl=[round(float(x),1) for x in cc],grasp=s1,after_retract=s2,lift=s3,ok=bool(ok)))
  print(ci,'cov',round(float(cov),2),'grasp tilt',s1['tilt'],'hand',s1['hand'],'| retr',s2['p'][2],'tilt',s2['tilt'],'hand',s2['hand'],'nest',s2['nest'],'pin',s2['pin'],'| lift z',s3['p'][2],'tilt',s3['tilt'],'hand',s3['hand'],'nest',s3['nest'],'OK' if ok else '')
 json.dump(results,open('experiments/p3_grasp_search.json','w'),indent=1)
 print('OK count',sum(1 for r in results if r['ok']))
if __name__=='__main__': main()
