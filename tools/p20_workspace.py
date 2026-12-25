"""Kinematic workspace probe: where can the fixed CRAFT hand surround a 17T gear with pads?"""
import sys, numpy as np, mujoco, time
sys.path.insert(0,'.')
from simulation import scene as S
m=S.load_model('p15',dt=0.001,retractable_pin=True); d=mujoco.MjData(m)
rng=np.random.default_rng(42)
jn={mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_JOINT,j):j for j in range(m.njnt)}
pad_names=['col_index4_pad','col_middle4_pad','col_ring4_pad','col_pinky4_pad','col_thumb4_pad']
pad_radii=np.array([0.008,0.008,0.008,0.008,0.0092])
pids=[m.geom(n).id for n in pad_names]
N=6000
qs=np.zeros((N,20))
for i in range(N):
    # index 0..3: spread, a, b ; middle 4..7 ; ring 8..11 ; pinky 12..15 ; thumb 16..19
    q=np.zeros(20)
    for fi, (lo_a,hi_a) in enumerate([(0,120),(0,90),(0,90),(0,90)]):
        q[fi*4]=np.deg2rad(rng.uniform(-35,35))
        q[fi*4+1]=np.deg2rad(rng.uniform(lo_a,hi_a))
        b=np.deg2rad(rng.uniform(0,110)); q[fi*4+2]=b; q[fi*4+3]=b
    q[16]=np.deg2rad(rng.uniform(-170,0)); q[17]=np.deg2rad(rng.uniform(0,90)); b=np.deg2rad(rng.uniform(0,110)); q[18]=b; q[19]=b
    qs[i]=q
pads=np.zeros((N,5,3))
for i in range(N):
    d.qpos[:20]=qs[i]; mujoco.mj_forward(m,d)
    for k,g in enumerate(pids): pads[i,k]=d.geom_xpos[g]
np.save('captures/p15_workspace_pads.npy',pads)
print('pads bounds x',pads[:,:,0].min()*1000,pads[:,:,0].max()*1000,'y',pads[:,:,1].min()*1000,pads[:,:,1].max()*1000,'z',pads[:,:,2].min()*1000,pads[:,:,2].max()*1000)
# evaluate grid
xs=np.arange(-0.02,0.076,0.004); ys=np.arange(0.040,0.126,0.004); z=0.036
best=np.zeros((len(ys),len(xs))); bestcov=np.zeros_like(best)
for iy,cy in enumerate(ys):
  for ix,cx in enumerate(xs):
    rel=pads-np.array([cx,cy,z])
    dist=np.linalg.norm(rel,axis=2)  # N,5
    contact=((dist>=0.024)&(dist<=0.0305)&(np.abs(rel[:,:,2])<=0.006))
    # require at least 3 pads; angular spread
    cnt=contact.sum(axis=1)
    angles=np.arctan2(rel[:,:,1],rel[:,:,0])
    # best config: count + coverage (max gap among contacting angles)
    order=np.argsort(-cnt); good=np.where(cnt>=3)[0]
    best_cov=0; best_cnt=0
    for i in good[:2000]:
        idx=np.where(contact[i])[0]; ang=np.sort(angles[i,idx]); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); gap=gaps.max(); cov=1-gap/(2*np.pi)
        if cnt[i]>best_cnt or (cnt[i]==best_cnt and cov>best_cov): best_cnt=int(cnt[i]); best_cov=cov
    best[iy,ix]=best_cnt; bestcov[iy,ix]=best_cov
print('grid centers with >=3 pads:',int((best>=3).sum()),'of',best.size)
# print compact map: rows y descending, cols x
print('x(mm):', [int(round(x*1000)) for x in xs])
for iy in range(len(ys)-1,-1,-1):
    row=''.join(str(int(best[iy,ix])) if best[iy,ix]>=1 else '.' for ix in range(len(xs)))
    covs=''.join(str(int(round(bestcov[iy,ix]*9))) if bestcov[iy,ix]>0.35 else ' ' for ix in range(len(xs)))
    print(f'y={ys[iy]*1000:5.0f}: {row}  cov {covs}')
