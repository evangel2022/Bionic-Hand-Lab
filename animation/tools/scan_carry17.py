import sys,math,json,mujoco
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=.036,.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
HP=json.load(open('animation/evidence/hand_poses.json')); gid=m.body('handling2').id; g17=m.body('handling').id; adr=m.jnt_qposadr[m.joint('handling2_free').id]
def q(c): return [c[0],c[1],c[2],c[2],c[3],c[4],c[5],c[5],c[6],c[7],c[8],c[8],c[9],c[10],c[11],c[11],c[12],c[13],c[14],c[14]]
def lp(a,b,u): return [x+(y-x)*u for x,y in zip(a,b)]
def ev(c,p,yaw=0,tx=0,ty=0,detail=False):
 for i,v in enumerate(q(c)): d.qpos[i]=math.radians(v)
 R=Rot.from_euler('ZXY',[yaw,tx,ty],degrees=True).as_quat(); d.qpos[adr:adr+7]=[*p,R[3],R[0],R[1],R[2]]
 for nm,val in [('pin_slide',-S.P15_PIN_TRAVEL),('pin2_slide',-S.P3_PIN2_TRAVEL),('p3_stage_b_slide',0.0)]:
  j=m.joint(nm); d.qpos[m.jnt_qposadr[j.id]]=val
 d.qvel[:]=0; mujoco.mj_forward(m,d)
 h=0; pen=0; bodies={}
 for ci in range(d.ncon):
  ct=d.contact[ci]; b1=int(m.geom_bodyid[ct.geom1]); b2=int(m.geom_bodyid[ct.geom2]); n1=m.body(b1).name or ''; n2=m.body(b2).name or ''
  h1=any(n1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(n2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
  if g17 in (b1,b2) and (h1 or h2):
   bn=n1 if h1 else n2; bodies[bn]=max(bodies.get(bn,0),-float(ct.dist))
  if gid in (b1,b2) and (h1 or h2): h+=1; pen=max(pen,-float(ct.dist))
 if detail: print(' hand17 bodies',{k:round(v*1000,2) for k,v in bodies.items()})
 return h,round(pen*1000,2),max([0]+list(bodies.values()))*1000
base=HP['PHASE']; print('base PHASE'); ev(base,(.15,.15,.15),detail=True)
for label,mods in [
 ('spread+5',{0:7.79,6:2.27,9:2.3}),('spread-?',{0:2.79,6:2.27,9:-2.3}),
 ('ring_a+6',{7:11.92}),('pinky_a+6',{10:12.99}),('mid_a+6',{4:15.61}),
 ('thumb_t2-15',{13:33.99}),('pinky_b+8',{11:46.66}),('ring_b+8',{8:43.91}),('index_b+8',{2:46.37}),
 ('open_all+a2',{1:9.45,4:17.61,7:13.92,10:8.99}),
]:
 c=list(base)
 for k,v in mods.items(): c[k]=v
 print(label,'h31 at Pc',ev(c,(.060,.060,.068),65,0,0),'at Pb',ev(c,(.060,.070,.052),150,0,0),'h17',ev(c,(.15,.15,.15))[2])
