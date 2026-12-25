import sys, numpy as np, math, mujoco, time
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_insert_proto as P
from simulation import scene as S
m15,d15,ids,pa,gid,z0,p0,tv=P.run_to_target()
# load fixture model and copy state
m=S.load_model('p2',dt=.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m)
d.qpos[:]=d15.qpos; d.qvel[:]=d15.qvel; d.ctrl[:]=d15.ctrl; d.time=float(d15.time); mujoco.mj_forward(m,d)
ids=S.hand_actuator_ids(m); gid=m.body('handling').id
P.ramp(m,d,ids,S.HAND_UNDER,1.2); 
for _ in range(500): mujoco.mj_step(m,d)
qU=d.qpos.copy(); vU=d.qvel.copy(); cU=d.ctrl.copy(); tU=float(d.time); p=np.array(d.xpos[gid]); print('after UNDER',np.round(p*1000,2),'tilt',round(P.tilt(d,gid),1),P.classify(m,d))
under=np.deg2rad(np.asarray(S.HAND_UNDER)); pre=np.deg2rad(np.asarray(S.HAND_PRE));
def rel(frac=0.0,label=''):
 # blend UNDER -> PRE by frac, then hold 2.0s
 dd=mujoco.MjData(m); dd.qpos[:]=qU; dd.qvel[:]=vU; dd.ctrl[:]=cU; dd.time=tU; mujoco.mj_forward(m,dd)
 tgt=np.rad2deg(under+(pre-under)*frac)
 P.ramp(m,dd,ids,tgt,0.9)
 free=0; tot=0; minhc=99; rows=[]
 for k in range(2000):
  mujoco.mj_step(m,dd)
  if k%20==0:
   c=P.classify(m,dd); p=np.array(dd.xpos[gid]); tot+=1; minhc=min(minhc,c['hand'])
   if c['hand']==0 and c['p2']>0 and c['nest']==0 and c['table']==0: free+=1
   if k%400==399: rows.append((round(float(dd.time),2),[round(float(x)*1000,2) for x in p],round(P.tilt(dd,gid),1),c['hand'],c['p2'],sorted(c['p2names']),c['nest'],c['table']))
 c=P.classify(m,dd); p=np.array(dd.xpos[gid]); ax,ay=S.P2_SHAFT_XY; off=math.hypot(p[0]-ax,p[1]-ay)*1000
 print(f'rel frac={frac} {label}: final',np.round(p*1000,2),'offA',round(off,2),'tilt',round(P.tilt(dd,gid),2),'p2',c['p2'],sorted(c['p2names']),'hand',c['hand'],'nest',c['nest'],'table',c['table'],'freeHold',free,'/',tot,'minhc',minhc)
 for r in rows: print('   ',r)
for frac in (0.15,0.3,0.5,0.7,1.0):
 try: rel(frac)
 except Exception as e: print('ERR',frac,repr(e))
