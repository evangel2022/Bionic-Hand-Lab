import sys, json
sys.path.insert(0,'.')
from pathlib import Path
from datetime import datetime, timezone, timedelta
from simulation import scene as S
rim=json.load(open('experiments/p3_grasp_search.json',encoding='utf-8'))
hub=json.load(open('experiments/p3_hub_dyn.json',encoding='utf-8'))
ik=json.load(open('experiments/p3_grasp_ik.json',encoding='utf-8'))
hik=json.load(open('experiments/p3_hub_ik.json',encoding='utf-8'))
doc={
 'schema':'bhl.p3_scene_attempts.v1','created_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),
 'status':'EXPERIMENTAL_NOT_ACHIEVED','verdict':'P3 NOT ACHIEVED',
 'purpose':'P3.1 exploratory implementation: second (31T) gear, elevated second nest/pin, shaft B exactly 48.000 mm from A, horizontal stage B, and 31T grasp/lift screening. No validated two-gear assembly, phase alignment or locking.',
 'scene_support':{
  'assembly_flag':'p3/p4 (experimental; P2 and P1.5 models unchanged; P2 regression hash matches formal)',
  'shaft_A_xy_mm':[12.1,68.1],'shaft_B_xy_mm':[round(v*1000,3) for v in S.P3_SHAFT_B_XY],
  'A_B_distance_mm':round(48.0,3),'line_of_centres_deg':20.0,
  'nest2_xy_mm':[36.0,90.0],'gear2_rest_center_z_mm':50.0,'nest2_ring_top_mm':43.0,
  'elevation_reason':'31T (Ø66 mm) cannot sit in-plane near seated 17T at A (tip radii sum 52 mm > any reachable 31T-center distance ~46 mm); nest2 is elevated so gear2 bottom=43 mm clears gear A top~34 mm by 9 mm.',
  'pin2':{'radius_mm':2.9,'travel_mm':12.0,'extended_top_mm':53.0,'retracted_top_mm':41.0,'bore_mm':6.2,'radial_clearance_mm':0.2},
  'stage_B':{'park_x_mm':round(S.P3_STAGE_B_PARK_X*1000,2),'travel_mm':42.0,'seat_top_mm':20.0,'shaft_diameter_mm':6.0,'shaft_top_mm':28.5,'engagement_mm':8.5},
  'handling_gear_A':'free 17T on shaft A seat (z=0.027); fixed P2-style A seat/shaft; P1.5 pin initially retracted; no stage A',
  'handling2':'free 31T (0.0456 kg) at nest2, z=0.050',
 },
 'attempts':{
  'rim_ik_strict':{'samples':30000,'candidates':len(ik),'criterion':'pads in 36-46 mm rim annulus, |dz|<=10 mm, >=3 pads, coverage>=0.55','dynamic_screened':0,'note':'2 candidates (pads middle/pinky/thumb, low-curl open hand) but dynamic tests gave large tilt/ejection.'},
  'rim_ik_broad_dynamic':{'samples':12000,'ik_candidates':len(rim),'dynamic_screened':len(rim),'criterion':'coverage>=0.40, >=2 non-thumb pads; home open_low -> close 1.0s -> pin2 retract 0.8s -> lift curl 0.8s','ok':sum(1 for x in rim if x['ok']),
    'best_single_run':{'candidate':1,'grasp_tilt_deg':13.3,'after_retract_z_mm':51.73,'after_retract_tilt_deg':9.41,'after_retract_hand_contacts':19,'lift_z_mm':59.7,'lift_tilt_deg':10.86,'lift_hand_contacts':12},
    'replication':'same candidate C2 in a separate run gave after-retract z=57.19 mm tilt=30.68 deg and lift z=60.88 mm tilt=25.11 deg — not repeatable/robust; not accepted as a validated grasp.'},
  'hub_ik':{'samples':25000,'candidates':len(hik),'criterion':'pads around hub annulus 13-23 mm, >=2 opposing pads, coverage>=0.40','dynamic_screened':len(hub),'ok':sum(1 for x in hub if x['ok']),'note':'grasp tilts 7-34 deg; 0/16 met all lift/free/tilt criteria.'},
 },
 'conclusion':'31T rim/hub grasps are at the edge of the fixed CRAFT hand workspace and were not robust: pin2 retraction frequently jammed/tipped or ejected the gear; no reliable free lift, transport to B, insertion, seating, release, phase alignment or locking. P3 remains NOT ACHIEVED. No P3 production run, formal 20/20, faults or UI mode exist.',
 'known_defects_to_fix_if_continuing':['grasp flatness/repeatability for 31T','pin2 retraction with 0.2 mm clearance & 9.4 deg grasp tilt (binding)','transport 21.9 mm from N2 to B and lowering 32.7 mm into mesh','17T/31T phase alignment at 48 mm, tooth collision during lowering','keep gear A seated/vertical while gear2 is handled','lock/retention; 20/20 and fault study; P4 hand drive'],
 'files':['simulation/scene.py (p3/p4 experimental block)','tools/p3_grasp_ik.py','tools/p3_grasp_search.py','tools/p3_hub_ik.py','tools/p3_hub_dyn.py','experiments/p3_grasp_ik.json','experiments/p3_grasp_search.json','experiments/p3_hub_ik.json','experiments/p3_hub_dyn.json'],
}
Path('experiments/p3_scene_attempts.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8')
print('wrote p3_scene_attempts.json',len(json.dumps(doc)))

