import sys, numpy as np, math, mujoco, time
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_flatlift_search as F
from simulation import scene as S
FLATC=[9.2,27.5,69.5,0.0,19.4,69.5,0.0,27.7,69.5,-9.2,21.9,69.5,-88.7,82.7,78.7]
m,d,ids,gid,q,v,c,t,z0=F.post_retract_snapshot(); F.ramp(m,d,ids,FLATC,.9)
for _ in range(700): mujoco.mj_step(m,d)
p=np.array(d.xpos[gid]); print('FLATC hold',np.round(p*1000,2),'tilt',round(F.tilt(d,gid),1),'lift',round((float(p[2])-z0)*1000,1),'fam',F.fam(m,d))
base=list(FLATC); qsnap=d.qpos.copy(); vsnap=d.qvel.copy(); csnap=d.ctrl.copy(); tsnap=float(d.time)
def cand_eval(tg,ramp_s=.6,hold_s=1.0):
 dd=mujoco.MjData(m); dd.qpos[:]=qsnap; dd.qvel[:]=vsnap; dd.ctrl[:]=csnap; dd.time=tsnap; mujoco.mj_forward(m,dd)
 F.ramp(m,dd,ids,tg,ramp_s)
 free=0; tot=0; minhc=99
 for k in range(int(hold_s/m.opt.timestep)):
  mujoco.mj_step(m,dd)
  if k%20==0:
   tot+=1; f=F.fam(m,dd); p=np.array(dd.xpos[gid])
   if f['hand'] and f['nest']==0 and f['pin']==0: free+=1
   minhc=min(minhc,f['hand'])
 f=F.fam(m,dd); p=np.array(dd.xpos[gid]); ax,ay=S.P2_SHAFT_XY
 return dict(end=[round(float(x)*1000,2) for x in p],z=round(float(p[2])*1000,2),offA=round(float(np.hypot(p[0]-ax,p[1]-ay)*1000),2),tilt=round(F.tilt(dd,gid),1),lift=round((float(p[2])-z0)*1000,2),hand=f['hand'],F=round(f['handF'],2),p2=f['p2'],nest=f['nest'],free=f'{free}/{tot}',minhc=minhc,target=[round(float(x),1) for x in tg])
trials=[]
for idx,vals,lab in [(0,(-28,-22,-16,-10,0,8,14),'idx_sp'),(3,(-20,-12,-6,6,12),'mid_sp'),(6,(-20,-12,-6,6,12),'ring_sp'),(9,(-14,-8,0,8,14),'pinky_sp'),(1,(18,24,30,36,42),'idx_a'),(4,(14,18,22,26,30),'mid_a'),(7,(20,24,28,32,36,40),'ring_a'),(10,(16,20,24,28,32),'pinky_a'),(2,(58,64,72,78,84),'idx_b'),(5,(58,64,72,78,84),'mid_b'),(8,(60,66,74,82,88),'ring_b'),(11,(58,64,72,78,84),'pinky_b'),(12,(-100,-96,-92,-88,-84),'mcp'),(13,(76,80,84,88),'t2'),(14,(66,72,78,84,90),'t3')]:
 for val in vals:
  if abs(val-base[idx])<1e-9: continue
  tg=base.copy(); tg[idx]=val; trials.append((f'{lab}={val}',tg))
# some coordinated pushes: ring & pinky together
for dr in (-8,-4,4,8,12):
 for da in (-6,6):
  tg=base.copy(); tg[7]=base[7]+da; tg[8]=base[8]+dr; tg[10]=base[10]+da; tg[11]=base[11]+dr; trials.append((f'ring+pinky a{da:+d} b{dr:+d}',tg))
res=[]
for name,tg in trials:
 r=cand_eval(tg); r['name']=name; res.append(r)
ok=[r for r in res if r['hand']>=3 and r['p2']==0 and r['nest']==0 and r['free'].split('/')[0]!='0']
ok.sort(key=lambda r:r['offA']+r['tilt']*0.1)
print('=== single moves toward A ===')
for r in ok[:22]: print(r['name'],'offA',r['offA'],'tilt',r['tilt'],'z',r['z'],'lift',r['lift'],'hand',r['hand'],'F',r['F'],'free',r['free'],'end',r['end'])
print('trials',len(res))
