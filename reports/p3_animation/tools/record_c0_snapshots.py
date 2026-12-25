"""Record R2 layout2 c0 snapshots at N2=(48,88) with actual axis tilt/yaw and hand-17T checks."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.048,0.088; ang=0.0
S.P3_NEST2_XY=(nx,ny); S.P3_ANGLE=math.radians(ang); S.P3_SHAFT_B_XY=(A[0]+.048,A[1]); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id; g17=m.body('handling').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(800): mujoco.mj_step(m,d)
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(500): mujoco.mj_step(m,d)
G.ramp(m,d,ids,C,1.0)
for _ in range(500): mujoco.mj_step(m,d)
def axis(d):
 w,x,y,z=[float(v) for v in d.xquat[gid]]; tilt=math.degrees(math.acos(max(-1,min(1,1-2*(x*x+y*y))))); yaw=math.degrees(math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))); return round(tilt,2),round(yaw,2)
def diag():
 cnt={'hand31':0,'hand17':0,'nest':0,'pin':0}; maxp={'hand31':0,'hand17':0}
 for ci in range(d.ncon):
  c=d.contact[ci]; b1=int(m.geom_bodyid[c.geom1]); b2=int(m.geom_bodyid[c.geom2]); n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
  h1=any(n1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(n2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
  if gid in (b1,b2):
   if h1 or h2: cnt['hand31']+=1; maxp['hand31']=max(maxp['hand31'],-float(c.dist))
   other=n2 if b1==gid else n1
   if other.startswith('p3_nest2_ring'): cnt['nest']+=1
   if other.startswith('locating_pin2'): cnt['pin']+=1
  if g17 in (b1,b2):
   if h1 or h2: cnt['hand17']+=1; maxp['hand17']=max(maxp['hand17'],-float(c.dist))
 return cnt,{k:round(v*1000,2) for k,v in maxp.items()}
def snap(label):
 tilt,yaw=axis(d); st=G.stats(m,d,gid); c,mp=diag()
 rec={'label':label,'qpos_deg':[round(float(x)*180/math.pi,2) for x in d.qpos[:20]],'gear_p_mm':[round(float(x)*1000,2) for x in d.xpos[gid]],'gear_quat_wxyz':[round(float(x),5) for x in d.xquat[gid]],'axis_tilt_deg':tilt,'yaw_deg':yaw,'stats':st,'contacts':c,'max_pen_mm':mp}
 print(label,'p',rec['gear_p_mm'],'axisTilt',tilt,'yaw',yaw,'hand31',c['hand31'],'hand17',c['hand17'],'pen',mp,'nest',c['nest'],'pin',c['pin'])
 return rec
out=[snap('grasp')]
G.ramp1(m,d,p2a,-S.P3_PIN2_TRAVEL,0.8)
for _ in range(500): mujoco.mj_step(m,d)
out.append(snap('after_retract'))
tg=list(C)
for j in (1,4,7,10): tg[j]+=6.0
for j in (2,5,8,11): tg[j]+=5.0
tg[14]+=4.0
G.ramp(m,d,ids,tg,0.8)
for _ in range(800): mujoco.mj_step(m,d)
out.append(snap('lift'))
json.dump(out,open('animation/evidence/c0_physical_snapshots.json','w'),indent=1)

