# Opens Fusion's own simulation on a copy, optionally keeping only the first n operations. Nothing is saved.
import adsk.core, adsk.cam, adsk, time
B=r'PASTA_DO_ENSAIO'
FID='ID_DA_COPIA_S4'   # working copy of S4
# flute=True tried to lengthen the 10 mm flutes; the read-back showed the tools unchanged, so it is not evidence
# feed=True maps every rapid move to high feed (highFeedrateMode='always') and regenerates: contacts left are not rapid ones
def start(name,n=None,sec=40,feed=False,flute=False):
    app=adsk.core.Application.get(); ui=app.userInterface
    if ui.activeCommand=='IronSimulation': ui.terminateActiveCommand(); adsk.doEvents()
    for d in list(app.documents):
        a=d.attributes.itemByName('arc_v11','route')
        if a or d.name.startswith('ARC_V11_ensaio_S4_copia'): d.close(False)   # working copies only, never saved
    if name=='S4': d=app.documents.open(app.data.findFileById(FID),True)
    else:
        d=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(B+'\\f3d\\'+name+'.f3d')); d.attributes.add('arc_v11','route',name+'sim')
    ui.workspaces.itemById('CAMEnvironment').activate()
    s=adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType')).setups.item(0); ops=list(s.allOperations)
    if n:
        for o in ops[n:]: o.isSuppressed=True
    if feed or flute:
        c=adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType'))
        for o in ops[:n]:
            if feed: o.parameters.itemByName('highFeedrateMode').expression="'always'"
            if flute and abs(o.parameters.itemByName('tool_diameter').value.value-1)<1e-6:
                for k,v in (('tool_shoulderLength','140mm'),('tool_fluteLength','130mm')): o.parameters.itemByName(k).expression=v
        f=c.generateAllToolpaths(True); t=time.time()
        while not f.isGenerationCompleted and time.time()-t<150: adsk.doEvents(); time.sleep(.05)
        print('regenerado',f.isGenerationCompleted,round(time.time()-t),'s',[(o.name,o.parameters.itemByName('highFeedrateMode').expression,round(o.parameters.itemByName('tool_fluteLength').value.value*10,1)) for o in ops])
    print(name,n,[(o.name,o.isToolpathValid,o.isSuppressed) for o in ops])
    for _ in range(40): adsk.doEvents(); time.sleep(.05)
    ui.activeSelections.clear(); ui.activeSelections.add(s); ui.commandDefinitions.itemById('IronSimulation').execute(); t=time.time()
    while time.time()-t<sec: adsk.doEvents(); time.sleep(.05)
    print(ui.activeCommand)
