import json, sys
sys.path.insert(0,'.')
from datetime import datetime, timezone, timedelta
doc={
 'schema':'bhl.p3_angle_sensitivity.v1','created_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),
 'purpose':'Check whether moving shaft B from 20 deg to 3 deg (both 48.000 mm from A) makes the 31T lift land near B. It did not; the 31T grasp/lift also diverged despite no change to the grasp targets, showing extreme sensitivity.',
 'setup':'same C2 grip, same home->close->pin2 retract->lift sequence; only P3_ANGLE changed (affects gear A yaw, shaft B/stage B positions; no effect on nest2/gear2 geometry).',
 'results':{
  'B_angle_20deg':{'B_xy_mm':[57.204,84.516],'grasp_tilt_deg':13.3,'after_retract_z_mm':51.73,'after_retract_tilt_deg':9.41,'lift_xyz_mm':[53.66,70.29,60.26],'lift_tilt_deg':11.76,'hand_contacts':12,'note':'repeatable across 3 fresh runs in that model build; 3.5 mm left / 14.2 mm behind B'},
  'B_angle_3deg':{'B_xy_mm':[60.034,70.612],'lift_xyz_mm':[20.85,75.19,60.82],'lift_tilt_deg':25.45,'hand_contacts':39,'note':'diverged (gear carried left/up, tilt 25.5 deg) though grasp targets/sequence identical; not near B'},
 },
 'conclusion':'31T grasp is not robust: tiny unrelated model changes lead to different lift outcomes (tilt 11.8 vs 25.5 deg; x 53.7 vs 20.9 mm). Do not claim a P3 grasp. Reverted to documented B angle 20 deg; P3 remains NOT ACHIEVED.',
}
open('experiments/p3_angle_sensitivity.json','w',encoding='utf-8').write(json.dumps(doc,ensure_ascii=False,indent=2))
print('wrote',len(json.dumps(doc)))
