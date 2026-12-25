from PIL import Image, ImageDraw, ImageFont
import math
W,H=1920,480; S=2
def font(n,s): return ImageFont.truetype('C:/Windows/Fonts/'+n,s*S)
img=Image.new('RGB',(W*S,H*S)); px=img.load()
for y in range(H*S):
 t=y/(H*S-1)
 for x in range(0,W*S,4):
  u=x/(W*S-1); k=min(1,max(0,.55*t+.45*u)); r=int(4+5*k); g=int(8+10*k); b=int(13+14*k)
  for xx in range(x,min(W*S,x+4)): px[xx,y]=(r,g,b)
d=ImageDraw.Draw(img)
for x in range(0,W*S,64*S): d.line([(x,0),(x,H*S)],fill=(15,24,33),width=1)
for y in range(0,H*S,64*S): d.line([(0,y),(W*S,y)],fill=(15,24,33),width=1)
# gears right
def gear(cx,cy,r,teeth,color,fill=None,width=3):
 pts=[]
 for k in range(teeth*4):
  a=2*math.pi*k/(teeth*4); rr=r*(1.0 if k%2 else .86); pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
 d.polygon(pts,fill=fill,outline=color,width=width)
 d.ellipse([cx-r*.68,cy-r*.68,cx+r*.68,cy+r*.68],outline=color,width=max(2,width//2))
 d.ellipse([cx-r*.36,cy-r*.36,cx+r*.36,cy+r*.36],outline=color,width=max(2,width//2))
 d.ellipse([cx-r*.075,cy-r*.075,cx+r*.075,cy+r*.075],fill=color)
gear(1640*S,235*S,140*S,31,(255,178,100),(27,21,14),5*S)
gear(1640*S-48*(140/33)*S,235*S,19*(140/33)*S,17,(140,213,222),(15,26,34),4*S)
for rr in range(210,110,-40): d.ellipse([1640*S-rr*S,235*S-rr*S,1640*S+rr*S,235*S+rr*S],outline=(26,46,60),width=2)
# text
d.text((72*S,54*S),'BIONIC HAND LAB',font=font('bahnschrift.ttf',23),fill=(240,245,250))
d.text((72*S,92*S),'PRECISION DEXTEROUS ASSEMBLY  ·  17T / 31T  ·  v1.1.0',font=font('consola.ttf',12),fill=(128,149,166))
d.text((70*S,150*S),'PRECISION IN MOTION',font=font('bahnschrift.ttf',62),fill=(244,248,252))
d.text((70*S,228*S),'17T / 31T ASSEMBLY SHOWCASE',font=font('bahnschrift.ttf',38),fill=(255,178,100))
d.text((74*S,296*S),'Real CRAFT hand topology  ·  real gear geometry  ·  exact 48.000 mm mesh  ·  ω31/ω17 = −17/31',font=font('segoeui.ttf',15),fill=(165,183,199))
x=74*S
for txt,col in [('P1.5  PASS',(139,227,168)),('P2  PASS',(139,227,168)),('P3-R4  BLOCKED',(255,178,100)),('PRESET ANIMATION · NOT PHYSICS-VERIFIED',(255,178,100))]:
 w=d.textlength(txt,font=font('consola.ttf',11)); d.rounded_rectangle([x,346*S,x+w+26*S,376*S],radius=8*S,fill=(10,17,24),outline=col,width=1); d.text((x+13*S,355*S),txt,font=font('consola.ttf',11),fill=col); x+=w+34*S
d.text((72*S,430*S),'Lei Meng  ·  evangel2022@163.com',font=font('segoeui.ttf',13),fill=(205,216,228))
img.resize((W,H),Image.LANCZOS).save('docs/media/v1_1_0_banner.png'); print('banner ok')
