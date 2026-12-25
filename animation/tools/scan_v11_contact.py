exec(open('animation/tools/scan_timing.py').read().split("print('LIFT scan")[0])
NEST=(.036,.090,.050); C=(.048,.064,.060)
print('LIFT gs/hoff scan (current poses)')
for hoff in (0.0,0.08,0.15):
 for gs in (0.40,0.45,0.50,0.55,0.60):
  worst=0; wt=0; minh=999
  for k in range(31):
   u=k/30
   c=lp(HP['GRASP'],HP['LIFT'],eio(max(0,min(1,(u-hoff)/(1-hoff)))))
   e=eio(max(0,min(1,u/gs))); p=[NEST[i]+(C[i]-NEST[i])*e for i in range(3)]; p[2]+=.0025*math.sin(math.pi*min(1,u/gs))
   h,pen,h17=ev(c,p,0,0,0); worst=max(worst,pen); minh=min(minh,h)
   if pen>=worst: wt=u
  print(' hoff',hoff,'gs',gs,'worst',round(worst,2),'at',round(wt,2),'minhand',minh)
# phase pulse variants for hand17
print('PHASE pose hand17 (gear moved far)')
base=HP['PHASE']
for label,delta in [('no pulse',(0,0,0)),('ring+2,pinky-2,t3+2',(2,-2,2)),('ring+1,pinky-1,t3+1',(1,-1,1))]:
 c=list(base); c[7]+=delta[0]; c[10]+=delta[1]; c[13]+=delta[2]
 n,pen,h17=ev(c,(.15,.15,.15)); print(label,'hand17 contacts',h17)
