from pathlib import Path
import subprocess, re, os, json, hashlib, urllib.parse
ROOT=Path('.').resolve(); REP=ROOT/'reports'/'v1_1_0'
def sh(*a): return subprocess.check_output(list(a),cwd=str(ROOT),text=True,encoding='utf-8',errors='replace')
files=sh('git','-c','core.quotepath=false','ls-files').splitlines()
staged={f: ROOT/f for f in files}
TEXT={'.py','.js','.mjs','.json','.md','.txt','.html','.css','.ps1','.bat','.yml','.yaml','.toml','.cfg','.ini','.xml','.srt','.csv','.log','.sh','.gitignore'}
skip_scan={'tools/scan_v110_sensitive.py','tools/public_release_audit.py','docs/V1_1_0_SENSITIVE_SCAN_REPORT.md','docs/V1_1_0_PUBLIC_RELEASE_AUDIT.md','reports/v1_1_0/public_release_audit.json','reports/v1_1_0/security_audit.json'}
patterns={
 'github_token': r'gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}',
 'aws_access_key': r'AKIA[0-9A-Z]{16}',
 'private_key_block': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
 'secret_assignment': r'(?i)(api[_-]?key|client[_-]?secret|password|passwd|access[_-]?token|auth[_-]?token)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{8,}',
 'user_home_path': r'(?i)[A-Z]:[\\/]+Users[\\/]+[A-Za-z0-9_.\-]+|[\\/]home[\\/]+[A-Za-z0-9_.\-]+',
 'repo_abs_path': r'(?i)[A-Z]:[\\/]+AI-Robot[\\/]+Bionic-Hand-Lab|/mnt/[a-z]/AI-Robot',
 'ssh_private_meta': r'(?i)ssh-rsa\s+AAAA|ssh-ed25519\s+AAAA|BEGIN OPENSSH',
 'db_url': r'(?i)(postgres|mysql|mongodb|redis)://[^\s"\']+',
 'emails': r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}',
}
findings={k:[] for k in patterns}; emails={}; scanned=0
for f,p in staged.items():
 ext=p.suffix.lower(); name=p.name
 if ext not in TEXT and name not in ('LICENSE','NOTICE','VERSION','SHA256SUMS.txt','.gitignore','Dockerfile'): continue
 if f in skip_scan or p.stat().st_size>6_000_000: continue
 try: txt=p.read_text(encoding='utf-8',errors='ignore')
 except Exception: continue
 scanned+=1
 for k,pat in patterns.items():
  for m in re.finditer(pat,txt):
   s=m.group(0)
   if k=='emails': emails[s]=emails.get(s,0)+1; continue
   line=txt[max(0,txt.rfind('\n',0,m.start())+1):txt.find('\n',m.end())][:180].strip()
   findings[k].append({'file':f,'match':s[:100],'line':line})
forbidden=[]
for f in files:
 low=f.lower()
 if any(x in low for x in ['.venv/','node_modules/','/captures/','captures/','video_frames/','_bench/']) or low.endswith(('.zip','.pem','.key','.ppk','.sqlite','.db')) or '/release/' in low and not low.startswith('release/') or f.startswith('reports/') and '/release/' in f or f.startswith('release/Bionic-Hand-Lab-') and not f.endswith('SHA256SUMS.txt'): forbidden.append(f)
# keep only explicit release docs allowed
forbidden=[f for f in forbidden if f not in ('release/README.md','release/SHA256SUMS.txt','release/Bionic-Hand-Lab-v1.1.0.SHA256SUMS.txt')]
sizes={f:p.stat().st_size for f,p in staged.items() if p.exists()}; total=sum(sizes.values()); top=sorted(sizes.items(),key=lambda kv:-kv[1])[:12]
# links in READMEs
link_results={}
for md in ['README.md','README.zh-CN.md']:
 txt=(ROOT/md).read_text(encoding='utf-8'); links=[]
 for m in re.finditer(r'!?\[[^\]]*\]\(([^)]+)\)',txt):
  t=m.group(1).strip(); t=t.split()[0].strip('<>')
  if t.startswith(('http://','https://','#','mailto:')): continue
  target=t.split('#')[0]
  if not target: continue
  links.append({'target':t,'exists':(ROOT/urllib.parse.unquote(target)).exists()})
 link_results[md]={'total_local':len(links),'broken':[x for x in links if not x['exists']]}
