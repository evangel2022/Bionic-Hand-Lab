"""Bake collision-consistent gear hold path for LIFT: for each u, fit gear position to the interpolated preset hand pose."""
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
def eio(u): u=max(0,min(1,u)); return 4*u*u*u if u<.5 else 1-(-2*u+2)**3/2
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
NEST=(.036,.090,.050); L=(.056,.070,.060)
def fit(c,pref,radius=.012):
 best=None
 xs=np.arange(pref[0]-radius,pref[0]+radius+1e-9,.002); ys=np.arange(pref[1]-radius,pref[1]+radius+1e-9,.002); zs=np.arange(pref[2]-.008,pref[2]+.009,.002)
 for x in xs:
  for y in ys:
   for z in zs:
    h,pen,h17=ev(c,(x,y,z))
    if h17>0 or h<2 or pen>.8: continue
    score=h - pen*3 - math.dist((x,y,z),pref)*250
    if best is None or score>best[0]: best=(score,x,y,z,h,pen)
 return best
out=[]
for k in range(21):
 u=k/20; c=lp(HP['GRASP'],HP['LIFT'],eio(u)); pref=[NEST[i]+(L[i]-NEST[i])*eio(u) for i in range(3)]
 b=fit(c,pref)
 if b is None: print(u,'none'); out.append(None); continue
 out.append({'u':u,'p':[round(b[1],4),round(b[2],4),round(b[3],4)],'hand':b[4],'pen':round(b[5],2)})
 print(u,'p',[round(b[1]*1000,1),round(b[2]*1000,1),round(b[3]*1000,1)],'hand',b[4],'pen',round(b[5],2))
json.dump(out,open('animation/evidence/path_lift_solved.json','w'),indent=1)
