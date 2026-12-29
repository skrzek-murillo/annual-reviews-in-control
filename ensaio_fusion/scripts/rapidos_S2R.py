"""Repaired S2: smallest vertical clearance between each rapid move of the contour operation and the replayed stock."""
import sys
from baseline import *
ops=read_cl(ROOT/'cl/rep2_S2.csv')
for h in (.2,.1):
    s=Stock(BOX,h)
    for o in ops[:3]: print(h,o['strategy'],s.cut(o))
    o=ops[3]; X=o['xyz']; k=o['kind']; print('contorno',len(X),'rapidos',int((k==0).sum()),'kinds',np.unique(k,return_counts=True))
    np.save(ROOT/f'dados/_S2R_pre_{h}.npy',s.H)
    # replay the contour move by move; before each rapid, overlap with a cutter enlarged by d mm in radius and lowered by e mm
    dt=np.where(k==1,np.linalg.norm(np.diff(X,axis=0,prepend=X[:1]),axis=1)/(10000/60),np.linalg.norm(np.diff(X,axis=0,prepend=X[:1]),axis=1)*60/100/1)
    x,y=s.grid(); R=o['d']/2; i=0; rows=[]
    while i<len(X):
        j=i
        while j+1<len(X) and k[j+1]!=1: j+=1
        if j>i: sweep(s.H,s.x0,s.y0,h,X[i:j+1],np.full(j+1-i,2,dtype=np.int64),R,0.)
        if j+1<len(X):
            P=X[j:j+2]; best={}
            for d,e in ((0,0),(.02,.02),(.1,.05),(.3,.1),(.6,.1),(1.,.1)):
                Q=P-[0,0,e]; T=s.H.copy() if False else None
                xa,xb=P[:,0].min()-R-2,P[:,0].max()+R+2; ya,yb=P[:,1].min()-R-2,P[:,1].max()+R+2
                ia,ib=max(0,np.searchsorted(x,xa)),np.searchsorted(x,xb); ja,jb=max(0,np.searchsorted(y,ya)),np.searchsorted(y,yb)
                H=np.ascontiguousarray(s.H[ja:jb,ia:ib]).copy(); v=sweep(H,x[ia],y[ja],h,np.ascontiguousarray(Q),np.array([1,1],dtype=np.int64),R+d,0.)[1] if H.size else 0.
                best[d]=round(float(v),4)
            if best[1.]>0: rows.append((j+1,P.round(3).tolist(),best,round(dt[:j+2].sum(),1)))
        i=j+1
    for r in sorted(rows,key=lambda r:[-r[2][q] for q in (0,.02,.1,.3,.6,1.)])[:12]: print(r)
    print(len(rows),'rapidos com contato na ferramenta ampliada em 1 mm; tempo total aprox',round(dt.sum(),1))
