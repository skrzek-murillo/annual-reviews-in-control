"""Verify the reduced final-stock measurements and make the manuscript table."""
from pathlib import Path
import csv
root=Path(__file__).resolve().parent
def read(f):
    with (root/'data'/(f+'.csv')).open() as h:return list(csv.DictReader(h))
rows=read('final_stocks')
H=read('bore_stocks')
C=read('stock_sensitivity')
assert [(r['route'],r['stock_file']) for r in rows]==[('S1','Bloco_3.stl'),('S2','Bloco_1.stl'),('S3','Bloco_2.stl'),('S4','Bloco_0.stl')]
out=[]
for x in rows:
    r=x['route']
    keys=['stock_cm3','excess_cm3','band_occupied_cm3','ideal_bore_removal_cm3','remaining_excess_cm3']
    stock,extra,band,rem,other=[float(x[k]) for k in keys]
    assert abs(stock-extra+float(x['missing_cm3'])-float(x['reference_mesh_cm3']))<1e-6
    assert band<rem and abs(extra-rem-other)<1e-6
    assert abs(band-sum(float(h['occupied_mm3']) for h in H if h['route']==r)/1000)<1e-6
    assert abs(rem-sum(float(h['full_column_mm3']) for h in H if h['route']==r)/1000)<1e-6
    assert float(x['missing_cm3'])<.003
    values=[t for t in C if t['route']==r]
    assert len(values)==7
    assert all(abs(extra-float(t['excess_cm3']))<(.054 if t['axis']=='coarse' else 8.31) for t in values)
    out.append(' & '.join([r]+[f'{float(x[k]):.2f}' for k in keys])+r' \\')
(root.parent/'generated/stock_rows.tex').write_text('\\newcommand{\\stockRows}{%\n'+'\n'.join(out)+'\n}\n')
print('\n'.join(out))
