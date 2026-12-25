"""v1.1.0 formal promo film cards — 1920×1080 @ 30 fps (project-owned artwork)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
R=Path('reports/v1_1_0'); F=R/'video_frames'; F.mkdir(parents=True,exist_ok=True)
S=2; W,H=1920*S,1080*S
def font(path,size): return ImageFont.truetype('C:/Windows/Fonts/'+path,size*S)
def bg():
 img=Image.new('RGB',(W,H)); px=img.load()
 for y in range(H):
  t=y/(H-1)
  for x in range(0,W,4):
   u=x/(W-1); k=min(1,max(0,0.55*t+0.45*u))
   r=int(4+(9-4)*k); g=int(8+(18-8)*k); b=int(13+(27-13)*k)
   for xx in range(x,min(W,x+4)): px[xx,y]=(r,g,b)
 d=ImageDraw.Draw(img)
 for x in range(0,W,72*S): d.line([(x,0),(x,H)],fill=(15,24,33),width=1)
 for y in range(0,H,72*S): d.line([(0,y),(W,y)],fill=(15,24,33),width=1)
 # halos
 for cx,cy,r,c in [(W*0.77,H*0.46,520*S,(34,80,98)),(W*0.20,H*0.86,380*S,(88,54,28))]:
  for rr in range(r,0,-28*S):
   a=max(0,1-rr/r); col=(int(4+ c[0]*a*0.32),int(8+c[1]*a*0.32),int(13+c[2]*a*0.32))
   d.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],fill=col)
 return img,d
def gear(d,cx,cy,r,teeth,color,fill=None,width=2):
 pts=[]
 for k in range(teeth*4):
  a=2*math.pi*k/(teeth*4); rr=r*(1.0 if k%2 else 0.86); pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
 d.polygon(pts,fill=fill,outline=color,width=width)
 d.ellipse([cx-r*0.76,cy-r*0.76,cx+r*0.76,cy+r*0.76],outline=color,width=max(2,width//2))
 d.ellipse([cx-r*0.45,cy-r*0.45,cx+r*0.45,cy+r*0.45],fill=fill or (8,14,20),outline=color,width=max(2,width//2))
 for k in range(5):
  a=2*math.pi*k/5+0.3; d.ellipse([cx+r*0.51*math.cos(a)-r*0.055,cy+r*0.51*math.sin(a)-r*0.055,cx+r*0.51*math.cos(a)+r*0.055,cy+r*0.51*math.sin(a)+r*0.055],fill=(8,13,19),outline=color,width=max(1,width//2))
 d.ellipse([cx-r*0.085,cy-r*0.085,cx+r*0.085,cy+r*0.085],fill=color)
def motif(d):
 # 17T / 31T meshing at the real 48.000 mm centre distance (pitch/tip proportional)
 cx31, cy31 = 1520*S, 510*S; r31=228*S; cx17 = cx31 - 48*(r31/33.0); r17=19*(r31/33.0); cy17=cy31
 for rr,al in [(330,22),(265,30),(200,40)]:
  d.ellipse([cx31-rr*S,cy31-rr*S,cx31+rr*S,cy31+rr*S],outline=(22+al,40+al//2,52+al//2),width=2)
 gear(d,cx17,cy17,r17,17,(140,213,222),fill=(16,27,35),width=4*S)
 gear(d,cx31,cy31,r31,31,(255,178,100),fill=(28,22,15),width=4*S)
 # dimension witness
 y=cy31+r31+48*S
 d.line([(cx17,y),(cx31,y)],fill=(255,178,100),width=2*S)
 for xx in (cx17,cx31): d.line([(xx,y-12*S),(xx,y+12*S)],fill=(255,178,100),width=2*S)
 d.text(((cx17+cx31)/2, y+18*S),'48.000 mm  ·  ω31 / ω17 = −17 / 31',font=font('consola.ttf',13),fill=(210,200,186),anchor='ma')
def badge(d,x,y,txt,col,bgcol=(10,18,26)):
 w=d.textlength(txt,font=font('consola.ttf',13)); d.rounded_rectangle([x,y,x+w+32*S,y+38*S],radius=10*S,fill=bgcol,outline=col,width=2); d.text((x+16*S,y+10*S),txt,font=font('consola.ttf',13),fill=col); return x+w+32*S+14*S
def brand(d):
 d.text((84*S,54*S),'BIONIC HAND LAB',font=font('bahnschrift.ttf',22),fill=(240,245,250))
 d.text((84*S,90*S),'P3-ANIMATION  ·  17T / 31T PRECISION ASSEMBLY  ·  v1.1.0',font=font('consola.ttf',11),fill=(128,149,166))
 d.line([(84*S,124*S),(W-84*S,124*S)],fill=(32,47,60),width=1)
def fade(img,f):
 if f>=1: return img
 return Image.eval(img,lambda v:int(v*max(0,min(1,f))))
def intro():
 img,d=bg(); motif(d); brand(d)
 d.text((84*S,182*S),'A FIXED FIVE-FINGER HAND.  A 31T GEAR.  48 MILLIMETRES.',font=font('consola.ttf',14),fill=(103,227,234))
 d.text((82*S,224*S),'PRECISION',font=font('bahnschrift.ttf',88),fill=(244,248,252))
 d.text((82*S,312*S),'IN MOTION',font=font('bahnschrift.ttf',88),fill=(255,178,100))
 d.text((86*S,426*S),'A mechanically grounded, preset 3D assembly film.',font=font('segoeui.ttf',20),fill=(214,225,235))
 d.text((86*S,462*S),'Real CRAFT hand topology · real 17T/31T gear geometry · exact 48.000 mm mesh · ω31/ω17 = −17/31.',font=font('segoeui.ttf',15),fill=(150,170,188))
 x=86*S; y=522*S
 for txt,col in [('P1.5  PASS',(139,227,168)),('P2  PASS',(139,227,168)),('P3-R4  BLOCKED',(255,178,100)),('v1.1.0',(103,227,234))]: x=badge(d,x,y,txt,col)
 d.rounded_rectangle([84*S,604*S,1110*S,700*S],radius=12*S,fill=(28,20,13),outline=(137,93,50),width=2)
 d.text((106*S,620*S),'PRESET ANIMATION — NOT A PHYSICS-VERIFIED RESULT',font=font('bahnschrift.ttf',20),fill=(255,196,136))
 d.text((106*S,660*S),'P3 real grasp & assembly remain BLOCKED. This film is a visual product, not a physics pass or feasibility proof.',font=font('segoeui.ttf',13),fill=(204,181,155))
 d.text((84*S,772*S),'Real assets.  Real geometry.  Preset motion — disclosed, not disguised.',font=font('bahnschrift.ttf',18),fill=(228,236,244))
 d.text((84*S,932*S),'Lei Meng  ·  evangel2022@163.com',font=font('segoeui.ttf',17),fill=(220,229,238))
 d.text((84*S,964*S),'Three.js  ·  Vite  ·  FastAPI  ·  CRAFT Hand MIT © 2026 Leo Lin  ·  Poly Haven CC0  ·  code Apache-2.0 / docs CC BY 4.0',font=font('segoeui.ttf',11),fill=(107,127,144))
 return img.resize((1920,1080),Image.LANCZOS)
def outro():
 img,d=bg(); motif(d); brand(d)
 d.text((84*S,190*S),'BIONIC HAND LAB  ·  v1.1.0',font=font('consola.ttf',14),fill=(103,227,234))
 d.text((82*S,232*S),'DESIGNED TO BE SEEN.',font=font('bahnschrift.ttf',76),fill=(244,248,252))
 d.text((82*S,318*S),'HONEST BY DESIGN.',font=font('bahnschrift.ttf',76),fill=(255,178,100))
 d.text((86*S,436*S),'12 stages  ·  72.0 s  ·  8 camera stations  ·  17T ↔ 31T  ·  48.000 mm  ·  ω31/ω17 = −17/31',font=font('consola.ttf',18),fill=(205,218,230))
 d.rounded_rectangle([84*S,500*S,1110*S,624*S],radius=12*S,fill=(14,23,31),outline=(43,64,80),width=2)
 d.text((106*S,516*S),'REAL-PHYSICS STATUS — UNCHANGED',font=font('consola.ttf',12),fill=(139,162,181))
 d.text((106*S,546*S),'P1.5 PASS  ·  P2 PASS  ·  P3-R4 BLOCKED  ·  P4 not executed  ·  full V1.1 FAIL / PARTIAL',font=font('bahnschrift.ttf',23),fill=(240,245,250))
 d.text((106*S,588*S),'P3-R1/R2/R4 real grasp, release, reorientation, transport and assembly were not achieved.',font=font('segoeui.ttf',12.5),fill=(166,184,200))
 d.rounded_rectangle([84*S,648*S,1110*S,732*S],radius=12*S,fill=(28,20,13),outline=(137,93,50),width=2)
 d.text((106*S,664*S),'PRESET ANIMATION — NOT A PHYSICS-VERIFIED RESULT',font=font('bahnschrift.ttf',19),fill=(255,196,136))
 d.text((106*S,700*S),'Grasp pose is a settled static MuJoCo contact snapshot; pin retract, lift, attitude, carry, insertion, release and drive are staged.',font=font('segoeui.ttf',12.5),fill=(204,181,155))
 d.text((84*S,780*S),'Explore the interactive cell at /animation/  ·  Technical notes, licence audit & evidence in the release package.',font=font('segoeui.ttf',14),fill=(202,214,226))
 d.text((84*S,932*S),'Lei Meng  ·  evangel2022@163.com',font=font('segoeui.ttf',17),fill=(220,229,238))
 d.text((84*S,964*S),'CRAFT Hand MIT © 2026 Leo Lin  ·  Poly Haven CC0  ·  project code Apache-2.0  ·  docs & artwork CC BY 4.0  ·  2026-12-25',font=font('segoeui.ttf',10.5),fill=(107,127,144))
 return img.resize((1920,1080),Image.LANCZOS)
def write_frames(img,prefix,n):
 for i in range(n):
  f=min(1.0,(i+1)/(0.40*30)); f=min(f,(n-i)/(0.28*30)); f=min(1.0,f*1.4)
  fade(img,f).save(F/f'{prefix}_{i:05d}.jpg',quality=94,subsampling=0)
if __name__=='__main__':
 write_frames(intro(),'intro',90); write_frames(outro(),'outro',120)
 print('v1.1.0 cards written',90,120)
