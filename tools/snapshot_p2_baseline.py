from pathlib import Path
import hashlib, json
from datetime import datetime, timezone, timedelta
root=Path('.')
files=['release/Bionic-Hand-Lab-v0.3.0-p2.zip','experiments/p2_formal_20.json','experiments/p2_failures.json','experiments/p2_geometry.json','runs/latest_p2.json','runs/latest_p15.json','docs/P2_REPORT.md','docs/P1_5_REPORT.md','docs/V1_1_FINAL_ACCEPTANCE.md','simulation/p2.py','simulation/p15.py','tests/test_p2.py','tests/test_p15.py','web/dist/index.html']
doc={'captured_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),'files':{}}
for f in files:
 p=root/f
 if p.exists(): doc['files'][f]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
Path('reports/p3_continuation/baseline/p2_baseline_hashes.json').write_text(json.dumps(doc,indent=2),encoding='utf-8')
print(json.dumps(doc,indent=1)[:900])
