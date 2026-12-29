"""Replay any CL file. usage: simula.py <cl name> [pitch]"""
from baseline import *
n=sys.argv[1]; h=float(sys.argv[2]) if len(sys.argv)>2 else .1
T=target(h);s=Stock(BOX,h);log=[]
for o in read_cl(ROOT/f'cl/{n}.csv'):
    c=s.cut(o); r,B=metrics(s,T)
    log.append(dict(cl=n,pitch=h,op=o['op'],strategy=o['strategy'],tool=o['tool'],d=o['d'],zmin=float(o['xyz'][:,2].min()),**c,**r,bores=B))
    print(n,o['op'],o['strategy'],{k:round(v,3) for k,v in {**c,**r}.items()},[round(b['band_occ_pct'],3) for b in B],[round(b['column_mm3'],1) for b in B],flush=True)
json.dump(log,open(ROOT/f'dados/sim_{n}_{h}.json','w'),indent=1)
np.savez_compressed(ROOT/f'dados/zmap_{n}_{h}.npz',H=s.H.astype('f4'))
