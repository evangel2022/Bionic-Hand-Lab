from pathlib import Path
import tempfile, zipfile, hashlib, json
R=Path('.').resolve(); z=R/'release'/'Bionic-Hand-Lab-v1.1.0.zip'; tmp=Path(tempfile.mkdtemp(prefix='bhl110_clean_')); pkg=tmp/'Bionic-Hand-Lab-v1.1.0'
with zipfile.ZipFile(z) as zz: zz.extractall(tmp)
info={'temp_dir':str(tmp),'package_dir':str(pkg),'zip_sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'zip_bytes':z.stat().st_size,'extracted_files':sum(1 for p in pkg.rglob('*') if p.is_file()),'extracted_mb':round(sum(p.stat().st_size for p in pkg.rglob('*') if p.is_file())/1048576,1),'dev_workspace_used':False,'preinstalled_venv':(pkg/'.venv').exists(),'node_modules_present':(pkg/'web'/'node_modules').exists() or (pkg/'animation'/'node_modules').exists()}
(R/'reports'/'v1_1_0'/'clean_install_env.json').write_text(json.dumps(info,indent=1),encoding='utf-8'); print(json.dumps(info,indent=1))