# gitignore key checks
ignore_checks={}
for p in ['captures/','web/screenshots/','release/Bionic-Hand-Lab-v1.1.0/','release/Bionic-Hand-Lab-v1.1.0.zip','release/Bionic-Hand-Lab-v0.3.0-p2/','reports/p3_animation/release/','reports/p3_continuation/release/','reports/v1_1_0/video/p3-animation-v1.1.0.mp4','assets/hand/CRAFT-hand-MJCF/.git/','web/node_modules/','.venv/']:
 r=subprocess.run(['git','check-ignore','-q',p],cwd=str(ROOT)); ignore_checks[p]= r.returncode==0
# licences
lic={}
for f in ['LICENSE','NOTICE','docs/LICENSE','docs/THIRD_PARTY_LICENSES.md','assets/LICENSES.md','assets/hand/CRAFT-hand-MJCF/LICENSE','assets/hand/CRAFT-hand-MJCF/LICENSE.txt']:
 p=ROOT/f; lic[f]={'exists':p.exists(),'bytes':p.stat().st_size if p.exists() else 0}
cand=ROOT/'assets'/'hand'/'CRAFT-hand-MJCF'/'LICENSE'; lic['craft_mit_text']= 'MIT' in cand.read_text(encoding='utf-8',errors='ignore') if cand.exists() else False
manifest=json.loads((ROOT/'assets'/'manifest.json').read_text(encoding='utf-8'))
# count manifest entries valid if simple list/dict; fallback: rely on audit_project result later
am=json.loads((ROOT/'reports'/'v1_1_0'/'release_manifest.json').read_text(encoding='utf-8'))
git={}
git['remote']=sh('git','remote','-v').strip(); git['branch']=sh('git','branch','--show-current').strip(); git['log']=subprocess.run(['git','log','--oneline','-3'],cwd=str(ROOT),capture_output=True,text=True).stdout.strip(); git['tags']=sh('git','tag').strip()
# expected author email only
other_emails={k:v for k,v in emails.items() if k!='evangel2022@163.com'}
res={'generated_at':time.strftime('%Y-%m-%dT%H:%M:%S%z') if False else None,'staged':{'files':len(files),'total_mb':round(total/1048576,1),'largest':[{'file':k,'mb':round(v/1048576,2)} for k,v in top],'over_100mb':[k for k,v in sizes.items() if v>100*1024*1024]},'secret_scan':{'text_files_scanned':scanned,'patterns':{k:len(v) for k,v in findings.items()},'findings':{k:v[:10] for k,v in findings.items() if v},'emails':emails,'other_emails':other_emails,'self_reference_notes':'scanner pattern files excluded from scan'},'forbidden_staged':forbidden,'readme_links':link_results,'gitignore_checks':ignore_checks,'licences':lic,'git':git,'release_meta':am}
(REP/'public_release_audit.json').write_text(json.dumps(res,indent=1),encoding='utf-8')
print('staged files',len(files),'MB',round(total/1048576,1)); print('largest',[(k,round(v/1048576,1)) for k,v in top[:5]])
print('secret findings',{k:len(v) for k,v in findings.items() if v}); print('other emails',other_emails); print('forbidden',forbidden[:5],len(forbidden))
print('readme links',{k:{'total':v['total_local'],'broken':[b['target'] for b in v['broken']]} for k,v in link_results.items()})
print('ignore checks all ok',all(ignore_checks.values()),{k:v for k,v in ignore_checks.items() if not v}); print('git',git)

