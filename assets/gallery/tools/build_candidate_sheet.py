from PIL import Image, ImageDraw, ImageFont
import os
BG=(13,15,20); FG=(240,242,246); MUTED=(154,163,178); ACCENT=(255,122,47); BORDER=(44,50,62); GREEN=(88,214,141)
F="/Windows/Fonts/"
def font(n,s): return ImageFont.truetype(F+n,s)
items=[("metal_tool_chest","Metal Tool Chest","hero storage · red",True),
 ("bench_vice_01","Bench Vice 01","bench fixture",True),
 ("flathead_screwdriver","Flathead Screwdriver","hand tool · grasp",True),
 ("adjustable_wrench","Adjustable Wrench","hand tool · grasp",True),
 ("plastic_crate_03","Plastic Crate 03","parts bin",True),
 ("metal_toolbox","Metal Toolbox","optional extra",True),
 ("drill_press_01","Drill Press 01","tall floor machine · too dominant",False),
 ("industrial_pastic_container","Industrial Plastic Container","blue, off-palette · duplicate bin",False),
 ("industrial_storage_cart","Industrial Storage Cart","green cabinet cart · duplicate storage",False),
 ("portable_welding_cart","Portable Welding Cart","gas cylinders · off-theme",False),
 ("tool_cart","Tool Cart","green rolling cart · duplicate",False),
 ("empty_workshop","—","",None)]
# only 11 real candidate thumbs exist; add a 12th "slot" is not honest -> use 11 items, 4x3 grid with 1 empty panel noting "other assets considered via API"
items=items[:11]
cols=4; rw,rh=320,213; gap=18; top=104; lab=58
rows=3
W=cols*rw+(cols+1)*gap; H=top+rows*(rh+lab+gap)+gap-10
sh=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(sh); d.rectangle([0,0,W,4],fill=ACCENT)
d.text((gap,24),"Model candidate pool — 11 reviewed, 6 downloaded",font=font("segoeuib.ttf",34),fill=FG)
d.text((gap,68),"Poly Haven props evaluated against the precision-lab brief · selected items downloaded as 1k glTF; rejected items documented only (no payload)",font=font("segoeui.ttf",16),fill=MUTED)
for i,(cid,name,tag,sel) in enumerate(items):
    x0=gap+(i%cols)*(rw+gap); y0=top+(i//cols)*(rh+lab+gap)
    p=f"assets/gallery/candidates_polyhaven/{cid}.png"
    im=Image.open(p).convert("RGB"); im.thumbnail((rw,rh),Image.LANCZOS)
    tile=Image.new("RGB",(rw,rh),(18,20,26))
    tile.paste(im,((rw-im.width)//2,(rh-im.height)//2)); sh.paste(tile,(x0,y0))
    d.rectangle([x0,y0,x0+rw-1,y0+rh-1],outline=(ACCENT if sel else BORDER),width=(3 if sel else 1))
    if sel:
        bw=94; bh=26; bx=x0+rw-bw-9; by=y0+9
        d.rounded_rectangle([bx,by,bx+bw,by+bh],radius=5,fill=ACCENT)
        d.text((bx+bw/2,by+bh/2),"SELECTED",(20,14,8),font=font("segoeuib.ttf",12),anchor="mm")
    d.text((x0+2,y0+rh+9),name,(255,180,130) if sel else FG,font=font("segoeuib.ttf",18))
    d.text((x0+2,y0+rh+33),tag,MUTED,font=font("segoeui.ttf",13))
# last panel: editorial note
i=len(items); x0=gap+(i%cols)*(rw+gap); y0=top+(i//cols)*(rh+lab+gap)
d.rounded_rectangle([x0,y0,x0+rw-1,y0+rh-1],radius=8,fill=(17,20,26),outline=BORDER,width=1)
d.text((x0+18,y0+22),"ALSO SCREENED VIA API",ACCENT,font=font("consolab.ttf",12))
notes=["drill press / welding cart / carts","were rejected for footprint,","palette or theme; only the","selected six were downloaded."]
for j,n in enumerate(notes): d.text((x0+18,y0+52+j*24),n,MUTED,font=font("segoeui.ttf",14))
sh.save("assets/gallery/models_candidates_contact.png",optimize=True)
print(sh.size)

