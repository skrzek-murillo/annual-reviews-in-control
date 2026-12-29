# One cutter diameter is reduced by 10 percent, only its operations are regenerated, then all flags are read and the setup is posted.
import adsk.core, adsk.cam, adsk, time, json, os
B=r'PASTA_DO_ENSAIO'
FID='ID_DA_COPIA_S4'   # working copy of S4
def trial(r,k,sec=60):
    app=adsk.core.Application.get(); im=app.importManager
    doc=app.documents.open(app.data.findFileById(FID),True) if r=='S4' else im.importToNewDocument(im.createFusionArchiveImportOptions(B+'\\f3d\\'+r+'.f3d'))
    cam=adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType')); s=cam.setups.item(0); ops=list(s.allOperations)
    t=ops[k-1].tool; q=t.parameters.itemByName('tool_diameter'); old=q.value.value*10; q.expression='%g mm'%(old*.9)
    sh=t.parameters.itemByName('tool_shoulderDiameter'); print('shoulder',sh.expression if sh else None)
    ops[k-1].tool=t; F=lambda:[o.isToolpathValid for o in ops]; a=F(); t0=time.time(); f=cam.generateToolpath(ops[k-1])
    while not f.isGenerationCompleted and time.time()-t0<sec: adsk.doEvents(); time.sleep(.05)
    cam.checkToolpath(s); cam.checkValidity(); b=F(); n='rev_%s_op%d'%(r,k); ok=False
    if ops[k-1].isToolpathValid:
        i=adsk.cam.PostProcessInput.create(n,B+'\\scripts\\cldump.cps',B+'\\cl',adsk.cam.PostOutputUnitOptions.MillimetersOutput); i.isOpenInEditor=False; ok=cam.postProcess(s,i)
    rec=dict(route=r,edited_op=k,old_mm=old,new_mm=old*.9,strategies=[o.strategy for o in ops],flags_after_edit=a,flags_after_regeneration=b,seconds=round(time.time()-t0,1),posted=ok)
    print(rec); json.dump(rec,open(B+'\\dados\\'+n+'.json','w')); doc.close(False)
