"""Identify every route passing the tool check with as few lookups as possible.

Each observation reveals the true status of one tool and costs one lookup.
All completions compatible with a starting record are enumerated. Conditional
means weight them equally. No empirical distribution is fitted or assumed.
"""
from collections import Counter
from fractions import Fraction
from functools import cache
from itertools import product, permutations
from pathlib import Path
import csv
import json

DATA = Path(__file__).resolve().parent / 'data'
ops = json.loads((DATA / 'extracted_data.json').read_text(encoding='utf-8'))['operations']
tools = sorted({o['tool'] for o in ops})
required = {s: frozenset(tools.index(o['tool']) for o in ops if o['scenario'] == s)
            for s in sorted({o['scenario'] for o in ops})}
catalogue = tuple(range(len(tools)))
common_first = tuple(sorted(catalogue, key=lambda t: -sum(t in r for r in required.values())))
available, absent, unconfirmed = 'available', 'absent', 'unconfirmed'


def reveal(state, j, answer):
    assert state[j] == unconfirmed
    return state[:j] + (answer,) + state[j + 1:]


def eligible(state):
    return frozenset(s for s, need in required.items()
                     if all(state[j] == available for j in need))


@cache
def pending(state):
    return tuple(frozenset(j for j in need if state[j] == unconfirmed)
                 for need in required.values()
                 if all(state[j] != absent for j in need)
                 and any(state[j] == unconfirmed for j in need))


@cache
def optimal(state):
    # Exact dynamic programming. Even irrelevant pending records are allowed as actions.
    if not pending(state):
        return Fraction(0), None
    return min((1 + sum(optimal(reveal(state, j, a))[0] for a in (available, absent)) / 2, j)
               for j, value in enumerate(state) if value == unconfirmed)


def run(state, completion, order=None):
    observed = []
    while pending(state):
        useful = frozenset.union(*pending(state))
        j = optimal(state)[1] if order is None else next(j for j in order if j in useful)
        observed.append(tools[j])
        state = reveal(state, j, completion[j])
    assert eligible(state) == eligible(completion)
    return observed


def save(name, rows):
    with (DATA / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    states = list(product((available, absent, unconfirmed), repeat=len(tools)))
    complete = list(product((available, absent), repeat=len(tools)))
    results, traces, hist = [], [], Counter()
    for idx, s in enumerate(states, 1):
        need = pending(s)
        hist.update(map(len, need))
        worlds = [w for w in complete if all(v == unconfirmed or v == x for v, x in zip(s,w))]
        assert bool(need) == (len({eligible(w) for w in worlds}) > 1)
        costs = Counter()
        for w in worlds:
            trace = dict(state=idx, **dict(zip(tools, w)), eligible=' '.join(sorted(eligible(w))))
            for name, order in [('catalogue', catalogue), ('shared', common_first), ('optimal', None)]:
                path = run(s, w, order)
                trace[name] = ' '.join(path)
                costs[name] += len(path)
            traces.append(trace)
        means = {k: Fraction(v, len(worlds)) for k,v in costs.items()}
        assert means['optimal'] == optimal(s)[0] == means['shared'] <= means['catalogue']
        results.append(dict(state=idx, **dict(zip(tools,s)), completions=len(worlds),
                            deferred=len(need), min_confirmations=min(map(len,need), default=0),
                            **{k+'_mean':float(v) for k,v in means.items()}))
    save('query_states.csv', results)
    save('query_paths.csv', traces)
    print('Deferred by required confirmations:', hist)
    print('Minimum confirmations to gain a route:', Counter(r['min_confirmations'] for r in results))
    print('Strict improvements:', sum(r['shared_mean'] < r['catalogue_mean'] for r in results))
    for label in ['catalogue_mean','shared_mean','optimal_mean']:
        subset = [r[label] for r in results if r['deferred']]
        print(label, 'over', len(subset), 'unsettled states:', sum(subset), '/', len(subset), '=', sum(subset)/len(subset))
        print('All unconfirmed:', results[-1][label])
    fixed = []
    for order in permutations(catalogue):
        paths = [run(states[-1], w, order) for w in complete]
        fixed.append(dict(priority=' '.join(tools[j] for j in order),
                          mean=sum(map(len, paths))/len(paths), maximum=max(map(len, paths))))
    save('query_orders.csv', fixed)
    print('Fixed orders, all unconfirmed:', Counter(r['mean'] for r in fixed))


if __name__ == '__main__':
    main()
