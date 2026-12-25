import json, math, numpy as np, trimesh
from scipy.spatial import ConvexHull
g=json.load(open('assets/gears/gear_spec.json',encoding='utf-8'))
def teeth(tag):
 out=[]
 for pc in g['collision'][f'gear_{tag}']['pieces']:
  if '_tooth_' not in pc['id']: continue
  v=np.array(trimesh.load(pc['stl_path']).vertices)+np.array(pc['position_in_gear_frame_m'])
  hull=ConvexHull(v[:,:2]); out.append(v[hull.vertices,:2])
 return out
def rot(poly,ang,center):
 c,s=math.cos(ang),math.sin(ang); R=np.array([[c,-s],[s,c]]); return poly@R.T+center
def sep_poly(A,B):
 # SAT: return max separation along axes (positive gap, negative overlap); approximate
 axes=[]
 for P in (A,B):
  for i in range(len(P)):
   e=P[(i+1)%len(P)]-P[i]; n=np.array([-e[1],e[0]]); nn=np.linalg.norm(n)
   if nn>1e-12: axes.append(n/nn)
 best=-1e9
 for ax in axes:
  a=A@ax; b=B@ax; gap=max(b.min()-a.max(), a.min()-b.max()); best=max(best,gap)
 return best
T17=teeth('z17'); T31=teeth('z31'); A=np.array([.0121,.0681]); B=A+np.array([.048,0]); y17=0.0; y31=math.pi-math.pi/31
P17=[rot(p,y17,A) for p in T17]; P31=[rot(p,y31,B) for p in T31]
mind=1e9; neg=0; pairs=[]
for i,a in enumerate(P17):
 for j,b in enumerate(P31):
  s=sep_poly(a,b); 
  if s<mind: mind=s; pair=(i,j)
  if s<-1e-5: neg+=1
  pairs.append(s)
print('n17',len(P17),'n31',len(P31),'min sep mm',round(mind*1000,4),'pair',pair,'overlap pairs',neg,'min5',[round(x*1000,3) for x in sorted(pairs)[:5]])
