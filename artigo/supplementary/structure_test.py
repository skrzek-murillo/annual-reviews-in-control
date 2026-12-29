"""Finite structural control for the four-tool experiment.

Generate all labelled route-tool incidence matrices with row sums taken from
the reports, then reduce the fourth row sum by one as a structural control.
Counterfactual matrices stand for logical dependencies only, never CAM plans.
This solver uses a truth table over complete inventories rather than pending
route lists. Each of the 16 possible inventories has the same weight.
"""
import csv
from collections import Counter
from functools import cache
from itertools import combinations, permutations, product
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'


def analyse(rows, ntools):
    axes = tuple(range(ntools))
    outcomes = {bits: tuple(all(bits[t] for t in row) for row in rows)
                for bits in product((0, 1), repeat=ntools)}
    common = tuple(sorted(axes, key=lambda t: -sum(t in row for row in rows)))

    @cache
    def choices(worlds):
        # A coordinate is useful iff some pair of remaining inventories
        # differing only there has distinct vectors of eligible routes.
        useful = []
        for t in axes:
            yes = frozenset(w for w in worlds if w[t])
            no = worlds - yes
            if no and yes and any(outcomes[w] != outcomes[w[:t]+(1,)+w[t+1:]]
                                  for w in no):
                useful.append((t, yes, no))
        assert bool(useful) == (len({outcomes[w] for w in worlds}) > 1)
        return useful

    @cache
    def exact(worlds):
        # Total cost over all equally weighted completions.
        if not choices(worlds):
            return 0
        return len(worlds) + min(exact(a) + exact(b) for _, a, b in choices(worlds))

    def fixed(worlds, order):
        if not choices(worlds):
            return 0
        _, a, b = min(choices(worlds), key=lambda entry: order.index(entry[0]))
        return len(worlds) + fixed(a, order) + fixed(b, order)

    root = frozenset(outcomes)
    totals = {order: fixed(root,order) for order in permutations(axes)}
    optimum = exact(root)
    assert optimum <= min(totals.values()) <= totals[common]
    shared_ties = [v for o,v in totals.items() if [sum(t in r for r in rows) for t in o] ==
                   [sum(t in r for r in rows) for t in common]]
    return dict(best_order=' '.join(f'T{j+1}' for j in min(totals,key=totals.get)),
                best_tie_break=min(shared_ties)/len(root),
                worst_tie_break=max(shared_ties)/len(root),
                shared_order=' '.join(f'T{j+1}' for j in common),
                catalogue=totals[axes]/len(root), shared=totals[common]/len(root),
                best_fixed=min(totals.values())/len(root), optimal=optimum/len(root))


def main():
    with (DATA/'operation_details.csv').open(encoding='utf-8') as stream:
        ops = list(csv.DictReader(stream))
    labels = sorted(set(op['scenario'] for op in ops))
    tools = sorted(set(op['tool'] for op in ops))
    raw = tuple(frozenset(tools.index(op['tool']) for op in ops if op['scenario'] == s)
                for s in labels)
    # Use every labelled matrix once, including permutations of tool identities.
    sizes = tuple(map(len,raw))
    families = (sizes, sizes[:-1]+(sizes[-1]-1,))
    results = []
    for family in families:
        possibilities = [list(combinations(range(len(tools)),k)) for k in family]
        family_id = '-'.join(str(k) for k in family)
        for spec in product(*possibilities):
            rows = tuple(frozenset(r) for r in spec)
            nested = all(a <= b or b <= a for a,b in combinations(rows,2))
            roles = {s:' '.join(tools[j] for j in r) for s,r in zip(labels,spec)}
            results.append(dict(family=family_id, **roles, observed=rows==raw, nested=nested, **analyse(rows,len(tools))))
    assert sum(r['observed'] for r in results) == 1
    with (DATA/'structure_test.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f,fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print('Observed:',next(r for r in results if r['observed']))
    print('Matrix count:',len(results))
    print('Nested, shared optimal, best fixed optimal:',Counter(
        (r['nested'],r['shared']==r['optimal'],r['best_fixed']==r['optimal']) for r in results))
    print('Shared excess:',Counter(r['shared']-r['optimal'] for r in results))
    print('Fixed excess:',Counter(r['best_fixed']-r['optimal'] for r in results))
    print('Largest shared gap:', max(results,key=lambda r:r['shared']-r['optimal']))


if __name__ == '__main__':
    main()
