"""Route/feature compatibility using OWL + SWRL. No CAM API calls.
Run from any directory. Inputs are the clipped STEP extract and the 14 report rows.
Outcomes are absent from the saved OWL. Run Pellet to infer them.
"""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import product
from math import pi
import csv,json
from owlready2 import (Thing,World,Imp,DataProperty,FunctionalProperty,ObjectProperty,
                       AllDisjoint,sync_reasoner_pellet)
H=Path(__file__).resolve().parent
D=H.parent/'data'
G=json.loads((H.parent/'observations/section_geometry.json').read_text())
F=G['bores']
R=defaultdict(list)
for row in csv.DictReader((D/'operation_details.csv').open()):
    R[row['scenario']].append(row)
def save(name,rows):
    with (D/(name+'.csv')).open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def units(x):return round(float(x)*1000)
def label(row):return row['scenario']+'.'+str(row['operation_order'])
def axial(row):return row['strategy_en'] in ('Drilling','Drill cycle')
def build():
    w=World()
    o=w.get_ontology('https://example.org/cam-planning/section#')
    with o:
        class Bore(Thing): pass
        class Operation(Thing): pass
        class Axial(Operation): pass
        class Lateral(Operation): pass
        class Requirement(Thing): pass
        class Trial(Thing): pass
        class DeepEnough(Trial):pass
        class SizeSuitable(Trial):pass
        class SectionCandidate(Trial):pass
        class PositiveStock(SectionCandidate):pass
        class ZeroStock(SectionCandidate):pass
        class HasCandidate(Requirement):pass
        class HasZeroStockOption(HasCandidate):pass
        class HasAllowanceOption(HasCandidate):pass
        AllDisjoint([Axial,Lateral])
        AllDisjoint([ZeroStock,PositiveStock])
        class checks(ObjectProperty,FunctionalProperty):domain,range=[Trial],[Operation]
        class forRequirement(ObjectProperty,FunctionalProperty):domain,range=[Trial],[Requirement]
        class concerns(ObjectProperty,FunctionalProperty):domain,range=[Requirement],[Bore]
        class minZUm(DataProperty,FunctionalProperty):domain,range=[Operation],[int]
        class planeUm(DataProperty,FunctionalProperty):domain,range=[Requirement],[int]
        class diameterUm(DataProperty,FunctionalProperty):range=[int]
        class allowanceUm(DataProperty,FunctionalProperty):domain,range=[Operation],[int]
        prefix='Trial(?x), checks(?x, ?a), forRequirement(?x, ?r), '
        dim=prefix+'concerns(?r, ?h), diameterUm(?h, ?b), diameterUm(?a, ?d), '
        rules={
        'Reach':prefix+'minZUm(?a, ?z), planeUm(?r, ?p), lessThanOrEqual(?z, ?p) -> DeepEnough(?x)',
        'SweptDiameter':dim+'Lateral(?a), lessThanOrEqual(?d, ?b) -> SizeSuitable(?x)',
        'StraightDiameter':dim+'Axial(?a), equal(?d, ?b) -> SizeSuitable(?x)',
        'SameOperation':'DeepEnough(?x), SizeSuitable(?x) -> SectionCandidate(?x)',
        'Evidence':'SectionCandidate(?x), forRequirement(?x, ?r) -> HasCandidate(?r)',
        'StockPositive':'SectionCandidate(?x), checks(?x, ?a), allowanceUm(?a, ?s), greaterThan(?s, 0) -> PositiveStock(?x)',
        'StockZero':'SectionCandidate(?x), checks(?x, ?a), allowanceUm(?a, ?s), equal(?s, 0) -> ZeroStock(?x)',
        'ReportZero':'ZeroStock(?x), forRequirement(?x, ?r) -> HasZeroStockOption(?r)',
        'ReportAllowance':'PositiveStock(?x), forRequirement(?x, ?r) -> HasAllowanceOption(?r)'}
        for name,rule in rules.items():Imp(name).set_as_rule(rule)
    tests=[]
    for r,ops in R.items():
        for f in F:
            tests.append(('report',r,f,ops,-110))
    # Same CAM operation individuals. Vary only the externally specified plane.
    planes={'edge':-92., 'below_edge':-92.001, 'bottom':-125.}
    assert min(f['height'] for f in F)>35
    for group,h in planes.items():
        for r,ops in R.items():
            for f in F:tests.append((group,r,f,ops,h))
    # Synthetic unit tests vary one input field. No new trajectories are implied.
    for name,r,index,key,val in [('at_plane','S4',1,'min_z_mm','-110'),
                                ('above_plane','S4',1,'min_z_mm','-109.999'),
                                ('missing_depth','S4',1,'min_z_mm',''),
                                ('missing_allowance','S1',1,'stock_to_leave_mm',''),
                                ('match_axial','S4',3,'diameter_mm','17.5'),
                                ('missing_diameter','S2',0,'diameter_mm','')]:
        ops=[dict(a) for a in R[r]]
        ops[index][key]=val
        tests.append((name,r,F[0],ops,-110))
    items=[]
    for trial,r,f,ops,plane in tests:
        name=trial+'_'+r+'_'+f['bore']
        b=o.Bore(f['bore'],diameterUm=units(f['diameter']))
        req=o.Requirement(name,concerns=b,planeUm=units(plane))
        pairs=[]
        for row in ops:
            op=(o.Axial if axial(row) else o.Lateral)(('report' if trial in planes else trial)+'_'+label(row))
            for key,prop in [('min_z_mm','minZUm'),('diameter_mm','diameterUm'),('stock_to_leave_mm','allowanceUm')]:
                if row[key]!='':setattr(op,prop,units(row[key]))
            x=o.Trial(name+'_'+label(row),checks=op,forRequirement=req)
            pairs.append((x,row))
        items.append((trial,r,f,req,pairs,plane))
    assert not o.SectionCandidate.instances() and not o.HasCandidate.instances()
    o.save(file=str(H/'coverage.owl'),format='rdfxml')
    sync_reasoner_pellet(w,debug=0)
    def is_a(v,k):return k in v.INDIRECT_is_a
    detail,summary=[],[]
    for trial,r,f,req,pairs,plane in items:
        passing=[]
        sufficient=True
        evidence=[]
        for x,row in pairs:
            # independent dimensional computation in mm, without reading inferred axioms
            depth=row['min_z_mm']!='' and float(row['min_z_mm'])<=plane
            d=row['diameter_mm']
            fit=d!='' and (float(d)==f['diameter'] if axial(row) else float(d)<=f['diameter'])
            if (row['min_z_mm']=='' or d==''):sufficient=False
            joined=depth and fit
            assert [depth,fit,joined]==[is_a(x,k) for k in (o.DeepEnough,o.SizeSuitable,o.SectionCandidate)]
            pos=joined and row['stock_to_leave_mm']!='' and float(row['stock_to_leave_mm'])>0
            zero=joined and row['stock_to_leave_mm']!='' and float(row['stock_to_leave_mm'])==0
            assert [pos,zero]==[is_a(x,k) for k in (o.PositiveStock,o.ZeroStock)]
            if joined:passing.append(label(row))
            evidence.append(dict(source=trial,z_mm=plane,route=r,bore=f['bore'],operation=label(row),tool=row['tool'],
                             reaches=int(depth),fits=int(fit),joint=int(joined),positive=int(pos),zero=int(zero)))
        assert bool(passing)==is_a(req,o.HasCandidate)
        assert any(v['zero'] for v in evidence)==is_a(req,o.HasZeroStockOption)
        assert any(v['positive'] for v in evidence)==is_a(req,o.HasAllowanceOption)
        # Closed report list. Absence is a request for evidence and never a physical rejection.
        if is_a(req,o.HasZeroStockOption):action='inspect path'
        elif not sufficient or any(v['joint'] and not (v['positive'] or v['zero']) for v in evidence):action='request data'
        elif is_a(req,o.HasAllowanceOption):action='check finishing'
        else:action='request coverage'
        split=any(v['reaches'] for v in evidence) and any(v['fits'] for v in evidence)
        detail+=evidence
        summary.append(dict(source=trial,z_mm=plane,route=r,bore=f['bore'],separate_tests=int(split),joined=int(bool(passing)),
                         operations=' '.join(passing),action=action))
    save('section_trials',detail)
    save('section_decisions',summary)
    records=[x for x in summary if x['source']=='report']
    assert len(records)==20 and sum(x['separate_tests'] for x in records)==20 and sum(x['joined'] for x in records)==10
    assert Counter(x['action'] for x in records)=={'inspect path':5,'check finishing':5,'request coverage':10}
    assert [x['action'] for x in summary[-6:]]==['inspect path','request coverage','request data','request data','inspect path','request data']
    print('Records',len(records),'operation pairs',sum(x['source']=='report' for x in detail),
          'joined',sum(x['joined'] for x in records),Counter(x['action'] for x in records))
    for group,total in zip(planes,[20,10,10]):
        subset=[v for v in summary if v['source']==group]
        assert len(subset)==20 and sum(v['joined'] for v in subset)==total
        assert sum(v['separate_tests'] for v in subset)==20
        print(group, Counter(v['action'] for v in subset))
    assert sum(x['joint'] for x in detail if x['source']=='report')==15
    # Exhaust the status inputs to the documented skip-valid selector, independently by route.
    # This is an interface model, not a run inside Fusion. Each bit assumes a path exists.
    cases=[]
    for r,ops in R.items():
        outcomes=[v for v in records if v['route']==r]
        for bits in product((0,1),repeat=len(ops)):
            skipped=[label(a) for a,b in zip(ops,bits) if b]
            regen=[label(a) for a,b in zip(ops,bits) if not b]
            cases.append(dict(route=r,assumed_valid=''.join(map(str,bits)),skip=' '.join(skipped),
                 regenerate=' '.join(regen),reported_pairs=len(outcomes),semantic_candidates=sum(v['joined'] for v in outcomes),
                 additional_review=outcomes[0]['action'],
                 review_at_minus92=next(v['action'] for v in summary if v['route']==r and v['source']=='edge')))
    assert len(cases)==60
    switches=[v for v in cases if v['additional_review']!=v['review_at_minus92']]
    assert len(switches)==24 and {v['route'] for v in switches}=={'S2','S4'}
    save('validity_replay',cases)
    print('Hypothetical masks',len(cases))
    # bottom of part in [-127,-126] mm. At all positions the lower 34 mm lie below -92 mm.
    assert min(f['height'] for f in F)>35
    lower=34*pi/4*sum(f['diameter']**2 for f in F)
    deep=[a for a in R['S4'] if float(a['min_z_mm'])<-92]
    assert len(deep)==1 and axial(deep[0])
    bound=pi/4*float(deep[0]['diameter_mm'])**2*float(deep[0]['cutting_distance_mm'])
    assert lower>bound
    mass=dict(band_height_mm=34,required_void_mm3=round(lower,3),max_drill_sweep_mm3=round(bound,3),
              conditional_shortfall_mm3=round(lower-bound,3),note='Conditional model only. No final simulated stock was read.')
    (D/'section_bound.json').write_text(json.dumps(mass,indent=2)+'\n')
    print(mass)
if __name__=='__main__':build()
