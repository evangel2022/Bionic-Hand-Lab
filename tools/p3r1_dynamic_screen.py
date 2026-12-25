"""P3-R1 dynamic screening of all high-coverage 31T rim candidates at the current N2/B layout."""
import sys, json, math, time
from pathlib import Path
import numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
OUT=Path('reports/p3_continuation/experiments'); OUT.mkdir(parents=True,exist_ok=True)
pads=np.load(OUT/'workspace31_pads.npy'); ctrls=np.load(OUT/'workspace31_ctrls.npy')
cx,cy,cz=S.P3_NEST2_XY[0],S.P3_NEST2_XY[1],S.P3_GEAR2_Z
rel=pads-np.array([cx,cy,cz]); dist=np.linalg.norm(rel,axis=2); contact=(dist>=0.036)&(dist<=0.046)&(np.abs(rel[:,:,2])<=0.010); cnt=contact.sum(axis=1)
cand=[]
for i in np.where(cnt>=3)[0]:
 idx=np.where(contact[i])[0]; ang=np.sort(np.arctan2(rel[i,idx,1],rel[i,idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi); nt=len(set(idx.tolist())&{0,1,2,3})
 if cov>=0.42 and nt>=2: cand.append((float(cov),int(cnt[i]),i,idx.tolist()))
cand.sort(reverse=True)
# dedupe by rounded ctrl
seen=set(); sel=[]
for cov,n,i,idx in cand:
 key=tuple(np.round(ctrls[i],0)); 
 if key in seen: continue
 seen.add(key); sel.append((cov,n,ctrls[i].copy(),idx))
 if len(sel)>=24: break
print('N2',S.P3_NEST2_XY,'B',S.P3_SHAFT_B_XY,'pads',len(np.where(cnt>=3)[0]),'candidates',len(cand),'screened',len(sel))
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
for _ in range(900): mujoco.mj_step(m,d0)
G.ramp(m,d0,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d0)
q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
print('home',G.stats(m,d0,gid))
res=[]; tstart=time.time()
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
 ok = s2['hand']>=3 and s2['nest']<=5 and s2['tilt']<=25 and s3['hand']>=3 and s3['nest']==0 and s3['other']==0 and s3['p'][2]>=56 and s3['tilt']<=20
 res.append(dict(i=ci,coverage=round(cov,3),npad=n,candidate_pads=idx,ctrl=[round(float(x),2) for x in cc],grasp=s1,after_retract=s2,lift=s3,ok=bool(ok)))
 print(ci,'cov',round(cov,2),'n',n,'pads',idx,'| grasp',s1['p'][2],'tilt',s1['tilt'],'hand',s1['hand'],'up',s1['up'],'| retr',s2['p'],'tilt',s2['tilt'],'hand',s2['hand'],'nest',s2['nest'],'| lift',s3['p'],'tilt',s3['tilt'],'hand',s3['hand'],'nest',s3['nest'],'OK' if ok else '')
doc={'schema':'bhl.p3r1_dynamic_screen.v1','N2_xy_mm':[round(v*1000,2) for v in S.P3_NEST2_XY],'B_xy_mm':[round(v*1000,2) for v in S.P3_SHAFT_B_XY],'B_angle_deg':round(math.degrees(S.P3_ANGLE),1),'candidate_count':len(cand),'screened':len(sel),'results':res,'ok_count':sum(1 for r in res if r['ok']),'wall_s':round(time.time()-tstart,1)}
tag=f"{int(round(cx*1000))}_{int(round(cy*1000))}"
(OUT/f'dyn_screen_N2_{tag}.json').write_text(json.dumps(doc,indent=1),encoding='utf-8')
print('OK',doc['ok_count'],'wall',doc['wall_s'])
