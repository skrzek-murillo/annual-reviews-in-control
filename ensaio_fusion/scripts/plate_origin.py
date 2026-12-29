"""Sensitivity of the 60 plate classifications to the origin of the grid.

plate_robustness.py changes the pitch and keeps the origin. Here the origin moves
by i/m and j/m of the pitch in X and Y, with i and j from 0 to m-1. Trajectories,
nominal holes and removal method stay the same, so the results are repeated
evaluations of the same 60 plans and not independent samples. The test was
proposed, with its first implementation, in a simulated review of the manuscript.
Writes dados/plate_origin.csv, one row per series, and dados/plate_origin_plans.csv,
one row per plan and series with the range of its error over the origins.

    python scripts/plate_origin.py            (a few minutes)
"""
import csv, json
from pathlib import Path
from zmap import *
ROOT = Path(__file__).resolve().parents[1]
HOLES = {'B01': (-50, 22, 12, 30), 'B02': (0, 22, 20, 30), 'B03': (50, 22, 32, 30),
         'B04': (-50, -22, 12, 12), 'B05': (0, -22, 20, 18), 'B06': (50, -22, 32, 24)}
SERIES = [(.125, 16), (.125, 4), (.1, 4), (.05, 4), (.025, 4)]
names = [r['name'] for r in json.load(open(ROOT/'dados/placa_validade_nativa.json', encoding='utf-8'))]
exact = {r['case']: bool(int(r['exact'])) for r in csv.DictReader(open(ROOT/'dados/placa_solidos_ideais_original.csv'))}
plans = {}
for name, op in zip(names, read_cl(ROOT/'placa/placa.csv')):
    plans.setdefault(name.rsplit('_', 1)[0], []).append(op)
assert len(plans) == 60


def error(case, h, dx, dy):
    """Larger of the excess and missing volumes, in per cent of the hole volume."""
    x, y, d, dep = HOLES[case[:3]]
    R = d/2+4.0137
    n = int(2*R/h)
    ax, ay = x-R+dx, y-R+dy
    s = Stock(((ax, ax+n*h), (ay, ay+n*h), (-30., 0.)), h)
    X, Y = np.meshgrid(*s.grid())
    T = np.where((X-x)**2+(Y-y)**2 <= (d/2)**2, -float(dep), 0.)
    for o in plans[case]:
        s.cut(o)
    D = s.H-T
    return 100*max(float(np.clip(k*D, 0, None).sum()*h*h) for k in (1, -1))/(np.pi*d*d/4*dep)


summary, detail = [], []
for h, m in SERIES:
    e = {c: [error(c, h, i*h/m, j*h/m) for i in range(m) for j in range(m)] for c in plans}
    for c, v in e.items():
        below = sum(p < .1 for p in v)
        detail.append(dict(pitch_mm=h, origins=m*m, plan=c, sound=int(exact[c]), min_error_pct=round(min(v), 4),
                           max_error_pct=round(max(v), 4), origins_below_0p1_pct=below,
                           class_at_0p1_pct='match' if below == m*m else 'no match' if below == 0 else 'unclear'))
    here = detail[-60:]
    summary.append(dict(pitch_mm=h, origins=m*m, evaluations=60*m*m,
                        largest_error_sound_pct=round(max(max(e[c]) for c in e if exact[c]), 4),
                        smallest_error_faulty_pct=round(min(min(e[c]) for c in e if not exact[c]), 4),
                        agree_below_0p1_pct=sum((p < .1) == exact[c] for c in e for p in e[c]),
                        agree_up_to_0p3_pct=sum((p <= .3) == exact[c] for c in e for p in e[c]),
                        faulty_accepted_0p1_pct=sum(p < .1 for c in e if not exact[c] for p in e[c]),
                        plans_unclear_0p1_pct=sum(r['class_at_0p1_pct'] == 'unclear' for r in here)))
    print(summary[-1], [r['plan'] for r in here if r['class_at_0p1_pct'] == 'unclear'], flush=True)
for f, rows in (('plate_origin.csv', summary), ('plate_origin_plans.csv', detail)):
    w = csv.DictWriter(open(ROOT/'dados'/f, 'w', newline=''), list(rows[0]), lineterminator='\n')
    w.writeheader(); w.writerows(rows)
