from pathlib import Path
import re, json
ROOT=Path('.').resolve()
skip_dirs={'.git','.venv','node_modules','__pycache__','.pytest_cache','release','captures','video_frames','_bench'}
skip_paths={ROOT/'assets'/'hand'/'CRAFT-hand-MJCF' / '.git', ROOT/'web'/'screenshots'}
text_ext={'.py','.js','.mjs','.json','.md','.txt','.html','.css','.ps1','.bat','.yml','.yaml','.toml','.cfg','.ini','.xml','.srt','.csv','.log','.sh'}
cands=[]
for p in ROOT.rglob('*'):
 if not p.is_file(): continue
 rel=p.relative_to(ROOT); parts=rel.parts
 if any(x in skip_dirs for x in parts): continue
 if p.suffix.lower() not in text_ext and p.name not in ('LICENSE','NOTICE','VERSION','SHA256SUMS.txt'): continue
 if p.stat().st_size>6_000_000: continue
 cands.append(p)
patterns={
 'github_token': r'gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}',
 'aws_key': r'AKIA[0-9A-Z]{16}',
 'private_key': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
 'generic_secret_assign': r'(?i)(api[_-]?key|secret|password|passwd|access[_-]?token|auth[_-]?token)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{8,}',
 'user_home_path': r'(?i)[A-Z]:[\\/]+Users[\\/]+[A-Za-z0-9_.\-]+|[\\/]home[\\/]+[A-Za-z0-9_.\-]+',
 'repo_abs_path': r'(?i)[A-Z]:[\\/]+AI-Robot[\\/]+Bionic-Hand-Lab|/mnt/[a-z]/AI-Robot',
 'ssh_meta': r'ssh-rsa|ssh-ed25519|known_hosts|id_rsa',
 'emails': r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}',
 'db_url': r'(?i)(postgres|mysql|mongodb|redis)://[^\s"\']+',
}
res={k:[] for k in patterns}; emails={}
for p in cands:
 try: txt=p.read_text(encoding='utf-8',errors='ignore')
 except Exception: continue
 rel=p.relative_to(ROOT).as_posix()
 for k,pat in patterns.items():
  for m in re.finditer(pat,txt):
   s=m.group(0)
   if k=='emails': emails[s]=emails.get(s,0)+1; continue
   # ignore obvious placeholders / documentation false positives
   line=txt[max(0,txt.rfind('\n',0,m.start())+1):txt.find('\n',m.end())][:180].strip()
   res[k].append({'file':rel,'match':s[:80] if k not in ('generic_secret_assign','user_home_path','repo_abs_path','db_url') else s[:120],'line':line})
print('candidate text files:',len(cands))
for k,v in res.items(): print(f'{k:22s} {len(v)}')
print('emails:',emails)
for k in ('github_token','aws_key','private_key','generic_secret_assign','user_home_path','repo_abs_path','ssh_meta','db_url'):
 if res[k]:
  print('\n##',k)
  for x in res[k][:12]: print(' ',x['file'],'|',x['match'])
