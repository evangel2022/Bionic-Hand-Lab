import sys, time
sys.path.insert(0,"_research")
from render_gltf import render
jobs=[("metal_tool_chest",38,22),("bench_vice_01",38,22),("flathead_screwdriver",55,20),("adjustable_wrench",55,18),("plastic_crate_03",40,24),("metal_toolbox",40,22)]
for mid,az,el in jobs:
    print(mid)
    t=time.time()
    render(f"assets/polyhaven/models/{mid}/{mid}_1k.gltf", f"assets/gallery/renders/{mid}_gltf.png", az_deg=az, el_deg=el, zoom=0.80)
    print("   ",round(time.time()-t,1),"s")
