"""S3 material missing below the nominal part: locate peaks, measure the penetration normal to a refined reference, refine locally."""
import csv
from baseline import *
from numba import njit, prange
F=read_stl(ROOT/'stl/alvo_fino.stl')
@njit
def ptri(p,a,b,c):
    ab=b-a;ac=c-a;ap=p-a;d1=(ab*ap).sum();d2=(ac*ap).sum()
    if d1<=0 and d2<=0: q=a
    else:
        bp=p-b;d3=(ab*bp).sum();d4=(ac*bp).sum();cp=p-c;d5=(ab*cp).sum();d6=(ac*cp).sum()
        vc=d1*d4-d3*d2;vb=d5*d2-d1*d6;va=d3*d6-d5*d4
        if d3>=0 and d4<=d3: q=b
        elif d6>=0 and d5<=d6: q=c
        elif vc<=0 and d1>=0 and d3<=0: q=a+ab*(d1/(d1-d3))
        elif vb<=0 and d2>=0 and d6<=0: q=a+ac*(d2/(d2-d6))
        elif va<=0 and d4-d3>=0 and d5-d6>=0: q=b+(c-b)*((d4-d3)/((d4-d3)+(d5-d6)))
        else:
            s=1/(va+vb+vc); q=a+ab*vb*s+ac*vc*s
    return ((p-q)**2).sum()**.5
@njit(parallel=True)
def dist(P,T,lo,hi):
    o=np.empty(len(P))
    for i in prange(len(P)):
        b=1e9
        for t in range(len(T)):
            e=0.
            for k in range(3):
                g=max(lo[t,k]-P[i,k],P[i,k]-hi[t,k],0.); e+=g*g
            if e<b*b: b=min(b,ptri(P[i],T[t,0],T[t,1],T[t,2]))
        o[i]=b
    return o
lo,hi=F.min(1),F.max(1); ops=read_cl(ROOT/'cl/base_S3.csv'); rows=[]; peaks=[]
def ref(s): R=np.full(s.H.shape,-127.); raster_top(F,R,s.x0,s.y0,s.h); return R
for h in (.1,.125,.2):
    H=np.load(ROOT/f'dados/zmap_S3_{h}.npz')['H'].astype(float); s=Stock(BOX,h); x,y=s.grid(); Tc=target(h); Tf=ref(s)
    for nm,T in (('original mesh',Tc),('refined mesh',Tf)):
        d=np.clip(T-H,0,None); j,i=np.nonzero(d>.002); P=np.c_[x[i],y[j],H[j,i]]; n=dist(P,F,lo,hi); dz=d[j,i]
        r=dict(pitch_mm=h,reference=nm,missing_mm3=d.sum()*h*h,max_vertical_mm=d.max(),columns_vertical_gt_0p05=int((d>.05).sum()),max_normal_mm=n.max(),p99_normal_mm=np.quantile(n,.99),columns_normal_gt_0p01=int((n>.01).sum()),volume_where_normal_gt_0p01_mm3=dz[n>.01].sum()*h*h,volume_vertical_gt_1_mm3=d[d>1].sum()*h*h)
        rows.append(r); print({k:(round(v,4) if isinstance(v,float) else v) for k,v in r.items()},flush=True)
        if nm=='original mesh':
            for q in np.argsort(-dz)[:6]:
                if dz[q]>1: peaks.append((h,*P[q],dz[q],n[q]))
        q=np.argmax(n); print('   maior normal em',P[q].round(3),'vertical',round(dz[q],4))
print('\npicos'); out=[]
for h,px,py,pz,dv,n in peaks:
    e=dict(pitch_mm=h,x_mm=px,y_mm=py,cut_z_mm=pz,vertical_mm=dv,normal_to_refined_mm=n)
    for hh in (.02,.005):
        w=.5; s=Stock(((px-w,px+w),(py-w,py+w),(-127.,0.)),hh)
        for o in ops[:2]: s.cut(o)
        T=ref(s); d=np.clip(T-s.H,0,None); m=d>1
        e[f'columns_gt1mm_at_{hh}']=int(m.sum()); e[f'strip_width_mm_at_{hh}']=m.sum()*hh*hh/1.; e[f'missing_mm3_1x1mm_at_{hh}']=d.sum()*hh*hh; e[f'max_vertical_at_{hh}']=d.max()
    out.append(e); print({k:round(v,5) for k,v in e.items()},flush=True)
for f,R in (('T10_perda_S3.csv',rows),('T10b_picos_S3.csv',out)):
    w=csv.DictWriter(open(ROOT/'dados'/f,'w',newline=''),R[0].keys()); w.writeheader(); w.writerows({k:(round(v,6) if isinstance(v,float) else v) for k,v in r.items()} for r in R)
print('\ntolerancia dos arcos, passo 0,1 mm, referencia refinada')
import os
for f in ('s3_0.0005','base_S3','s3_0.02'):
    if not os.path.exists(ROOT/f'cl/{f}.csv'): continue
    s=Stock(BOX,.1); T=ref(s); L=[]
    for o in read_cl(ROOT/f'cl/{f}.csv'): s.cut(o); L.append(round(float(np.clip(T-s.H,0,None).sum()*.01),3))
    print(f,'perda acumulada por operacao mm3',L)
