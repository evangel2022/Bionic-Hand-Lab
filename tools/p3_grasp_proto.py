"""P3 grasp prototype: approach 31T at elevated N2 with IK candidate, close, retract pin2, try lift."""
import sys, math, numpy as np, mujoco, json, time
sys.path.insert(0,'.')
from simulation import scene as S
C1=[23.5,9.7,51.0, 0.0,7.5,46.3, 0.0,1.3,58.1, 0.0,5.3,56.9, -122.6,89.8,84.8]
C2=[17.9,15.2,45.8, 0.0,9.9,53.2, 0.0,19.6,43.8, 0.0,6.8,54.5, -137.7,78.8,93.5]
def ramp(m,d,ids,tgt,secs):
 s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp1(m,d,a,target,secs):
 s0=float(d.ctrl[a]); n=max(1,int(round(secs/m.opt.timestep)))
 for k in range(n):
  e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[a]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def contacts(m,d,gname):
 gid=m.body(gname).id; o={'hand':[], 'pin':[], 'nest':[], 'table':[], 'handF':0.0,'pinF':0.0,'up':0.0,'names':set()}
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
  f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); fw=np.array(c.frame,dtype=float).reshape(3,3).T@f[:3]
  if b1==gid: fw=-fw
  F=float(np.linalg.norm(fw))
  if nm.startswith('col_'): o['hand'].append(fw); o['handF']+=F
  elif nm.startswith('locating_pin2'): o['pin'].append(fw); o['pinF']+=F; o['up']+=float(fw[2]); o['names'].add(nm)
  elif nm.startswith(('p3_nest2_ring','p3_seat_a','p3_shaft_a','p3_tip_a','p3_tip_b','p3_tip_c')): o['nest'].append(fw)
  elif nm.startswith(('p3_seat_b','p3_shaft_b','p3_tip_b_')): o['table'].append(fw)
  elif nm=='table': o['table'].append(fw)
 return o
def tilt(d,gid):
 q=d.xquat[gid]; w,x,y,z=[float(v) for v in q]; return math.degrees(math.acos(max(-1,min(1,1-2*(x*x+y*y)))))
def report(m,d,gid,lab):
 c=contacts(m,d,'handling2'); p=np.array(d.xpos[gid]); print(f'{lab:18s} p={np.round(p*1000,2)} tilt={tilt(d,gid):.1f} hand={len(c["hand"])} F={c["handF"] if False else c["handF"]:.2f} pin={len(c["pin"])} up={c["up"]:.3f} nest={len(c["nest"])} p2={len(c["table"])} names={sorted(c["names"])}')
 return c,p

def run(cand,label):
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m)
 S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
 for _ in range(1000): mujoco.mj_step(m,d)
 gid=m.body('handling2').id; report(m,d,gid,'settled')
 S.set_hand_ctrl(m,d,S.HAND_PRE); d.ctrl[p2a]=0
 for _ in range(1): pass
 # ramp to PRE/UNDER using direct ctrl
 ramp(m,d,ids,S.HAND_PRE,.9); ramp(m,d,ids,S.HAND_UNDER,.9); report(m,d,gid,'after UNDER')
 ramp(m,d,ids,cand,.9); 
 for _ in range(500): mujoco.mj_step(m,d)
 c,p=report(m,d,gid,'at grasp')
 ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,.7)
 for _ in range(260): mujoco.mj_step(m,d)
 c,p=report(m,d,gid,'pin2 retracted')
 # try lifts: candidate + finger curl changes (a,b) for all? use simple variations
 for name,tg in [('cand',list(cand)),('curl+5',[cand[0],cand[1]+5,cand[2]+4,cand[3],cand[4]+5,cand[5]+4,cand[6],cand[7]+5,cand[8]+4,cand[9],cand[10]+5,cand[11]+4,cand[12],cand[13],cand[14]]),('curl+10',[cand[0],cand[1]+10,cand[2]+8,cand[3],cand[4]+10,cand[5]+8,cand[6],cand[7]+10,cand[8]+8,cand[9],cand[10]+10,cand[11]+8,cand[12],cand[13],cand[14]])]:
  # restore snapshot? just test sequential may drop; use snapshot after pin retract
  q=d.qpos.copy(); v=d.qvel.copy(); ct=d.ctrl.copy(); tt=float(d.time)
  dd=mujoco.MjData(m); dd.qpos[:]=q; dd.qvel[:]=v; dd.ctrl[:]=ct; dd.time=tt; mujoco.mj_forward(m,dd)
  ramp(m,dd,ids,tg,.8)
  for _ in range(700): mujoco.mj_step(m,dd)
  c2,p2=report(m,dd,gid,f'lift {name}')
  print('   dz vs start',round((p2[2]-p[2])*1000,2),'mm; end contacts',len(c2['hand']),'nest',len(c2['nest']))
 print('---',label,'done')
for cand,label in [(C1,'C1'),(C2,'C2')]:
 try: run(cand,label)
 except Exception as e: print('ERR',label,repr(e))
