import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
C=[31.96,0.19,58.42,0.0,-9.67,67.91,0.0,5.41,70.48,0.0,3.83,63.93,-122.51,65.41,66.91]
def gnames(m,d,gid):
 out=set()
 for ci in range(d.ncon):
  c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
  if gid not in (b1,b2): continue
  nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2 if b1==gid else c.geom1) or ''
  if nm.startswith('p3_collar') or nm.startswith('p3_guide'): out.add(nm)
 return sorted(out)
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); q2=S.pin2_qpos_adr(m); gid=m.body('handling2').id
S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=-S.P3_PIN2_TRAVEL; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; d.qpos[q2]=-S.P3_PIN2_TRAVEL; mujoco.mj_forward(m,d)
for _ in range(1000): mujoco.mj_step(m,d)
print('settle',G.stats(m,d,gid),'collar',gnames(m,d,gid))
G.ramp(m,d,ids,G.HOME,1.0)
for _ in range(600): mujoco.mj_step(m,d)
print('home',G.stats(m,d,gid),'collar',gnames(m,d,gid))
G.ramp(m,d,ids,C,1.0)
for _ in range(600): mujoco.mj_step(m,d)
print('grasp',G.stats(m,d,gid),'collar',gnames(m,d,gid))
# lift targets from grasp snapshot
q=d.qpos.copy(); v=d.qvel.copy(); ct=d.ctrl.copy(); tt=float(d.time)
for label,tg in [('curl+6/+5.5/+4',[C[0],C[1]+6,C[2]+5.5,C[3],C[4]+6,C[5]+5.5,C[6],C[7]+6,C[8]+5.5,C[9],C[10]+6,C[11]+5.5,C[12],C[13],C[14]+4])]:
 d2=mujoco.MjData(m); d2.qpos[:]=q; d2.qvel[:]=v; d2.ctrl[:]=ct; d2.time=tt; mujoco.mj_forward(m,d2); G.ramp(m,d2,ids,tg,0.9)
 for _ in range(1000): mujoco.mj_step(m,d2)
 print(label,G.stats(m,d2,gid),'collar',gnames(m,d2,gid))
# direct lift search variations
res=[]
for da,db,t3 in [(6,5.5,4),(10,20,4),(5,15,4),(15,25,4),(10,10,4),(0,25,4),(20,20,4),(10,20,12),(10,20,-8),(6,20,4)]:
 tg=list(C)
 for j in (1,4,7,10): tg[j]+=da
 for j in (2,5,8,11): tg[j]+=db
 tg[14]+=t3
 d2=mujoco.MjData(m); d2.qpos[:]=q; d2.qvel[:]=v; d2.ctrl[:]=ct; d2.time=tt; mujoco.mj_forward(m,d2); G.ramp(m,d2,ids,tg,0.9)
 for _ in range(1000): mujoco.mj_step(m,d2)
 s=G.stats(m,d2,gid); col=gnames(m,d2,gid); res.append({'label':f'a+{da} b+{db} t3+{t3}','ctrl':tg,'stats':s,'collar':col})
 print(f'a+{da} b+{db} t3+{t3}',s['p'],'tilt',s['tilt'],'hand',s['hand'],'nest',s['nest'],'collar',len(col))
json.dump({'grip':'layout2 c0','pin2':'retracted from start','collar':{'inner_mm':S.P3_COLLAR_INNER_R*1000,'outer_mm':S.P3_COLLAR_OUTER_R*1000,'z0':S.P3_COLLAR_Z0*1000,'z1':S.P3_COLLAR_Z1*1000},'results':res},open('reports/p3_r4/experiments/r4_collar_c0_lift.json','w'),indent=1)
