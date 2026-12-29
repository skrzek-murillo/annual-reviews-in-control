"""Optional STEP audit. Usage: python supplementary/section_extract.py reference.step
The input must be the study part, in its model axes. Lengths are expressed in mm
at the reported CAM envelope. No solid is distributed by this module.
"""
from pathlib import Path
from collections import defaultdict
import sys, math, json
import cadquery as cq
ROOT=Path(__file__).resolve().parent

def extract(path):
    part=cq.importers.importStep(str(path)).val()
    assert len(part.Solids())==1 and part.isValid()
    box=part.BoundingBox()
    # Use X extent to register units to the experimental dimensions. Refuse non-uniform fits.
    factor=round(385/box.xlen,7)
    part=part.scale(factor)
    b=part.BoundingBox()
    assert max(abs(a-c) for a,c in zip([b.xlen,b.ylen,b.zlen],[385,224,126]))<.001
    part=part.translate(tuple(-round(v,4) for v in [b.center.x,b.center.y,b.zmin]))
    circles=defaultdict(list)
    for face in part.Faces():
        if face.geomType()!='CYLINDER': continue
        cyl=face._geomAdaptor().Cylinder()
        if abs(cyl.Axis().Direction().Z())<.999999: continue
        x,y,_=cyl.Location().Coord()
        bb=face.BoundingBox()
        if abs(bb.zmin)>.0001: continue
        key=tuple(round(v,4) for v in (x,y,2*cyl.Radius(),bb.zmax))
        circles[key].append(face.Area())
    full=[k for k,v in circles.items() if math.isclose(sum(v),math.pi*k[2]*k[3],rel_tol=1e-6)]
    assert len(full)==5
    checks=[]
    for h in (.5,17.,34.):
        sec=cq.Workplane().add(part).section(h)
        if h==17.:
            perimeter=max(sec.wires().vals(),key=lambda w:w.Length())
            pts=[]
            from OCP.BRepTools import BRepTools_WireExplorer
            exp=BRepTools_WireExplorer(perimeter.wrapped)
            while exp.More():
                edge=cq.Edge(exp.Current())
                xyz=[edge.positionAt(i/24) for i in range(25)] if edge.geomType()!='LINE' else [edge.startPoint(),edge.endPoint()]
                start=cq.Vertex(exp.CurrentVertex()).Center()
                if (xyz[-1]-start).Length<(xyz[0]-start).Length:xyz.reverse()
                pts.extend([(round(p.x,3),round(p.y,3)) for p in xyz[:-1]])
                exp.Next()
            # The outline is for the diagram only. Counts use unsampled OCC wires.
            P=ROOT/'observations/section_outline.csv'
            if not P.exists():
                P.write_text('x,y\n'+''.join(f'{x},{y}\n' for x,y in pts))
        cent=[]
        for wire in sec.wires().vals():
            if not all(e.geomType()=='CIRCLE' for e in wire.Edges()):continue
            center=wire.Center()
            cent.append(tuple(round(v,4) for v in (center.x,center.y,wire.Length()/math.pi)))
        assert sorted(cent)==sorted(k[:3] for k in full)
        checks.append(dict(height_mm=h,closed_bores=len(cent)))
    data=[dict(bore=f'Bore_{i:02}',x=x,y=y,diameter=d,height=h) for i,(x,y,d,h) in enumerate(sorted(full),1)]
    trace=json.loads((ROOT/'data/scaled_ontology_trace.json').read_text())
    assert [(o['bore'],o['diameter']) for o in data]==[(q['bore_id'],q['bore_mm']) for q in trace['features']]
    return dict(units='mm',frame='XY at envelope centre, Z from lower face, H01-H05 by increasing X',
                envelope=[385,224,126],faces=len(part.Faces()),checks=checks,bores=data)

if __name__=='__main__':
    results=extract(sys.argv[1])
    p=ROOT/'observations/section_geometry.json'
    if p.exists():assert json.loads(p.read_text())==results
    else:p.write_text(json.dumps(results,indent=2)+'\n')
    print(results)
