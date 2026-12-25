import sys, math, json, numpy as np, mujoco
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
HP=json.load(open('animation/evidence/hand_poses.json')); gid=m.body('handling2').id; g17=m.body('handling').id; adr=m.jnt_qposadr[m.joint('handling2_free').id]
def q(c): return [c[0],c[1],c[2],c[2],c[3],c[4],c[5],c[5],c[6],c[7],c[8],c[8],c[9],c[10],c[11],c[11],c[12],c[13],c[14],c[14]]
def setpose(c):
 for i,v in enumerate(q(c)): d.qpos[i]=math.radians(v)
 for nm,val in [('pin_slide',-S.P15_PIN_TRAVEL),('pin2_slide',-S.P3_PIN2_TRAVEL),('p3_stage_b_slide',0.0)]:
  j=m.joint(nm); d.qpos[m.jnt_qposadr[j.id]]=val
def ev(c,p,yaw,tx,ty):
 setpose(c); R=Rot.from_euler('ZXY',[yaw,tx,ty],degrees=True).as_quat(); d.qpos[adr:adr+7]=[*p,R[3],R[0],R[1],R[2]]; d.qvel[:]=0; mujoco.mj_forward(m,d)
 h=0; pen=0; h17=0; pen17=0
 for ci in range(d.ncon):
  ct=d.contact[ci]; b1=int(m.geom_bodyid[ct.geom1]); b2=int(m.geom_bodyid[ct.geom2]); n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
  h1=any(n1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(n2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
  if gid in (b1,b2) and (h1 or h2): h+=1; pen=max(pen,-float(ct.dist))
  if g17 in (b1,b2) and (h1 or h2): h17+=1; pen17=max(pen17,-float(ct.dist))
 return h,pen*1000,h17,pen17*1000
def search(name,pose,pref,region,yaw,tx,ty,step=.002):
 c=HP[pose]; out=[]
 for x in np.arange(region[0],region[1]+1e-9,step):
  for y in np.arange(region[2],region[3]+1e-9,step):
   for z in np.arange(region[4],region[5]+1e-9,step):
    h,pen,h17,pen17=ev(c,(x,y,z),yaw,tx,ty)
    if h>=3 and pen<=1.0 and h17==0:
     out.append((h-pen*3, math.dist((x,y,z),pref),x,y,z,h,round(pen,2)))
 out.sort(key=lambda r:(-r[4], r[1]))
 print('\n',name,'pose',pose,'yaw',yaw,'tilt',tx,ty,'n',len(out))
 for r in out[:8]: print('  p',[round(v*1000,1) for v in r[2:5]],'hand',r[5],'pen',r[6],'dist',round(r[1]*1000,1))
search('ATT','ATT',(0.047,0.074,0.061),(0.036,0.060,0.062,0.090,0.052,0.072),30,12,6)
search('CARRY','CARRY',(0.060,0.068,0.058),(0.048,0.070,0.056,0.084,0.048,0.074),65,0,0)
