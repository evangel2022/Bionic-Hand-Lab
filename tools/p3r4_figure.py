from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFont
R=Path('reports/p3_r4'); F=R/'figures'; F.mkdir(parents=True,exist_ok=True)
def font(n,s):
 try:return ImageFont.truetype('C:/Windows/Fonts/'+n,s)
 except:return ImageFont.load_default()
W,H=1280,820; img=Image.new('RGB',(W,H),(8,12,18)); d=ImageDraw.Draw(img)
d.text((40,26),'R4-A actual 31T collision cross-section — solid web to r=28.5 mm (not a narrow hub)',font=font('bahnschrift.ttf',24),fill=(240,244,248))
# radial section: r horizontal 0..35mm, z vertical -8..8mm
x0,y0=120,420; sx=22; sz=26
def P(r,z): return (x0+r*sx, y0-z*sz)
# disc r3.13..28.5 z -7..7
d.rectangle([P(3.13,-7)[0],P(28.5,7)[1],P(28.5,-7)[0],P(3.13,7)[1]],fill=(70,95,120),outline=(160,200,225))
# bore white
d.rectangle([P(0,-7)[0],P(3.13,7)[1],P(3.13,-7)[0],P(0,7)[1]],fill=(8,12,18))
# teeth z -5..5 r28.5..33
for z0,z1 in [(-5,5)]:
 d.rectangle([P(28.5,z0)[0],P(33,z1)[1],P(33,z0)[0],P(28.5,z1)[1]],fill=(255,170,90),outline=(255,210,150))
# axes
d.line([P(0,0),P(35,0)],fill=(120,140,160)); d.line([P(0,-9),P(0,9)],fill=(120,140,160))
for r in (0,3.1,9.5,18,28.5,33):
 px,_=P(r,0); d.line((px,P(r,-8.2)[1],px,P(r,8.2)[1]),fill=(30,40,50)); d.text((px-10,y0+9*sz+8),str(r),font=font('consola.ttf',14),fill=(150,170,185))
for z in (-7,-5,0,5,7):
 _,py=P(0,z); d.text((55,py-8),str(z),font=font('consola.ttf',14),fill=(150,170,185)); d.line((P(0,z)[0],py,P(35,z)[0],py),fill=(24,34,46))
d.text((x0+4,y0-8*sz-34),'solid collision ring  r 3.13–28.5 mm, z ±7 mm',font=font('segoisb.ttf',18),fill=(190,220,240))
d.text((x0+28.5*sx+10,y0-3*sz),'teeth\nr 28.5–33\nz ±5',font=font('segoeui.ttf',16),fill=(255,200,150))
# inaccessible markers
d.text((x0+10*sz,y0+5.8*sz+30),'R4-C collar at r=18.6–20.4, z=42.5–55 → intersects solid disc (32 collar geoms / 114 contacts at rest)',font=font('segoeui.ttf',17),fill=(255,140,120))
d.text((x0+10*sz,y0+6.8*sz+32),'Hub / web / collar grasping impossible: only tooth rim (10 mm band) and top/bottom faces are exposed',font=font('segoeui.ttf',17),fill=(255,190,140))
# right panel
x=820
d.text((x,100),'What is actually accessible',font=font('seguisb.ttf',22),fill=(240,244,248))
lines=['31T collision = 24 ring pieces + 31 tooth pieces','ring global: r 3.13–28.5 mm, z ±7 mm (solid disc)','teeth global: r 28.5–33.0 mm, z ±5 mm','bore r 3.1 mm; no open spoke/web gap','','=> hub pinch: impossible (disc fills r<28.5)','=> low hub collar: impossible (collides)','=> side grasp only on 10 mm tooth rim band','   r 28.5–33 mm, z 45–55 mm at rest','','Pad radius 8–9.2 mm on a 4.5 mm radial tooth band:','small contact patches, weak anti-tilt lever arm.','','R4 evidence:','- 15k workspace map + 13 layouts x 71 candidates','- 75 diametric thumb-opposed pinch candidates: 0 OK','- pin engagement 2/4/6/8/10 mm: 0 OK','- C-wall / post cage / collar all fail','','R4 verdict: BLOCKED']
for i,t in enumerate(lines):
 d.text((x,140+i*27),t,font=font('segoeui.ttf',16),fill=(180,196,208) if not t.startswith(('=>','R4 verdict')) else (255,190,140))
img.save(F/'gear31_solid_disc_section.png'); print('figure saved')

