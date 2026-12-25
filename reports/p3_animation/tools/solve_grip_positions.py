"""Find gear positions that are collision-consistent with each preset hand pose (real MuJoCo collision geoms)."""
import sys, math, json, numpy as np, mujoco
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
HP=json.load(open('animation/evidence/hand_poses.json')); gid=m.body('handling2').id; g17=m.body('handling').id
adr=m.jnt_qposadr[m.joint('handling2_free').id]
def q(c): return [c[0],c[1],c[2],c[2],c[3],c[4],c[5],c[5],c[6],c[7],c[8],c[8],c[9],c[10],c[11],c[11],c[12],c[13],c[14],c[14]]
def setpose(c):
 for i,v in enumerate(q(c)): d.qpos[i]=math.radians(v)
 for nm,val in [('pin_slide',-S.P15_PIN_TRAVEL),('pin2_slide',-S.P3_PIN2_TRAVEL),('p3_stage_b_slide',0.0)]:
  j=m.joint(nm); d.qpos[m.jnt_qposadr[j.id]]=val
def ev(c,p,yaw=0,tiltX=0,tiltY=0):
 setpose(c)
 R=Rot.from_euler('ZXY',[yaw,tiltX,tiltY],degrees=True).as_quat(); d.qpos[adr:adr+7]=[*p,R[3],R[0],R[1],R[2]]; d.qvel[:]=0; mujoco.mj_forward(m,d)
 h=0; pen=0; h17=0; gg=0; pen17=0
 for ci in range(d.ncon):
  ct=d.contact[ci]; b1=int(m.geom_bodyid[ct.geom1]); b2=int(m.geom_bodyid[ct.geom2]); n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
  h1=any(n1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(n2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
  if gid in (b1,b2) and (h1 or h2): h+=1; pen=max(pen,-float(ct.dist))
  if g17 in (b1,b2) and (h1 or h2): h17+=1; pen17=max(pen17,-float(ct.dist))
  if {b1,b2}=={gid,g17}: gg+=1
 return h,pen*1000,h17,pen17*1000,gg
def search(name,pref,region,poseName,yaw=0,tiltX=0,tiltY=0,step=0.002):
 c=HP[poseName]; best=[]
 xs=np.arange(region[0],region[1]+1e-9,step); ys=np.arange(region[2],region[3]+1e-9,step); zs=np.arange(region[4],region[5]+1e-9,step)
 for x in xs:
  for y in ys:
   for z in zs:
    h,pen,h17,pen17,gg=ev(c,(x,y,z),yaw,tiltX,tiltY)
    if h==0 and pen>1: continue
    dist=math.dist((x,y,z),pref)
    # prefer holding contacts (>=6) with low penetration and close to preferred point
    score=(min(h,40))*1.0 - pen*4.0 - pen17*6.0 - dist*400.0
    if h>=4 and pen<=0.8: best.append((score,x,y,z,h,round(pen,2),h17,round(pen17,2),gg,round(dist*1000,1)))
 best.sort(reverse=True)
 print('\n==',name,'pose',poseName,'yaw',yaw,'tilt',tiltX,tiltY,'candidates',len(best))
 for b in best[:5]: print(' score',round(b[0],2),'p',[round(v*1000,1) for v in b[1:4]],'hand',b[4],'pen31',b[5],'hand17',b[6],'pen17',b[7],'gg',b[8],'dist',b[9],'mm')
 return best[0] if best else None
out={}
out['LIFT']=search('LIFT',(0.042,0.084,0.060),(0.032,0.056,0.068,0.094,0.050,0.068),'LIFT')
out['ATT']=search('ATT',(0.046,0.080,0.064),(0.034,0.060,0.064,0.094,0.050,0.070),'ATT',yaw=30,tiltX=10,tiltY=4)
out['CARRY']=search('CARRY',(0.055,0.074,0.060),(0.046,0.066,0.060,0.086,0.050,0.070),'CARRY',yaw=60)
out['PHASE']=search('PHASE',(0.0601,0.0681,0.046),(0.054,0.066,0.060,0.076,0.042,0.062),'PHASE',yaw=110)
json.dump({k:(None if v is None else {'p_mm':[v[1]*1000,v[2]*1000,v[3]*1000],'hand':v[4],'pen':v[5],'h17':v[6],'pen17':v[7],'gg':v[8]}) for k,v in out.items()},open('animation/evidence/grip_solver.json','w'),indent=1)
