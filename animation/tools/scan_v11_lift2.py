exec(open('animation/tools/scan_timing.py').read().split("print('LIFT scan")[0])
NEST=(.036,.090,.050); C=(.048,.064,.060)
for hs in (0.40,0.50,0.60,0.70,0.85):
 for g0 in (0.0,0.15,0.30):
  worst=0; wt=0; minh=999
  for k in range(31):
   u=k/30
   c=lp(HP['GRASP'],HP['LIFT'],eio(max(0,min(1,u/hs))))
   e=eio(max(0,min(1,(u-g0)/(1-g0)))); p=[NEST[i]+(C[i]-NEST[i])*e for i in range(3)]; p[2]+=.0025*math.sin(math.pi*max(0,min(1,(u-g0)/(1-g0))))
   h,pen,h17=ev(c,p,0,0,0); worst=max(worst,pen); minh=min(minh,h)
   if pen>=worst: wt=u
  print('hs',hs,'g0',g0,'worst',round(worst,2),'at',round(wt,2),'minhand',minh)
