"""Same-view, same-scale, same-colour images of the four final stocks.
Heights: stock meshes exported from the Fusion simulation (Bloco_n.stl, 0.1 mm raster).
Colour: operation that last lowered each column in the independent replay of the Fusion cutter locations.
Red marks: start-to-end of rapid moves that remove more than 1 mm3 in the replay.
usage: imagens_estoque.py S1..S4 | figura"""
import sys
from baseline import *
from numba import njit, prange
from zmap import sweep
OUT=ROOT/'imagens'; OUT.mkdir(exist_ok=True)
KEY={'S1':'S1','S2':'S2','S3':'S3','S4':'S4r'}; NUM={'S1':3,'S2':1,'S3':2,'S4':0}
CLS={'face':1,'flat':1,'adaptive':2,'contour_new':3,'morphed_spiral':4,'drill':5,'circular':6}
COL=np.array([[176,176,176],[230,159,0],[86,180,233],[0,158,115],[204,121,167],[213,205,60],[0,84,160]],float)/255
NAME=['Uncut blank','Face or flat','Adaptive','Contour','Morph spiral','Drill','Circular']
RED=(.84,.05,.05)
def stock(r,h=.1):
    f=OUT/f'estoque_{r}.npz'
    if f.exists(): z=np.load(f); return z['H'],z['L'],z['R']
    s=Stock(BOX,h); L=np.zeros(s.H.shape,np.uint8); R=[]
    for o in read_cl(ROOT/f'cl/base_{KEY[r]}.csv'):
        P,K=o['xyz'],o['kind']; cot=1/np.tan(np.radians(o['tip']/2)) if o['tip']>0 else 0.
        old=s.H.copy(); i=1
        while i<len(P):
            j=i
            while j+1<len(P) and K[j+1]==K[i] and K[i]!=1: j+=1
            v=sweep(s.H,s.x0,s.y0,h,P[i-1:j+1],np.r_[0,K[i:j+1]],o['d']/2,cot)
            if K[i]==1 and v[1]>1: R.append([*P[i-1],*P[i],o['op'],v[1]])
            i=j+1
        L[s.H<old-1e-9]=CLS[o['strategy']]
    org=np.array([-33,32,72.8]) if r!='S4' else np.array([228,47,47.6])
    M=read_stl(ROOT.parents[1]/f'Bloco_{NUM[r]}.stl')-org
    rep=s.H; H=np.full(rep.shape,-127.); raster_top(M,H,s.x0,s.y0,h)
    miss=(L==0)&(H<-.05)
    if miss.any():
        from scipy.ndimage import distance_transform_edt
        ix=distance_transform_edt(L==0,return_distances=False,return_indices=True); L[miss]=L[tuple(ix)][miss]
    np.savez_compressed(f,H=H.astype('f4'),L=L,R=np.array(R)); print(r,'rapidos >1 mm3',len(R),'volume STL',(H+127).sum()*h*h/1000)
    return H,L,np.array(R)
