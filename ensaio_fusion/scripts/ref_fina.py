# Refined nominal mesh and exact B-rep distances, from a working copy. Nothing is saved.
import adsk.core, adsk.fusion, adsk, struct, json, os
B=r'PASTA_DO_ENSAIO'
ORG=(-33,32,72.8)
def body(d): return adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType')).rootComponent.bRepBodies.item(0)
def opencopy():
    app=adsk.core.Application.get()
    for d in list(app.documents):
        if d.attributes.itemByName('arc_v11','route'): d.close(False)
    d=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(B+'\\f3d\\S3.f3d')); d.attributes.add('arc_v11','route','S3ref'); return d
def mesh(d,tol_mm,name):
    c=body(d).meshManager.createMeshCalculator(); c.surfaceTolerance=tol_mm/10; m=c.calculate(); X=m.nodeCoordinatesAsDouble; I=m.nodeIndices
    with open(B+'\\stl\\'+name,'wb') as f:
        n=len(I)//3; f.write(b'\0'*80+struct.pack('<I',n))
        for t in range(n):
            f.write(struct.pack('<3f',0,0,0))
            for k in I[3*t:3*t+3]: f.write(struct.pack('<3f',*(X[3*k+q]*10-ORG[q] for q in range(3))))
            f.write(b'\0\0')
    print(name,n,'triangulos')
def dist(d,pts):
    # signed-free distance (mm) from points in the setup frame to the exact nominal faces, and inside/outside test
    b=body(d); mm=adsk.core.Application.get().measureManager; out=[]
    for p in pts:
        q=adsk.core.Point3D.create(*[(p[k]+ORG[k])/10 for k in range(3)]); best=min(mm.measureMinimumDistance(q,f).value for f in b.faces)
        out.append((best*10,int(b.pointContainment(q))))
    return out
