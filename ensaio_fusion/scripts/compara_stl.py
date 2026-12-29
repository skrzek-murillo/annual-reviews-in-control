"""Z-map of each Fusion stock STL against the independent replay on the same grid."""
import sys
from baseline import *
r=sys.argv[1]; key={'S1':'S1','S2':'S2','S3':'S3','S4':'S4r'}[r]; j={'S1':3,'S2':1,'S3':2,'S4':0}[r]
org=np.array([-33,32,72.8]) if r!='S4' else np.array([228,47,47.6])
h=.1; s=Stock(BOX,h); M=read_stl(ROOT.parents[1]/f'Bloco_{j}.stl')-org
s.H[:]=-127; raster_top(M,s.H,s.x0,s.y0,h)
T=target(h); mt,B=metrics(s,T); ours=np.load(ROOT/f'dados/zmap_{key}_0.1.npz')['H'].astype(float)
d=s.H-ours; a=h*h/1000
# walls: columns within 0.6 mm of a step >1 mm in the replayed stock
from scipy.ndimage import maximum_filter,minimum_filter
wall=(maximum_filter(ours,13)-minimum_filter(ours,13))>1
out=dict(route=r,mesh_cm3=mesh_volume(M)/1000,zmap_of_mesh_cm3=mt['stock_cm3'],replay_cm3=float((ours+127).sum()*a),
 more_in_fusion_cm3=float(np.clip(d,0,None).sum()*a),less_in_fusion_cm3=float(np.clip(-d,0,None).sum()*a),
 share_near_walls_pct=float(100*np.abs(d)[wall].sum()/np.abs(d).sum()),median_abs_diff_off_walls_mm=float(np.median(np.abs(d[~wall]))),p99_off_walls_mm=float(np.quantile(np.abs(d[~wall]),.99)),
 fusion_excess_cm3=mt['excess_cm3'],fusion_band_pct=[b['band_occ_pct'] for b in B],fusion_sec110_pct=[b['sec110_occ_pct'] for b in B])
json.dump(out,open(ROOT/f'dados/compara_{r}.json','w'),indent=1); print({k:(round(v,3) if isinstance(v,float) else v) for k,v in out.items()})
