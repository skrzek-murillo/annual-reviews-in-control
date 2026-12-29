import sys,json,time,numpy as np,csv
from pathlib import Path
from zmap import *
ROOT=Path(__file__).resolve().parents[1]
BOX=((-193.5,193.5),(-113.,113.),(-127.,0.))
ORG={'S1':(-33,32,72.8)}
def target(h):
    p=ROOT/'dados'/f'alvo_{h}.npy'
    if p.exists(): return np.load(p)
    T=read_stl(ROOT/'stl/alvo_nominal.stl')-np.array(ORG['S1'])
    s=Stock(BOX,h); s.H[:]=-127.
    raster_top(T,s.H,s.x0,s.y0,h)
    np.save(p,s.H); return s.H
def metrics(s,T):
    x,y=s.grid(); X,Y=np.meshgrid(x,y); a=s.h**2
    d=s.H-T
    exc,mis=np.clip(d,0,None),np.clip(-d,0,None)
    r=dict(stock_cm3=s.volume()/1000,excess_cm3=float(exc.sum())*a/1000,missing_cm3=float(mis.sum())*a/1000,
           max_gouge_mm=float(mis.max()))
    # gouge deeper than 0.05 mm away from vertical walls is reported separately
    B=[];allb=np.zeros(d.shape,bool)
    for n,bx,by,D in BORES:
        m=(X-bx)**2+(Y-by)**2<=(D/2)**2; allb|=m
        occ=np.clip(np.minimum(s.H[m],-93.)+127,0,None).sum()*a
        sec=(s.H[m]>-110).sum()*a
        B.append(dict(bore=n,band_occ_pct=100*occ/(m.sum()*a*34),sec110_occ_pct=100*(s.H[m]>-110).sum()/m.sum(),
             column_mm3=float((s.H[m]+127).sum()*a),open_through_pct=100*float((s.H[m]<=-127+1e-6).sum())/m.sum()))
    r['bore_columns_cm3']=sum(b['column_mm3'] for b in B)/1000
    r['elsewhere_cm3']=r['excess_cm3']-r['bore_columns_cm3']
    r['band_cm3']=sum(b['band_occ_pct']/100*np.pi/4*dict((q[0],q[3]) for q in BORES)[b['bore']]**2*34 for b in B)/1000
    return r,B
if __name__=='__main__':
    route,h=sys.argv[1],float(sys.argv[2])
    ops=read_cl(ROOT/f'cl/base_{route}.csv')
    T=target(h); s=Stock(BOX,h); t=time.time(); log=[]
    for o in ops:
        c=s.cut(o); r,B=metrics(s,T)
        log.append(dict(route=route,pitch=h,op=o['op'],strategy=o['strategy'],tool=o['tool'],d=o['d'],zmin=float(o['xyz'][:,2].min()),**c,**r,bores=B))
        print(route,h,o['op'],o['strategy'],{k:round(v,3) for k,v in {**c,**r}.items()},[round(b['band_occ_pct'],2) for b in B],[round(b['sec110_occ_pct'],1) for b in B],flush=True)
    json.dump(log,open(ROOT/f'dados/base_{route}_{h}.json','w'),indent=1)
    np.savez_compressed(ROOT/f'dados/zmap_{route}_{h}.npz',H=s.H.astype('f4'))
    print('t',round(time.time()-t,1))
