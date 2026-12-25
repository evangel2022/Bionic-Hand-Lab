"""Kinematic hub-pinch grasp search for 31T at N2 (pad centres around Ø19 mm hub)."""
import sys, numpy as np, mujoco, json, time
sys.path.insert(0,'.')
from simulation import scene as S
m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); d=mujoco.MjData(m)
pad_names=['col_index4_pad','col_middle4_pad','col_ring4_pad','col_pinky4_pad','col_thumb4_pad']; pids=[m.geom(n).id for n in pad_names]
def ctrl_q(c): return np.array([c[0],c[1],c[2],c[2], 0,c[4],c[5],c[5], 0,c[7],c[8],c[8], -c[0],c[10],c[11],c[11], c[12],c[13],c[14],c[14]],float)
rng=np.random.default_rng(4242); cx,cy,cz=0.036,0.090,0.050; out=[]; t0=time.time(); N=25000
for i in range(N):
 c=np.zeros(15)
 sp=float(rng.uniform(-30,30)); a=float(rng.uniform(5,55)); b=float(rng.uniform(20,100))
 c[0]=sp; c[1]=a; c[2]=b
 c[4]=a+float(rng.uniform(-12,12)); c[5]=b+float(rng.uniform(-14,14))
 c[7]=a+float(rng.uniform(-14,12)); c[8]=b+float(rng.uniform(-14,14))
 c[10]=a+float(rng.uniform(-12,12)); c[11]=b+float(rng.uniform(-14,14))
 c[12]=float(rng.uniform(-155,-55)); c[13]=float(rng.uniform(30,92)); c[14]=float(rng.uniform(20,100))
 d.qpos[:20]=np.deg2rad(ctrl_q(c)); mujoco.mj_forward(m,d); pads=np.array([d.geom_xpos[g] for g in pids]); rel=pads-np.array([cx,cy,cz]); dist=np.linalg.norm(rel,axis=1)
 for lo,hi,label in ((0.013,0.023,'hub'),):
  contact=(dist>=lo)&(dist<=hi)&(np.abs(rel[:,2])<=0.008); cnt=int(contact.sum())
  if cnt<2: continue
  idx=np.where(contact)[0]; ang=np.sort(np.arctan2(rel[idx,1],rel[idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi)
  if cov<0.4: continue
  # need opposing pads: angular span > 2.0 rad
  if ang.max()-ang.min()<2.1: continue
  out.append((float(cov),cnt,c.copy(),idx.tolist()))
out.sort(key=lambda t:-t[0]); print('hub candidates',len(out),'wall',round(time.time()-t0,1))
for cov,cnt,c,idx in out[:15]: print('cov',round(cov,2),'n',cnt,'pads',idx,'ctrl',[round(float(x),1) for x in c])
json.dump([{'coverage':round(cov,3),'n':cnt,'pads':idx,'ctrl':[round(float(x),2) for x in c]} for cov,cnt,c,idx in out[:20]],open('experiments/p3_hub_ik.json','w'),indent=1)

