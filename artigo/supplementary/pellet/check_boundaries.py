"""Probe inclusive limits and open-world behaviour in the supplied SWRL module."""
import csv
from pathlib import Path
from owlready2 import World, sync_reasoner_pellet

HERE = Path(__file__).resolve().parent


def main():
    world = World()
    onto = world.get_ontology((HERE / 'drilling.owl').as_uri()).load()
    limit = onto.T4_Bore_01.thresholdUm
    rows = []
    for bore in sorted(onto.Bore.instances(), key=lambda item: item.name):
        for label, offset in [('below', -limit-1), ('lower', -limit), ('match', 0),
                              ('upper', limit), ('above', limit+1), ('missing', None)]:
            key = bore.name + '_' + label
            tool = onto.Drill('tool_' + key)
            if offset is not None:
                tool.diameterUm = bore.diameterUm + offset
            proposal = onto.DirectFinalSize('test_' + key, targets=bore,
                                            usesDrill=tool, thresholdUm=limit)
            rows.append((bore, tool, proposal, label, offset))
    assert not onto.DiameterCompatible.instances() and not onto.ReferForReview.instances()
    sync_reasoner_pellet(world, debug=0)
    results = []
    for bore, tool, proposal, label, offset in rows:
        inferred = proposal.INDIRECT_is_a
        passed = onto.DiameterCompatible in inferred
        referred = onto.ReferForReview in inferred
        assert not (passed and referred)
        outcome = 'compatible' if passed else 'review' if referred else 'unresolved'
        if offset is None:
            expected = 'unresolved'
        else:
            expected = 'compatible' if abs(offset) <= limit else 'review'
        assert outcome == expected, (proposal.name, expected, outcome)
        assert (onto.Undersized in inferred) == (label == 'below')
        assert (onto.Oversized in inferred) == (label == 'above')
        results.append(dict(feature=bore.name, bore_um=bore.diameterUm, test=label,
                            threshold_um=limit, diameter_um=tool.diameterUm, offset_um=offset,
                            expected=expected, inferred=outcome))
    with (HERE.parent / 'data' / 'rule_boundaries.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    for state in ('compatible', 'review', 'unresolved'):
        print(state, sum(r['inferred'] == state for r in results))


if __name__ == '__main__':
    main()
