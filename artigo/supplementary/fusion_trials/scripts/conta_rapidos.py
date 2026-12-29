# Depth reached below the stock top against flute length, and count of rapid moves through stock at several thresholds
import sys
from baseline import *
from zmap import sweep
r=sys.argv[1]; h=.25; s=Stock(BOX,h)
print(r,'BOX',BOX)
for o in read_cl(ROOT/f'cl/base_{r}.csv'):
    P,K=o['xyz'],o['kind']; cot=1/np.tan(np.radians(o['tip']/2)) if o['tip']>0 else 0.
    v=[];i=1
    while i<len(P):
        j=i
        while j+1<len(P) and K[j+1]==K[i] and K[i]!=1: j+=1
        q=sweep(s.H,s.x0,s.y0,h,P[i-1:j+1],np.r_[0,K[i:j+1]],o['d']/2,cot)
        if K[i]==1: v.append(q[1])
        i=j+1
    v=np.array(v or [0]); print(r,o['op'],'D',o['d'],'zmin',round(P[:,2].min(),2),'rapidos',len(v),{t:int((v>t).sum()) for t in (0,1,5,50,500)},'menores',np.round(np.sort(v[v>0])[:8],1).tolist())
