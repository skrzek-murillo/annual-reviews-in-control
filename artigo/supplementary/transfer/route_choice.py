"""Post hoc route screening from paired stock measurements and CAM estimates.
Each hole is a required occurrence in this illustration. No production limits
are specified, no stock is assigned to a timed programmer trial.
"""
import csv
from pathlib import Path

root = Path(__file__).resolve().parent
def read(name):
    with (root.parent / 'data' / name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

holes = read('bore_stocks.csv')
times = {row['scenario']:int(row['total_time_s']) for row in read('scenario_summary.csv')}
assert len(holes)==20 and set(times)=={'S1','S2','S3','S4'}
maximum = {}
for route in times:
    obs=[r for r in holes if r['route']==route]
    assert len(obs)==len(set(r['bore'] for r in obs))==5
    maximum[route]=max(float(r['occupied_pct']) for r in obs)
assert all(0<=m<=100 for m in maximum.values())
print('Worst occupancy (%)',maximum)
records=[]
for limit in sorted({0,5,10,20,100,*maximum.values()}):
    candidates=sorted((s for s,x in maximum.items() if x<=limit),key=times.get)
    best=candidates[0] if candidates else ''
    records.append(dict(limit_percent=limit,retained=' '.join(candidates),fastest=best,
                        estimate_s=times.get(best,''),extra_vs_fastest_unconstrained_s=times[best]-min(times.values()) if best else ''))
assert [(r['limit_percent'],r['fastest']) for r in records if r['limit_percent'] in (10,20,100)]==[(10,''),(20,'S1'),(100,'S4')]
assert times['S1']-times['S4']==777 and times['S3']-times['S1']==5250
with (root/'output'/'route_choice.csv').open('w',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=list(records[0]))
    w.writeheader()
    w.writerows(records)
