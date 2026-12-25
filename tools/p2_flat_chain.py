import sys, numpy as np, math, mujoco, time
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_flatlift_search as F
from simulation import scene as S
FLATC=[9.2,27.5,69.5,0.0,19.4,69.5,0.0,27.7,69.5,-9.2,21.9,69.5,-88.7,82.7,78.7]
m,d,ids,gid,q,v,c,t,z0=F.post_retract_snapshot(); F.ramp(m,d,ids,FLATC,.9)
for _ in range(700): mujoco.mj_step(m,d)
# step 1: ring_sp=-12
base=list(FLATC); base[6]=-12.0; F.ramp(m,d,ids,base,.6)
for _ in range(300): mujoco.mj_step(m,d)
q1=d.qpos.copy(); v1=d.qvel.copy(); c1=d.ctrl.copy(); t1=float(d.time); p=np.array(d.xpos[gid]); print('after ring_sp=-12',np.round(p*1000,2),'tilt',round(F.tilt(d,gid),1),'lift',round((float(p[2])-z0)*1000,1),'fam',F.fam(m,d))
def ev(tg,ramp_s=.55,hold_s=1.0):
 dd=mujoco.MjData(m); dd.qpos[:]=q1; dd.qvel[:]=v1; dd.ctrl[:]=c1; dd.time=t1; mujoco.mj_forward(m,dd)
 F.ramp(m,dd,ids,tg,ramp_s)
 for _ in range(int(hold_s/m.opt.timestep)): mujoco.mj_step(m,dd)
 f=F.fam(m,dd); p=np.array(dd.xpos[gid]); ax,ay=S.P2_SHAFT_XY
 return dict(end=[round(float(x)*1000,2) for x in p],z=round(float(p[2])*1000,2),offA=round(float(np.hypot(p[0]-ax,p[1]-ay)*1000),2),tilt=round(F.tilt(dd,gid),1),lift=round((float(p[2])-z0)*1000,2),hand=f['hand'],F=round(f['handF'],2),p2=f['p2'],nest=f['nest'],table=f['table'])
res=[]
for idx,vals,lab in [(0,(-24,-16,-8,0,8),'idx_sp'),(1,(16,22,28,34,40),'idx_a'),(2,(56,62,68,74,80),'idx_b'),(3,(-18,-10,0,10),'mid_sp'),(4,(14,20,26,32),'mid_a'),(5,(56,62,68,74,80),'mid_b'),(6,(-20,-16,-8,0,8),'ring_sp'),(7,(18,22,26,30,34),'ring_a'),(8,(58,64,70,76,82,88),'ring_b'),(9,(-18,-10,0,10),'pinky_sp'),(10,(16,22,28,34),'pinky_a'),(11,(56,62,68,74,80),'pinky_b'),(12,(-100,-96,-92,-88,-84),'mcp'),(13,(76,80,84,88),'t2'),(14,(66,72,78,84,90),'t3')]:
 for val in vals:
  if abs(val-base[idx])<1e-9: continue
  tg=base.copy(); tg[idx]=val
  r=ev(tg); r['name']=f'{lab}={val}'; 
  if r['hand']>=3 and r['p2']==0 and r['nest']==0 and r['table']==0: res.append(r)
res.sort(key=lambda r:r['offA']+r['tilt']*.08)
print('=== chains toward A ===')
for r in res[:22]: print(r['name'],'offA',r['offA'],'tilt',r['tilt'],'z',r['z'],'lift',r['lift'],'hand',r['hand'],'F',r['F'],'end',r['end'])
print('count',len(res))
