"""Article figures: native toolpaths, final Fusion stocks and excess maps of S1-S4 (English labels)."""
from imagens_estoque import *
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from PIL import Image
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42})
RT=['S1','S2','S3','S4']; FUS={'S1':0,'S2':4,'S3':21,'S4':58}; EXC={'S1':207.34,'S2':300.97,'S3':102.63,'S4':304.51}
OPS={'S1':'adaptive, adaptive','S2':'adaptive, drill, contour','S3':'flat, spiral, drill, circular, adaptive','S4':'face, contour, flat, drill'}
def save(f,n): f.savefig(OUT/f'{n}.pdf',dpi=450); f.savefig(OUT/f'{n}.png',dpi=450); plt.close(f)
# 1. final stocks
f,A=plt.subplots(2,2,figsize=(7.1,5.75)); f.subplots_adjust(0,.085,1,.94,.01,.13)
for a,r in zip(A.flat,RT):
    im,p,R=render(r); Image.fromarray(im).save(OUT/f'estoque_final_{r}.png',dpi=(600,600))
    a.imshow(im,interpolation='antialiased')
    if len(p): a.scatter(p[:,0],p[:,1],s=15,c=[RED],edgecolors='w',linewidths=.6,zorder=5)
    a.set_xlim(-.5,im.shape[1]-.5); a.set_ylim(im.shape[0]-.5,-.5); a.set_axis_off(); a.set_title(f'{r}: {OPS[r]}\nexcess {EXC[r]:.1f} cm$^3$, {FUS[r]} collisions reported by Fusion',fontsize=7.5,pad=3)
f.legend(handles=[Patch(fc=np.clip(c*.95,0,1),label=n) for c,n in zip(COL,NAME) if n!='Drill']+[Line2D([],[],ls='',marker='o',mfc=RED,mec='w',ms=6,label='Rapid move through material')],
  loc='lower center',ncol=4,frameon=False,fontsize=7.5,handlelength=1.2,columnspacing=1.6)
save(f,'fig_estoques_S1_S4')
# 2. native toolpaths
f,A=plt.subplots(2,2,figsize=(7.1,5.5)); f.subplots_adjust(0,.05,1,.96,.01,.08)
for a,r in zip(A.flat,RT):
    im=Image.open(OUT/f'percursos_{r}.png').convert('RGBA'); b=Image.new('RGB',im.size,'white'); b.paste(im,(0,0),im)
    a.imshow(np.asarray(b),interpolation='antialiased'); a.set_axis_off(); a.set_title(r,fontsize=9,pad=2)
q=lambda c,n:Line2D([],[],color=np.array(c)/255,lw=2,label=n)
f.legend(handles=[q((74,144,226),'Cutting'),q((255,178,92),'Rapid'),q((80,220,140),'Lead'),q((255,130,200),'Helical ramp')],loc='lower center',ncol=4,frameon=False,fontsize=8)
save(f,'fig_percursos_S1_S4')
# 3. excess over the nominal part, seen from above
f,A=plt.subplots(2,2,figsize=(7.1,4.75)); f.subplots_adjust(.01,.12,.99,.95,.03,.1); T=target(.1)
from matplotlib.colors import BoundaryNorm,ListedColormap
bn=[0,.02,.2,.6,1,3,10,35,130]; cm=ListedColormap(['#f4f4f4','#d6e6f4','#9dc6e0','#5fa3d0','#f9c784','#f08a4b','#cf3f2e','#6d0f1e'])
for a,r in zip(A.flat,RT):
    H,L,R=stock(r); d=np.clip(H-T,0,None); d=d[:d.shape[0]//4*4,:d.shape[1]//4*4]
    m=a.imshow(d.reshape(d.shape[0]//4,4,-1,4).mean((1,3)),origin='lower',cmap=cm,norm=BoundaryNorm(bn,8),extent=(-193.5,193.5,-113,113),interpolation='nearest')
    for n,x,y,D in BORES: a.text(x,y+D/2+3,n[-2:],ha='center',va='bottom',fontsize=6.5)
    a.set_xticks([]); a.set_yticks([]); a.set_title(r,fontsize=9,pad=2)
c=f.colorbar(m,cax=f.add_axes([.2,.065,.6,.02]),orientation='horizontal',ticks=bn); c.ax.tick_params(labelsize=7); c.ax.set_xticklabels([str(b) for b in bn]); c.set_label('Excess height over the nominal part (mm)',fontsize=7.5,labelpad=1)
save(f,'fig_excesso_S1_S4')
