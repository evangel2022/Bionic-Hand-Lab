"""Verify the downloaded GitHub Release ZIP: SHA, extraction, inner manifest, standalone runtime."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path
ROOT=Path('.').resolve(); REP=ROOT/'reports'/'v1_1_0'
EXP='31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697'
DL=Path(os.environ['TEMP'])/'bhl110_postrelease'/'Bionic-Hand-Lab-v1.1.0.zip'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for c in iter(lambda:f.read(1<<20),b''): h.update(c)
 return h.hexdigest()
def get(url, timeout=20, method='GET'):
 req=urllib.request.Request(url,method=method)
 r=urllib.request.urlopen(req,timeout=timeout); data=r.read(); return r.status,len(data),dict(r.headers)
res={'downloaded_zip':str(DL),'expected_sha256':EXP,'local_zip':str(ROOT/'release'/'Bionic-Hand-Lab-v1.1.0.zip')}
res['downloaded_bytes']=DL.stat().st_size; res['downloaded_sha256']=sha(DL); res['sha_matches_expected']=res['downloaded_sha256']==EXP; res['sha_matches_local']=res['downloaded_sha256']==sha(ROOT/'release'/'Bionic-Hand-Lab-v1.1.0.zip'); res['bytes_match_local']=DL.stat().st_size==(ROOT/'release'/'Bionic-Hand-Lab-v1.1.0.zip').stat().st_size
with zipfile.ZipFile(DL) as z: res['zip_testzip']=z.testzip(); res['zip_entries']=len(z.namelist()); tmp=Path(tempfile.mkdtemp(prefix='bhl110_dlverify_')); z.extractall(tmp)
pkg=tmp/'Bionic-Hand-Lab-v1.1.0'; res['extract_dir']=str(tmp); res['extracted_files']=sum(1 for p in pkg.rglob('*') if p.is_file())
bad=0; n=0
for ln in (pkg/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
 h,p=ln.split('  ',1); n+=1
 if sha(pkg/p)!=h: bad+=1
res['inner_manifest_files']=n; res['inner_manifest_mismatches']=bad
# runtime from freshly extracted download using clean consumer venv (not repo deps)
venv=Path(os.environ['TEMP'])/'bhl110_clean_zkqqf3s4'/'Bionic-Hand-Lab-v1.1.0'/'.venv'/'Scripts'/'python.exe'
if not venv.exists(): venv=ROOT/'.venv'/'Scripts'/'python.exe'
res['runtime_python']='clean consumer-test venv (reused)' if 'bhl110_clean_' in str(venv) else 'repo venv'
port=8793; env=os.environ.copy(); env['BHL_PORT']=str(port); env['PYTHONIOENCODING']='utf-8'
logpath=REP/'post_release_server.log'; log=open(logpath,'w',encoding='utf-8'); p=subprocess.Popen([str(venv),'-m','simulation.server'],cwd=str(pkg),env=env,stdout=log,stderr=subprocess.STDOUT)
ok=False
try:
 for i in range(80):
  try:
   r=get(f'http://127.0.0.1:{port}/api/health'); ok=True; break
  except Exception: time.sleep(.25)
 res['runtime']={'health_ok':ok}
 if ok:
  for name,path in [('animation','/animation/'),('legacy','/'),('meta','/api/meta'),('gear','/assets/gears/gear_z31.glb'),('video','/docs/media/p3-animation-v1.1.0.mp4'),('acceptance','/docs/V1_1_0_ACCEPTANCE_REPORT.md')]:
   st,ln,hd=get(f'http://127.0.0.1:{port}{path}',timeout=30); res['runtime'][name]={'status':st,'bytes':ln}
  st,ln,hd=get(f'http://127.0.0.1:{port}/animation/'); html=urllib.request.urlopen(f'http://127.0.0.1:{port}/animation/').read().decode('utf-8','replace'); res['runtime']['version_1_1_0']= '1.1.0' in html
finally:
 try: p.terminate(); p.wait(timeout=10)
 except Exception: p.kill()
 log.close(); shutil.rmtree(tmp,ignore_errors=True)
res['ok']=bool(res['sha_matches_expected'] and res['zip_testzip'] is None and bad==0 and ok and res['runtime'].get('video',{}).get('bytes')==45030190)
(REP/'post_release_verification.json').write_text(json.dumps(res,indent=1),encoding='utf-8'); print(json.dumps(res,indent=1))
