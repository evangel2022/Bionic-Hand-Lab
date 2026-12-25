import os, shutil, glob
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

G="assets/gallery"
BG=(13,15,20); PANEL=(20,23,30); FG=(240,242,246); MUTED=(154,163,178); ACCENT=(255,122,47); GREEN=(88,214,141); BORDER=(44,50,62)
F="/Windows/Fonts/"
def font(name,size): return ImageFont.truetype(F+name,size)
def text(d,xy,s,size=20,color=FG,bold=False,anchor="la"):
    d.text(xy,s,font=font("segoeuib.ttf" if bold else "segoeui.ttf",size),fill=color,anchor=anchor)
def mono(d,xy,s,size=15,color=MUTED,anchor="la"):
    d.text(xy,s,font=font("consola.ttf",size),fill=color,anchor=anchor)

# 0. copy candidate previews into gallery so it is self-contained
os.makedirs(f"{G}/candidates_hdri",exist_ok=True); os.makedirs(f"{G}/candidates_textures",exist_ok=True)
for i in ["aerodynamics_workshop","empty_workshop","machine_shop_01","machine_shop_02","machine_shop_03","university_workshop","industrial_workshop_foundry","studio_small_08","vintage_measuring_lab","white_studio_01"]:
    shutil.copyfile(f"_research/ph_previews/{i}.png",f"{G}/candidates_hdri/{i}.png")
for i in ["metal_plate","metal_plate_02","blue_metal_plate"]:
    shutil.copyfile(f"_research/ph_previews/{i}.png",f"{G}/candidates_textures/{i}.png")

# 1. actual HDRI tone-map
im=cv2.imread("assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr", cv2.IMREAD_ANYDEPTH|cv2.IMREAD_ANYCOLOR)
rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); x=rgb*0.5
y=np.clip((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14),0,1)
out=(np.power(y,1/2.2)*255).astype(np.uint8)
Image.fromarray(out).save(f"{G}/hdri_aerodynamics_workshop_equirect.png",optimize=True)
print("hdri equirect",out.shape)

# 2. texture maps sheet (from downloaded maps)
maps=[("metal_plate_diff_1k.jpg","DIFFUSE","sRGB albedo"),("metal_plate_nor_gl_1k.jpg","NORMAL","OpenGL +Y, tangent space"),("metal_plate_rough_1k.jpg","ROUGHNESS","linear, 0=smooth"),("metal_plate_metal_1k.jpg","METALNESS","linear, 0=dielectric"),("metal_plate_ao_1k.jpg","AO","linear, cavity occlusion")]
tw=296; pad=16; top=92; bottom=52
W=5*tw+6*pad; H=top+tw+72+bottom
sh=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(sh)
d.rectangle([0,0,W,4],fill=ACCENT)
text(d,(pad,22),"metal_plate — 1k PBR map set",32,bold=True)
text(d,(pad,62),"Decoded from the downloaded JPG files · 1024 × 1024 px each · Poly Haven · CC0 · Rob Tuytel",16,MUTED)
for i,(fn,label,sub) in enumerate(maps):
    x0=pad+i*(tw+pad); y0=top
    im=Image.open(f"assets/polyhaven/textures/metal_plate/{fn}").convert("RGB").resize((tw,tw),Image.LANCZOS)
    sh.paste(im,(x0,y0))
    d.rectangle([x0,y0,x0+tw-1,y0+tw-1],outline=BORDER,width=1)
    text(d,(x0,y0+tw+12),label,18,bold=True)
    text(d,(x0,y0+tw+34),sub,14,MUTED)
    mono(d,(x0,y0+tw+52),fn,12,(120,129,144))
sh.save(f"{G}/texture_metal_plate_maps.png",optimize=True)
print("texture maps sheet",sh.size)

# 3. models rendered contact sheet (from actual glTF renders)
models=[("metal_tool_chest","Metal Tool Chest","0.685 × 0.652 × 0.407 m · 13,360 tris","hero storage / workshop anchor"),
        ("bench_vice_01","Bench Vice 01","0.200 × 0.285 × 0.396 m · 2,864 tris","bench fixture / clamp reference"),
        ("flathead_screwdriver","Flathead Screwdriver","0.030 × 0.261 × 0.030 m · 2,300 tris","small hand-tool prop"),
        ("adjustable_wrench","Adjustable Wrench","0.068 × 0.254 × 0.031 m · 5,390 tris","hand-tool prop / grasp target"),
        ("plastic_crate_03","Plastic Crate 03","0.481 × 0.266 × 0.265 m · 21,740 tris","parts bin / container"),
        ("metal_toolbox","Metal Toolbox","0.400 × 0.305 × 0.271 m · 14,228 tris","optional secondary container")]
