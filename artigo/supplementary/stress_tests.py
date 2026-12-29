"""Evaluate catalogue uncertainty and timing sensitivity on the four fixed routes."""
import csv
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'data'
CONFIRMED, ABSENT, UNCONFIRMED = 'available', 'absent', 'unconfirmed'


def save(name, records):
    with (DATA / name).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def disposition(required, inventory):
    states = {inventory[t] for t in required}
    if ABSENT in states:
        return 'fail'
    if UNCONFIRMED in states:
        return 'defer'
    return 'pass'


def admissible(required, inventory):
    return {route for route, tools in required.items()
            if disposition(tools, inventory) == 'pass'}


def main():
    source = json.loads((DATA / 'extracted_data.json').read_text())
    totals = {r['scenario']: r['total_time_s'] for r in source['reports']}
    required = {route: {op['tool'] for op in source['operations'] if op['scenario'] == route}
                for route in totals}
    catalogue = sorted(set.union(*required.values()))
    policies, queries = [], []
    for index, states in enumerate(product((CONFIRMED, ABSENT, UNCONFIRMED),
                                           repeat=len(catalogue)), 1):
        inventory = dict(zip(catalogue, states))
        for route, tools in required.items():
            result = disposition(tools, inventory)
            policies.append(dict(state=index, **inventory, route=route,
                                 required=' '.join(sorted(tools)), result=result,
                                 optimistic_pass=all(inventory[t] != ABSENT for t in tools),
                                 strict_pass=all(inventory[t] == CONFIRMED for t in tools)))
        for tool in catalogue:
            if inventory[tool] != UNCONFIRMED:
                continue
            yes = admissible(required, {**inventory, tool: CONFIRMED})
            no = admissible(required, {**inventory, tool: ABSENT})
            assert no <= yes
            queries.append(dict(state=index, **inventory, queried=tool,
                                changes_pass_set=yes != no,
                                gained_if_confirmed=' '.join(sorted(yes - no))))
    save('inventory_states.csv', policies)
    save('inventory_queries.csv', queries)

    counts = {}
    for route, tools in required.items():
        outcomes = Counter(row['result'] for row in policies if row['route'] == route)
        # Direct combinatorial check independent of the enumeration procedure.
        k = len(tools)
        free = 3 ** (len(catalogue) - k)
        assert outcomes['pass'] == free
        assert outcomes['defer'] == (2 ** k - 1) * free
        assert outcomes['fail'] == 3 ** len(catalogue) - 2 ** k * free
        counts[route] = outcomes
    impact = Counter(q['queried'] for q in queries if q['changes_pass_set'])
    print('Route decisions:', counts)
    print('Changed pass sets:', impact, 'of', len(queries), 'queries')
    print('Optimistic passes:', sum(r['optimistic_pass'] for r in policies))
    print('Strict passes:', sum(r['strict_pass'] for r in policies))

    pairs = []
    for first, second in combinations(sorted(totals, key=totals.get), 2):
        a, b = totals[first], totals[second]
        pairs.append(dict(shorter=first, longer=second, margin_seconds=b-a,
                          symmetric_crossover_pct=100*(b-a)/(a+b)))
    save('timing_sensitivity.csv', pairs)
    print('Crossover thresholds:', pairs)


if __name__ == '__main__':
    main()
