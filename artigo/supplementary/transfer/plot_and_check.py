"""Read the archived local results, verify the tables and draw the transfer figure."""
import csv, statistics, math
from collections import Counter
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from transfer import save
HERE=Path(__file__).resolve().parent
OUT=HERE/'output'
def get(name,base=OUT):
    with (base/(name+'.csv')).open() as stream:return list(csv.DictReader(stream))
st=get('trials')
assert len(st)==60 and len({t['case'] for t in st})==60
assert sum(int(t['exact']) for t in st)==15
for t in get('comparison'):
    k=t['test']
    assert int(t['proceed'])==sum(int(r[k]) for r in st)
    assert int(t['nonmatching_proceed'])==sum(int(r[k])*(1-int(r['exact'])) for r in st)
assert {r['variant'] for r in st if not int(r['exact_after'])}=={'prior'}
assert len(get('workflow_trace'))==180
assert len(get('roles'))==60
for k in ['first_match','without_strategy','without_tooling','without_parameter','final_match']:
    print(k,sum(int(d[k]) for d in get('roles')))
for arm in ['solids','procedural','OWL']:
    times=[float(r['batch_seconds']) for r in get('runtime') if r['arm']==arm]
    rows=[r for r in get('workflow_trace') if r['arm']==arm]
    print(arm,times,statistics.median(times),sum(int(r['n_eval']) for r in rows))
    assert len(rows)==60 and all(int(r['final_ok']) for r in rows)
for item in get('roles'):
    case=item['case']
    assert len({r['proposal'] for r in get('workflow_trace') if r['case']==case})==1
    assert next(r for r in st if r['case']==case)['exact_after']==item['first_match']
a=get('bore_stocks',HERE.parent/'data')
sens=[]
for limit in [0,5,10,20]:
    row={'max_occupancy_pct':limit}
    for i in ['S1','S2','S3','S4']:
        row[i]=sum(t['route']==i and float(t['occupied_pct'])<=limit for t in a)
    row['count']=sum(row[x] for x in ['S1','S2','S3','S4'])
    sens.append(row)
print(sens)
save(OUT/'stock_screen.csv',sens)
ink='#192f43';teal='#0c726e';rust='#ae4a24';fog='#eaf0f5';grey='#597184'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':9.2,'text.color':ink,'axes.labelcolor':ink,'pdf.fonttype':42})
fig=plt.figure(figsize=(7.35,2.94))
a=fig.add_axes([.026,.19,.448,.695])
a.set_aspect('equal')
a.set_xlim(-82,82);a.set_ylim(-51.5,51.5);a.axis('off')
a.add_patch(Rectangle((-80,-50),160,100,facecolor=fog,edgecolor=ink,lw=1.1))
for row in get('features'):
    x,y,d,h=[float(row[k]) for k in ['x','y','d','h']]
    blind=row['blind']=='True'
    a.add_patch(Circle((x,y),d/2,fc='#a7d6d2' if blind else 'white',ec=teal if blind else ink,lw=1.05))
    a.text(x,y+(-21 if blind else 21),row['name']+'  '+('d'+str(int(h)) if blind else 'TH'),ha='center',va='center',fontsize=8.3)
    a.text(x,0.5,'Ø'+str(int(d)),ha='center',va='center',weight='bold',fontsize=9)
fig.text(.025,.935,'(a)  Plate B, dimensions in mm',weight='bold',fontsize=10.4)
fig.text(.025,.110,'TH = through     d = blind depth',fontsize=8.85)
fig.text(.025,.052,'Plate size 160 × 100 × 30 mm',fontsize=8.85)
fig.text(.516,.935,'(b)  Plans sent forward unchanged',weight='bold',fontsize=10.4)
ax=fig.add_axes([.710,.238,.263,.64])
data=get('comparison')
for i,r in enumerate(data):
    wrong=int(r['nonmatching_proceed']);good=int(r['proceed'])-wrong
    ax.barh(i,good,color=teal,height=.58)
    ax.barh(i,wrong,color=rust,left=good,height=.58)
    ax.text(good/2,i,str(good),color='white',weight='bold',ha='center',va='center')
    ax.text(good+wrong/2,i,str(wrong),color='white',weight='bold',ha='center',va='center')
ax.set(xlim=(0,43),ylim=(3.5,-.5),yticks=range(4),yticklabels=['Separate tests','Same operation','+ Radial coverage','+ Centre and floor'],xticks=[0,10,20,30,40])
ax.tick_params(length=0,pad=4,labelcolor=ink,labelsize=8.9)
for k,v in ax.spines.items():v.set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis='x',color='#d9e1e5',lw=.6)
for x,col,lab in [(.515,teal,'Solid matches'),(.749,rust,'Solid differs')]:
    fig.add_artist(Rectangle((x,.058),.019,.035,fc=col,transform=fig.transFigure))
    fig.text(x+.025,.059,lab,fontsize=8.9)
fig.savefig(HERE.parents[1]/'figures'/'plate_transfer.pdf',bbox_inches='tight',pad_inches=.02)
