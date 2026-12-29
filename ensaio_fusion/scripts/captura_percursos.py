# Same-camera capture of the native toolpath display on working copies. Nothing is saved.
import adsk.core, adsk.cam, adsk, time
B=r'PASTA_DO_ENSAIO'
FID='ID_DA_COPIA_S4'
def wait(t):
    e=time.time()+t
    while time.time()<e: adsk.doEvents(); time.sleep(.05)
def cap(name):
    app=adsk.core.Application.get(); ui=app.userInterface
    for d in list(app.documents):
        if d.attributes.itemByName('arc_v11','route') or d.name.startswith('ARC_V11_ensaio_S4_copia'): d.close(False)
    if name=='S4': d=app.documents.open(app.data.findFileById(FID),True)
    else:
        d=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(B+'\\f3d\\'+name+'.f3d')); d.attributes.add('arc_v11','route',name+'img')
    ui.workspaces.itemById('CAMEnvironment').activate(); wait(1)
    s=adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType')).setups.item(0)
    ui.activeSelections.clear(); ui.activeSelections.add(s); ui.commandDefinitions.itemById('IronDrawAllToolpathsInParent').execute(); wait(5)
    ui.activeSelections.clear(); wait(1)
    # camera defined in the setup frame: stock centre, home direction, orthographic, same extents
    m=s.workCoordinateSystem; vp=app.activeViewport; c=vp.camera
    print(name,[round(x,3) for x in m.asArray()],[(o.name,o.isToolpathValid) for o in s.allOperations])
    t=m.translation; t.scaleBy(.1); m.translation=t      # the setup matrix comes in mm, points are in cm
    def P(v,w=1):
        q=adsk.core.Point3D.create(*v); q.transformBy(m); return q
    a=P((0,0,-6.35)); b=P((60,-60,-6.35+60)); z0=P((0,0,0)); z1=P((0,0,1))
    c.cameraType=adsk.core.CameraTypes.OrthographicCameraType; c.isSmoothTransition=False
    c.target=a; c.eye=b; c.upVector=z0.vectorTo(z1); c.viewExtents=39; vp.camera=c; vp.refresh(); wait(1)
    print([round(x,2) for x in vp.camera.eye.asArray()],vp.camera.viewExtents)
    o=adsk.core.SaveImageFileOptions.create(B+'\\imagens\\percursos_'+name+'.png'); o.width=2400; o.height=1720; o.isAntiAliased=True; o.isBackgroundTransparent=True
    print(vp.saveAsImageFileWithOptions(o))
