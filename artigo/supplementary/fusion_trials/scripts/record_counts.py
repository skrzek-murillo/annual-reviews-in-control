"""Denominators of the validity and warning results, from the stored records only.

    python scripts/record_counts.py
"""
import csv, json
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parents[1]/'data'
load = lambda n: json.load(open(D/n, encoding='utf-8'))
for title, tag in (('plate, main series', ''), ('plate, first run with 10 mm shoulder', '_ressalto10')):
    flags = load(f'placa_validade_nativa{tag}.json')
    warned = sorted({r['name'].rsplit('_', 1)[0] for r in flags if r['warning']})
    cases = list(csv.DictReader(open(D/f'placa_nativa{tag}_0.05.csv')))
    differ = sorted(r['case'] for r in cases if (float(r['max_error_pct_of_hole']) < .1) != bool(int(r['ideal_exact'])))
    print(title, '| operations', len(flags), '| valid', sum(r['valid'] for r in flags),
          '| warnings', sum(bool(r['warning']) for r in flags), '| errors', sum(bool(r['error']) for r in flags))
    print('  plans with a warning', warned, '| plans that differ from the ideal solid', differ)
trials = load('validade_nativa_S1S3.json')+load('validade_nativa_S4.json')
print('tool revision trials', dict(Counter(t['kind'] for t in trials)))
read = Counter()
for t in trials:
    if t['kind'] != 'diameter':
        continue
    seen = False
    for tool, valid in zip(t['tools'], t['after']):
        direct = tool in t['changed'].split('+')
        read['uses a revised tool' if direct else 'later' if seen else 'earlier', 'valid' if valid else 'invalid'] += 1
        seen |= direct
print('operation readings after a diameter change', sum(read.values()), dict(read))
