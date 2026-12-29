"""Draw the measured reference section and the operation-wise audit from released data."""
import csv, json
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, FancyBboxPatch
root=Path(__file__).resolve().parent
def read(name):
    with (root/name).open() as f:return list(csv.DictReader(f))
bores=json.loads((root/'observations/section_geometry.json').read_text())['bores']
outline=[(float(r['x']),float(r['y'])) for r in read('observations/section_outline.csv')]
rows=[r for r in read('data/section_trials.csv') if r['source']=='report']
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.4,'pdf.fonttype':42})
navy='#203D51'
fig=plt.figure(figsize=(6.3,2.51))
def axat(rect,x,y):
    a=fig.add_axes(rect)
    a.set(xlim=x,ylim=y)
    a.axis('off')
    return a
def label(x,y,txt,size=8.3,weight='normal',color=navy,ha='left'):
    fig.text(x,y,txt,ha=ha,va='center',fontsize=size,weight=weight,color=color)
label(.012,.947,'(a)  STEP section at mid-band',9.1,'bold')
label(.47,.947,'(b)  Operations in report order',9.1,'bold')
a=axat([.005,.205,.435,.695],[-207,207],[-137,137])
a.set_aspect('equal')
a.add_patch(Polygon(outline,fc='#DAE3E9',ec=navy,lw=1.12))
for bore in bores:
    x,y=bore['x'],bore['y']
    d=bore['diameter']
    a.add_patch(Circle((x,y),d/2,fc='white',ec=navy,lw=.9))
    k=bore['bore'][-2:]
    a.annotate(k,(x,y+d/2),(x+(10 if k in ['01','04'] else 0),y+d/2+32),
                fontsize=8.2,ha='center',color=navy,weight='bold',
                arrowprops=dict(arrowstyle='-',color=navy,lw=.6,shrinkA=1,shrinkB=1))
a.plot([-170,-120],[82,82],color=navy,lw=1.5)
a.text(-113,82,'50 mm',size=7.4,va='center',color=navy)
label(.216,.222,'01, 03, 04   Ø17.5     •     02, 05   Ø38.5 mm',7.55,ha='center')
b=axat([.456,.192,.54,.687],[-1.15,4.56],[-.55,4.05])
for j in range(5):b.text(j,3.79,str(j+1),color=navy,ha='center',va='center',size=8)
colors=['#EEF1F4','#EDDBC1','#C4D4E2','#08746F']
keys=['Neither','Depth only','Diameter only','Both']
for i in range(4):
    yy=3-i
    route='S'+str(i+1)
    b.text(-.68,yy,route,ha='right',va='center',color=navy,weight='bold')
    for r in rows:
        if r['route']!=route or r['bore']!='Bore_01':continue
        j=int(r['operation'].split('.')[1])-1
        index=int(r['reaches'])+2*int(r['fits'])
        assert all((q['fits'],q['reaches'])==(r['fits'],r['reaches']) for q in rows if q['operation']==r['operation'])
        b.add_patch(FancyBboxPatch((j-.452,yy-.417),.904,.834,boxstyle='round,pad=0,rounding_size=.08',fc=colors[index],ec='#ADB8BE',lw=.45))
        b.text(j,yy,r['tool']+' '+['–','Z','D','ZD'][index],ha='center',va='center',color='white' if index==3 else navy,fontsize=7.2,weight='bold')
for x,i in [(.055,3),(.256,1),(.486,2),(.786,0)]:
    fig.add_artist(FancyBboxPatch((x,.047),.025,.061,boxstyle='round,pad=0,rounding_size=.006',fc=colors[i],ec='#8796A2',lw=.5,transform=fig.transFigure))
    label(x+.036,.078,['–  Neither','Z  Depth only','D  Diameter only','ZD  Both'][i],7.85)
fig.savefig(root.parent/'figures/section_audit.pdf',metadata={'CreationDate':None,'ModDate':None})
