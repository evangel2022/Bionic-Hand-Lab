"""P3-R1.1 systematic workspace map for 31T rim / hub grasps (kinematic pad-centre screening, all configs retained)."""
import sys, json, time
from pathlib import Path
import numpy as np, mujoco
sys.path.insert(0,'.')
from simulation import scene as S
OUT=Path('reports/p3_continuation/experiments'); OUT.mkdir(parents=True,exist_ok=True)
m=S.load_model('p15',dt=.001,retractable_pin=True); d=mujoco.MjData(m)
pads_names=['col_index4_pad','col_middle4_pad','col_ring4_pad','col_pinky4_pad','col_thumb4_pad']; pids=[m.geom(n).id for n in pads_names]
def ctrl_q(c): return np.array([c[0],c[1],c[2],c[2], 0,c[4],c[5],c[5], 0,c[7],c[8],c[8], -c[0],c[10],c[11],c[11], c[12],c[13],c[14],c[14]],float)
rng=np.random.default_rng(31415); N=15000; pads=np.zeros((N,5,3)); ctrls=np.zeros((N,15)); t0=time.time()
for i in range(N):
 c=np.zeros(15)
 sp=float(rng.uniform(-35,35)); a=float(rng.uniform(0,55)); b=float(rng.uniform(20,100))
 c[0]=sp; c[1]=a; c[2]=b
 c[4]=a+float(rng.uniform(-14,14)); c[5]=b+float(rng.uniform(-16,16))
 c[7]=a+float(rng.uniform(-16,14)); c[8]=b+float(rng.uniform(-16,16))
 c[10]=a+float(rng.uniform(-14,14)); c[11]=b+float(rng.uniform(-16,16))
 c[12]=float(rng.uniform(-160,-50)); c[13]=float(rng.uniform(25,92)); c[14]=float(rng.uniform(15,105))
 ctrls[i]=c; d.qpos[:20]=np.deg2rad(ctrl_q(c)); mujoco.mj_kinematics(m,d)
 for k,g in enumerate(pids): pads[i,k]=d.geom_xpos[g]
np.save(OUT/'workspace31_pads.npy',pads); np.save(OUT/'workspace31_ctrls.npy',ctrls)
print('sampled',N,'wall',round(time.time()-t0,1))
def best_for(center,lo,hi,dz=0.008,minpads=3):
 rel=pads-np.array(center); dist=np.linalg.norm(rel,axis=2); contact=(dist>=lo)&(dist<=hi)&(np.abs(rel[:,:,2])<=dz); cnt=contact.sum(axis=1); good=np.where(cnt>=minpads)[0]
 if len(good)==0: return None
 # evaluate up to 400 candidates with highest count
 good=good[np.argsort(-cnt[good])][:400]; best=None
 for i in good:
  idx=np.where(contact[i])[0]; ang=np.sort(np.arctan2(rel[i,idx,1],rel[i,idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi)
  span=float(ang.max()-ang.min())
  nonthumb=len(set(idx.tolist())&{0,1,2,3})
  zspread=float(rel[i,idx,2].max()-rel[i,idx,2].min())
  score=cov+0.02*len(idx)-0.35*zspread
  if best is None or score>best['score']: best={'score':float(score),'coverage':float(cov),'npad':int(len(idx)),'pads':idx.tolist(),'span':span,'nonthumb':nonthumb,'zspread':zspread,'ctrl':[round(float(x),2) for x in ctrls[i]],'i':int(i)}
 return best
xs=list(range(-16,64,4)); ys=list(range(52,122,4))
out={'rim_z45':{},'rim_z50':{},'hub_z50':{}}
for (key,zc,lo,hi) in [('rim_z45',0.045,0.037,0.046),('rim_z50',0.050,0.037,0.046),('hub_z50',0.050,0.014,0.023)]:
 for x in xs:
  for y in ys:
   b=best_for((x/1000,y/1000,zc),lo,hi,minpads=2 if key.startswith('hub') else 3)
   if b and ((key.startswith('hub') and b['coverage']>=0.4) or (key.startswith('rim') and b['coverage']>=0.55)):
    out[key][f'{x},{y}']=b
 print(key,'centers',len(out[key]))
print('wall total',round(time.time()-t0,1))
json.dump({'schema':'bhl.p3r1_workspace.v1','samples':N,'seed':31415,'grid':{'x':xs,'y':ys},'centers':out},open(OUT/'workspace31_map.json','w'),indent=1)
for key in out:
 arr=[(v['coverage'],v['npad'],k,v['ctrl']) for k,v in out[key].items()]
 arr.sort(reverse=True); print('TOP',key)
 for a in arr[:12]: print(' ',round(a[0],2),a[1],a[2],a[3])
