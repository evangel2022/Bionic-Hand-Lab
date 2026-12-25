import sys, numpy as np, math, time
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p2_lower_search as L
from simulation import scene as S
t0=time.time(); m,d,ids,gid,base,q,v,c,t=L.target_snapshot(); rng=np.random.default_rng(7)
res=[]; N=320
for i in range(N):
    # random deltas; thumb/ring biased larger, others smaller
    tg=list(base)
    for j in range(12):
        if rng.random()<0.45: tg[j]=float(np.clip(base[j]+rng.uniform(-18,18), -45 if j%3==0 else (0 if j%3==1 else 0), 45 if j%3==0 else (120 if j%3==1 else 110)))
    for j in range(12,15):
        if rng.random()<0.75:
            lim=(-170,0) if j==12 else ((0,90) if j==13 else (0,110))
            tg[j]=float(np.clip(base[j]+rng.uniform(-30,30),lim[0],lim[1]))
    try:
        r=L.run_candidate(m,d,ids,gid,base,q,v,c,t,tg,ramp_s=0.7,hold_s=0.7)
        r['i']=i
        res.append(r)
    except Exception as e: pass
flat=[r for r in res if r['hand']>=10 and r['p2']==0 and r['nest']==0 and r['tilt']<20]
flat.sort(key=lambda r:r['tilt'])
print('flat candidates',len(flat))
for r in flat[:15]: print('tilt',r['tilt'],'z',r['z'],'offA',r['offA'],'hand',r['hand'],'F',r['handF'],'end',r['end'],'target',r['target'])
# best tradeoff tilt + offset with hand>=8
ok=[r for r in res if r['hand']>=8 and r['p2']==0 and r['nest']==0 and r['z']>33]
ok.sort(key=lambda r:r['tilt']+r['offA']*2)
print('best tilt+off:',[(round(r['tilt'],1),round(r['z'],1),round(r['offA'],1),r['hand'],round(r['handF'],1),r['end']) for r in ok[:12]])
print('N',len(res),'wall',round(time.time()-t0,1))