cols=3; rw,rh=440,317; gap=18; top=100; lab=92
W=cols*rw+(cols+1)*gap; H=top+2*(rh+lab+gap)+gap-16
sh=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(sh)
d.rectangle([0,0,W,4],fill=ACCENT)
text(d,(gap,24),"Selected models — rendered from the downloaded 1k glTF files",32,bold=True)
text(d,(gap,66),"Software rasterizer (NumPy + Pillow) using the actual glTF geometry, UVs, vertex normals and diffuse textures · 1000 × 720 px originals in renders/",15,MUTED)
for i,(mid,name,dims,role) in enumerate(models):
    x0=gap+(i%cols)*(rw+gap); y0=top+(i//cols)*(rh+lab+gap)
    im=Image.open(f"{G}/renders/{mid}_gltf.png").convert("RGB").resize((rw,rh),Image.LANCZOS)
    sh.paste(im,(x0,y0)); d.rectangle([x0,y0,x0+rw-1,y0+rh-1],outline=BORDER,width=1)
    text(d,(x0+2,y0+rh+10),name,21,bold=True)
    mono(d,(x0+2,y0+rh+38),dims,13,(150,160,176))
    text(d,(x0+2,y0+rh+60),role,14,MUTED)
sh.save(f"{G}/models_gltf_renders_contact.png",optimize=True)
print("models contact",sh.size)

# 4. HDRI candidates contact sheet
hd=[("aerodynamics_workshop","Aerodynamics Workshop","bright wind-tunnel lab · warm windows + red epoxy floor",True,"SELECTED"),
    ("empty_workshop","Empty Workshop","bare sunlit brick/wood shed · rustic",False,""),
    ("machine_shop_01","Machine Shop 01","warm timber-roofed machine hall · heavy industrial",False,""),
    ("machine_shop_02","Machine Shop 02","spacious machine hall, green floor · runner-up",False,""),
    ("machine_shop_03","Machine Shop 03","wood-roofed machine hall · heavy industrial",False,""),
    ("university_workshop","University Workshop","carpentry workshop · wood-dominated",False,""),
    ("industrial_workshop_foundry","Industrial Workshop Foundry","foundry with yellow gantries · too heavy",False,""),
    ("studio_small_08","Studio Small 08","clean white studio · no lab context",False,""),
    ("vintage_measuring_lab","Vintage Measuring Lab","green period lab · not modern",False,""),
    ("white_studio_01","White Studio 01","white infinity cove · no workshop identity",False,"")]
cols=4; rw,rh=360,225; gap=18; top=100; lab=66
rows=(len(hd)+cols-1)//cols
W=cols*rw+(cols+1)*gap; H=top+rows*(rh+lab+gap)+gap-14
sh=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(sh); d.rectangle([0,0,W,4],fill=ACCENT)
text(d,(gap,24),"HDRI candidates — curated for a modern precision lab",32,bold=True)
text(d,(gap,66),"Poly Haven 1k HDRIs evaluated from local preview images · selected: aerodynamics_workshop (1,488,808 bytes, 1024 × 512 equirectangular)",15,MUTED)
for i,(mid,name,tag,sel,badge) in enumerate(hd):
    x0=gap+(i%cols)*(rw+gap); y0=top+(i//cols)*(rh+lab+gap)
    im=Image.open(f"{G}/candidates_hdri/{mid}.png").convert("RGB").resize((rw,rh),Image.LANCZOS)
    sh.paste(im,(x0,y0))
    d.rectangle([x0,y0,x0+rw-1,y0+rh-1],outline=(ACCENT if sel else BORDER),width=(3 if sel else 1))
    if sel:
        bw=118; bh=30; bx=x0+rw-bw-10; by=y0+10
        d.rounded_rectangle([bx,by,bx+bw,by+bh],radius=6,fill=ACCENT)
        text(d,(bx+bw/2,by+bh/2),"SELECTED",14,(20,14,8),bold=True,anchor="mm")
    text(d,(x0+2,y0+rh+10),name,20,(255,180,130) if sel else FG,bold=True)
    text(d,(x0+2,y0+rh+36),tag,13,MUTED)
sh.save(f"{G}/hdri_candidates_contact.png",optimize=True)
print("hdri candidates",sh.size)

# 5. texture candidates contact sheet
tx=[("metal_plate","Metal Plate","dark worn diamond-plate steel · industrial, dark",True),
    ("metal_plate_02","Metal Plate 02","rusted / corroded dark sheet · heavier rust & pitting",False),
    ("blue_metal_plate","Blue Metal Plate","scratched painted blue steel · painted, not dark metal",False)]
cols=3; rw,rh=420,262; gap=20; top=100; lab=70
W=cols*rw+(cols+1)*gap; H=top+rh+lab+gap+14
sh=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(sh); d.rectangle([0,0,W,4],fill=ACCENT)
text(d,(gap,24),"PBR texture candidates — dark / industrial metal",32,bold=True)
text(d,(gap,66),"Poly Haven 1k texture previews · selected: metal_plate (dark diamond-plate steel; no clean brushed-metal set exists in the Poly Haven metal category)",15,MUTED)
for i,(mid,name,tag,sel) in enumerate(tx):
    x0=gap+i*(rw+gap); y0=top
    im=Image.open(f"{G}/candidates_textures/{mid}.png").convert("RGB").resize((rw,rh),Image.LANCZOS)
    sh.paste(im,(x0,y0)); d.rectangle([x0,y0,x0+rw-1,y0+rh-1],outline=(ACCENT if sel else BORDER),width=(3 if sel else 1))
    if sel:
        bw=118; bh=30; bx=x0+rw-bw-10; by=y0+10
        d.rounded_rectangle([bx,by,bx+bw,by+bh],radius=6,fill=ACCENT)
        text(d,(bx+bw/2,by+bh/2),"SELECTED",14,(20,14,8),bold=True,anchor="mm")
    text(d,(x0+2,y0+rh+12),name,21,(255,180,130) if sel else FG,bold=True)
    text(d,(x0+2,y0+rh+40),tag,14,MUTED)
sh.save(f"{G}/texture_candidates_contact.png",optimize=True)
print("texture candidates",sh.size)
