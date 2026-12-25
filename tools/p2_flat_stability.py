import sys, numpy as np, math, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_flatlift_search as F
from simulation import scene as S
cands={
 'flatA_tilt11.3_F3': [14.7,21.9,55.0,0.0,21.9,55.0,0.0,21.9,55.0,-14.7,21.9,55.0,-102.4,77.3,80.0],
 'flatB_tilt14.4_F7.5': [-5.8,17.3,56.6,0.0,17.3,56.6,0.0,17.3,56.6,5.8,17.3,56.6,-114.7,87.7,80.1],
 'flatC_tilt16.1_F8.3': [9.2,27.5,69.5,0.0,19.4,69.5,0.0,27.7,69.5,-9.2,21.9,69.5,-88.7,82.7,78.7],
 'flatD_tilt20.3_F25.3': [-6.3,22.7,66.1,0.0,22.7,66.1,0.0,22.7,66.1,6.3,22.7,66.1,-112.9,74.6,79.2],
}
m,d,ids,gid,q,v,c,t,z0=F.post_retract_snapshot()
for name,tg in cands.items():
 dd=mujoco.MjData(m); dd.qpos[:]=q; dd.qvel[:]=v; dd.ctrl[:]=c; dd.time=t; mujoco.mj_forward(m,dd)
 F.ramp(m,dd,ids,tg,0.9)
 free=0; tot=0; minhc=99; drop=None; ts=[]
 for k in range(int(3.0/m.opt.timestep)):
  mujoco.mj_step(m,dd)
  if k%20==0:
   tot+=1; f=F.fam(m,dd); p=np.array(dd.xpos[gid]); ts.append(F.tilt(dd,gid))
   if f['hand'] and f['nest']==0 and f['pin']==0 and f['table']==0: free+=1
   minhc=min(minhc,f['hand'])
   if f['hand']==0 and drop is None: drop=round(k*.001,2)
 f=F.fam(m,dd); p=np.array(dd.xpos[gid]); print(name,'free',free,'/',tot,'minhc',minhc,'drop',drop,'end',[round(float(x)*1000,1) for x in p],'lift',round((float(p[2])-z0)*1000,1),'tiltEnd',round(F.tilt(dd,gid),1),'tiltMax',round(max(ts),1),'hand',f['hand'],'F',round(f['handF'],1),'nest',f['nest'])
