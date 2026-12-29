"""Repaired S2: position of the Fusion collision mark on the simulation bar (proportional to distance) and clearance of the first contour plunge."""
from baseline import *
ops=read_cl(ROOT/'cl/rep2_S2.csv'); o=ops[3]; X=o['xyz']; k=o['kind']; d=np.r_[0,np.linalg.norm(np.diff(X,axis=0),axis=1)].cumsum()
r=np.nonzero(k==1)[0]; print('distancia percorrida (mm) no contorno ao fim dos primeiros rapidos',[(int(i),X[i].round(2).tolist(),round(d[i],1)) for i in r[:6]])
for h in (.02,.01):
    s=Stock(((-200,-186),(-114,-100),(-127.,0.)),h); x,y=s.grid(); XX,YY=np.meshgrid(x,y); s.H[(XX<-193.5)|(abs(YY)>113)]=-127
    for q in ops[:3]: s.cut(q)
    c=X[r[0]]; z=X[r[0]:r[0]+2][:,2].min(); rho=np.hypot(XX-c[0],YY-c[1]); m=s.H>z
    j=np.argmin(np.where(m,rho,9e9)); print(h,'z final',z,'raio',o['d']/2,'menor distancia do eixo ao material acima de z',round(rho.flat[j],4),'folga',round(rho.flat[j]-o['d']/2,4),'altura ali',round(s.H.flat[j],3),'em',XX.flat[j].round(3),YY.flat[j].round(3),'vol rapido',s.cut(dict(o,xyz=X[:r[1]+1] if False else X[:3],kind=k[:3])))
