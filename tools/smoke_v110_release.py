import hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path
ROOT=Path('.').resolve(); ZIP=ROOT/'release'/'Bionic-Hand-Lab-v1.1.0.zip'; OUT=ROOT/'reports'/'v1_1_0'/'release_smoke.json'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
tmp=Path(tempfile.mkdtemp(prefix='bhl110_smoke_')); pkg=tmp/'Bionic-Hand-Lab-v1.1.0'
with zipfile.ZipFile(ZIP) as z:
    bad=z.testzip(); names=z.namelist(); z.extractall(tmp)
inner=pkg/'SHA256SUMS.txt'; badhash=0; n=0
for ln in inner.read_text(encoding='utf-8').splitlines():
    h,p=ln.split('  ',1); n+=1
    if sha(pkg/p)!=h: badhash+=1
forbidden=[x for x in names if any(f in x for f in ['/.venv/','/node_modules/','/reports/','/video_frames/','/tests/','/.git/']) or x.endswith('.zip')]
port=8791; env=os.environ.copy(); env['BHL_PORT']=str(port); env['PYTHONIOENCODING']='utf-8'
log=open(OUT.parent/'smoke_server.log','w',encoding='utf-8')
p=subprocess.Popen([sys.executable,'-m','simulation.server'],cwd=str(pkg),env=env,stdout=log,stderr=subprocess.STDOUT)
res={}
try:
    ok=False
    for i in range(80):
        try:
            h=json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health',timeout=2)); ok=True; break
        except Exception: time.sleep(.25)
    res['health_ok']=ok
    if ok:
        def get(path):
            r=urllib.request.urlopen(f'http://127.0.0.1:{port}{path}',timeout=20); return r.status, len(r.read())
        res['animation']=get('/animation/'); res['legacy']=get('/'); res['api_meta']=get('/api/meta'); res['gear']=get('/assets/gears/gear_z31.glb'); res['video']=get('/docs/media/p3-animation-v1.1.0.mp4'); res['doc']=get('/docs/V1_1_0_ACCEPTANCE_REPORT.md')
        html=urllib.request.urlopen(f'http://127.0.0.1:{port}/animation/',timeout=10).read().decode('utf-8','replace'); res['animation_version_1_1_0']='v1.1.0' in html or '1.1.0' in html
        res['legacy_four_modes']=json.loads(urllib.request.urlopen(f'http://127.0.0.1:{port}/api/meta',timeout=10).read())['modes']
finally:
    p.terminate()
    try: p.wait(timeout=10)
    except Exception: p.kill()
    log.close(); shutil.rmtree(tmp,ignore_errors=True)
doc={'release':str(ZIP.relative_to(ROOT)),'zip_sha256':sha(ZIP),'zip_bytes':ZIP.stat().st_size,'zip_testzip':bad,'zip_entries':len(names),'inner_sha_files':n,'inner_sha_mismatches':badhash,'forbidden_paths':forbidden,'server_port':port,'standalone_extract':True,'checks':res,'smoke_ok':bool(res.get('health_ok') and res.get('animation',[0])[0]==200 and res.get('legacy',[0])[0]==200 and res.get('video',[0])[0]==200 and bad is None and badhash==0 and not forbidden)}
OUT.write_text(json.dumps(doc,indent=1),encoding='utf-8'); print(json.dumps(doc,indent=1))
