"""Vector figure of ideal radial proposals, from the computed file only."""
from pathlib import Path
from csv import DictReader
from math import isclose
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Rectangle
from matplotlib.lines import Line2D
root=Path(__file__).resolve().parent
rows=list(DictReader((root/'data/radial_comparison.csv').open()))
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.4,'pdf.fonttype':42})
fig=plt.figure(figsize=(6.3,2.17))
c='#18394c'
band='#aad8d5'
gap='#e8ad6a'
def txt(x,y,s,size=8.4,w='normal',align='center'):
    fig.text(x,y,s,ha=align,va='center',fontsize=size,weight=w,color=c)
for j,(var,title) in enumerate([('periphery','(a)  Outer sweep'),('pilot_periphery','(b)  Pilot and outer sweep'),('connected','(c)  Overlapping sweeps')]):
    sub=[r for r in rows if r['variant']==var]
    r=next(r for r in sub if r['bore']=='Bore_02')
    assert all(r[k]==sub[-1][k] for k in r if k!='bore')
    R,o,L,u=[float(r[k]) for k in ('bore_radius_mm','orbit_mm','outer_band_from_mm','core_to_mm')]
    x0=(j+.5)/3
    txt(x0,.936,title,8.2,'bold')
    a=fig.add_axes([x0-.116,.225,.232,.635],aspect='equal',xlim=(-21,21),ylim=(-21,21))
    a.axis('off')
    a.add_patch(Circle((0,0),R,ec=c,fc=band,lw=1.1))
    if L>u:a.add_patch(Circle((0,0),L,ec=c,lw=.64,fc=gap))
    if L>u>0:a.add_patch(Circle((0,0),u,ec=c,lw=.64,fc=band))
    if u>L:a.add_patch(Circle((0,0),u,ec='none',fc='#56a8a5'))
    for rad in [o]+([u-(R-o)] if u>L else []):
        a.add_patch(Circle((0,0),rad,fc='none',ec=c,ls=(0,(3,2)),lw=.88))
    a.plot(0,0,'+',color=c,ms=4,mew=.7)
    txt(x0,.177,f"{sum(float(s['unswept_mm3']) for s in sub)/1000:.2f} cm³ unswept",8.1)
for x,color,title in [(.076,band,'Covered'),(.338,gap,'Uncovered'),(.627,None,'Cutter centre orbit')]:
    if color:fig.add_artist(Rectangle((x,.02),.025,.054,facecolor=color,edgecolor=c,transform=fig.transFigure,lw=.6))
    else:fig.add_artist(Line2D([x-.007,x+.028],[.046,.046],ls=(0,(3,2)),color=c,transform=fig.transFigure,lw=.9))
    txt(x+.041,.05,title,7.65,align='left')
fig.savefig(root.parent/'figures/radial_comparison.pdf',metadata={'CreationDate':None,'ModDate':None})
