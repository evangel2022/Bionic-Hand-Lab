"""Build the independent P3-ANIMATION release candidate (preserves all old releases)."""
from pathlib import Path
import hashlib, json, os, shutil, stat, time
from datetime import datetime, timezone, timedelta
ROOT=Path('.').resolve(); R=ROOT/'reports'/'p3_animation'; REL=R/'release'
PKG='Bionic-Hand-Lab-P3-Animation-v1.0.0'; PD=REL/PKG; ZIP=REL/(PKG+'.zip')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for c in iter(lambda:f.read(1<<20),b''): h.update(c)
 return h.hexdigest()
def ign(src,names):
 p=Path(src).resolve(); out=set()
 for n in names:
  if n in {'.git','.venv','captures','__pycache__','.pytest_cache','node_modules','.DS_Store','_bench','video_frames','web_dist'} or n.endswith('.pyc'): out.add(n)
  if n=='release' and (p==ROOT or (p.is_relative_to(ROOT/'reports'))): out.add(n)
  if n=='screenshots' and p==ROOT/'web': out.add(n)
  if p==ROOT/'web' and n.startswith('tmp_'): out.add(n)
  if p==R and (n.startswith('server.') or n.startswith('probe')): out.add(n)
 return out
def main():
 t0=time.time(); REL.mkdir(parents=True,exist_ok=True)
 if PD.exists():
  def err(f,p,e): os.chmod(p,stat.S_IWRITE); f(p)
  shutil.rmtree(PD,onexc=err)
 if ZIP.exists(): ZIP.unlink()
 shutil.copytree(ROOT,PD,ignore=ign)
 # Never include our own release directory recursively (ign covers it); ensure no old zips slipped through
 for z in list(PD.rglob('*.zip')):
  z.unlink()
 files=sorted(p for p in PD.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
 lines=[f'{sha(p)}  {p.relative_to(PD).as_posix()}' for p in files]
 (PD/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 shutil.make_archive(str(REL/PKG),'zip',root_dir=str(REL),base_dir=PKG)
 zh=sha(ZIP); zs=ZIP.stat().st_size
 (REL/'SHA256SUMS.txt').write_text(f'{zh}  {ZIP.name}\n',encoding='utf-8')
 readme=f'''# Bionic Hand Lab — P3-ANIMATION v1.0.0 (preset visual demonstration)
**Author:** Lei Meng · evangel2022@163.com · **Date:** 2026-12-25 (Asia/Shanghai)
**Status:** local release candidate only. No git commit, tag, push, GitHub Release or upload. All prior release archives (P2, P3-R2, P3-R4) are preserved separately and untouched.

## Verdict
**P3-ANIMATION product delivered (preset visual demonstration, with disclosed limits).**
This is **NOT** a P3 physics pass: P1.5 PASS · P2 PASS · P3-R1/R2/R4 BLOCKED · P3-R3/P4 NOT EXECUTED · full V1.1 FAIL · project PARTIAL.

## Package
- `{ZIP.name}` — {zs/1024/1024:.1f} MiB, SHA-256 `{zh}` (written to SHA256SUMS.txt)
- Unpacked tree `{PKG}/` with `SHA256SUMS.txt` for every file.
- Old release archives are NOT included; P2 `release/Bionic-Hand-Lab-v0.3.0-p2.zip` (f1c63054…), P3-R2 (ab5732ec…), P3-R4 (be73ba13…) remain in the repository untouched.

## Run
```powershell
.\.venv\Scripts\python.exe -m simulation.server
# open http://127.0.0.1:8765/animation/   (prebuilt animation/dist included; no npm install needed to view)
```
Frontend rebuild (optional, needs existing web/node_modules): `node web/node_modules/vite/bin/vite.js build --config animation/vite.config.js`.

## Contents
- `animation/` source (choreography, Three.js stage, UI/CSS, tests, evidence tools, README, prebuilt `dist/`).
- `docs/P3_ANIMATION_*.md` (acceptance, technical notes, tests, licence audit) + existing P1.5/P2/P3 reports.
- `reports/p3_animation/` (screenshots, video, evidence, telemetry, manifests — release archive excluded).
- `docs/media/p3-animation-demo.mp4` (79.0 s, 1440×900, 15 fps, H.264/yuv420p).
- Real assets (CRAFT hand, 17T/31T gears, Poly Haven HDRI/decor, licences), legacy four-mode UI, tests, runs and P3-R1–R4 evidence.

## Honest limits
Preset animation, not a physics experiment. Grasp pose is a settled static MuJoCo contact pose; pin retract, lift, in-hand attitude, carry, insertion, release and transmission are preset choreography. Real tooth phase clearance 0.0759–0.0769 mm; wrong half-pitch −2.8753 mm. Hand/gear contact diagnostic: max 2.85 mm (31T, soft contact during lift) / 0.55 mm (17T) overlap; 0 after release. No P3 20/20, no P3 5/5, no legacy P3 UI mode. P3 remains BLOCKED. See `docs/P3_ANIMATION_ACCEPTANCE_REPORT.md` and `P3_ANIMATION_TECHNICAL_NOTES.md`.
'''
 (REL/'README.md').write_text(readme,encoding='utf-8')
 # P3-ANIMATION manifest
 entries=[]
 p3docs=sorted((ROOT/'docs').glob('P3_ANIMATION_*.md'))
 entries+=p3docs
 entries+=[ROOT/'docs'/'media'/'p3-animation-demo.mp4']
 for sub in ['screenshots','video','evidence','telemetry','tools','baseline']:
  entries+=sorted(p for p in (R/sub).rglob('*') if p.is_file())
 entries+=[R/'README.md',R/'ANIMATION_README.md',R/'ui_regression.json',R/'video_capture.json',REL/'README.md',REL/'SHA256SUMS.txt',ZIP]
 seen=set(); mlines=[]
 for p in entries:
  if p.is_file() and p.resolve() not in seen and not p.is_relative_to(PD):
   seen.add(p.resolve()); mlines.append(f'{sha(p)}  {p.relative_to(ROOT).as_posix()}')
 (R/'P3_ANIMATION_SHA256_MANIFEST.txt').write_text('\n'.join(mlines)+'\n',encoding='utf-8')
 print(json.dumps({'package':PKG,'files':len(files)+1,'zip_bytes':zs,'zip_sha256':zh,'manifest_entries':len(mlines),'wall_s':round(time.time()-t0,1),'created_at':datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')},indent=1))
if __name__=='__main__': main()
