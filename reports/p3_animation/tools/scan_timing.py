"""Quick scan: LIFT and ATTITUDE sub-path timing to minimise hand-31T overlap (diagnostic)."""
import sys, math, json, numpy as np, mujoco
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
HP=json.load(open('animation/evidence/hand_poses.json')); gid=m.body('handling2').id; g17=m.body('handling').id; adr=m.jnt_qposadr[m.joint('handling2_free').id]
def q(c): return [c[0],c[1],c[2],c[2],c[3],c[4],c[5],c[5],c[6],c[7],c[8],c[8],c[9],c[10],c[11],c[11],c[12],c[13],c[14],c[14]]
def lp(a,b,u): return [x+(y-x)*u for x,y in zip(a,b)]
def ev(c,p,yaw=0,tx=0,ty=0):
 for i,v in enumerate(q(c)): d.qpos[i]=math.radians(v)
 R=Rot.from_euler('ZXY',[yaw,tx,ty],degrees=True).as_quat(); d.qpos[adr:adr+7]=[*p,R[3],R[0],R[1],R[2]]
 for nm,val in [('pin_slide',-S.P15_PIN_TRAVEL),('pin2_slide',-S.P3_PIN2_TRAVEL),('p3_stage_b_slide',0.0)]:
  j=m.joint(nm); d.qpos[m.jnt_qposadr[j.id]]=val
 d.qvel[:]=0; mujoco.mj_forward(m,d)
 h=0; pen=0; h17=0
 for ci in range(d.ncon):
  ct=d.contact[ci]; b1=int(m.geom_bodyid[ct.geom1]); b2=int(m.geom_bodyid[ct.geom2]); n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
  h1=any(n1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(n2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
  if gid in (b1,b2) and (h1 or h2): h+=1; pen=max(pen,-float(ct.dist))
  if g17 in (b1,b2) and (h1 or h2): h17+=1
 return h,pen*1000,h17
def eio(u): u=max(0,min(1,u)); return 4*u*u*u if u<.5 else 1-(-2*u+2)**3/2
NEST=(.036,.090,.050); L=(.056,.070,.060); C=(.048,.064,.060)
print('LIFT scan: gear progress ease(clamp(u/gs)), hand progress ease(clamp(u/hs))')
for hoff in (0.0,0.15,0.25):
 for gs in (0.55,0.7,0.85,1.0):
  worst=0; minc=999
  for k in range(21):
   u=k/20; c=lp(HP['GRASP'],HP['LIFT'],eio(max(0,min(1,(u-hoff)/(1-hoff)))))
   eg=eio(max(0,min(1,u/gs))); p=[NEST[i]+(L[i]-NEST[i])*eg for i in range(3)]; p[2]+=.0025*math.sin(math.pi*u)
   h,pen,h17=ev(c,p,0,0,0); worst=max(worst,pen); minc=min(minc,h)
  print(' hoff',hoff,'gs',gs,'worst pen',round(worst,2),'min hand',minc)
print('ATT scan: position/yaw settle by us; tilt sin(pi*u/tp)')
for us in (0.45,0.6,1.0):
 for tp in (0.9,1.0,1.2):
  worst=0; minc=999
  for k in range(21):
   u=k/20; e1=eio(min(1,u/us)) if us<1 else eio(u)
   c=lp(HP['LIFT'],HP['ATT'],e1) if u<.5 else lp(HP['ATT'],HP['CARRY'],eio((u-.5)/.5))
   # position: L->C by us
   ep=eio(min(1,u/us)) if us<1 else eio(u); p=[L[i]+(C[i]-L[i])*ep for i in range(3)]
   yaw=30*eio(min(1,u/us))
   tx=12*math.sin(math.pi*min(1,u/tp)); ty=6*math.sin(math.pi*min(1,u/tp))
   h,pen,h17=ev(c,p,yaw,tx,ty); worst=max(worst,pen); minc=min(minc,h)
  print(' us',us,'tp',tp,'worst pen',round(worst,2),'min hand',minc)
