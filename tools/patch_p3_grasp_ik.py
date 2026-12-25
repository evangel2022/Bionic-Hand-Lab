from pathlib import Path
p=Path('tools/p3_grasp_ik.py'); s=p.read_text(encoding='utf-8')
old='''def eval_center(pads,center,lo=0.036,hi=0.046,dz=0.010):
 rel=pads-np.array(center); dist=np.linalg.norm(rel,axis=2); contact=(dist>=lo)&(dist<=hi)&(np.abs(rel[:,:,2])<=dz); cnt=int(contact.sum())
 if cnt<3: return None
 idx=np.where(contact)[0]; ang=np.sort(np.arctan2(rel[idx,1],rel[idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi)
 return cnt,float(cov),idx'''
new='''def eval_center(pads,center,lo=0.036,hi=0.046,dz=0.010):
 rel=pads-np.array(center); dist=np.linalg.norm(rel,axis=1); contact=(dist>=lo)&(dist<=hi)&(np.abs(rel[:,2])<=dz); cnt=int(contact.sum())
 if cnt<3: return None
 idx=np.where(contact)[0]; ang=np.sort(np.arctan2(rel[idx,1],rel[idx,0])); gaps=np.diff(np.r_[ang,ang[0]+2*np.pi]); cov=1-gaps.max()/(2*np.pi)
 return cnt,float(cov),idx'''
s=s.replace(old,new)
s=s.replace("idx=np.where((np.linalg.norm(rel,axis=2)>=0.036)&(np.linalg.norm(rel,axis=2)<=0.046)&(np.abs(rel[:,:,2])<=0.010))[0]","idx=np.where((np.linalg.norm(rel,axis=1)>=0.036)&(np.linalg.norm(rel,axis=1)<=0.046)&(np.abs(rel[:,2])<=0.010))[0]")
p.write_text(s,encoding='utf-8')
