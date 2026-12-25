"""Search an approach pose/path that avoids hand-17T collision, evaluated on real collision geoms."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
H={k:v for k,v in {
 'HOME':[0,0,10,0,0,10,0,0,10,0,0,10,-100,20,20],
 'GRASP':[2.79,1.45,28.37,0.0,9.61,16.82,0.27,4.92,25.91,-2.70,0.0,30.66,-128.79,42.99,58.32],
}.items()}
def q(c): return [c[0],c[1],c[2],c[2],c[3],c[4],c[5],c[5],c[6],c[7],c[8],c[8],c[9],c[10],c[11],c[11],c[12],c[13],c[14],c[14]]
def ev(c):
 for i,v in enumerate(q(c)): d.qpos[i]=math.radians(v)
 adr=m.jnt_qposadr[m.joint('handling2_free').id]; d.qpos[adr:adr+3]=[0.15,0.15,0.15]; d.qpos[adr+3:adr+7]=[1,0,0,0]
 for nm,val in [('pin_slide',-S.P15_PIN_TRAVEL),('pin2_slide',-S.P3_PIN2_TRAVEL),('p3_stage_b_slide',0.0)]:
  j=m.joint(nm); d.qpos[m.jnt_qposadr[j.id]]=val
 d.qvel[:]=0; mujoco.mj_forward(m,d)
 g17=m.body('handling').id; n=0; mp=0
 for ci in range(d.ncon):
  ct=d.contact[ci]; b1=int(m.geom_bodyid[ct.geom1]); b2=int(m.geom_bodyid[ct.geom2]); nm1=m.body(b1).name or ''; nm2=m.body(b2).name or ''
  h1=any(nm1.startswith(x) for x in ('index','middle','ring','pinky','thumb','base')); h2=any(nm2.startswith(x) for x in ('index','middle','ring','pinky','thumb','base'))
  if g17 in (b1,b2) and (h1 or h2): n+=1; mp=max(mp,-float(ct.dist))
 return n,mp*1000
def lerp(a,b,u): return [x+(y-x)*u for x,y in zip(a,b)]
cands={
 'A_open_a0_b10':[2.79,0,10,0.0,0,10,0.27,0,10,-2.7,0,10,-110,25,25],
 'B_b12':[2.79,1.45,16.37,0.0,9.61,4.82,0.27,4.92,13.91,-2.7,0,18.66,-120,36,46],
 'C_open_spread':[5,0,8,0,0,8,0,0,8,0,0,8,-105,25,25],
 'D_mid':[2.79,0.7,18,0,4.8,10,0.27,2.5,16,-2.7,0,20,-115,34,42],
 'E_wide':[8,2,14,0,2,14,0,3,14,-6,0,14,-115,32,40],
 'F_up':[4,0,4,0,0,4,0,0,4,-2,0,4,-100,20,20],
}
for name,c in cands.items():
 n,mp=ev(c); # path HOME->c then c->GRASP
 worst=0; wu=''
 for seg,(a,b) in enumerate([(H['HOME'],c),(c,H['GRASP'])]):
  for k in range(11):
   u=k/10; nn,mm=ev(lerp(a,b,u)); worst=max(worst,mm); wu=f'{seg}:{u}' if mm>=worst else wu
 print(name,'pre pen17',round(mp,2),'worst path',round(worst,2),wu)
