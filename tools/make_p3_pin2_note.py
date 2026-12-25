import json, sys
sys.path.insert(0,'.')
from datetime import datetime, timezone, timedelta
doc={
 'schema':'bhl.p3_pin2_sensitivity.v1','created_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),
 'purpose':'Test whether pin2 clearance/engagement explains the 31T lift chaos (same C2 grip, same 20 deg B layout).',
 'cases':[
  {'case':'r=2.9 mm, engagement 10 mm (baseline documented in p3_scene_attempts)','radial_clearance_mm':0.2,'home_tilt_deg':1.78,'grasp_tilt_deg':13.3,'after_retract':{'z_mm':51.73,'tilt_deg':9.41,'hand':19},'lift':{'xyz_mm':[53.66,70.29,60.26],'tilt_deg':11.76,'hand':12},'note':'repeatable 3/3 in that model build; still diverged when only B angle changed (see p3_angle_sensitivity.json)'},
  {'case':'r=2.8 mm, short 4 mm engagement','radial_clearance_mm':0.3,'home_tilt_deg':4.29,'grasp_tilt_deg':36.71,'after_retract':{'z_mm':56.81,'tilt_deg':32.3,'hand':33},'lift':{'xyz_mm':[39.54,62.6,64.54],'tilt_deg':23.06,'hand':29},'note':'less pin guidance at rest (tilt 4.3 deg) led to much worse grasp'},
  {'case':'r=2.7 mm, engagement 10 mm','radial_clearance_mm':0.5,'home_tilt_deg':3.28,'grasp_tilt_deg':8.83,'after_retract':{'z_mm':57.12,'tilt_deg':30.13,'hand':30},'lift':{'xyz_mm':[21.4,74.96,60.97],'tilt_deg':25.25,'hand':32},'note':'looser pin let gear tilt more during retract; lift carried far left'},
 ],
 'conclusion':'No tested pin2 clearance/engagement yields a robust flat 31T grasp/lift; outcomes are highly sensitive to grasp pose, pin geometry and even unrelated model changes. Reverted to baseline r=2.9 mm/10 mm, B angle 20 deg. P3 remains NOT ACHIEVED.',
}
open('experiments/p3_pin2_sensitivity.json','w',encoding='utf-8').write(json.dumps(doc,ensure_ascii=False,indent=2))
print('wrote')
