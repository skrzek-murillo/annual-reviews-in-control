# Body shared by the repair runs. ROUTE is set by the caller. Runs inside Fusion only on copies.
import adsk.core, adsk.cam, adsk.fusion, adsk, os, json, time
B=r'PASTA_DO_ENSAIO'
FID='ID_DA_COPIA_S4'   # working copy of S4, never the original
def build(R):
    app=adsk.core.Application.get(); im=app.importManager
    P=json.load(open(B+'\\dados\\parametros_rotas.json'))
    if R=='S4': doc=app.documents.open(app.data.findFileById(FID),True)
    else: doc=im.importToNewDocument(im.createFusionArchiveImportOptions(B+'\\f3d\\'+R+'.f3d'))
    a=doc.attributes.itemByName('arc_v11','route')
    if a: a.value=R+'R'
    else: doc.attributes.add('arc_v11','route',R+'R')
    cam=adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType')); s=cam.setups.item(0)
    body=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')).rootComponent.bRepBodies.item(0)
    lo=body.boundingBox.minPoint.z
    faces=[f for f in body.faces if f.geometry.surfaceType==1 and abs(f.geometry.axis.z)>.999 and round(f.geometry.radius*20,2) in (17.5,38.5) and abs(f.boundingBox.minPoint.z-lo)<.01]
    assert len(faces)==5
    ops=[s.allOperations.item(i) for i in range(s.allOperations.count)]
    def tool(d,kind): return next(o.tool for o in ops if abs(o.tool.parameters.itemByName('tool_diameter').value.value*10-d)<1e-6 and o.tool.parameters.itemByName('tool_type').value.value==kind)
    def add(strategy,t,ref,name):
        inp=s.operations.createInput(strategy); inp.tool=t; inp.displayName=name; sk=[]
        for p in inp.parameters:
            if p.name in ref and ref[p.name] not in ('',p.expression) and p.isEditable and not p.name.startswith('tool_') and 'CadObject' not in p.value.objectType:
                try: p.expression=ref[p.name]
                except Exception: sk.append(p.name)
        o=s.operations.add(inp); print(name,'skipped',sk); return o
    T2=tool(10,'flat end mill'); T3=tool(40,'face mill')
    if R=='S2':
        a2=add('adaptive',T2,P['S1'][1]['pars'],'R_Adapt_T2'); a2.moveAfter(ops[0])
    if R=='S3':
        a3=add('adaptive',T3,P['S1'][0]['pars'],'R_Adapt_T3'); a3.moveBefore(ops[0])
        ops[4].moveAfter(a3)   # existing T2 adaptive ahead of drilling and circular passes
    if R=='S4':
        a3=add('adaptive',T3,P['S1'][0]['pars'],'R_Adapt_T3'); a3.moveAfter(ops[0])
        a2=add('adaptive',T2,P['S1'][1]['pars'],'R_Adapt_T2'); a2.moveAfter(a3)
    c=add('circular',T2,P['S3'][3]['pars'],'R_Circular_5_furos'); c.parameters.itemByName('doMultiplePasses').expression='true'; c.parameters.itemByName('numberOfStepovers').expression='3'; c.parameters.itemByName('circularFaces').value.value=faces
    cam.generateToolpath(s)
    print(R,[(o.name,o.operationState,o.isToolpathValid) for o in s.allOperations])
def wait(tag,sec):
    app=adsk.core.Application.get()
    d=next(d for d in app.documents if d.attributes.itemByName('arc_v11','route') and d.attributes.itemByName('arc_v11','route').value==tag); d.activate()
    s=adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType')).setups.item(0); t=time.time()
    while any(o.isGenerating for o in s.allOperations) and time.time()-t<sec: adsk.doEvents(); time.sleep(.05)
    print(tag,round(time.time()-t,1),[(o.name,o.operationState,o.isToolpathValid,o.generatingProgress,o.warning,o.error) for o in s.allOperations])
