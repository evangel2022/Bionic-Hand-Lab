"""Evaluate candidate animation hand poses for hand-17T collision (diagnostic, gear31 moved far in throw-away data)."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
from simulation import scene as S
A=S.P2_SHAFT_XY; nx,ny=0.036,0.090
S.P3_NEST2_XY=(nx,ny); S.P3_GEAR_A_YAW=0.0; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
c3=[2.79,1.45,28.37,0.0,9.61,16.82,0.27,4.92,25.91,-2.70,-0.01,30.66,-128.79,42.99,58.32]
def q(c):
 return [c[0],c[1],c[2],c[2], c[3],c[4],c[5],c[5], c[6],c[7],c[8],c[8], c[9],c[10],c[11],c[11], c[12],c[13],c[14],c[14]]
def evalpose(name,c):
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
 print(name,'hand17 contacts',n,'max pen mm',round(mp*1000,2))
def add(a_inc=0,b_inc=0,th_inc=0,t2_inc=0,t3_inc=0,spread=0):
 return [c3[0]+spread,c3[1]+a_inc,c3[2]+b_inc, 0.0,c3[4]+a_inc,c3[5]+b_inc, c3[6],c3[7]+a_inc,c3[8]+b_inc, c3[9],c3[10]+a_inc,c3[11]+b_inc, c3[12]+th_inc,c3[13]+t2_inc,c3[14]+t3_inc]
for label,c in [
 ('c3',c3),
 ('lift_a4_b6',add(4,6,-3,4,4)),
 ('lift_a6_b10',add(6,10,-4,6,6)),
 ('lift_a8_b14',add(8,14,-5,8,8)),
 ('att_a6_b10',add(6,10,-4,6,6,1)),
 ('carry_a8_b12',add(8,12,-3,6,6,2)),
 ('carry_a10_b14',add(10,14,-2,6,6,2)),
 ('lower_a4_b8',add(4,8,-6,2,2,2)),
 ('open_a2_b4',add(2,4,-8,0,0,4)),
]: evalpose(label,c)
