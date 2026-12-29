"""Five bores of S3 before and after operations 4 and 5, by replay in local windows and by the exported mesh."""
import csv
from baseline import *
Z=[.25,1,5,17,34,40]     # mm above the base (Z=-127)
def wall(s,bx,by,R,z,nsec=180):
    x,y=s.grid(); X,Y=np.meshgrid(x-bx,y-by); r=np.hypot(X,Y); sol=s.H>-127+z
    inn=r<=R; area=inn.sum()*s.h**2; op=(inn&~sol).sum()*s.h**2
    # radial stock: first solid column outside the largest open radius, by sector
    k=((np.arctan2(Y,X)+np.pi)/(2*np.pi)*nsec).astype(int)%nsec; gap=[]
    for q in range(nsec):
        m=(k==q)&(r<=R+1.5); o=np.argsort(r[m]); rr=r[m][o]; ss=sol[m][o]
        if not (~ss).any(): gap.append(np.nan); continue
        last=np.flatnonzero(~ss)[-1]; gap.append(R-rr[last]-s.h/2)
    core=(inn&sol&(r<R-3)).sum()*s.h**2
    g=np.array(gap); g=g[~np.isnan(g)]
    return dict(open_mm2=op,occupied_pct=100*(1-op/area),equiv_radius_mm=(R*R*op/area)**.5,gap_equiv_mm=R-(R*R*op/area)**.5,
      gap_mean_mm=g.mean() if len(g) else np.nan,gap_min_mm=g.min() if len(g) else np.nan,gap_max_mm=g.max() if len(g) else np.nan,core_mm2=core)
def run(label,cl,h):
    out=[]; ops=read_cl(cl)
    for n,bx,by,D in BORES:
        R=D/2; w=np.ceil(R+2); s=Stock(((bx-w,bx+w),(by-w,by+w),(-127.,0.)),h)
        for o in ops:
            s.cut(o)
            if o['op']>=3:
                for z in Z: out.append(dict(source=label,pitch_mm=h,state=f"after op {o['op']}",bore=n[-2:],nominal_radius_mm=R,z_above_base_mm=z,**wall(s,bx,by,R,z)))
    return out
if __name__=='__main__':
    rows=[]
    for t,f,hs in (('replay, arcs 0.002 mm',ROOT/'cl/base_S3.csv',(.1,.05,.025)),('replay, arcs 0.0005 mm',ROOT/'cl/s3_0.0005.csv',(.05,)),('replay, arcs 0.02 mm',ROOT/'cl/s3_0.02.csv',(.05,))):
        for h in hs: rows+=run(t,f,h)
    M=read_stl(ROOT.parents[1]/'Bloco_2.stl')-np.array([-33,32,72.8])
    for n,bx,by,D in BORES:
        R=D/2; w=np.ceil(R+2); s=Stock(((bx-w,bx+w),(by-w,by+w),(-127.,0.)),.05); s.H[:]=-127; raster_top(M,s.H,s.x0,s.y0,.05)
        for z in Z: rows.append(dict(source='Fusion mesh (original export)',pitch_mm=.05,state='after op 5',bore=n[-2:],nominal_radius_mm=R,z_above_base_mm=z,**wall(s,bx,by,R,z)))
    with open(ROOT/'dados/T9_furos_S3.csv','w',newline='') as f:
        w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows({k:(round(v,4) if isinstance(v,float) else v) for k,v in r.items()} for r in rows)
    for r in rows:
        if r['z_above_base_mm'] in (.25,1,17,34) and (r['pitch_mm']==.05): print(r['source'][:22],r['state'],r['bore'],r['z_above_base_mm'],'occ',round(r['occupied_pct'],2),'gapeq',round(r['gap_equiv_mm'],3),'gap',*(round(r[k],3) for k in ('gap_mean_mm','gap_min_mm','gap_max_mm')),'core',round(r['core_mm2'],1))
