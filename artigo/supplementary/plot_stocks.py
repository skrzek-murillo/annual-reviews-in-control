"""Actual STL sections and volumes, calculated with fusion/measure_final.py."""
from pathlib import Path
import csv,json
from collections import defaultdict
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Circle,Polygon,Rectangle
root=Path(__file__).resolve().parent
def read(n):
    with (root/'data'/(n+'.csv')).open() as f:return list(csv.DictReader(f))
B=json.loads((root/'observations/section_geometry.json').read_text())['bores']
P=defaultdict(list)
for row in read('stock_profiles'):
    P[row['route'],row['bore']].append((float(row['dx_mm']),float(row['dy_mm'])))
S=read('final_stocks')
D=read('section_decisions')
H=read('bore_stocks')
vals=defaultdict(list)
for h in H:
    route=h['route']
    key=h['bore']
    x=next(v for v in D if v['source']=='report' and v['route']==route and v['bore']==key)
    vals[x['joined']].append(float(h['occupied_pct']))
assert max(vals['1'])<min(vals['0'])
for status,v in vals.items():print(status,len(v),min(v),max(v))
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.3,'pdf.fonttype':42})
c='#1a3648'
amber='#e0a356'
teal='#147675'
dull='#adbed0'
fig=plt.figure(figsize=(6.28,3.13))
def txt(x,y,s,sz=8.2,w='normal',align='left',color=c):
    fig.text(x,y,s,ha=align,va='center',fontsize=sz,weight=w,color=color)
txt(.012,.952,'(a)  Bore sections at 17 mm',9.1,'bold')
txt(.505,.952,'(b)  Excess stock (cm³)',9.1,'bold')
left=fig.add_axes([.068,.144,.398,.74])
right=fig.add_axes([.505,.144,.478,.74])
left.set(xlim=(-25,225),ylim=(-31,181),aspect='equal')
right.set(xlim=(0,392),ylim=(-31,181))
for a in (left,right):a.axis('off')
for k in range(5):
    left.text(50*k,179,f'0{k+1}',color=c,fontsize=8,ha='center',va='center')
for n in [0,100,200,300]:
    right.plot([n,n],[-19,166],color='#d5dde1',lw=.6,zorder=0)
    right.text(n,179,str(n),fontsize=7.5,color=c,ha='center',va='center')
for i,row in enumerate(S):
    route=row['route']
    y=(3-i)*50
    total=float(row['excess_cm3'])
    full=float(row['ideal_bore_removal_cm3'])
    rem=float(row['remaining_excess_cm3'])
    assert abs(total-rem-full)<.0001
    assert abs(float(row['band_occupied_cm3'])-sum(float(k['occupied_mm3']) for k in H if k['route']==route)/1000)<1e-6
    left.text(-28,y,route,color=c,fontsize=8.7,ha='right',va='center',weight='bold')
    for j,b in enumerate(B):
        x=50*j
        path=P[route,b['bore']]
        left.add_patch(Circle((x,y),b['diameter']/2,fc=amber,ec=c,lw=.49))
        if path:left.add_patch(Polygon([(x+u,y+v) for u,v in path],fc='white',ec=c,lw=.30))
    right.barh(y,full,height=22,color=teal)
    right.barh(y,rem,height=22,left=full,color=dull)
    right.text(total+8,y,f'{total:.1f}',color=c,weight='bold',va='center',fontsize=8.2)
for x,color,title in [(.016,amber,'Stock inside nominal bore'),(.436,teal,'Full bore columns'),(.752,dull,'Other regions')]:
    fig.add_artist(Rectangle((x,.047),.022,.042,facecolor=color,edgecolor=c,lw=.4,transform=fig.transFigure))
    txt(x+.032,.069,title,7.8)
fig.savefig(root.parent/'figures/stock_comparison.pdf',metadata={'CreationDate':None,'ModDate':None})