E_=np.array([1.,-1.,1.]);E_/=np.linalg.norm(E_)                 # towards the eye, Fusion home view
U_=np.array([1.,1.,0.])/2**.5; V_=np.cross(E_,U_)
CEN=np.array([0,0,-63.5])
@njit(parallel=True,cache=True)
def cast(H,L,x0,y0,h,xa,xb,ya,yb,za,E,U,V,C,W,Hh,s):
    img=np.zeros((Hh,W,2),np.float32); lab=np.full((Hh,W),-1,np.int16); dep=np.full((Hh,W),1e9,np.float32)
    ny,nx=H.shape
    for r in prange(Hh):
        for c in range(W):
            u=(c+.5-W/2)*s; v=(Hh/2-r-.5)*s
            o=C+u*U+v*V+E*600.
            # entry into the bounding box
            t0=0.;t1=1e9
            for k,(a,b) in enumerate(((xa,xb),(ya,yb),(za,0.))):
                p=(a-o[k])/(-E[k]);q=(b-o[k])/(-E[k])
                t0=max(t0,min(p,q));t1=min(t1,max(p,q))
            if t0>=t1: continue
            st=h*.5; t=t0+1e-6; pi=-1;pj=-1
            while t<t1:
                x=o[0]-E[0]*t;y=o[1]-E[1]*t;z=o[2]-E[2]*t
                i=int((x-xa)/h);j=int((y-ya)/h)
                if 0<=i<nx and 0<=j<ny:
                    if z<=H[j,i]:
                        if pi<0 or z>H[j,i]-h*1.2:       # box side or top face
                            if pi<0 and z<H[j,i]-h*1.2:
                                lab[r,c]=0; f=.62 if abs(y-ya)<h*1.5 else .47; img[r,c,0]=f
                            else:
                                a=max(0,i-2);b=min(nx-1,i+2);d=max(0,j-2);e=min(ny-1,j+2)
                                gx=(H[j,b]-H[j,a])/((b-a)*h);gy=(H[e,i]-H[d,i])/((e-d)*h)
                                if abs(gx)>3: gx=0.
                                if abs(gy)>3: gy=0.
                                n=1/(1+gx*gx+gy*gy)**.5
                                img[r,c,0]=min(1.,.42+.58*max(0.,(-gx*.35+gy*.45+.82)*n)); lab[r,c]=L[j,i]
                        else:                              # vertical wall: colour of the cut in front of it
                            f=.68 if j!=pj and i==pi else .52
                            # smooth normal from height differences over a wider window
                            gx=0.;gy=0.
                            for m in range(-6,7):
                                for n2 in range(-6,7):
                                    jj=min(max(j+n2,0),ny-1);ii=min(max(i+m,0),nx-1)
                                    q=1. if H[jj,ii]>=z else 0.
                                    gx-=q*m;gy-=q*n2
                            g=(gx*gx+gy*gy)**.5
                            if g>0: f=.36+.34*max(0.,(gx*.35-gy*.9)/g)+.08
                            img[r,c,0]=f; lab[r,c]=L[pj,pi]
                        dep[r,c]=t; break
                    pi=i;pj=j
                t+=st
    return img,lab,dep
def render(r,W=2400,Hh=1720,s=.205,ss=2,marks=True):
    H,L,R=stock(r); H=H.astype(float); (xa,xb),(ya,yb),(za,zb)=BOX
    s2=s/ss
    img,lab,dep=cast(H,L,0,0,.1,xa,xb,ya,yb,za,E_,U_,V_,CEN,W*ss,Hh*ss,s2)
    rgb=np.ones((Hh*ss,W*ss,3)); m=lab>=0; rgb[m]=COL[lab[m]]*img[m][:,:1]*1.12
    # dark edges at depth or label discontinuities
    d=np.where(m,dep,900.); e=np.zeros_like(m)
    e[1:]|=np.abs(d[1:]-d[:-1])>1.5; e[:,1:]|=np.abs(d[:,1:]-d[:,:-1])>1.5
    rgb[e]*=.35
    rgb=np.clip(rgb,0,1).reshape(Hh,ss,W,ss,3).mean((1,3))
    # marks sit on the visible surface above the end point; in a bore, on the floor around it
    X=xa+.05+.1*np.arange(H.shape[1]); Y=ya+.05+.1*np.arange(H.shape[0]); pts=[]
    for q in R:
        x,y=np.clip(q[3],xa+4,xb-4),np.clip(q[4],ya+4,yb-4); z=H[int(np.clip((y-ya)/.1,0,H.shape[0]-1)),int(np.clip((x-xa)/.1,0,H.shape[1]-1))]
        for n,bx,by,D in BORES:
            if np.hypot(x-bx,y-by)<D/2+1:
                r1=16 if D<20 else 25; m=(np.abs(np.hypot(X[None,::5]-bx,Y[::5,None]-by)-r1)<1); z=np.median(H[::5,::5][m])
        p=np.array([x,y,z]); pts.append((W/2+(p-CEN)@U_/s,Hh/2-(p-CEN)@V_/s))
    return (rgb*255).astype(np.uint8),np.array(pts),R
if __name__=='__main__':
    from PIL import Image
    for r in sys.argv[1:]:
        a,p,R=render(r); Image.fromarray(a).save(OUT/f'teste_{r}.png'); print(r,a.shape,len(R))
