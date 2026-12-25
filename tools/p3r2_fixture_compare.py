"""R2 fixture comparison at N2=(48,88), B=0deg, layout2 c0 grip: none / post cage / C-wall."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
def guide_names(m,d,gid):
 out=set()
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2 if b1==gid else c.geom1) or ''
  if nm.startswith('p3_guide'): out.add(nm)
 return sorted(out)
res={}
for mode,cage,wall in [('none',False,False),('posts',True,False),('cwall',False,True)]:
 S.P3_GUIDE_CAGE=cage; S.P3_GUIDE_WALL=wall
 S.P3_NEST2_XY=(0.048,0.088); S.P3_ANGLE=0.0
 S.P3_SHAFT_B_XY=(S.P2_SHAFT_XY[0]+0.048,S.P2_SHAFT_XY[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d0=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
 S.set_hand_ctrl(m,d0,S.HAND_INIT); d0.ctrl[pa]=-S.P15_PIN_TRAVEL; d0.ctrl[p2a]=0; d0.ctrl[sb]=0; S.set_motor(m,d0,0,0); d0.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d0)
 for _ in range(900): mujoco.mj_step(m,d0)
 rec={'mode':mode}
 rec['settle']={'stats':G.stats(m,d0,gid),'guide':guide_names(m,d0,gid)}
 G.ramp(m,d0,ids,G.HOME,1.0)
 for _ in range(600): mujoco.mj_step(m,d0)
 rec['home']={'stats':G.stats(m,d0,gid),'guide':guide_names(m,d0,gid)}
 G.ramp(m,d0,ids,C,1.0)
 for _ in range(500): mujoco.mj_step(m,d0)
 rec['grasp']={'stats':G.stats(m,d0,gid),'guide':guide_names(m,d0,gid)}
 G.ramp1(m,d0,p2a,-S.P3_PIN2_TRAVEL,0.8)
 for _ in range(500): mujoco.mj_step(m,d0)
 rec['after_retract']={'stats':G.stats(m,d0,gid),'guide':guide_names(m,d0,gid)}
 q0=d0.qpos.copy(); v0=d0.qvel.copy(); c0=d0.ctrl.copy(); t0=float(d0.time)
 rec['lifts']=[]
 for label,da,db,t3 in [('lift moderate',6,5.5,4),('lift strong',10,20,4)]:
  tg=list(C)
  for j in (1,4,7,10): tg[j]+=da
  for j in (2,5,8,11): tg[j]+=db
  tg[14]+=t3
  d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[:]=v0; d.ctrl[:]=c0; d.time=t0; mujoco.mj_forward(m,d)
  G.ramp(m,d,ids,tg,0.9)
  for _ in range(900): mujoco.mj_step(m,d)
  rec['lifts'].append({'label':label,'stats':G.stats(m,d,gid),'guide':guide_names(m,d,gid)})
 res[mode]=rec
 print(mode,'| grasp',rec['grasp']['stats']['p'],'t',rec['grasp']['stats']['tilt'],'guide',len(rec['grasp']['guide']),'| retr',rec['after_retract']['stats']['p'],'t',rec['after_retract']['stats']['tilt'],'guide',len(rec['after_retract']['guide']),'| lift',rec['lifts'][0]['stats']['p'],'t',rec['lifts'][0]['stats']['tilt'],'guide',len(rec['lifts'][0]['guide']))
out={'schema':'bhl.p3r2_fixture_comparison.v1','layout':'N2=(48,88), B=0deg (60.1,68.1), C grip (layout2 c0)','modes':res,'conclusion':'INFEASIBLE_WITH_CURRENT_HARDWARE / NOT_READY: no guide mode produced a free flat lift; posts/wall reduce tilt only by supporting/wedging the gear, causing guide contacts and blocking vertical exit; none mode loses the gear on pin2 retract.'}
open('reports/p3_continuation/experiments/r2_fixture_comparison.json','w').write(json.dumps(out,indent=1))
print('saved')
