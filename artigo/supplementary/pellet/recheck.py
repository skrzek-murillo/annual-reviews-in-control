"""Recompute operation provenance after hypothetical changes to one or more cutters.
Compare a complete rebuild of the ordered inputs, a procedural walk and Pellet.
Only the input records are from Fusion. No virtual stock or operator time is measured.
"""
from pathlib import Path
from itertools import combinations
from collections import defaultdict
import json, csv
from owlready2 import World, Thing, ObjectProperty, Imp, sync_reasoner_pellet

HOME = Path(__file__).resolve().parent
DATA = HOME.parent / 'data'


def save(name, rows):
    with (DATA/name).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    routes = defaultdict(list)
    with (DATA/'operation_details.csv').open(encoding='utf-8') as f:
        for op in csv.DictReader(f):
            seq = routes[op['scenario']]
            assert int(op['operation_order']) == len(seq) + 1
            seq.append(op['tool'])
    tools = sorted(set(t for seq in routes.values() for t in seq))
    scenarios = [ss for k in range(len(tools)+1) for ss in combinations(tools,k)]
    world = World()
    kb = world.get_ontology('https://example.org/cam-planning/revisions#')
    with kb:
        class Operation(Thing): pass
        class Cutter(Thing): pass
        class Revised(Cutter): pass
        class Recheck(Operation): pass
        class uses(ObjectProperty): pass
        class previous(ObjectProperty): pass
        Imp('Local').set_as_rule('Operation(?x), uses(?x, ?t), Revised(?t) -> Recheck(?x)')
        Imp('Stock').set_as_rule('Operation(?x), previous(?x, ?y), Recheck(?y) -> Recheck(?x)')
    # Each scenario is disjoint from the others. No outcome is asserted.
    cases = []
    for idx,changed in enumerate(scenarios):
        cutters = {t: (kb.Revised if t in changed else kb.Cutter)('trial%d_%s'%(idx,t)) for t in tools}
        for key,seq in routes.items():
            prev = None
            for j,t in enumerate(seq,1):
                x = kb.Operation('trial%d_%s_op%d'%(idx,key,j), uses=[cutters[t]])
                if prev is not None:
                    x.previous.append(prev)
                cases.append((idx,key,j,t,x))
                prev = x
    assert not kb.Recheck.instances()
    kb.save(file=str(HOME/'revisions.owl'), format='rdfxml')
    sync_reasoner_pellet(world, debug=0)
    detail, summaries = [], []
    for idx,changed in enumerate(scenarios):
        label = '+'.join(changed) or 'none'
        subrows = []
        for trial,key,j,t,x in cases:
            if trial != idx:
                continue
            seq = routes[key]
            # Full rebuild: ordered, versioned tool prefix including the current operation.
            base = tuple((k,tool,0) for k,tool in enumerate(seq[:j],1))
            new  = tuple((k,tool,int(tool in changed)) for k,tool in enumerate(seq[:j],1))
            rebuild = base != new
            first = next((i for i,tool in enumerate(seq,1) if tool in changed),len(seq)+1)
            walk = j >= first
            inferred = kb.Recheck in x.INDIRECT_is_a
            assert rebuild == walk == inferred
            direct = t in changed
            assert not direct or inferred
            subrows.append(dict(changed=label,route=key,step=j,tool=t,local=int(direct),
                reference=int(rebuild),procedural=int(walk),pellet=int(inferred),
                reason='tool' if direct else 'preceding stock' if inferred else 'unchanged prefix'))
        detail.extend(subrows)
        direct = sum(r['local'] for r in subrows)
        n = sum(r['pellet'] for r in subrows)
        summaries.append(dict(changed=label,tools_revised=len(changed),local=direct,
                downstream_only=n-direct,recheck=n,retain=len(subrows)-n,
                scope=len(subrows),disagreements=sum(r['reference']!=r['pellet'] for r in subrows)))
    for k in (-1,0,1,2,3,4):
        selection=[r for r in summaries if k==-1 or r['tools_revised']==k]
        print(k, {a:sum(r[a] for r in selection) for a in list(summaries[0])[2:]})
    save('recheck_detail.csv',detail)
    save('recheck_summary.csv',summaries)


if __name__ == '__main__':
    main()
