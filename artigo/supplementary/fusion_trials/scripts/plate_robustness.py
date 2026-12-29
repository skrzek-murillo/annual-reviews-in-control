"""Sensitivity of the 60 plate classifications to grid pitch and acceptance limit.

Every plan is replayed on a fresh hole at each pitch. The larger of the excess and
missing volumes is classified before any rounding by three limits: below 0.1% of the
hole volume (consolida.py), at most 0.3% (two_histories.py) and at most 0.001 mm3
(the limit used for the ideal solids). The last one is not meant for a height map
and is included to show why. The reference is the classification of the ideal solid.
Writes data/plate_robustness.csv.

    python scripts/plate_robustness.py [pitch ...]
"""
import csv, json, sys
from pathlib import Path
from zmap import *
ROOT = Path(__file__).resolve().parents[1]
HOLES = {'B01': (-50, 22, 12, 30), 'B02': (0, 22, 20, 30), 'B03': (50, 22, 32, 30),
         'B04': (-50, -22, 12, 12), 'B05': (0, -22, 20, 18), 'B06': (50, -22, 32, 24)}
names = [r['name'] for r in json.load(open(ROOT/'data/placa_validade_nativa.json', encoding='utf-8'))]
exact = {r['case']: bool(int(r['exact'])) for r in csv.DictReader(open(ROOT/'data/placa_solidos_ideais_original.csv'))}
plans = {}
for name, op in zip(names, read_cl(ROOT/'cl/placa.csv')):
    plans.setdefault(name.rsplit('_', 1)[0], []).append(op)
assert len(plans) == 60
out = []
for h in [float(a) for a in sys.argv[1:]] or [.125, .1, .05, .025]:
    res = []
    for case, ops in plans.items():
        x, y, d, dep = HOLES[case[:3]]
        R = d/2+4.0137                 # window offset avoids grid lines on nominal walls
        n = int(2*R/h)
        s = Stock(((x-R, x-R+n*h), (y-R, y-R+n*h), (-30., 0.)), h)
        X, Y = np.meshgrid(*s.grid())
        T = np.where((X-x)**2+(Y-y)**2 <= (d/2)**2, -float(dep), 0.)
        for o in ops:
            s.cut(o)
        D = s.H-T
        err = max(float(np.clip(k*D, 0, None).sum()*h*h) for k in (1, -1))
        res.append((exact[case], err, 100*err/(np.pi*d*d/4*dep)))
    good, bad = [p for e, _, p in res if e], [p for e, _, p in res if not e]
    out.append(dict(pitch_mm=h, sound_plans=len(good), faulty_plans=len(bad),
                    largest_error_sound_pct=round(max(good), 3), smallest_error_faulty_pct=round(min(bad), 3),
                    agree_below_0p1_pct=sum(e == (p < .1) for e, _, p in res),
                    agree_up_to_0p3_pct=sum(e == (p <= .3) for e, _, p in res),
                    agree_up_to_0p001_mm3=sum(e == (v <= 1e-3) for e, v, _ in res)))
    print(out[-1])
w = csv.DictWriter(open(ROOT/'data/plate_robustness.csv', 'w', newline=''), list(out[0]), lineterminator='\n')
w.writeheader(); w.writerows(out)
