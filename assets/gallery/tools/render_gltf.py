import os, sys, time, math
import numpy as np
import trimesh
from PIL import Image, ImageFilter

def load_geometry(gltf):
    s = trimesh.load(gltf, process=False)
    V=[]; N=[]; UV=[]; F=[]; TEX=[]; TEXID=[]; OFF=0
    tex_cache={}
    for node in s.graph.nodes_geometry:
        T, gname = s.graph[node]
        geo = s.geometry[gname]
        if len(geo.faces)==0: continue
        v = trimesh.transform_points(geo.vertices, T).astype(np.float64)
        R = T[:3,:3]
        n = geo.vertex_normals.astype(np.float64) @ R.T
        ln = np.linalg.norm(n,axis=1,keepdims=True); ln[ln==0]=1; n=n/ln
        uv = geo.visual.uv.astype(np.float64) if geo.visual.uv is not None else np.zeros((len(v),2))
        mat = getattr(geo.visual,"material",None)
        tex = getattr(mat,"baseColorTexture",None) if mat is not None else None
        if tex is not None:
            key=getattr(tex,"filename",None) or id(tex)
            if key not in tex_cache:
                arr=np.asarray(tex.convert("RGB"),dtype=np.float64)/255.0
                tex_cache[key]=arr
            tid=list(tex_cache.keys()).index(key)
        else:
            if "flat" not in tex_cache:
                bc=getattr(mat,"baseColorFactor",None) if mat is not None else None
                col=(np.array(bc[:3],dtype=np.float64)/255.0 if bc is not None and max(bc)>1 else (np.array(bc[:3],dtype=np.float64) if bc is not None else np.array([0.62,0.64,0.68])))
                tex_cache["flat"]=(col[None,None,:]*np.ones((4,4,1)))
            tid=list(tex_cache.keys()).index("flat")
        V.append(v); N.append(n); UV.append(uv); F.append(geo.faces + OFF); TEXID.append(np.full(len(geo.faces), tid, dtype=np.int32)); OFF += len(v)
    return np.vstack(V), np.vstack(N), np.vstack(UV), np.vstack(F), np.concatenate(TEXID), [tex_cache[k] for k in tex_cache]

