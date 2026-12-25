"""Find a physically settled static 31T grasp at N2=(36,90) with pin present; save qpos for animation."""
import sys, math, json, numpy as np, mujoco
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import p3_grasp_search as G
from simulation import scene as S
ml=json.load(open('reports/p3_continuation/experiments/multi_layout_screen.json')); A=S.P2_SHAFT_XY
# pick candidates from layouts near N2 (36,90) plus diametric layout 6 (34,96)/7(28,96)
cands=[r for r in ml if (abs(r['N2'][0]-36)<1 and abs(r['N2'][1]-90)<1)]
print('layout0 candidates',len(cands))
out=[]
for ci,cd in enumerate(cands[:14]):
 nx,ny=cd['N2']; ang=cd['B_ang']; zc=cd.get('z_mm',50)/1000.0
 S.P3_NEST2_XY=(nx/1000,ny/1000); S.P3_ANGLE=math.radians(ang); S.P3_SHAFT_B_XY=(A[0]+.048*math.cos(S.P3_ANGLE),A[1]+.048*math.sin(S.P3_ANGLE)); S.P3_STAGE_B_PARK_X=S.P3_SHAFT_B_XY[0]+S.P3_STAGE_B_TRAVEL; S.P3_GEAR_A_YAW=S.P3_ANGLE; S.P3_GUIDE_WALL=False; S.P3_GUIDE_CAGE=False; S.P3_COLLAR=False
 m=S.load_model('p3',dt=.001,retractable_pin=True,assembly='p3'); S.setup_model(m); d=mujoco.MjData(m)
 ids=S.hand_actuator_ids(m); pa=S.pin_actuator_id(m); p2a=S.pin2_actuator_id(m); sb=S.p3_stage_actuator_id(m); qa=S.pin_qpos_adr(m); gid=m.body('handling2').id
 S.set_hand_ctrl(m,d,S.HAND_INIT); d.ctrl[pa]=-S.P15_PIN_TRAVEL; d.ctrl[p2a]=0; d.ctrl[sb]=0; S.set_motor(m,d,0,0); d.qpos[qa]=-S.P15_PIN_TRAVEL; mujoco.mj_forward(m,d)
 for _ in range(800): mujoco.mj_step(m,d)
 G.ramp(m,d,ids,G.HOME,1.0)
 for _ in range(500): mujoco.mj_step(m,d)
 G.ramp(m,d,ids,cd['ctrl'],1.0)
 for _ in range(700): mujoco.mj_step(m,d)
 st=G.stats(m,d,gid); qdeg=[round(float(x)*180/math.pi,2) for x in d.qpos[:20]]; ctrl=[round(float(x)*180/math.pi,2) for x in d.ctrl[ids]]
 rec={'i':ci,'layout':cd['layout'],'N2':cd['N2'],'B_ang':cd['B_ang'],'stats':st,'qpos_deg':qdeg,'ctrl_deg':ctrl,'ctrl_src':cd['ctrl']}
 out.append(rec); print(ci,'tilt',round(st['tilt'],2),'z',round(st['p'][2]*1000,1),'p',[round(x,1) for x in st['p'][:2]],'hand',st['hand'],'nest',st['nest'],'pin',st.get('pin'))
json.dump(out,open('animation/evidence/static_grasp_search.json','w'),indent=1)
