from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
R=Path('reports/p3_animation'); F=R/'video_frames'; S=2; W,H=1440*S,900*S
def font(path,size):
 return ImageFont.truetype('C:/Windows/Fonts/'+path,size*S)
def gradient(w,h,c1,c2):
 img=Image.new('RGB',(w,h)); px=img.load(); 
 for y in range(h):
  t=y/(h-1)
  for x in range(0,w,4):
   u=x/(w-1); k=min(1,max(0,0.55*t+0.45*u))
   r=int(c1[0]+(c2[0]-c1[0])*k); g=int(c1[1]+(c2[1]-c1[1])*k); b=int(c1[2]+(c2[2]-c1[2])*k)
   for xx in range(x,min(w,x+4)): px[xx,y]=(r,g,b)
 return img
def gear(d,cx,cy,r,teeth,color,width=2,angles=(0,360),fill=None):
 if fill:
  pts=[]
  for k in range(teeth*4):
   a=2*math.pi*k/(teeth*4); rr=r*(1.0 if k%2 else 0.86); pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
  d.polygon(pts,fill=fill,outline=color)
 else:
  for k in range(teeth):
   a0=math.radians(angles[0]+(angles[1]-angles[0])*k/teeth)
   rr=r*0.86
   d.arc([cx-rr,cy-rr,cx+rr,cy+rr],math.degrees(a0),math.degrees(a0+2*math.pi/teeth*0.56),fill=color,width=width)
  d.ellipse([cx-r*0.62,cy-r*0.62,cx+r*0.62,cy+r*0.62],outline=color,width=width)
  d.ellipse([cx-r*0.28,cy-r*0.28,cx+r*0.28,cy+r*0.28],outline=color,width=width)
  d.ellipse([cx-r*0.07,cy-r*0.07,cx+r*0.07,cy+r*0.07],fill=color)
