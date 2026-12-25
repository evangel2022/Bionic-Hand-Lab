import sys, numpy as np, math, mujoco, time
sys.path.insert(0,'.')
from simulation import scene as S
TH=(-100.,90.,70.)
def gesture(a,b,spread=0.,thumb=TH): return [spread,a,b, 0.,a,b, 0.,a,b, -spread,a,b, *thumb]
def ramp(m,d,ids,tgt,secs):
    s0=d.ctrl[ids].copy(); t=np.deg2rad(np.asarray(tgt,float)); n=max(1,int(round(secs/m.opt.timestep)))
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[ids]=s0+(t-s0)*e; mujoco.mj_step(m,d)
def ramp_pin(m,d,pa,target,secs):
    s0=float(d.ctrl[pa]); n=max(1,int(round(secs/m.opt.timestep)))
    for k in range(n):
        e=.5-.5*math.cos(math.pi*min(1,(k+1)/max(1,int(.65*n)))); d.ctrl[pa]=s0+(target-s0)*e; mujoco.mj_step(m,d)
def tilt(d,gid):
    q=d.xquat[gid]; return 2*math.degrees(math.acos(min(1,abs(float(q[0])))))
for lt in [(18,78),(18,76),(12,80),(12,84),(10,84),(18,80),(16,80),(14,80),(18,74),(20,76)]:
    m=S.load_model('p15',dt=.001,retractable_pin=True); S.setup_model(m); d=mujoco.MjData(m); ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); gid=m.body('handling').id
    S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=0; S.set_motor(m,d,0,0); mujoco.mj_forward(m,d)
    for _ in range(900): mujoco.mj_step(m,d)
    z0=float(d.xpos[gid][2])
    ramp(m,d,ids,S.HAND_PRE,.9); ramp(m,d,ids,S.HAND_UNDER,.9); ramp(m,d,ids,gesture(22,55),.8)
    for _ in range(350): mujoco.mj_step(m,d)
    ramp_pin(m,d,pa,-S.P15_PIN_TRAVEL,.7)
    for _ in range(260): mujoco.mj_step(m,d)
    ramp(m,d,ids,gesture(*lt),.9)
    rows=[]
    for k in range(1000):
        mujoco.mj_step(m,d)
        if k%100==99:
            p=np.array(d.xpos[gid]); hc=sum(1 for ci in range(d.ncon) if gid in (int(m.geom_bodyid[d.contact[ci].geom1]),int(m.geom_bodyid[d.contact[ci].geom2])))
            rows.append((round(float(d.time),1),round(tilt(d,gid),1),round((float(p[2])-z0)*1000,1),[round(float(v)*1000,1) for v in p],hc))
    print('lift',lt,'final',rows[-1],'tilt range',min(r[1] for r in rows),max(r[1] for r in rows),'peakLift',max(r[2] for r in rows),'minhc',min(r[4] for r in rows))
