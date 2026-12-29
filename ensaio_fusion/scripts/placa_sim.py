"""Local Z-map replay of the native plate operations, one fresh hole per plan."""
from zmap import *
import json,csv,re
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]; h=float(sys.argv[1]) if len(sys.argv)>1 else .05
H=dict((q[0],q[1:]) for q in [('B01',-50,22,12,30,0),('B02',0,22,20,30,0),('B03',50,22,32,30,0),('B04',-50,-22,12,12,1),('B05',0,-22,20,18,1),('B06',50,-22,32,24,1)])
names=[r['name'] for r in json.load(open(ROOT/'dados/placa_validade_nativa.json',encoding='utf-8'))]
ops=read_cl(ROOT/'cl/placa.csv'); assert len(ops)==len(names)==72,(len(ops),len(names))
old={r['case']:r for r in csv.DictReader(open(ROOT/'dados/placa_solidos_ideais_original.csv'))}
plans={}
for n,o in zip(names,ops): plans.setdefault(n.rsplit('_',1)[0],[]).append(o)
rows=[]
for case,seq in plans.items():
    x,y,d,dep,blind=H[case[:3]]; R=d/2+4.0137   # window offset avoids grid lines on nominal walls
    n=int(2*R/h)
    s=Stock(((x-R,x-R+n*h),(y-R,y-R+n*h),(-30.,0.)),h)
    X,Y=np.meshgrid(*s.grid()); T=np.where((X-x)**2+(Y-y)**2<=(d/2)**2,-float(dep),0.); rap=0
    for o in seq: rap+=s.cut(o)['rapid_cm3']*1000
    D=s.H-T; res=float(np.clip(D,0,None).sum()*h*h); gou=float(np.clip(-D,0,None).sum()*h*h); v=np.pi*d*d/4*dep
    q=old[case]; rows.append(dict(case=case,residual_mm3=round(res,2),overcut_mm3=round(gou,2),max_error_pct_of_hole=round(100*max(res,gou)/v,3),rapid_mm3=round(rap,2),
      ideal_residual_mm3=q['residual_mm3'],ideal_overcut_mm3=q['overcut_mm3'],ideal_exact=q['exact'],original_context_accepts=q['context'],original_separate=q['separate'],original_joint=q['joint'],original_radial=q['radial']))
w=csv.DictWriter(open(ROOT/f'dados/placa_nativa_{h}.csv','w',newline=''),list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(*[r[k] for k in ('case','residual_mm3','ideal_residual_mm3','overcut_mm3','ideal_overcut_mm3','max_error_pct_of_hole','ideal_exact','original_context_accepts','rapid_mm3')])
