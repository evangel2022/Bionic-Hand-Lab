"""R4-A: diametric thumb-opposed rim pinch search + dynamic screen."""
import sys, math, json, time
from pathlib import Path
import numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
E=Path('reports/p3_continuation/experiments'); O=Path('reports/p3_r4/experiments'); O.mkdir(parents=True,exist_ok=True)
pads=np.load(E/'workspace31_pads.npy'); ctrls=np.load(E/'workspace31_ctrls.npy')
A=S.P2_SHAFT_XY
layouts=[(36,90,20),(44,88,5),(48,88,0),(40,86,0),(34,96,28),(30,98,35),(34,98,30),(28,96,38),(28,100,32),(36,84,8),(40,80,0),(32,84,12),(26,92,35)]
def set_layout(nx,ny,angdeg):
 S.P3_NEST2_XY=(nx/1000,ny/1000); S.P3_ANGLE=math.radians(angdeg); S.P3_SHAFT_B_XY=(A[0]+.048*math.cos(S.P3_ANGLE),A[1]+.048*math.sin(S.P3_ANGLE)); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=S.P3_ANGLE
 S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
cands=[]
for li,(nx,ny,ang) in enumerate(layouts):
 for zc in (0.045,0.050):
  rel=pads-np.array([nx/1000,ny/1000,zc]); dist=np.linalg.norm(rel,axis=1) if False else np.linalg.norm(rel,axis=2)
  contact=(dist>=0.036)&(dist<=0.046)&(np.abs(rel[:,:,2])<=0.006); th=contact[:,4]; others=contact[:,:4].sum(axis=1); good=np.where(th&(others>=1))[0]
  best=[]
  for i in good:
   idx=np.where(contact[i])[0]; angs=np.arctan2(rel[i,idx,1],rel[i,idx,0]); ta=math.atan2(rel[i,4,1],rel[i,4,0]); sep=max(abs((a-ta+math.pi)%(2*math.pi)-math.pi) for a in angs if a!=ta) if len(idx)>1 else 0
   td=[abs(rel[i,j,2]) for j in idx if j!=4]; zd=max(0,min(td)) if td else 1
   if sep < math.radians(135) or zd>0.006: continue
   # two-pad or three-pad score: separation high, z mismatch low, radial near 41mm
   score=sep-8*zd-0.05*abs(np.mean(dist[i,idx])-0.041)
   best.append((score,float(sep),int(len(idx)),i,zc,zd))
  best.sort(reverse=True); seen=set(); n=0
  for sc,sep,ni,i,zc,zd in best[:20]:
   key=tuple(np.round(ctrls[i],0))
   if key in seen: continue
   seen.add(key); cands.append(dict(layout=li,N2=[nx,ny],B_ang=ang,z_mm=zc*1000,i=int(i),ctrl=[round(float(x),2) for x in ctrls[i]],pads=[int(j) for j in np.where(contact[i])[0]],sep_deg=round(math.degrees(sep),1),z_mismatch_mm=round(zd*1000,2),coverage=round((lambda ang: 1-np.diff(np.r_[ang,ang[0]+2*np.pi]).max()/(2*np.pi))(np.sort(np.arctan2(rel[i,np.where(contact[i])[0],1],rel[i,np.where(contact[i])[0],0]))),2)))
   n+=1
   if n>=3: break
print('diametric candidates',len(cands))
# dynamic screen all
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3') if False else None
res=[]; t0=time.time()
for ci,cd in enumerate(cands):
 set_layout(*cd['N2'],cd['B_ang'])
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
 S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
 for _ in range(900): mujoco.mj_step(m,d0)
 G.ramp(m,d0,ids,G.HOME,1.0)
 for _ in range(600): mujoco.mj_step(m,d0)
 q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); tt=float(d0.time)
 d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=tt; mujoco.mj_forward(m,d)
 G.ramp(m,d,ids,cd['ctrl'],1.0)
 for _ in range(500): mujoco.mj_step(m,d)
 s1=G.stats(m,d,gid)
 G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
 for _ in range(500): mujoco.mj_step(m,d)
 s2=G.stats(m,d,gid)
 tg=list(cd['ctrl'])
 for j in (1,4,7,10): tg[j]+=6.0
 for j in (2,5,8,11): tg[j]+=5.0
 tg[14]+=4.0
 G.ramp(m,d,ids,tg,0.8)
 for _ in range(800): mujoco.mj_step(m,d)
 s3=G.stats(m,d,gid)
 loose=(s3['nest']==0 and s3['hand']>=3 and s3['p'][2]>=56 and s3['tilt']<=20)
 rec=dict(ci=ci,**cd,grasp=s1,after_retract=s2,lift=s3,ok=bool(loose)); res.append(rec)
 print(ci,'L',cd['layout'],'z',cd['z_mm'],'pads',cd['pads'],'sep',cd['sep_deg'],'cov',cd['coverage'],'| g',s1['p'][2],'t',s1['tilt'],'h',s1['hand'],'up',s1['up'],'| r',s2['p'],'t',s2['tilt'],'h',s2['hand'],'n',s2['nest'],'| l',s3['p'],'t',s3['tilt'],'h',s3['hand'],'n',s3['nest'],'OK' if loose else '')
json.dump({'n_candidates':len(cands),'ok_count':sum(1 for r in res if r['ok']),'results':res},open(O/'diametric_screen.json','w'),indent=1)
print('OK',sum(1 for r in res if r['ok']),'wall',round(time.time()-t0,1))
