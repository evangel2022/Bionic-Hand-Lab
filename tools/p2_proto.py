"""P2 prototype: P1.5 transport to target, then lower/release gear onto P2 shaft/funnel."""
from __future__ import annotations
import sys, math, time
import numpy as np, mujoco
sys.path.insert(0,'.')
from simulation import scene as S

THUMB=(-100.0,90.0,70.0)
def gesture(a,b,spread=0.0,thumb=THUMB): return [spread,a,b, 0.0,a,b, 0.0,a,b, -spread,a,b, *thumb]
def ramp(m,d,ids,tgt,secs):
    s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp_pin(m,d,pa,target,secs):
    s0=float(d.ctrl[pa]); n=max(1,int(round(secs/m.opt.timestep)))
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[pa]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def contacts(m,d):
    gid=m.body('handling').id; out={'hand':0,'pin':0,'nest':0,'p2':0,'table':0,'handF':0.0,'p2F':0.0,'p2_names':set(),'hand_names':set()}
    for ci in range(d.ncon):
        c=d.contact[ci]; b1,b2=int(m.geom_bodyid[c.geom1]),int(m.geom_bodyid[c.geom2])
        if gid not in (b1,b2): continue
        other=c.geom2 if b1==gid else c.geom1; nm=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,other) or ''
        f=np.zeros(6); mujoco.mj_contactForce(m,d,ci,f); F=float(np.linalg.norm(f[:3]))
        if nm.startswith('col_'): out['hand']+=1; out['handF']+=F; out['hand_names'].add(nm)
        elif nm.startswith('p2_'): out['p2']+=1; out['p2F']+=F; out['p2_names'].add(nm)
        elif nm.startswith('locating_pin'): out['pin']+=1
        elif nm.startswith(('nest_ring','nest_pedestal','nest_pin')): out['nest']+=1
        elif nm=='table': out['table']+=1
    return out

def build():
    m=S.load_model('p2',dt=0.001,retractable_pin=True,assembly='p2'); S.setup_model(m); d=mujoco.MjData(m)
    ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m)
    S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0.0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
    for _ in range(900): mujoco.mj_step(m,d)
    return m,d,ids,pa

def to_target(verbose=True):
    m,d,ids,pa=build(); gid=m.body('handling').id; z0=float(d.xpos[gid][2]); p0=np.array(d.xpos[gid][:2])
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
    c=contacts(m,d); p=np.array(d.xpos[gid]); print('AT TARGET',np.round(p*1000,2),'lift',round((p[2]-z0)*1000,2),'contacts',c)
    return m,d,ids,pa,gid,z0,p0,tvec

def release_test(mode='init',secs=1.2,hold=1.5):
    m,d,ids,pa,gid,z0,p0,tvec=to_target(verbose=False)
    tgt = S.HAND_INIT if mode=='init' else (S.HAND_PRE if mode=='pre' else S.HAND_UNDER)
    # track during lowering
    n=int(secs/m.opt.timestep); s0=d.ctrl[ids].copy(); tt=np.deg2rad(np.asarray(tgt,float))
    rows=[]; first_shaft=None
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(tt-s0)*e; mujoco.mj_step(m,d)
        if k%50==0:
            c=contacts(m,d); p=np.array(d.xpos[gid]); rows.append(('lower',round(float(d.time),2),[round(float(v)*1000,1) for v in p],c['hand'],c['p2'],c['p2_names'],c['nest'],c['table']))
            if first_shaft is None and c['p2']>0: first_shaft=round(float(d.time),2)
    for k in range(int(hold/m.opt.timestep)):
        mujoco.mj_step(m,d)
        if k%100==0 or k==int(hold/m.opt.timestep)-1:
            c=contacts(m,d); p=np.array(d.xpos[gid]); rows.append(('settle',round(float(d.time),2),[round(float(v)*1000,1) for v in p],c['hand'],c['p2'],c['p2_names'],c['nest'],c['table']))
    c=contacts(m,d); p=np.array(d.xpos[gid]); ax,ay=S.P2_SHAFT_XY
    off=math.hypot(float(p[0])-ax,float(p[1])-ay)*1000; lift=(float(p[2])-z0)*1000
    tilt=2*math.degrees(math.acos(min(1,abs(float(d.xquat[gid][0])))))
    print(f'RELEASE {mode} secs={secs}: final={np.round(p*1000,2)} offA={off:.2f}mm lift={lift:.2f} z_center={p[2]*1000:.2f} tilt={tilt:.2f}deg p2contacts={c["p2"]} {c["p2_names"]} hand={c["hand"]} nest={c["nest"]} table={c["table"]} firstP2={first_shaft}')
    for r in rows[-5:]: print('  ',r)

if __name__=='__main__':
    t0=time.time()
    to_target()
    for mode,secs in [('init',1.2),('pre',1.2),('under',1.2),('init',2.0)]:
        try: release_test(mode,secs)
        except Exception as e: print('ERR',mode,e)
    print('wall',round(time.time()-t0,1))
