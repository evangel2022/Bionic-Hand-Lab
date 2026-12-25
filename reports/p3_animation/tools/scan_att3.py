exec(open('animation/tools/scan_timing.py').read().split("print('LIFT scan")[0])
L=(.056,.070,.060); Pc=(.060,.060,.068); C=(.048,.064,.060)
# ATT at fixed L
for fix in ('L','C'):
 worst=0; wt=0; minh=99
 for k in range(31):
  u=k/30; e=eio(u)
  c=lp(HP['LIFT'],HP['ATT'],eio(u/0.5)) if u<.5 else lp(HP['ATT'],HP['CARRY'],eio((u-.5)/.5))
  p=L if fix=='L' else C
  yaw=30*eio(u); tx=12*math.sin(math.pi*u); ty=6*math.sin(math.pi*u)
  h,pen,h17=ev(c,p,yaw,tx,ty); worst=max(worst,pen); minh=min(minh,h)
  if pen>=worst: wt=u
 print('ATT fixed',fix,'worst pen',round(worst,2),'at',round(wt,2),'minhand',minh)
# transport: start L or C; hand ATT/CARRY -> CARRY; gear -> Pc; yaw 30->65
for start,stp in [('L',L),('C',C)]:
 worst=0; wt=0; minh=99
 for k in range(31):
  u=k/30; e=eio(u)
  c=lp(HP['ATT'],HP['CARRY'],e) if start=='L' else HP['CARRY']
  p=[stp[i]+(Pc[i]-stp[i])*e for i in range(3)]
  yaw=30+(65-30)*e
  h,pen,h17=ev(c,p,yaw,0,0); worst=max(worst,pen); minh=min(minh,h)
  if pen>=worst: wt=u
 print('TRANSPORT from',start,'worst pen',round(worst,2),'at',round(wt,2),'minhand',minh)
