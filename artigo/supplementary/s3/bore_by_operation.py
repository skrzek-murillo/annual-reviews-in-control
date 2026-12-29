"""Bores of S3 after operations 3, 4 and 5: rows of the supplement table.

Reads ../fusion_trials/data/T9_furos_S3.csv, made by fusion_trials/scripts/s3_furos.py.
Checks that the section does not change between 1 and 40 mm above the base.
"""
import csv
from collections import defaultdict
from pathlib import Path
H = Path(__file__).resolve().parent
g = defaultdict(list)
for r in csv.DictReader((H.parent / 'fusion_trials/data/T9_furos_S3.csv').open()):
    size = '01, 03, 04' if r['bore'] in ('01', '03', '04') else '02, 05'
    level = 'floor' if float(r['z_above_base_mm']) < .5 else 'wall'
    g[r['source'], r['pitch_mm'], r['state'][-1], size, level].append(r)
get = lambda k, c: [float(r[c]) for r in g[k]]
rows = []
for src, label in (('replay, arcs 0.002 mm', 'Replay, 0.002'), ('replay, arcs 0.0005 mm', 'Replay, 0.0005'),
                   ('replay, arcs 0.02 mm', 'Replay, 0.02'), ('Fusion mesh (original export)', 'Exported mesh')):
    for p in ('0.1', '0.05', '0.025'):
        for size in ('01, 03, 04', '02, 05'):
            if (src, p, '5', size, 'wall') not in g:
                continue
            cells = []
            for op in '345':
                k = (src, p, op, size, 'wall')
                if k in g:
                    v = get(k, 'occupied_pct'); assert max(v) - min(v) < .01, (k, v)
                    cells.append(f'{v[0]:.2f}')
                else:
                    cells.append('--')
            k = (src, p, '5', size, 'floor')
            w = (src, p, '5', size, 'wall')
            rows.append(f"{label} & {p} & {size} & " + ' & '.join(cells) +
                        f" & {get(k, 'occupied_pct')[0]:.2f} & {get(w, 'gap_equiv_mm')[0]:.3f} & {max(get(w, 'gap_max_mm')):.3f} \\\\")
(H.parents[1] / 'generated' / 'bore_operation_rows.tex').write_text('\n'.join(rows).replace(' -0', ' $-$0') + '\n\\bottomrule\n')
print('\n'.join(rows))
