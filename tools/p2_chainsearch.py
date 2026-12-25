import sys, numpy as np, math, time, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_transport_p2 as P
from simulation import scene as S
m,d,ids,gid,base,q,v,c,t,z0=P.lift_snapshot()
def chain_eval(first_idx, first_val, second_idx=None, second_val=None, hold1=.35, hold2=1.0, ramp1=.55, ramp2=.55):
 dd=mujoco.MjData(m); dd.qpos[:]=q; dd.qvel[:]=v; dd.ctrl[:]=c; dd.time=t; mujoco.mj_forward(m,dd)
 tg=list(base); tg[first_idx]=first_val
 P.ramp(m,dd,ids,tg,ramp1)
 for _ in range(int(hold1/m.opt.timestep)): mujoco.mj_step(m,dd)
 if second_idx is not None:
  tg2=list(tg); tg2[second_idx]=second_val; P.ramp(m,dd,ids,tg2,ramp2)
  for _ in range(int(hold2/m.opt.timestep)): mujoco.mj_step(m,dd)
 f=P.fam(m,dd); p=np.array(dd.xpos[gid]); ax,ay=S.P2_SHAFT_XY
 return dict(end=[round(float(x)*1000,2) for x in p],z=round(float(p[2])*1000,2),offA=round(float(np.hypot(p[0]-ax,p[1]-ay)*1000),2),tilt=round(P.tilt(dd,gid),1),hand=f['hand'],F=round(f['handF'],2),p2=f['p2'],nest=f['nest'],table=f['table'])
res=[]
for first in [(6,10),(6,8),(7,20),(7,22),(6,10)]:
 for idx,vals,lab in [(7,(14,16,18,20,22,24,26,28),'ra'),(8,(60,64,68,72,76,80,84),'rb'),(12,(-106,-104,-102,-98,-96),'mcp'),(13,(84,86,88,90),'t2'),(14,(64,68,72,76,80),'t3'),(6,(0,4,6,8,10,12),'rs')]:
  for val in vals:
   if (idx,val)==first: continue
   r=chain_eval(first[0],first[1],idx,val); r['name']=f'{first[1]}->{lab}={val}'
   if r['hand']>=3 and r['p2']==0 and r['nest']==0 and r['table']==0: res.append(r)
res.sort(key=lambda r:r['offA']+r['tilt']*.1)
print('=== chains (offA,tilt,z,hand,F,end) ===')
for r in res[:20]: print(r['name'],'offA',r['offA'],'tilt',r['tilt'],'z',r['z'],'hand',r['hand'],'F',r['F'],'end',r['end'])
print('count',len(res))


