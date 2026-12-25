from pathlib import Path
import csv, json, shutil, hashlib
from datetime import datetime, timezone, timedelta
ROOT=Path('.').resolve(); R=ROOT/'reports'/'p3_r4'; E=R/'experiments'
for f in (ROOT/'docs').glob('P3_R4*.md'): shutil.copy2(f,R/f.name)
for f in (ROOT/'tools').glob('p3r4_*.py'): shutil.copy2(f,E/f.name)
for f in (R/'figures').glob('*.png'): shutil.copy2(f,R/'screenshots'/f.name)
# telemetry CSV for diametric screen
d=json.load(open(E/'diametric_screen.json',encoding='utf-8'))
cols=['ci','layout','N2_x','N2_y','B_ang','z_mm','pads','sep_deg','coverage','grasp_z','grasp_tilt','grasp_hand','retr_x','retr_y','retr_z','retr_tilt','retr_hand','retr_nest','lift_x','lift_y','lift_z','lift_tilt','lift_hand','lift_nest','ok']
with (R/'telemetry'/'diametric_screen_75.csv').open('w',newline='',encoding='utf-8') as fh:
 w=csv.writer(fh); w.writerow(cols)
 for r in d['results']:
  w.writerow([r['ci'],r['layout'],r['N2'][0],r['N2'][1],r['B_ang'],r['z_mm'],'/'.join(map(str,r['pads'])),r['sep_deg'],r['coverage'],*[round(x,2) for x in r['grasp']['p']],r['grasp']['tilt'],r['grasp']['hand'],*[round(x,2) for x in r['after_retract']['p']],r['after_retract']['tilt'],r['after_retract']['hand'],r['after_retract']['nest'],*[round(x,2) for x in r['lift']['p']],r['lift']['tilt'],r['lift']['hand'],r['lift']['nest'],r['ok']])
# baseline snapshot
files=['release/Bionic-Hand-Lab-v0.3.0-p2.zip','reports/p3_continuation/release/Bionic-Hand-Lab-v0.3.0-p3r2-blocked.zip','experiments/p2_formal_20.json','experiments/p2_failures.json','runs/latest_p2.json','docs/P3_R1_GRASP_FEASIBILITY_REPORT.md','docs/P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md','tests/test_p3.py','simulation/scene.py']
b={'captured_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),'files':{}}
for f in files:
 p=ROOT/f
 if p.exists(): b['files'][f]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
(R/'baseline'/'r4_baseline_hashes.json').write_text(json.dumps(b,indent=1),encoding='utf-8')
print('copied reports',len(list(R.glob('P3_R4*.md'))),'scripts',len(list(E.glob('p3r4_*.py'))))
