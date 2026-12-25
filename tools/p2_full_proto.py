"""P2 continuous prototype: retract pin -> flat lift -> transport -> deploy stage -> lower -> release -> retain."""
import sys, math, numpy as np, mujoco, time
sys.path.insert(0,'.')
from simulation import scene as S
TH=(-100.,90.,70.)
FLATC=[9.2,27.5,69.5, 0.0,19.4,69.5, 0.0,27.7,69.5, -9.2,21.9,69.5, -88.7,82.7,78.7]
def gesture(a,b,spread=0.,thumb=TH): return [spread,a,b,0.,a,b,0.,a,b,-spread,a,b,*thumb]
def ramp(m,d,ids,tgt,secs):
 s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp1(m,d,a,target,secs):
 s0=float(d.ctrl[a]); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[a]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def contacts(m,d):
 gid=m.body('handling').id; o={'hand':0,'pin':0,'nest':0,'p2':0,'table':0,'handF':0.0,'p2F':0.0,'p2names':set(),'hand_p2':0,'p2_up':0.0}
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  n1=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''; n2=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
  f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); fw=np.array(c.frame,dtype=float).reshape(3,3).T@f[:3]
  F=float(np.linalg.norm(fw))
  if (n1.startswith('col_') and n2.startswith('p2_')) or (n2.startswith('col_') and n1.startswith('p2_')): o['hand_p2']+=1
  if gid not in (b1,b2): continue
  if b1==gid: fw=-fw
  other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
  if nm.startswith('col_'): o['hand']+=1; o['handF']+=F
  elif nm.startswith('p2_'): o['p2']+=1; o['p2F']+=F; o['p2names'].add(nm); o['p2_up']+=float(fw[2])
  elif nm.startswith('locating_pin'): o['pin']+=1
  elif nm.startswith(('nest_ring','nest_pedestal','nest_pin')): o['nest']+=1
  elif nm=='table': o['table']+=1
 return o
def axis_tilt(d,gid):
 w,x,y,z=[float(v) for v in d.xquat[gid]]; return math.degrees(math.acos(max(-1,min(1,1-2*(x*x+y*y)))))
def state_report(m,d,gid,label):
 c=contacts(m,d); p=np.array(d.xpos[gid]); ax,ay=S.P2_SHAFT_XY; off=math.hypot(p[0]-ax,p[1]-ay)*1000
 print(f'{label:22s} pos={[round(float(v)*1000,2) for v in p]} offA={off:.2f} tilt={axis_tilt(d,gid):.2f} hand={c["hand"]} F={c["handF"]:.2f} p2={c["p2"]} {sorted(c["p2names"])} p2F={c["p2F"]:.2f} up={c["p2_up"]:.3f} nest={c["nest"]} table={c["table"]} hand_p2={c["hand_p2"]}')
 return c,p,off

def run():
 t0=time.time(); m=S.load_model('p2',dt=.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); sa=m.actuator('p2_stage_lift').id; qa=S.pin_qpos_adr(m); sqa=m.jnt_qposadr[m.joint('p2_stage_slide').id]; gid=m.body('handling').id
 S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0.0; d.ctrl[sa]=0.0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
 for _ in range(900): mujoco.mj_step(m,d)
 z0=float(d.xpos[gid][2]); state_report(m,d,gid,'t=0 settled'); print('stage qpos',round(float(d.qpos[sqa])*1000,2))
 ramp(m,d,ids,S.HAND_PRE,.9); ramp(m,d,ids,S.HAND_UNDER,.9); ramp(m,d,ids,gesture(22,55),.8)
 for _ in range(350): mujoco.mj_step(m,d)
 ramp1(m,d,pa,-S.P15_PIN_TRAVEL,.7)
 for _ in range(260): mujoco.mj_step(m,d)
 ramp(m,d,ids,FLATC,.9)
 for _ in range(700): mujoco.mj_step(m,d)
 tv=list(FLATC); tv[1]=42.0; ramp(m,d,ids,tv,.8)
 for _ in range(700): mujoco.mj_step(m,d)
 state_report(m,d,gid,'at target (flat)')
 # deploy stage
 pre_z=float(d.xpos[gid][2]); pre_p=np.array(d.xpos[gid]); c0=contacts(m,d)
 ramp1(m,d,sa,S.P2_STAGE_TRAVEL,.45)
 for _ in range(250): mujoco.mj_step(m,d)
 c1=contacts(m,d); p1=np.array(d.xpos[gid]); print('after deploy stage qpos',round(float(d.qpos[sqa])*1000,2),'gear dz',round((float(p1[2])-pre_z)*1000,2),'mm  dp',round(float(np.linalg.norm(p1-pre_p))*1000,2),'mm  p2 contacts',c1['p2'],'p2 names',sorted(c1['p2names']),'p2F',round(c1['p2F'],2))
 state_report(m,d,gid,'after stage deploy')
 # lower to UNDER
 ramp(m,d,ids,S.HAND_UNDER,1.2)
 for _ in range(500): mujoco.mj_step(m,d)
 state_report(m,d,gid,'lowered (UNDER)')
 # release blend UNDER->PRE 0.6
 u=np.deg2rad(np.asarray(S.HAND_UNDER)); pr=np.deg2rad(np.asarray(S.HAND_PRE)); tgt=np.rad2deg(u+(pr-u)*0.6)
 # current ctrl under? use ramp from current to target
 ramp(m,d,ids,tgt,.9)
 rows=[]; minhand=99; free=0; tot=0
 for k in range(1800):
  mujoco.mj_step(m,d)
  if k%20==0:
   c=contacts(m,d); p=np.array(d.xpos[gid]); tot+=1; minhand=min(minhand,c['hand'])
   if c['hand']==0 and c['p2']>0 and c['nest']==0 and c['table']==0: free+=1
   if k in (99,199,399,799,1199,1799): rows.append((round(float(d.time),2),[round(float(v)*1000,2) for v in p],round(axis_tilt(d,gid),2),c['hand'],c['p2'],sorted(c['p2names']),c['nest'],c['table']))
 print('release trace:')
 for r in rows: print('  ',r)
 c,p,off=state_report(m,d,gid,'final (released)'); print('free hold frames',free,'/',tot,'minhand',minhand,'offA',round(off,2),'axis tilt',round(axis_tilt(d,gid),2),'gear z-lift',round((float(p[2])-z0)*1000,2),'p2 contacts',sorted(c['p2names']))
 print('wall',round(time.time()-t0,2))
if __name__=='__main__': run()