def render(gltf, out_png, size=(1000,720), az_deg=38.0, el_deg=22.0, fov_deg=30.0, zoom=0.86, bg_top=(30,33,40), bg_bot=(13,14,18), shadow=True, exposure=1.0):
    V,N,UV,F,TEXID,TEX = load_geometry(gltf)
    W,H = size
    center = (V.min(axis=0)+V.max(axis=0))/2
    radius = np.linalg.norm(V.max(axis=0)-V.min(axis=0))/2
    az=math.radians(az_deg); el=math.radians(el_deg)
    cam = center + radius*5.2*np.array([math.cos(el)*math.sin(az), math.sin(el), math.cos(el)*math.cos(az)])
    fwd = center-cam; fwd/=np.linalg.norm(fwd)
    wup=np.array([0.0,1.0,0.0])
    right=np.cross(fwd,wup); right/=np.linalg.norm(right)
    up=np.cross(right,fwd)
    P=V-cam
    x=P@right; y=P@up; z=P@fwd
    focal=(H/2)/math.tan(math.radians(fov_deg)/2)
    sx=focal*x/z; sy=focal*y/z
    # auto fit in projected space
    s=min((W*zoom)/(sx.max()-sx.min()), (H*zoom)/(sy.max()-sy.min()))
    cx=(sx.max()+sx.min())/2; cy=(sy.max()+sy.min())/2
    px=W/2 + (sx-cx)*s; py=H/2 - (sy-cy)*s
    # background
    yy=np.linspace(0,1,H)[:,None,None]
    bg=(np.array(bg_top)[None,None,:]*(1-yy)+np.array(bg_bot)[None,None,:]*yy)
    bg=np.repeat(bg,W,axis=1)
    # radial glow behind object
    xg=np.linspace(-1,1,W)[None,:]; yg=np.linspace(-1,1,H)[:,None]
    glow=np.exp(-((xg-0.05)**2/0.55+(yg-0.05)**2/0.55))
    bg=bg+glow[:,:,None]*np.array([18,20,25])[None,None,:]
    img=np.clip(bg,0,255).astype(np.float64)/255.0
    if shadow:
        sh=Image.new("L",(W,H),0); 
        # soft contact shadow ellipse
        from PIL import ImageDraw
        dr=ImageDraw.Draw(sh)
        dr.ellipse([W*0.22,H*0.78,W*0.78,H*0.94],fill=120)
        sh=sh.filter(ImageFilter.GaussianBlur(28))
        sha=np.asarray(sh,dtype=np.float64)/255.0
        img=img*(1-0.55*sha[:,:,None])
    zbuf=np.full((H,W), np.inf)
    t0=time.time()
    # light directions (from surface to light)
    L1=-0.42*right+0.72*up-0.55*fwd; L1/=np.linalg.norm(L1)
    L2= 0.65*right+0.15*up-0.35*fwd; L2/=np.linalg.norm(L2)
    for fi in range(len(F)):
        ia,ib,ic=F[fi]
        x0,y0,z0=px[ia],py[ia],z[ia]; x1,y1,z1=px[ib],py[ib],z[ib]; x2,y2,z2=px[ic],py[ic],z[ic]
        minx=max(int(math.floor(min(x0,x1,x2))),0); maxx=min(int(math.ceil(max(x0,x1,x2))),W-1)
        miny=max(int(math.floor(min(y0,y1,y2))),0); maxy=min(int(math.ceil(max(y0,y1,y2))),H-1)
        if minx>maxx or miny>maxy: continue
        area=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(area)<1e-9: continue
        xs=np.arange(minx,maxx+1)+0.5; ys=np.arange(miny,maxy+1)+0.5
        gx,gy=np.meshgrid(xs,ys)
        w0=((x1-gx)*(y2-gy)-(x2-gx)*(y1-gy))/area
        w1=((x2-gx)*(y0-gy)-(x0-gx)*(y2-gy))/area
        w2=1.0-w0-w1
        mask=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
        if not mask.any(): continue
        iz=w0/z0+w1/z1+w2/z2
        zz=1.0/iz
        sub=zbuf[miny:maxy+1,minx:maxx+1]
        m=mask&(zz<sub)
        if not m.any(): continue
        sub[m]=zz[m]
        # interpolate normal & uv
        na=N[ia]; nb=N[ib]; nc=N[ic]
        # flip vertex normals if triangle faces away from camera
        fn=np.cross(V[ib]-V[ia],V[ic]-V[ia]); fn/= (np.linalg.norm(fn)+1e-12)
        if np.dot(fn, (cam-(V[ia]+V[ib]+V[ic])/3.0))<0:
            na=-na; nb=-nb; nc=-nc
        ww0=(w0[m]*1/z0)/iz[m]; ww1=(w1[m]*1/z1)/iz[m]; ww2=(w2[m]*1/z2)/iz[m]
        nx=ww0*na[0]+ww1*nb[0]+ww2*nc[0]; ny=ww0*na[1]+ww1*nb[1]+ww2*nc[1]; nz=ww0*na[2]+ww1*nb[2]+ww2*nc[2]
        nl=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-12
        nx/=nl; ny/=nl; nz/=nl
        d1=np.maximum(nx*L1[0]+ny*L1[1]+nz*L1[2],0); d2=np.maximum(nx*L2[0]+ny*L2[1]+nz*L2[2],0)
        shade=(0.40+0.72*d1+0.22*d2)*exposure
        # uv
        uva=UV[ia]; uvb=UV[ib]; uvc=UV[ic]
        u=ww0*uva[0]+ww1*uvb[0]+ww2*uvc[0]; v=ww0*uva[1]+ww1*uvb[1]+ww2*uvc[1]
        tex=TEX[TEXID[fi]]
        th,tw=tex.shape[:2]
        tx=np.clip((u%1.0*tw).astype(np.int32),0,tw-1); ty=np.clip(((1.0-(v%1.0))*th).astype(np.int32),0,th-1)
        col=tex[ty,tx]
        col=np.clip(col*shade[:,None],0,1.0)
        region=img[miny:maxy+1,minx:maxx+1]
        region[m]=col
    print(f"  rendered {len(F)} tris in {time.time()-t0:.1f}s")
    os.makedirs(os.path.dirname(out_png),exist_ok=True)
    Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save(out_png,optimize=True)
    return out_png

if __name__=="__main__":
    render("assets/polyhaven/models/metal_tool_chest/metal_tool_chest_1k.gltf","assets/gallery/renders/metal_tool_chest_gltf.png")

