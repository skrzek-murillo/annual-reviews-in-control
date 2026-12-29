"""Offline comparison of radial coverage proposals. No actual path or machine commands.
The standard run needs the excerpt only. Use --step /path/to/part.step for
an optional independent intersection with the native reference geometry.
"""
from pathlib import Path
import csv, json, sys, math
import cadquery as cq
from owlready2 import World,Thing,Imp,ObjectProperty,FunctionalProperty,DataProperty,sync_reasoner_pellet
P=Path(__file__).resolve().parent
D=P.parent/'data'
G=json.loads((P.parent/'observations/section_geometry.json').read_text())
ops=list(csv.DictReader((D/'operation_details.csv').open()))
B=G['bores']
H=34.
def tip(op):return float(op['diameter_mm'])/2
def tool(t):
    values={tip(row) for row in ops if row['tool']==t}
    assert len(values)==1
    return values.pop()
a=tool('T2')
pilot=tool('T4')
assert a==pilot==5
def cylinder(f,r):
    return cq.Solid.makeCylinder(r,H,cq.Vector(f['x'],f['y'],0))
def annulus(f,lo,hi):
    return cylinder(f,hi) if lo==0 else cylinder(f,hi).cut(cylinder(f,lo))
def vol(v):
    return sum(x.Volume() for x in v.Solids())
def prepare(path):
    part=cq.importers.importStep(path).val()
    part=part.scale(round(385/part.BoundingBox().xlen,7))
    b=part.BoundingBox()
    assert max(abs(x-y) for x,y in zip((b.xlen,b.ylen,b.zlen),G['envelope']))<.001
    return part.translate(tuple(-round(t,4) for t in (b.center.x,b.center.y,b.zmin)))
def run(part=None):
    world=World()
    o=world.get_ontology('https://example.org/cam-planning/radial#')
    with o:
        class Proposal(Thing): pass
        class Region(Thing): pass
        class Joined(Proposal):pass
        class Gap(Proposal):pass
        class outerSweep(ObjectProperty,FunctionalProperty):domain,range=[Proposal],[Region]
        class priorOpening(ObjectProperty,FunctionalProperty):domain,range=[Proposal],[Region]
        class innerUm(DataProperty,FunctionalProperty):domain,range=[Region],[int]
        class outerUm(DataProperty,FunctionalProperty):domain,range=[Region],[int]
        class targetUm(DataProperty,FunctionalProperty):domain,range=[Proposal],[int]
        common=('Proposal(?p), outerSweep(?p, ?b), priorOpening(?p, ?c), targetUm(?p, ?r), '
                'innerUm(?b, ?l), outerUm(?b, ?u), outerUm(?c, ?m), equal(?r, ?u), ')
        Imp('BandJoined').set_as_rule(common+'greaterThanOrEqual(?m, ?l) -> Joined(?p)')
        Imp('BandGap').set_as_rule(common+'lessThan(?m, ?l) -> Gap(?p)')
    items=[]
    for f in B:
        R=f['diameter']/2
        assert H<f['height'] and R>a
        low=max(0.,R-2*a)
        target=cylinder(f,R)
        outer=annulus(f,low,R)
        if part is not None:
            assert vol(target.intersect(part))<1e-5
            rim=annulus(f,R,R+.05)
            assert abs(vol(rim.intersect(part))-vol(rim))<1e-5
        # Idealised sweeps only. The additional orbit is one third of the outer orbit.
        for mode in ['periphery','pilot_periphery','connected']:
            u=0.
            if mode=='pilot_periphery':u=pilot
            if mode=='connected' and low>0:
                rho=(R-a)/3
                # inner centre radius 4.75 for a 38.5 mm diameter bore
                assert rho<=a and rho+a<=R
                u=rho+a
            name=mode+'_'+f['bore']
            p=o.Proposal(name,targetUm=round(R*1000))
            p.outerSweep=o.Region(name+'_rim',innerUm=round(low*1000),outerUm=round(R*1000))
            p.priorOpening=o.Region(name+'_core',innerUm=0,outerUm=round(u*1000))
            left=target.cut(outer)
            if u>0 and left.Solids():left=left.cut(cylinder(f,u))
            remaining=vol(left)
            extra=vol(outer.cut(target))
            if u>0:extra+=vol(cylinder(f,u).cut(target))
            exact=math.pi*H*max(0.,low**2-u**2)
            assert abs(remaining-exact)<1.e-5 and extra<1.e-5
            items.append((p,dict(variant=mode,bore=f['bore'],bore_radius_mm=R,
                          orbit_mm=R-a,outer_band_from_mm=low,core_to_mm=u,
                          unswept_mm3=round(remaining,6),outside_mm3=round(extra,6))))
    assert not o.Gap.instances() and not o.Joined.instances()
    o.save(file=str(P/'radial.owl'),format='rdfxml')
    sync_reasoner_pellet(world,debug=0)
    for p,r in items:
        gap=r['unswept_mm3']>1.e-5
        assert (o.Gap in p.INDIRECT_is_a)==gap
        assert (o.Joined in p.INDIRECT_is_a)==(not gap)
        r['status']='Gap' if gap else 'Joined'
    with open(D/'radial_comparison.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0][1]))
        w.writeheader()
        w.writerows(r for _,r in items)
    for kind in ['periphery','pilot_periphery','connected']:
        data=[r for _,r in items if r['variant']==kind]
        print(kind,sum(r['status']=='Joined' for r in data),sum(r['unswept_mm3'] for r in data)/1000)
    # Apply the same prospective check to each set of reported starting evidence.
    evidence=list(csv.DictReader((D/'section_decisions.csv').open()))
    with open(D/'route_review.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['route','bore','candidate_steps','action','common_test','unverified'])
        for v in evidence:
            if v['source']!='report':continue
            q=next(r for _,r in items if r['bore']==v['bore'] and r['variant']=='connected')
            w.writerow([v['route'],v['bore'],v['operations'],v['action'],q['status'],'actual toolpath and final stock'])
    if part is not None:print('Five voids and 0.05 mm surrounding rings checked against STEP.')
if __name__=='__main__':
    if len(sys.argv)>1:assert len(sys.argv)==3 and sys.argv[1]=='--step'
    run(prepare(sys.argv[2]) if len(sys.argv)>1 else None)
