# Native Fusion operations for the 60 plans of transfer.py. New unsaved document from Plate_B.step.
import adsk.core, adsk.cam, adsk.fusion, adsk, json, time
B=r'PASTA_DO_ENSAIO'
H=[('B01',-50,22,12,30,0),('B02',0,22,20,30,0),('B03',50,22,32,30,0),('B04',-50,-22,12,12,1),('B05',0,-22,20,18,1),('B06',50,-22,32,24,1)]
def get(tag):
    return next(d for d in adsk.core.Application.get().documents if d.attributes.itemByName('arc_v11','route') and d.attributes.itemByName('arc_v11','route').value==tag)
def cam_of(d): return adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType'))
def make():
    app=adsk.core.Application.get(); im=app.importManager
    s1=cam_of(get('S1R')).setups.item(0); base=s1.allOperations.item(1).tool.toJson()
    doc=im.importToNewDocument(im.createSTEPImportOptions(B+'\\f3d\\Plate_B.step')); doc.attributes.add('arc_v11','route','PLACA')
    des=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')); root=des.rootComponent
    body=root.bRepBodies.item(0) if root.bRepBodies.count else root.allOccurrences.item(0).bRepBodies.item(0)
    bb=body.boundingBox; print('bbox',[round(v*10,3) for v in bb.minPoint.asArray()+bb.maxPoint.asArray()],'vol',body.volume)
    zt=bb.maxPoint.z
    sk=root.sketches.add(root.xYConstructionPlane); pts={}
    for n,x,y,d,h,b in H: pts[n]=sk.sketchPoints.add(sk.modelToSketchSpace(adsk.core.Point3D.create((x+1)/10,y/10,zt)))
    faces={}
    for f in body.faces:
        if f.geometry.surfaceType==1:
            o=f.geometry.origin
            faces[next(q[0] for q in H if abs(q[1]-o.x*10)<.01 and abs(q[2]-o.y*10)<.01)]=f
    assert len(faces)==6
    app.userInterface.workspaces.itemById('CAMEnvironment').activate()
    cam=cam_of(doc); si=cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models=[body]
    s=cam.setups.add(si)
    for k,v in (('job_stockOffsetMode',"'simple'"),('job_stockOffsetSides','0mm'),('job_stockOffsetTop','0mm'),('job_stockOffsetBottom','0mm'),('wcs_origin_mode',"'stockPoint'"),('wcs_origin_boxPoint',"'top center'")):
        p=s.parameters.itemByName(k)
        if p: p.expression=v
        else: print('no param',k)
    print('wcs',s.workCoordinateSystem.asArray(),[s.parameters.itemByName(k).expression for k in ('stockXLow','stockXHigh','stockYLow','stockYHigh','stockZLow','stockZHigh')])
    def tool(d,num):
        t=adsk.cam.Tool.createFromJson(base); t.parameters.itemByName('tool_diameter').expression='%g mm'%d
        t.parameters.itemByName('tool_number').expression=str(num); return t
    for n,x,y,d,h,b in H:
        A=lambda D,H_,off=0:('A',D,H_,off); L=lambda m:('L',4,h,m)
        V={'direct':[A(d,h)],'short':[A(d,h-2)],'deep':[A(d,h+2)],'undersize':[A(d-2,h)],'oversize':[A(d+2,h)],'offset':[A(d,h,1)],
           'split':[A(d-2,h),A(d,h-2)],'rim':[L(0)],'filled':[L(1)],'prior':[A(d+2,h),A(d,h)]}
        for v,ops in V.items():
            for i,(m,D,dep,x1) in enumerate(ops):
                inp=s.operations.createInput('drill' if m=='A' else 'circular'); inp.tool=tool(D,int(D)); inp.displayName='%s_%s_%d'%(n,v,i)
                o=s.operations.add(inp); P=o.parameters.itemByName
                if m=='A':
                    if x1:
                        P('holeMode').expression="'selection-points'"; P('holePoints').value.value=[pts[n]]
                        P('bottomHeight_mode').expression="'from hole top'"; P('bottomHeight_offset').expression='%gmm'%-dep
                    else:
                        P('holeFaces').value.value=[faces[n]]; P('bottomHeight_offset').expression='%gmm'%(h-dep)
                else:
                    P('circularFaces').value.value=[faces[n]]
                    P('useStockToLeave').expression='false'
                    P('maximumStepdown').expression='2mm'
                    if x1:
                        P('doMultiplePasses').expression='true'; P('stepover').expression='3mm'; P('numberOfStepovers').expression=str(-(-(d/2-2)//3)).split('.')[0]
    t=time.time(); cam.generateToolpath(s)
    while any(o.isGenerating for o in s.allOperations) and time.time()-t<30: adsk.doEvents(); time.sleep(.05)
    print('ops',s.allOperations.count,'gen',round(time.time()-t,1))
    report(cam,s)
def report(cam,s):
    chk=cam.checkToolpath(s); R=[dict(name=o.name,valid=o.isToolpathValid,has=o.hasToolpath,warning=o.warning if o.hasWarning else '',error=o.error if o.hasError else '') for o in s.allOperations]
    json.dump(R,open(B+'\\dados\\placa_validade_nativa.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
    print('setup valid',chk,'valid',sum(r['valid'] for r in R),'warn',[(r['name'],r['warning'][:70]) for r in R if r['warning']],'err',[(r['name'],r['error'][:90]) for r in R if r['error']])
    i=adsk.cam.PostProcessInput.create('placa',B+'\\scripts\\cldump.cps',B+'\\cl',adsk.cam.PostOutputUnitOptions.MillimetersOutput); i.isOpenInEditor=False
    print(cam.postProcess(s,i))