def base(accent1=(255,178,100),accent2=(103,227,234),title=None):
 img=gradient(W,H,(5,9,14),(10,20,29))
 d=ImageDraw.Draw(img)
 # subtle grid
 for x in range(0,W,60*S): d.line([(x,0),(x,H)],fill=(18,28,38),width=1)
 for y in range(0,H,60*S): d.line([(0,y),(W,y)],fill=(18,28,38),width=1)
 # glow rings right
 for rr,al in [(430,40),(330,50),(240,58)]:
  d.ellipse([W-430*S-rr*S,H//2-rr*S,W-430*S+rr*S,H//2+rr*S],outline=(24+al//3,44+al//2,56+al//2),width=2)
 gear(d,W-430*S,H//2-20*S,205*S,17,accent1,width=3*S)
 gear(d,W-250*S,H//2+115*S,130*S,31,accent2,width=2*S)
 # brand
 d.text((72*S,56*S),'BIONIC HAND LAB',font=font('bahnschrift.ttf',22),fill=(238,243,248))
 d.text((72*S,92*S),'P3-ANIMATION  ·  17T / 31T ASSEMBLY',font=font('consola.ttf',13),fill=(127,148,166))
 d.line([(72*S,126*S),(W-72*S,126*S)],fill=(34,50,64),width=1)
 return img,d
def fade(img,f):
 if f>=1: return img
 return Image.eval(img,lambda v:int(v*f))
def intro():
 img,d=base()
 d.text((72*S,200*S),'17T / 31T',font=font('bahnschrift.ttf',85),fill=(242,247,251))
 d.text((72*S,300*S),'ASSEMBLY',font=font('bahnschrift.ttf',85),fill=(255,178,100))
 d.text((76*S,412*S),'PRESET VISUAL DEMONSTRATION',font=font('consola.ttf',24),fill=(103,227,234))
 d.text((76*S,458*S),'A complete, interactive 3D assembly animation built on the real CRAFT hand and gear assets.',font=font('segoeui.ttf',18),fill=(176,192,207))
 # badges
 bx=76*S; by=530*S
 for txt,col in [('P1.5  PASS',(139,227,168)),('P2  PASS',(139,227,168)),('P3-R4  BLOCKED',(255,178,100))]:
  w=d.textlength(txt,font=font('consola.ttf',13)); d.rounded_rectangle([bx,by,bx+w+30*S,by+36*S],radius=9*S,outline=col,width=1,fill=(12,22,31)); d.text((bx+15*S,by+10*S),txt,font=font('consola.ttf',13),fill=col); bx+=w+44*S
 d.rounded_rectangle([72*S,648*S,W-470*S,722*S],radius=10*S,fill=(28,20,13),outline=(137,93,50),width=1)
 d.text((92*S,662*S),'PRESET ANIMATION — NOT A PHYSICS-VERIFIED RESULT',font=font('bahnschrift.ttf',19),fill=(255,196,136))
 d.text((92*S,695*S),'Every motion is a choreographed timeline. P3-R1–R4 real grasp/assembly research remained BLOCKED.',font=font('segoeui.ttf',14),fill=(202,178,152))
 d.text((72*S,790*S),'Lei Meng  ·  evangel2022@163.com',font=font('segoeui.ttf',16),fill=(210,220,230))
 d.text((72*S,820*S),'Three.js presentation  ·  real CRAFT hand / 17T / 31T meshes  ·  local Poly Haven HDRI  ·  code Apache-2.0 / docs CC BY 4.0',font=font('segoeui.ttf',11),fill=(108,128,145))
 return img.resize((1440,900),Image.LANCZOS)
def outro():
 img,d=base()
 d.text((72*S,200*S),'PRESET ANIMATION',font=font('bahnschrift.ttf',68),fill=(242,247,251))
 d.text((72*S,282*S),'COMPLETE',font=font('bahnschrift.ttf',68),fill=(255,178,100))
 d.text((76*S,392*S),'17T ↔ 31T  ·  48.000 mm centre distance  ·  ω31 / ω17 = −17 / 31',font=font('consola.ttf',20),fill=(103,227,234))
 d.text((76*S,436*S),'12 stages  ·  72.0 s  ·  8 camera stations  ·  interactive timeline  ·  bilingual EN / ZH interface',font=font('segoeui.ttf',16),fill=(184,199,214))
 d.rounded_rectangle([72*S,516*S,W-470*S,620*S],radius=10*S,fill=(16,24,32),outline=(45,66,82),width=1)
 d.text((92*S,532*S),'REAL PHYSICS STATUS (UNCHANGED)',font=font('consola.ttf',13),fill=(141,163,181))
 d.text((92*S,560*S),'P1.5 PASS  ·  P2 PASS  ·  P3-R4 BLOCKED  ·  P4 not executed  ·  full V1.1 FAIL / PARTIAL',font=font('bahnschrift.ttf',21),fill=(238,243,248))
 d.text((92*S,594*S),'P3-R1/R2/R4 real grasp, release, reorientation, transport and assembly were not achieved.',font=font('segoeui.ttf',13),fill=(163,180,196))
 d.rounded_rectangle([72*S,648*S,W-470*S,718*S],radius=10*S,fill=(28,20,13),outline=(137,93,50),width=1)
 d.text((92*S,662*S),'THIS ANIMATION DOES NOT PROVE MECHANICAL FEASIBILITY OR CHANGE THE P3 RESEARCH VERDICT.',font=font('bahnschrift.ttf',16),fill=(255,196,136))
 d.text((92*S,692*S),'Grasp, pin retraction, lift, attitude, carry, insertion and transmission are preset tracks — not MuJoCo measurements.',font=font('segoeui.ttf',13),fill=(202,178,152))
 d.text((72*S,800*S),'Lei Meng  ·  evangel2022@163.com',font=font('segoeui.ttf',16),fill=(210,220,230))
 d.text((72*S,828*S),'CRAFT Hand MIT © 2026 Leo Lin  ·  Poly Haven CC0  ·  project code Apache-2.0  ·  docs CC BY 4.0',font=font('segoeui.ttf',11),fill=(108,128,145))
 return img.resize((1440,900),Image.LANCZOS)
def write_frames(img,prefix,n):
 for i in range(n):
  # gentle 0.35s fade-in; 0.25s fade-out
  f=min(1.0,(i+1)/(0.35*15)); f=min(f,(n-i)/(0.25*15)); f=min(1.0,f*1.4)
  fade(img,f).save(F/f'{prefix}_{i:05d}.jpg',quality=94,subsampling=0)
if __name__=='__main__':
 write_frames(intro(),'intro',45); write_frames(outro(),'outro',60)
 print('cards written',45,60)

