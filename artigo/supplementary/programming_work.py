"""Replay the lookup and record-building tasks from the Fusion exports.

No time is measured here. The reference process configures each route separately.
The alternative reuses inventory evidence for one fixed stock record and shares
only identical, explicitly listed attributes. No face selection is reconstructed.
"""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
FIELDS = ('strategy_pt', 'tool', 'max_rpm', 'max_feed_mm_min',
          'tolerance_mm', 'stock_to_leave_mm', 'max_stepdown_mm',
          'optimal_load_mm', 'max_stepover_mm')
TOOL_FIELDS = ('tool_type_pt', 'diameter_mm', 'cutting_edges')
MOTION = ('cutting_distance_mm', 'rapid_distance_mm', 'estimated_time_s')


def main():
    ops = json.loads((DATA/'extracted_data.json').read_text(encoding='utf-8'))['operations']
    groups = defaultdict(list)
    routes = defaultdict(set)
    by_id = defaultdict(set)
    instances = []
    for op in ops:
        by_id[op['tool']].add(tuple(op[f] for f in TOOL_FIELDS))
        routes[op['scenario']].add(op['tool'])
        fields = tuple(op[k] for k in FIELDS)
        groups[fields].append(op)
        instances.append(dict(route=op['scenario'], position=op['operation_order'],
                              record=list(groups).index(fields)+1))
    assert all(len(items) == 1 for items in by_id.values())
    rows = []
    for i, (fields, members) in enumerate(groups.items(), 1):
        links = ' '.join(f"{o['scenario']}.{o['operation_order']}" for o in members)
        distinct_motion = len({tuple(o[k] for k in MOTION) for o in members})
        rows.append(dict(record=i, occurrences=links, count=len(members),
                         distinct_travel_and_time=distinct_motion, **dict(zip(FIELDS,fields))))
    for item, source in zip(instances, ops):
        record = rows[item['record']-1]
        assert item['route'] == source['scenario'] and item['position'] == source['operation_order']
        assert all(record[k] == source[k] for k in FIELDS)
    with (DATA/'operation_groups.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # Identical attributes support a partial record only. Absent fields stay empty.
    result = dict(by_route={s: sorted(values) for s,values in routes.items()},
                  separate_tool_checks=sum(map(len, routes.values())),
                  shared_tool_checks=len(by_id),
                  independent_operation_records=len(ops),
                  distinct_partial_records=len(groups),
                  repeated_groups=sum(row['count'] > 1 for row in rows),
                  groups_with_different_motion=sum(row['distinct_travel_and_time'] > 1 for row in rows),
                  distribution=dict(sorted(Counter(row['count'] for row in rows).items())),
                  assignments=instances)
    for key, base, new in [('lookup_reduction_pct','separate_tool_checks','shared_tool_checks'),
                           ('record_reduction_pct','independent_operation_records','distinct_partial_records')]:
        result[key] = round(100*(result[base]-result[new])/result[base],2)
    (DATA/'programming_work.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in result.items() if k!='assignments'})


if __name__ == '__main__':
    main()
