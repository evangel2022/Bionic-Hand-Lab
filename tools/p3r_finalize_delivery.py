from pathlib import Path
import csv, json, shutil
from datetime import datetime, timezone, timedelta
R=Path('reports/p3_continuation'); E=R/'experiments'
# dynamic screen CSV
ml=json.load(open(E/'multi_layout_screen.json',encoding='utf-8'))
cols=['layout','N2_x','N2_y','B_angle_deg','B_x','B_y','dB_mm','candidate','coverage','pads','grasp_x','grasp_y','grasp_z','grasp_tilt','grasp_hand','grasp_pin_up','retract_x','retract_y','retract_z','retract_tilt','retract_hand','retract_nest','lift_x','lift_y','lift_z','lift_tilt','lift_hand','lift_nest','loose_ok']
with (R/'telemetry'/'dynamic_screen_71.csv').open('w',newline='',encoding='utf-8') as fh:
 w=csv.writer(fh); w.writerow(cols)
 for r in ml:
  w.writerow([r['layout'],r['N2'][0],r['N2'][1],r['B_ang'],r['B'][0],r['B'][1],r['dB_mm'],r['i'],r['coverage'],r['pads'],*[round(x,2) for x in r['grasp']['p']],r['grasp']['tilt'],r['grasp']['hand'],r['grasp']['up'],*[round(x,2) for x in r['after_retract']['p']],r['after_retract']['tilt'],r['after_retract']['hand'],r['after_retract']['nest'],*[round(x,2) for x in r['lift']['p']],r['lift']['tilt'],r['lift']['hand'],r['lift']['nest'],r['ok']])
# copy reports into delivery dir
for f in Path('docs').glob('P3_*.md'):
 shutil.copy2(f,R/f.name)
# screenshots copies of figures
for f in (R/'figures').glob('*.png'): shutil.copy2(f,R/'screenshots'/f.name)
# baseline reference copy of p2 baseline hashes
(R/'videos'/'README.md').write_text('# P3 videos — not produced\n\nNo P3 assembly video was produced: R1/R2 concluded INFEASIBLE_WITH_CURRENT_HARDWARE and R3 was not executed. No P3 UI mode exists. The preserved P2 demo video remains at `docs/media/p2-demo.mp4`; R1/R2 figures are data visualisations under `../figures/` and `../screenshots/`.\n',encoding='utf-8')
print('telemetry rows',len(ml),'reports copied',len(list(R.glob('P3_*.md'))))
