"""P3-R1.3 multi-layout dynamic screen: candidate N2 centers x B angles, top IK configs -> MuJoCo dynamics."""
import sys, json, math, time
from pathlib import Path
import numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
OUT=Path('reports/p3_continuation/experiments'); OUT.mkdir(parents=True,exist_ok=True)
pads=np.load(OUT/'workspace31_pads.npy'); ctrls=np.load(OUT/'workspace31_ctrls.npy')
# layouts: (N2x,N2y,Bangle_deg)
layouts=[(36,90,20),(44,88,5),(48,88,0),(40,86,0),(34,96,28),(30,98,35),(34,98,30),(28,96,38),(28,100,32),(36,84,8),(40,80,0),(32,84,12),(26,92,35)]
A=S.P2_SHAFT_XY
def set_layout(nx,ny,angdeg):
 S.P3_NEST2_XY=(nx/1000,ny/1000); S.P3_ANGLE=math.radians(angdeg)
 S.P3_SHAFT_B_XY=(A[0]+0.048*math.cos(S.P3_ANGLE),A[1]+0.048*math.sin(S.P3_ANGLE))
 S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL
 S.P3_GEAR_A_YAW=S.P3_ANGLE
def candidates(nx,ny,cz=0.050,maxn=12):
 rel=pads-np.array([nx/1000,ny/1000,cz]); dist=np.linalg.norm(rel,axis=2); contact=(dist>=0.036)&(dist<=0.046)&(np.abs(rel[:,:,2])<=0.010); cnt=contact.sum(axis=1)
 raw=[]
 for i in np.where(cnt>=3)[0]:
  idx=np.where(contact[i])[0]; ang=np.sort(np.arctan2(rel[i,idx,1],rel[i,idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi); nt=len(set(idx.tolist())&{0,1,2,3})
  if cov>=0.35 and nt>=2: raw.append((float(cov),int(cnt[i]),i,idx.tolist()))
 raw.sort(reverse=True); seen=set(); sel=[]
 for cov,n,i,idx in raw:
  key=tuple(np.round(ctrls[i],0)); 
  if key in seen: continue
  seen.add(key); sel.append((cov,n,ctrls[i].copy(),idx))
  if len(sel)>=maxn: break
 return sel,len(raw)
allres=[]
for li,(nx,ny,ang) in enumerate(layouts):
 set_layout(nx,ny,ang)
 sel,nraw=candidates(nx,ny)
 try:
  m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
 except Exception as e:
  print('layout',nx,ny,ang,'LOAD ERR',e); continue
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
 S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
 for _ in range(900): mujoco.mj_step(m,d0)
 G.ramp(m,d0,ids,G.HOME,1.0)
 for _ in range(600): mujoco.mj_step(m,d0)
 home=G.stats(m,d0,gid); q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
 Bx,By=S.P3_SHAFT_B_XY
 print(f'LAYOUT {li} N2=({nx},{ny}) B=({Bx*1000:.1f},{By*1000:.1f}) ang={ang} dB={math.hypot(nx-Bx*1000,ny-By*1000):.1f} raw={nraw} cand={len(sel)} homeHand={home["hand"]} homeTilt={home["tilt"]}')
 for ci,(cov,n,cc,idx) in enumerate(sel):
  d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
  G.ramp(m,d,ids,cc,1.0)
  for _ in range(500): mujoco.mj_step(m,d)
  s1=G.stats(m,d,gid)
  G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
  for _ in range(500): mujoco.mj_step(m,d)
  s2=G.stats(m,d,gid)
  tg=list(cc)
  for j in (1,4,7,10): tg[j]+=6.0
  for j in (2,5,8,11): tg[j]+=5.0
  tg[14]+=4.0
  G.ramp(m,d,ids,tg,0.8)
  for _ in range(800): mujoco.mj_step(m,d)
  s3=G.stats(m,d,gid)
  ok = (s2['hand']>=3 and s2['nest']<=5 and s2['tilt']<=25 and s3['hand']>=3 and s3['nest']==0 and s3['other']==0 and s3['p'][2]>=56 and s3['tilt']<=20)
  rec=dict(layout=li,N2=[nx,ny],B_ang=ang,B=[round(Bx*1000,2),round(By*1000,2)],dB_mm=round(math.hypot(nx-Bx*1000,ny-By*1000),2),i=ci,coverage=round(float(cov),2),npad=n,pads=idx,ctrl=[round(float(x),2) for x in cc],grasp=s1,after_retract=s2,lift=s3,ok=bool(ok))
  allres.append(rec)
  print(f'  c{ci} cov={cov:.2f} n={n} pads={idx} | g z{s1["p"][2]:.1f} t{s1["tilt"]:.1f} h{s1["hand"]} up{s1["up"]:.1f} | r {s2["p"][0]:.1f},{s2["p"][1]:.1f},{s2["p"][2]:.1f} t{s2["tilt"]:.1f} h{s2["hand"]} n{s2["nest"]} | l {s3["p"][0]:.1f},{s3["p"][1]:.1f},{s3["p"][2]:.1f} t{s3["tilt"]:.1f} h{s3["hand"]} n{s3["nest"]} {"OK" if ok else ""}')
 json.dump(allres,open(OUT/'multi_layout_screen.json','w'),indent=1)
print('DONE total',len(allres),'OK',sum(1 for r in allres if r['ok']))
