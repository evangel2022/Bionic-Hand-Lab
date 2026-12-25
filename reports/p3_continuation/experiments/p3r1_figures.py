from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFont
R=Path('reports/p3_continuation'); F=R/'figures'; F.mkdir(parents=True,exist_ok=True); E=R/'experiments'
def font(n,s):
 try: return ImageFont.truetype('C:/Windows/Fonts/'+n,s)
 except: return ImageFont.load_default()
def canvas(w=1280,h=820,title=''):
 img=Image.new('RGB',(w,h),(8,12,18)); d=ImageDraw.Draw(img); d.text((40,26),title,font=font('bahnschrift.ttf',24),fill=(240,244,248)); return img,d
def color(c):
 c=max(0,min(1,c)); 
 # blue->cyan->orange
 if c<0.5: a=(40,70,100); b=(60,180,200); t=c/0.5
 else: a=(60,180,200); b=(255,160,70); t=(c-0.5)/0.5
 return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
# workspace maps
wm=json.load(open(E/'workspace31_map.json'))['centers']
for key,fname in [('rim_z50','workspace31_rim_z50.png'),('rim_z45','workspace31_rim_z45.png'),('hub_z50','workspace31_hub_z50.png')]:
 img,d=canvas(title=f'31T grasp kinematic feasibility map — {key}  (15,000 random hand configs, pad centres)')
 x0,y0=40,100; x1,y1=1000,760
 d.rectangle([x0,y0,x1,y1],outline=(70,85,100),width=1)
 def mp(x,y): return (x0+(x+16)/80*(x1-x0), y1-(y-52)/70*(y1-y0))
 for x in range(-16,65,8):
  px,_=mp(x,52); d.line((px,y0,px,y1),fill=(28,36,46)); d.text((px-10,y1+8),str(x),font=font('consola.ttf',14),fill=(140,160,175))
 for y in range(52,121,8):
  _,py=mp(-16,y); d.line((x0,py,x1,py),fill=(28,36,46)); d.text((x0-34,py-8),str(y),font=font('consola.ttf',14),fill=(140,160,175))
 for k,v in wm[key].items():
  x,y=[float(t) for t in k.split(',')]; px,py=mp(x,y)
  col=color(v['coverage']); r=9 if v['npad']>=4 else 7
  d.rectangle([px-r,py-r,px+r,py+r],fill=col)
 A=(12.1,68.1); B=(60.1,68.1); N2=(48,88)
 for (cx,cy),lab,cc in [(A,'A (17T shaft)',(255,230,120)),(B,'B = A + 48.000 mm',(255,140,90)),(N2,'N2 (48,88) candidate',(120,230,255))]:
  px,py=mp(cx,cy); d.ellipse([px-6,py-6,px+6,py+6],outline=cc,width=3); d.text((px+10,py-8),lab,font=font('segoeui.ttf',15),fill=cc)
 # gear A footprint radius 19 and 31T at N2 radius 33
 px,py=mp(*A); rr=19/80*(x1-x0); d.ellipse([px-rr,py-rr,px+rr,py+rr],outline=(255,230,120,120),width=2)
 px,py=mp(*N2); rr=33/80*(x1-x0); d.ellipse([px-rr,py-rr,px+rr,py+rr],outline=(120,230,255,110),width=2)
 d.text((1040,110),'Legend',font=font('seguisb.ttf',22),fill=(240,244,248))
 d.text((1040,150),'square = candidate centre',font=font('segoeui.ttf',15),fill=(180,196,208)); d.text((1040,174),'colour = angular coverage',font=font('segoeui.ttf',15),fill=(180,196,208)); d.rectangle([1040,202,1062,222],fill=color(0.35)); d.text((1070,204),'0.35 (open)',font=font('consola.ttf',14),fill=(180,196,208)); d.rectangle([1040,230,1062,250],fill=color(0.65)); d.text((1070,232),'0.65 (caged)',font=font('consola.ttf',14),fill=(180,196,208))
 # swatches
 for i,c in enumerate([0.35,0.45,0.55,0.65]):
  d.rectangle([1040,280+i*26,1062,298+i*26],fill=color(c)); d.text((1070,282+i*26),f'{c:.2f}',font=font('consola.ttf',14),fill=(180,196,208))
 d.text((1040,410),'Notes',font=font('seguisb.ttf',20),fill=(240,244,248))
 for i,ln in enumerate(['- pad centres in 36-46 mm annulus,','  |dz|<=10 mm, >=3 pads, >=2 non-thumb','- N2 must be >=29.5 mm from A (ring','  clears seated 17T) and >=20.5 mm from B','  (stage-B seat clearance)','- rim_z50: %d centres >=0.55' % len(wm['rim_z50']),'- rim_z45: %d centres >=0.55' % len(wm['rim_z45']),'- hub_z50: %d centres >=0.40' % len(wm['hub_z50'])]): d.text((1040,446+i*24),ln,font=font('segoeui.ttf',14),fill=(170,186,200))
 d.text((1040,690),'R1 conclusion: INFEASIBLE',font=font('seguisb.ttf',18),fill=(255,170,120)); d.text((1040,716),'with current fixed CRAFT hand',font=font('seguisb.ttf',18),fill=(255,170,120))
 img.save(F/fname)
