"""Deterministic geometry transfer benchmark. Local solids only, no CAM calls.
Python 3.12, CadQuery 2.7.0, Owlready2 0.49 with Pellet, Java 21.
Run on an extracted project copy. Only transfer/output is written by default.
"""
import argparse, csv, json, math, sys
from collections import Counter
from dataclasses import dataclass, asdict, replace
from pathlib import Path
import cadquery as cq
from owlready2 import World, sync_reasoner_pellet
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'pellet'
EPS=1e-3 # cubic mm, numerical check only
def save(path,rows):
    with path.open('w',encoding='utf-8',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def vol(obj):
    return sum(s.Volume() for s in obj.Solids())
def cyl(x,y,d,h):
    return cq.Solid.makeCylinder(d/2,h,cq.Vector(x,y,0),cq.Vector(0,0,-1))
def stock():
    return cq.Solid.makeBox(160,100,30,cq.Vector(-80,-50,-30))
def plate(dest):
    part=stock()
    for y,hs in [(22,[30,30,30]),(-22,[12,18,24])]:
        for x,d,h in zip([-50,0,50],[12,20,32],hs):
            part=part.cut(cyl(x,y,d,h))
    assert part.isValid() and len(part.Solids())==1
    part.exportStep(str(dest))
@dataclass(frozen=True)
class Hole:
    name:str
    x:float
    y:float
    d:float
    h:float
    blind:bool
def extract(path):
    # Only the new STEP is used to populate the six local specifications.
    obj=cq.importers.importStep(str(path)).val()
    assert obj.isValid() and len(obj.Solids())==1
    bb=obj.BoundingBox()
    faces=[]
    for f in obj.Faces():
        if f.geomType()!='CYLINDER':continue
        b=f.BoundingBox()
        assert abs(b.zmax)<1e-5 and abs(b.xlen-b.ylen)<1e-5
        assert abs(f.Area()-math.pi*b.xlen*b.zlen)<.001
        faces.append((round(b.center.x,5),round(b.center.y,5),round(b.xlen,5),
                      round(b.zlen,5),b.zmin>bb.zmin+.0001))
    holes=[Hole('B%02d'%(i+1),*t) for i,t in enumerate(sorted(faces,key=lambda v:(-v[1],v[0])))]
    assert len(holes)==6 and sum(f.blind for f in holes)==3
    assert abs(vol(stock())-vol(obj)-sum(math.pi*f.d*f.d*f.h/4 for f in holes))<EPS
    return obj,holes
@dataclass(frozen=True)
class Op:
    mode:str
    diameter:float
    depth:float
    dx:float=0.
    rings:tuple=()
def orbits(d):
    # 4 mm end mill, outer radius d/2. Ring centres at a pitch no greater than 3 mm.
    a=d/2-2
    return tuple([a]+[max(0.,a-3*k) for k in range(1,math.ceil(a/3)+1)])
def alternatives(f):
    exact=Op('A',f.d,f.h)
    shallow=replace(exact,depth=f.h-2)
    small=replace(exact,diameter=f.d-2)
    return {'direct':(exact,), 'short':(shallow,), 'deep':(replace(exact,depth=f.h+2),),
            'undersize':(small,), 'oversize':(replace(exact,diameter=f.d+2),),
            'offset':(replace(exact,dx=1.),), 'split':(small,shallow),
            'rim':(Op('L',4,f.h,0,(f.d/2-2,)),),
            'filled':(Op('L',4,f.h,0,orbits(f.d)),),
            'prior':(replace(exact,diameter=f.d+2),exact)}
def sweep(f,o):
    # Construct the union of full-depth cylindrical or annular swept solids.
    x,y=f.x+o.dx,f.y
    if o.mode=='A':return cyl(x,y,o.diameter,o.depth)
    a=o.diameter/2
    bodies=[]
    for radius in o.rings:
        b=cyl(x,y,2*(radius+a),o.depth)
        if radius>a:b=b.cut(cyl(x,y,2*(radius-a),o.depth))
        bodies.append(b)
    return bodies[0] if len(bodies)==1 else bodies[0].fuse(*bodies[1:]).clean()
def evaluate(f,plan,target):
    # Hold the other five finished holes fixed. Restore only the test hole to make a fresh blank.
    local=target.fuse(cyl(f.x,f.y,f.d,f.h)).clean()
    for op in plan:local=local.cut(sweep(f,op)).clean()
    assert local.isValid()
    residual=vol(local.cut(target))
    gouge=vol(target.cut(local))
    assert abs(vol(local)-vol(target)-residual+gouge)<EPS
    return residual,gouge,max(residual,gouge)<=EPS
def um(v):return round(1000*v)
def graphs(cases):
    # Frozen SWRL rules from the first application, new individuals only.
    w=World()
    c=w.get_ontology((SOURCE/'coverage.owl').as_uri()).load()
    r=w.get_ontology((SOURCE/'radial.owl').as_uri()).load()
    assert len(list(c.rules()))==9 and len(list(r.rules()))==2
    records={}
    for name,(f,ops) in cases.items():
        h=c.Bore('new_'+f.name,diameterUm=um(f.d))
        req=c.Requirement('new_'+name,concerns=h,planeUm=-um(f.h))
        trials=[]
        for i,op in enumerate(ops):
            label='new_'+name+'_'+str(i)
            o=(c.Axial if op.mode=='A' else c.Lateral)(label,diameterUm=um(op.diameter),
                       minZUm=-um(op.depth),allowanceUm=0)
            t=c.Trial(label+'_trial',checks=o,forRequirement=req)
            p=None
            if op.mode=='L':
                # Compute the continuous prefix starting at the axis, excluding the outermost orbit.
                a=op.diameter/2
                prior=0.
                for centre in sorted(op.rings[1:]):
                    if centre-a>prior:break
                    prior=max(prior,centre+a)
                p=r.Proposal(label,targetUm=um(f.d/2))
                p.outerSweep=r.Region(label+'_rim',innerUm=um(max(0.,op.rings[0]-a)),outerUm=um(op.rings[0]+a))
                p.priorOpening=r.Region(label+'_core',innerUm=0,outerUm=um(prior))
            trials.append((t,p))
        records[name]=(req,trials)
    assert not c.SectionCandidate.instances() and not r.Joined.instances()
    sync_reasoner_pellet(w,debug=0)
    outputs={}
    for name,(req,trials) in records.items():
        geom=[(c.DeepEnough in t.INDIRECT_is_a,c.SizeSuitable in t.INDIRECT_is_a,
               c.SectionCandidate in t.INDIRECT_is_a,p is None or r.Joined in p.INDIRECT_is_a) for t,p in trials]
        assert any(v[2] for v in geom)==(c.HasCandidate in req.INDIRECT_is_a)
        outputs[name]=geom
    w.close()
    return outputs
def procedure(f,ops):
    z=any(o.depth>=f.h for o in ops)
    size=lambda o:o.diameter==f.d if o.mode=='A' else o.diameter<=f.d
    joint=any(o.depth>=f.h and size(o) for o in ops)
    # Independent radial calculation on all intervals, without the ontology.
    def radial(o):
        if o.mode=='A':return True
        extent=0
        for rr in sorted(o.rings):
            if rr-o.diameter/2>extent:return False
            extent=max(extent,rr+o.diameter/2)
        return extent==f.d/2
    guarded=any(o.depth>=f.h and size(o) and radial(o) for o in ops)
    safe=guarded and all(o.dx==0 and (not f.blind or o.depth<=f.h) for o in ops)
    return (z and any(size(o) for o in ops),joint,guarded,safe)
def decisions(f,ops,status):
    sep=any(s[0] for s in status) and any(s[1] for s in status)
    joint=any(s[2] for s in status)
    radial=any(s[2] and s[3] for s in status)
    context=radial and all(o.dx==0 and (not f.blind or o.depth<=f.h) for o in ops)
    return (sep,joint,radial,context)
def repair(f,ops,status):
    # Three deterministic role handlers, with explicit reasons, not timed human agents.
    # Preserve a pilot if a nominal operation follows it. All changes precede any cutting.
    orders=[]
    updated=list(ops)
    if not any(s[1] for s in status):
        orders.append(('tooling','replace final cutter',len(ops)-1))
        updated[-1]=replace(updated[-1],diameter=f.d)
    for i,(o,s) in enumerate(zip(updated,status)):
        if o.dx!=0:
            orders.append(('strategy','restore feature centre',i))
            o=replace(o,dx=0.)
        if o.mode=='L' and not s[3]:
            orders.append(('strategy','add inner orbits',i))
            o=replace(o,rings=orbits(f.d))
        if o.depth<f.h or (f.blind and o.depth>f.h):
            orders.append(('parameter','restore target depth',i))
            o=replace(o,depth=f.h)
        updated[i]=o
    return tuple(updated),orders
def run(out,step=None):
    out.mkdir(parents=True,exist_ok=True)
    if step is None:
        step=out/'Plate_B.step'
        plate(step)
    target,holes=extract(step)
    save(out/'features.csv',[asdict(f) for f in holes])
    cases={f.name+'_'+variant:(f,ops) for f in holes for variant,ops in alternatives(f).items()}
    signals=graphs(cases)
    keys=['separate','joint','radial','context']
    rows=[];log=[];changes={}
    for name,(f,plan) in cases.items():
        signals_i=signals[name]
        preds=decisions(f,plan,signals_i)
        assert preds==procedure(f,plan)
        post,orders=(plan,[]) if preds[-1] else repair(f,plan,signals_i)
        if orders:changes['rev_'+name]=(f,post)
        log.append(dict(case=name,before=[asdict(a) for a in plan],checks=signals_i,actions=orders,after=[asdict(a) for a in post]))
        res,miss,ok=evaluate(f,plan,target)
        rows.append(dict(case=name,hole=f.name,variant=name.split('_',1)[1],**dict(zip(keys,map(int,preds))),
                    residual_mm3=round(res,7),overcut_mm3=round(miss,7),exact=int(ok),changed=int(bool(orders))))
    second=graphs(changes)
    for row in rows:
        key='rev_'+row['case']
        if key in changes:
            f,post=changes[key]
            assert decisions(f,post,second[key])[-1] and procedure(f,post)[-1]
            r,m,ok=evaluate(f,post,target)
        else:r,m,ok=row['residual_mm3'],row['overcut_mm3'],row['exact']
        row.update(residual_after_mm3=round(r,7),overcut_after_mm3=round(m,7),exact_after=int(ok))
    save(out/'trials.csv',rows)
    (out/'trace.json').write_text(json.dumps(log,indent=2)+'\n')
    metrics=[]
    for k in keys:
        a=sum(b[k] for b in rows)
        bad=sum(b[k]*(1-b['exact']) for b in rows)
        held=sum((1-b[k])*b['exact'] for b in rows)
        metrics.append(dict(test=k,proceed=a,nonmatching_proceed=bad,matching_held=held,requests=len(rows)-a))
    save(out/'comparison.csv',metrics)
    print('Solid volume mm3',vol(target),'initial matches',sum(t['exact'] for t in rows),'of',len(rows))
    print(metrics)
    print(Counter(o[0] for l in log for o in l['actions']))
    print('Revised before geometry',len(changes),'matches after precheck',sum(t['exact_after'] for t in rows))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=HERE/'output')
    ap.add_argument('--step',type=Path,help='Use a previously generated Plate_B.step')
    a=ap.parse_args()
    run(a.out,a.step)
