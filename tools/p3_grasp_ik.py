"""Kinematic 31T surround-grasp pose search at N2 and B (pads vs rim)."""
import sys, numpy as np, mujoco, json, time
sys.path.insert(0,'.')
from simulation import scene as S
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); d=mujoco.MjData(m)
rng=np.random.default_rng(123)
pad_names=['col_index4_pad','col_middle4_pad','col_ring4_pad','col_pinky4_pad','col_thumb4_pad']
pids=[m.geom(n).id for n in pad_names]
def ctrl_q(c):
 return np.array([c[0],c[1],c[2],c[2], 0,c[4],c[5],c[5], 0,c[7],c[8],c[8], -c[0],c[10],c[11],c[11], c[12],c[13],c[14],c[14]],float)
def pads_for(c):
 d.qpos[:20]=np.deg2rad(ctrl_q(c)); mujoco.mj_forward(m,d); return np.array([d.geom_xpos[g] for g in pids])
def eval_center(pads,center,lo=0.036,hi=0.046,dz=0.010):
 rel=pads-np.array(center); dist=np.linalg.norm(rel,axis=1); contact=(dist>=lo)&(dist<=hi)&(np.abs(rel[:,2])<=dz); cnt=int(contact.sum())
 if cnt<3: return None
 idx=np.where(contact)[0]; ang=np.sort(np.arctan2(rel[idx,1],rel[idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi)
 return cnt,float(cov),idx
centers={'N2':(0.036,0.090,0.050),'B':(S.P3_SHAFT_B_XY[0],S.P3_SHAFT_B_XY[1],0.050)}
found={k:[] for k in centers}
t0=time.time(); N=30000
for i in range(N):
 c=np.zeros(15)
 sp=float(rng.uniform(-25,25)); a=float(rng.uniform(8,48)); b=float(rng.uniform(38,98))
 c[0]=sp; c[1]=a; c[2]=b
 # middle / ring independently, small variation
 c[4]=a+float(rng.uniform(-10,8)); c[5]=b+float(rng.uniform(-10,10))
 c[7]=a+float(rng.uniform(-12,8)); c[8]=b+float(rng.uniform(-12,10))
 c[10]=a+float(rng.uniform(-10,10)); c[11]=b+float(rng.uniform(-10,10))
 c[12]=float(rng.uniform(-140,-65)); c[13]=float(rng.uniform(45,90)); c[14]=float(rng.uniform(30,100))
 pads=pads_for(c)
 for k,ce in centers.items():
  r=eval_center(pads,ce)
  if r and r[1]>=0.55: found[k].append((r[1],r[0],c.copy(),pads-np.array(ce)))
print('wall',round(time.time()-t0,1))
out={}
for k,arr in found.items():
 arr.sort(key=lambda t:-t[0]); out[k]=[]; print(k,'candidates',len(arr))
 for cov,cnt,c,rel in arr[:12]:
  idx=np.where((np.linalg.norm(rel,axis=1)>=0.036)&(np.linalg.norm(rel,axis=1)<=0.046)&(np.abs(rel[:,2])<=0.010))[0]
  print(' cov',round(cov,2),'n',cnt,'pads',idx.tolist(),'ctrl',[round(float(x),1) for x in c])
  out[k].append({'coverage':round(cov,3),'n':cnt,'pads':idx.tolist(),'ctrl':[round(float(x),2) for x in c]})
json.dump(out,open('experiments/p3_grasp_ik.json','w'),indent=1)