# dynamic screen scatter
ml=json.load(open(E/'multi_layout_screen.json'))
img,d=canvas(title='31T dynamic screening — 13 layouts × 71 IK/dynamic candidates (home → close → pin2 retract → curl lift)')
x0,y0=90,100; x1,y1=780,700; d.rectangle([x0,y0,x1,y1],outline=(70,85,100)); d.line((x0,y1-80,x1,y1-80),fill=(120,140,160),width=1); d.text((x0+8,y1-104),'target: lift tilt <= 15 deg, free (nest=0)',font=font('segoeui.ttf',14),fill=(160,180,195))
def sx(v): return x0+max(0,min(1,v/100))*(x1-x0)
def sy(v): return y1-max(0,min(1,(v-20)/75))*(y1-y0)
for v in range(0,101,20): d.text((sx(v)-10,y1+12),str(v),font=font('consola.ttf',14),fill=(140,160,175))
for v in range(20,96,15): d.text((x0-36,sy(v)-8),str(v),font=font('consola.ttf',14),fill=(140,160,175))
d.text((x0+220,y1+40),'after-retract gear axis tilt (deg)',font=font('segoeui.ttf',16),fill=(190,205,215)); d.text((20,y0+260),'lift tilt (deg)',font=font('segoeui.ttf',16),fill=(190,205,215))
for r in ml:
 px=sx(r['after_retract']['tilt']); py=sy(r['lift']['tilt'])
 free=r['lift']['nest']==0 and r['lift']['hand']>=3
 col=(80,235,190) if (free and r['lift']['tilt']<=20) else ((255,150,80) if free else (120,140,160))
 d.ellipse([px-5,py-5,px+5,py+5],fill=col,outline=(20,28,36))
# legend
d.text((830,110),'Candidates',font=font('seguisb.ttf',22),fill=(240,244,248))
d.ellipse([840,160,850,170],fill=(80,235,190)); d.text((860,155),'free lift (nest=0) & tilt<=20°',font=font('segoeui.ttf',15),fill=(190,205,215))
d.ellipse([840,190,850,200],fill=(255,150,80)); d.text((860,185),'free lift, tilt>20°',font=font('segoeui.ttf',15),fill=(190,205,215))
d.ellipse([840,220,850,230],fill=(120,140,160)); d.text((860,215),'nest/guide contact remains',font=font('segoeui.ttf',15),fill=(190,205,215))
for i,ln in enumerate(['Total: 71 candidates / 13 N2–B layouts','Free lift (nest=0, hand>=3): 12','Of those tilt<=20°: 1 (layout 12 c6)','Lift tilt<=15°: 3 (all nest>0 or far)','Usable for 48 mm assembly: 0','','The only low-tilt free lift (19.0°)','ended at (22.6,53.9,70.3) mm — about','50 mm from its B and 19° tilt; not a','transportable assembly grasp.','','Dominant failure: pin2 retract tilts','flat-grasped gears to 30–90°.']): d.text((830,280+i*25),ln,font=font('segoeui.ttf',15),fill=(180,196,208) if i not in (0,4,11) else (255,190,140))
img.save(F/'dynamic_screen_summary.png')
# fixture comparison bars
fc=json.load(open(E/'r2_fixture_comparison.json'))['modes']
img,d=canvas(title='R2 passive fixture comparison — layout2 c0 grip at N2=(48,88), B=(60.1,68.1)')
labels=['grasp','after pin2 retract','lift (moderate target)']; modes=['none','posts','cwall']; colors={'none':(120,150,175),'posts':(255,170,90),'cwall':(120,210,230)}
for mi,mode in enumerate(modes):
 rec=fc[mode]; vals=[rec['grasp']['stats']['tilt'],rec['after_retract']['stats']['tilt'],rec['lifts'][0]['stats']['tilt']]; gs=[len(rec['grasp']['guide']),len(rec['after_retract']['guide']),len(rec['lifts'][0]['guide'])]
 for i,v in enumerate(vals):
  x=140+mi*150+i*360; top=640; h=v/80*480; d.rectangle([x,top-h,x+90,top],fill=colors[mode]); d.text((x-10,top-h-24),f'{v:.1f}°',font=font('consola.ttf',16),fill=(240,244,248)); d.text((x+2,top+10),labels[i][:16],font=font('segoeui.ttf',13),fill=(170,186,200)); d.text((x+4,top+30),(f'guide contacts {gs[i]}' if gs[i] else 'no guide contact'),font=font('segoeui.ttf',12),fill=(120,220,190) if gs[i]==0 else (255,170,120))
 d.text((140+mi*150,700),mode,font=font('seguisb.ttf',20),fill=colors[mode])
for yv in range(0,81,20):
 py=640-yv/80*480; d.line((110,py,820,py),fill=(30,40,50)); d.text((70,py-8),f'{yv}°',font=font('consola.ttf',13),fill=(140,160,175))
d.text((850,120),'Outcome',font=font('seguisb.ttf',22),fill=(240,244,248))
for i,ln in enumerate(['none: grasp flat 1.9°, but gear is','  pushed out to 60.7° on pin2 retract','  (no support).','posts: gear rides up/out of cage;','  guide contact remains; 36.6° at lift.','C-wall: gear wedges against wall;','  5 guide contacts; lift unchanged at','  z=57.2 mm, 37.5° — fixture supports it.','','Conclusion: NOT_READY /','INFEASIBLE_WITH_CURRENT_HARDWARE.','No mode gives a free, flat, hand-only','lift that can be transported to B.']): d.text((850,160+i*25),ln,font=font('segoeui.ttf',15),fill=(255,190,140) if i>=9 else (180,196,208))
img.save(F/'fixture_comparison.png')
print('figures',len(list(F.glob('*.png'))))

