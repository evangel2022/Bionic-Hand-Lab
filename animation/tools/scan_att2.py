exec(open('animation/tools/scan_timing.py').read().split("print('LIFT scan")[0])
# ATT scan 2: hand leads; gear position lags
for hs in (0.35,0.45,0.55):
 for g0 in (0.0,0.2,0.35,0.5):
  worst=0; minc=999; wt=0
  for k in range(31):
   u=k/30
   # hand: LIFT -> ATT by hs, then ATT->CARRY over rest
   if u<hs: c=lp(HP['LIFT'],HP['ATT'],eio(u/hs))
   else: c=lp(HP['ATT'],HP['CARRY'],eio((u-hs)/(1-hs)))
   ep=eio(max(0,min(1,(u-g0)/(1-g0))))
   p=[L[i]+(C[i]-L[i])*ep for i in range(3)]
   yaw=30*eio(min(1,u/max(hs,1e-6)))
   tx=12*math.sin(math.pi*min(1,u/0.9)); ty=6*math.sin(math.pi*min(1,u/0.9))
   h,pen,h17=ev(c,p,yaw,tx,ty)
   if pen>worst: worst=pen; wt=u
   minc=min(minc,h)
  print('hs',hs,'g0',g0,'worst pen',round(worst,2),'at u',round(wt,2),'minhand',minc)
