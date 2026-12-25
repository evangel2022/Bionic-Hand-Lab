"""P2 lower search: from P1.5 target-hold snapshot, find finger targets that lower the gear while holding."""
import sys, math, numpy as np, mujoco, time
sys.path.insert(0,'.')
from simulation import scene as S
TH=(-100.0,90.0,70.0)
def gesture(a,b,spread=0.0,thumb=TH): return [spread,a,b, 0.0,a,b, 0.0,a,b, -spread,a,b, *thumb]
def ramp(m,d,ids,tgt,secs):
    s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp_pin(m,d,pa,target,secs):
    s0=float(d.ctrl[pa]); n=max(1,int(round(secs/m.opt.timestep)))
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[pa]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def fam(m,d):
    gid=m.body('handling').id; out={'hand':0,'pin':0,'nest':0,'p2':0,'table':0,'handF':0.0,'p2F':0.0,'p2names':set()}
    for ci in range(d.ncon):
        c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
        if gid not in (b1,b2): continue
        other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
        f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); F=float(np.linalg.norm(f[:3]))
        if nm.startswith('col_'): out['hand']+=1; out['handF']+=F
        elif nm.startswith('p2_'): out['p2']+=1; out['p2F']+=F; out['p2names'].add(nm)
        elif nm.startswith('locating_pin'): out['pin']+=1
        elif nm.startswith(('nest_ring','nest_pedestal','nest_pin')): out['nest']+=1
        elif nm=='table': out['table']+=1
    return out

def target_snapshot():
    m=S.load_model('p2',dt=.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m)
    ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); gid=m.body('handling').id
    S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0.0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
    for _ in range(900): mujoco.mj_step(m,d)
    ramp(m,d,ids,S.HAND_PRE,0.9); ramp(m,d,ids,S.HAND_UNDER,0.9); ramp(m,d,ids,gesture(22,55),0.8)
    for _ in range(350): mujoco.mj_step(m,d)
    ramp_pin(m,d,pa,-S.P15_PIN_TRAVEL,0.7)
    for _ in range(260): mujoco.mj_step(m,d)
    ramp(m,d,ids,gesture(12,84),0.9)
    for _ in range(800): mujoco.mj_step(m,d)
    tvec=gesture(12,84); tvec[8]=90.0; ramp(m,d,ids,tvec,0.55)
    for _ in range(210): mujoco.mj_step(m,d)
    tvec[7]=18.0; ramp(m,d,ids,tvec,0.55)
    for _ in range(210): mujoco.mj_step(m,d)
    tvec[8]=94.0; ramp(m,d,ids,tvec,0.55)
    for _ in range(350): mujoco.mj_step(m,d)
    base=list(tvec); q=d.qpos.copy(); v=d.qvel.copy(); c=d.ctrl.copy(); t=float(d.time); p=np.array(d.xpos[gid])
    print('target snapshot pos',np.round(p*1000,2),'contacts',fam(m,d)); return m,d,ids,gid,base,q,v,c,t

def run_candidate(m,d,ids,gid,base,q,v,c,t,target,ramp_s=0.9,hold_s=1.0,verbose=False):
    dd=mujoco.MjData(m); dd.qpos[:]=q; dd.qvel[:]=v; dd.ctrl[:]=c; dd.time=t; mujoco.mj_forward(m,dd)
    ramp(m,dd,ids,target,ramp_s)
    for _ in range(int(hold_s/m.opt.timestep)): mujoco.mj_step(m,dd)
    f=fam(m,dd); p=np.array(dd.xpos[gid]); ax,ay=S.P2_SHAFT_XY
    off=float(np.hypot(p[0]-ax,p[1]-ay)*1000); z=float(p[2]*1000); tilt=2*math.degrees(math.acos(min(1,abs(float(dd.xquat[gid][0])))))
    return dict(end=[round(float(x)*1000,2) for x in p],z=round(z,2),offA=round(off,2),tilt=round(tilt,1),hand=f['hand'],handF=round(f['handF'],2),p2=f['p2'],p2names=sorted(f['p2names']),nest=f['nest'],table=f['table'],target=[round(float(x),1) for x in target])

if __name__=='__main__':
    t0=time.time(); m,d,ids,gid,base,q,v,c,t=target_snapshot(); res=[]
    trials=[]
    # coordinate changes on ring [6,7,8] and thumb [12,13,14]
    for idx,vals,label in [(6,(-8,-4,4,8,12),'rs'),(7,(8,12,14,16,20,22,24,28),'ra'),(8,(72,76,80,84,88,90,92,98,102,106),'rb'),(12,(-112,-108,-104,-96,-92,-88),'mcp'),(13,(74,78,82,86,88,90),'t2'),(14,(52,58,62,66,70,74,78,84,90),'t3')]:
        for val in vals:
            if abs(val-base[idx])<1e-9: continue
            vv=base.copy(); vv[idx]=val; trials.append((f'{label}={val}',vv))
    # also open all fingers progressively (lower curl)
    for a in (16,20,24,28): 
        vv=base.copy(); vv[4]=a; vv[10]=a; trials.append((f'ring&mid_a={a}',vv))
    for name,tg in trials:
        try:
            r=run_candidate(m,d,ids,gid,base,q,v,c,t,tg); r['name']=name; res.append(r)
        except Exception as e: print('ERR',name,repr(e)[:90])
    res.sort(key=lambda r:(r['z']<33.5 and r['z']>27, r['hand']>=3, -r['offA']))
    print('=== candidates with lowered z (27-34mm) and holding ===')
    for r in res:
        if 26<r['z']<34 and r['hand']>=3 and r['nest']==0:
            print(r['name'],'z',r['z'],'offA',r['offA'],'tilt',r['tilt'],'hand',r['hand'],'F',r['handF'],'p2',r['p2'],r['p2names'],'end',r['end'])
    print('=== best by low z with hand>=3 ===')
    low=[r for r in res if r['hand']>=3 and r['nest']==0]
    low.sort(key=lambda r:(r['offA'], r['z']))
    for r in low[:15]: print(r['name'],'z',r['z'],'offA',r['offA'],'hand',r['hand'],'F',r['handF'],'p2',r['p2'],r['p2names'],'end',r['end'])
    print('trials',len(res),'wall',round(time.time()-t0,1))
