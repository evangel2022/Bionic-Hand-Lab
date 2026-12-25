from pathlib import Path
import shutil, json, csv, hashlib
from datetime import datetime, timezone, timedelta
ROOT=Path('.').resolve(); R=ROOT/'reports'/'p3_animation'; AN=ROOT/'animation'
for f in (ROOT/'docs').glob('P3_ANIMATION_*.md'): shutil.copy2(f,R/f.name)
shutil.copy2(AN/'README.md',R/'ANIMATION_README.md')
(R/'evidence').mkdir(exist_ok=True)
for f in (AN/'evidence').glob('*'):
 if f.is_file(): shutil.copy2(f,R/'evidence'/f.name)
(R/'tools').mkdir(exist_ok=True)
for f in (AN/'tools').glob('*'):
 if f.is_file() and f.suffix in ('.py','.mjs'): shutil.copy2(f,R/'tools'/f.name)
# telemetry CSVs from choreography via node
