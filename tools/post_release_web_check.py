import subprocess, json, base64, re, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path('.').resolve()
def gh(*a):
 r=subprocess.run(['gh',*a],cwd=str(ROOT),capture_output=True,text=True,encoding='utf-8'); return r.stdout.strip()
repo=json.loads(gh('api','repos/evangel2022/Bionic-Hand-Lab'))
tree=json.loads(gh('api','repos/evangel2022/Bionic-Hand-Lab/git/trees/main?recursive=1'))
paths={t['path'] for t in tree['tree']}
rd=json.loads(gh('api','repos/evangel2022/Bionic-Hand-Lab/readme')); readme=base64.b64decode(rd['content']).decode('utf-8')
rel=json.loads(gh('release','view','v1.1.0','--repo','evangel2022/Bionic-Hand-Lab','--json','name,tagName,url,isDraft,isPrerelease,publishedAt,assets,targetCommitish,body'))
tags=gh('api','repos/evangel2022/Bionic-Hand-Lab/git/ref/tags/v1.1.0')
res={'repo':{k:repo.get(k) for k in ['full_name','private','visibility','default_branch','html_url','description','homepage','topics','size','pushed_at']},'commit_sha':gh('api','repos/evangel2022/Bionic-Hand-Lab/commits/main','--jq','.sha'),'tag_object':json.loads(tags),'tag_commit':gh('api','repos/evangel2022/Bionic-Hand-Lab/commits/v1.1.0','--jq','.sha'),'tree_count':len(tree['tree']),'truncated':tree['truncated'],'readme':{'bytes':len(readme.encode()),'banner':'v1_1_0_banner.png' in readme,'cover':'v1_1_0_cover.png' in readme,'gif':'v1_1_0_demo.gif' in readme,'video':'p3-animation-v1.1.0.mp4' in readme,'preset':'PRESET ANIMATION' in readme,'p15':'P1.5 PASS' in readme,'p2':'P2 PASS' in readme,'p3blocked':'P3-R4 BLOCKED' in readme,'author':'evangel2022@163.com' in readme,'release_url':'releases/tag/v1.1.0' in readme},'release':{'name':rel['name'],'tag':rel['tagName'],'url':rel['url'],'draft':rel['isDraft'],'prerelease':rel['isPrerelease'],'publishedAt':rel['publishedAt'],'assets':[{'name':a['name'],'size':a['size'],'digest':a.get('digest'),'url':a['url']} for a in rel['assets']]},'links':{}}
for md in ['README.md','README.zh-CN.md']:
 local=(ROOT/md).read_text(encoding='utf-8'); broken_local=[]; n=0
 for m in re.finditer(r'!?\[[^\]]*\]\(([^)]+)\)',local):
  t=m.group(1).strip().split()[0].strip('<>')
  if t.startswith(('http://','https://','#','mailto:')): continue
  tgt=urllib.parse.unquote(t.split('#')[0])
  if not tgt: continue
  n+=1
  if tgt not in paths: broken_local.append(tgt)
 res['links'][md]={'local_links':n,'missing_in_remote_tree':broken_local}
# web status checks (public HTML pages)
web={}
for u in ['https://github.com/evangel2022/Bionic-Hand-Lab','https://github.com/evangel2022/Bionic-Hand-Lab/releases/tag/v1.1.0','https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/README.zh-CN.md','https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/V1_1_0_ACCEPTANCE_REPORT.md','https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/media/v1_1_0_banner.png','https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/media/p3-animation-v1.1.0.mp4','https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/V1_1_0_LICENSE_AUDIT.md','https://github.com/evangel2022/Bionic-Hand-Lab/blob/main/docs/media/p3-animation-v1.1.0-en.srt']:
 try:
  r=urllib.request.urlopen(u,timeout=45); web[u]={'status':r.status,'bytes':len(r.read())}
 except Exception as e: web[u]={'error':str(e)[:140]}
res['web']=web
(ROOT/'reports'/'v1_1_0'/'post_release_web.json').write_text(json.dumps(res,indent=1),encoding='utf-8')
print(json.dumps({'repo':res['repo'],'commit_sha':res['commit_sha'],'tag_commit':res['tag_commit'],'tree_count':res['tree_count'],'readme':res['readme'],'release_assets':len(res['release']['assets']),'links':res['links'],'web':{k:v.get('status',v.get('error')) for k,v in web.items()}},indent=1))
