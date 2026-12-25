"""Build independent P3-R1/R2 release candidate under reports/p3_continuation/release; preserve P2 release untouched."""
from pathlib import Path
import hashlib, json, os, shutil, stat, time
from datetime import datetime, timezone, timedelta
ROOT=Path('.').resolve(); R=ROOT/'reports'/'p3_continuation'; REL=R/'release'
PKG='Bionic-Hand-Lab-v0.3.0-p3r2-blocked'; PD=REL/PKG; ZIP=REL/(PKG+'.zip')
def ign(src,names):
 p=Path(src).resolve(); out=set()
 for n in names:
  if n in {'.git','.venv','captures','__pycache__','.pytest_cache','node_modules','.DS_Store','screenshots'} or n.endswith('.pyc'): out.add(n)
  if p==ROOT and n in {'release','reports'}: 
   # keep reports/p3_continuation; skip root release only; root reports handled below by allowing reports
   if n=='release': out.add(n)
  if p==R/'release': out.add(n)
  if p==ROOT/'web' and (n in {'node_modules','screenshots'} or n.startswith('tmp_')): out.add(n)
 return out
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for c in iter(lambda:f.read(1<<20),b''): h.update(c)
 return h.hexdigest()
def main():
 t0=time.time(); REL.mkdir(parents=True,exist_ok=True)
 if PD.exists():
  def err(f,p,e): os.chmod(p,stat.S_IWRITE); f(p)
  shutil.rmtree(PD,onexc=err)
 if ZIP.exists(): ZIP.unlink()
 # copy root content excluding root release and excluded dirs; reports stays but ignore release
 shutil.copytree(ROOT,PD,ignore=ign)
 files=sorted(p for p in PD.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
 lines=[f'{sha(p)}  {p.relative_to(PD).as_posix()}' for p in files]
 (PD/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 shutil.make_archive(str(REL/PKG),'zip',root_dir=str(REL),base_dir=PKG)
 zh=sha(ZIP); zs=ZIP.stat().st_size
 (REL/'SHA256SUMS.txt').write_text(f'{zh}  {ZIP.name}\n',encoding='utf-8')
 readme=f'''# P3-R1/R2 continuation release candidate — v0.3.0-p3r2-blocked

**Author:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Status:** local release candidate only. No git commit, tag, push, GitHub Release or public upload. P2 original release is preserved separately and untouched.

## Verdict

**P3 BLOCKED** — P3-R1/R2 `INFEASIBLE_WITH_CURRENT_HARDWARE`; P3-R3 NOT EXECUTED. P1.5 PASS, P2 PASS (preserved), P4 NOT EXECUTED, full V1.1 FAIL, project PARTIAL.

## Package

- `{ZIP.name}` — {zs/1024/1024:.1f} MiB, SHA-256 `{zh}`
- unpacked tree `{PKG}/` (includes `SHA256SUMS.txt` for every file)
- The previous P2 release `Bionic-Hand-Lab-v0.3.0-p2.zip` (SHA-256 `f1c63054b1b98c5a58a46c470f7cfa5f682e2db758cb132b8b25307c9a7dd49a`) is NOT included in this archive and remains untouched in the repository `release/` directory.

## Contents

- P3 reports: `docs/P3_R1_GRASP_FEASIBILITY_REPORT.md`, `P3_R2_FIXTURE_GRASP_OPTIMIZATION_REPORT.md`, `P3_R3_ASSEMBLY_REPORT.md` (not executed), `P3_FINAL_ACCEPTANCE_REPORT.md`, test matrix, failure analysis, asset audit.
- Delivery dir: `reports/p3_continuation/` (reports copies, experiments, telemetry, figures, baseline, README). Release zip itself is not recursively included.
- Preserved P1.5/P2 work: simulation, tests (67), runs, experiments, docs/media, assets, frozen four-mode UI (`web/dist`).
- Python `.venv` and `web/node_modules` are not included; install with `scripts/setup.ps1`.

## Verify

```powershell
# from unpacked package root
Get-Content SHA256SUMS.txt | ForEach-Object {{
  $h, $p = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() -ne $h) {{ Write-Host "MISMATCH $p" }}
}}
python -m pytest tests -q   # 67 passed after setup
```

## Honest limits

No P3 assembly exists: no 31T grasp was frozen, no P3 production run/20-20/5-5, no P3 UI mode, no P3 video. R1/R2 figures are data visualisations. The detailed blocking evidence and next options are in `P3_FINAL_ACCEPTANCE_REPORT.md`.

**Contact:** Lei Meng · evangel2022@163.com
'''
 (REL/'README.md').write_text(readme,encoding='utf-8')
 # P3 manifest (P3-specific repo files + release artifacts + package zip)
 p3res=[]
 for p in [ROOT/'docs']:
  p3res += sorted(p.glob('P3_*.md'))
 p3res += sorted((R).glob('*.md'))
 p3res += sorted((R/'figures').glob('*'))+sorted((R/'experiments').glob('*'))+sorted((R/'telemetry').glob('*'))+sorted((R/'baseline').glob('*'))
 p3res += [REL/'README.md',REL/'SHA256SUMS.txt',ZIP]
 seen=set(); mlines=[]
 for p in p3res:
  if p.is_file() and p.resolve() not in seen and 'release/Bionic-Hand-Lab-v0.3.0-p3r2-blocked/' not in p.as_posix():
   seen.add(p.resolve()); mlines.append(f'{sha(p)}  {p.relative_to(ROOT).as_posix()}')
 (R/'P3_SHA256_MANIFEST.txt').write_text('\n'.join(mlines)+'\n',encoding='utf-8')
 print(json.dumps({'package':PKG,'files':len(files)+1,'zip':str(ZIP),'zip_bytes':zs,'zip_sha256':zh,'manifest_entries':len(mlines),'wall_s':round(time.time()-t0,1),'created_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')},indent=1))
if __name__=='__main__': main()
