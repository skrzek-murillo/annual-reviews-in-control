"""Agreement between the two readings of the primary studies and the preliminary codings.

reading_researcher1.csv  form of Researcher 1
reading_researcher2.csv  form of Researcher 2
review_codes.csv         codes of the article, after the decisions of an author
review_corpus.csv        first coding, language model (Claude, Anthropic)
second_coder_form.csv    second coding, language model (ChatGPT, OpenAI)
review_reconciled.csv    reconciled by a language model from the first two codings

    python supplementary/coder_agreement.py                  checks, tables
    python supplementary/coder_agreement.py --form FILE.csv  compare a further form

A further form has the columns key,S,A,D,V,C,F with y, p or n (F: y or n). Studies
left blank are skipped. It is compared with the five files and changes none of them.
"""
import argparse, csv, difflib, re
from pathlib import Path
H = Path(__file__).resolve().parent
CODES = 'SADVCF'


def load(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    out = {r['key'].strip(): {**r, **{c: r[c].strip().lower() for c in CODES}} for r in rows}
    if len(out) != len(rows):
        raise SystemExit(f'{path}: repeated key')
    out = {k: r for k, r in out.items() if any(r[c] for c in CODES)}
    for k, r in out.items():
        if any(r[c] not in ('y', 'p', 'n') for c in CODES) or r['F'] == 'p':
            raise SystemExit(f'{path}: incomplete or invalid codes in {k}')
    return out


def stats(pairs):
    """Matches, number of codes, unweighted kappa and explicit against not reported."""
    n, po = len(pairs), sum(x == y for x, y in pairs)
    pe = sum(sum(x == v for x, _ in pairs) * sum(y == v for _, y in pairs) for v in {x for p in pairs for x in p}) / n**2
    return po, n, float('nan') if pe == 1 else (po / n - pe) / (1 - pe), sum({x, y} == {'y', 'n'} for x, y in pairs)


def pairs(a, b, codes=CODES, keys=None):
    return [(a[k][c], b[k][c]) for k in (keys or a) if k in a and k in b for c in codes]


binary = lambda ps: [(x == 'y', y == 'y') for x, y in ps]
FILES = {'researcher 1': 'reading_researcher1.csv', 'researcher 2': 'reading_researcher2.csv', 'first': 'review_corpus.csv', 'second': 'second_coder_form.csv',
         'reconciled': 'review_reconciled.csv'}
S = {n: load(H / f) for n, f in FILES.items()}
r1, r2, a, b, final = S.values()
codes = load(H / 'review_codes.csv')
ap = argparse.ArgumentParser()
ap.add_argument('--form', type=Path)
form = ap.parse_args().form
if form:
    new = load(form)
    unknown = set(new) - set(a)
    if unknown or not new:
        raise SystemExit(f'no usable rows, or unknown keys: {sorted(unknown)}')
    print(len(new), 'studies coded; missing:', sorted(set(a) - set(new)))
    for n, d in S.items():
        for c in (*CODES, CODES):
            po, m, k, _ = stats(pairs(new, d, c))
            print(f'against {n:12} {c:6} {po}/{m} kappa={k:.2f}')
        print('   differs:', [(k, c, new[k][c], d[k][c]) for k in new for c in CODES if new[k][c] != d[k][c]])
    raise SystemExit

assert set(r1) == set(r2) == set(a) == set(b) == set(final)
with (H / 'coding_resolution.csv').open() as f:
    res = {(r['key'], r['code']): r for r in csv.DictReader(f)}
for k in a:
    for c in CODES:
        x, y, z = a[k][c], b[k][c], final[k][c]
        r = res.get((k, c))
        assert (r is not None) == (x != y), (k, c)
        assert z == x if r is None else (r['first'], r['second'], r['reconciled']) == (x, y, z), (k, c)

label = dict(zip(CODES, ('S, stock', 'A, attribution', 'D, withholding', 'V, geometry', 'C, rejection', 'F, formal property')))
groups = [(label[c], c, None) for c in CODES] + [('All codes', CODES, None)]
main, two = [], []
for name, c, keys in groups:
    q = [stats(pairs(x, y, c, keys)) for x, y in ((r1, r2), (codes, r1), (codes, r2), (codes, final), (a, b))]
    print(name, [f'{p}/{n} {k:.3f} swaps {s}' for p, n, k, s in q])
    main.append(f'{name} & {q[0][1]} & ' + ' & '.join(f'{100 * p / n:.0f} & {k:.2f}' for p, n, k, _ in q) + r' \\')
    q2 = [stats(binary(pairs(x, y, c, keys))) for x, y in ((r1, r2), (codes, r1), (codes, r2), (codes, final), (a, b))]
    print('    explicit or not', [f'{p}/{n} {k:.3f}' for p, n, k, _ in q2])
    two.append(f'{name} & {q2[0][1]} & ' + ' & '.join(f'{p} & {k:.2f}' for p, n, k, _ in q2) + r' \\')
for f, rows in (('agreement_rows', main), ('agreement_binary_rows', two)):
    (H.parent / 'generated' / f'{f}.tex').write_text('\n'.join(rows) + '\n\\bottomrule\n')
took = ['first' if r['reconciled'] == r['first'] else 'second' if r['reconciled'] == r['second'] else 'neither' for r in res.values()]
print(len(res), 'disagreements of the first two; reconciled code equals:', {t: took.count(t) for t in ('first', 'second', 'neither')},
      '; paper reopened:', sum(r['basis'] == 'paper reopened' for r in res.values()))
best = {k: {c: 'y' if any(d[k][c] == 'y' for d in (r1, r2, a, b)) else 'n' for c in CODES} for k in a}
print('S, V and F explicit if the most favourable of the two readings and two models is taken for each code:',
      [k for k in a if all(best[k][c] == 'y' for c in 'SVF')])
best = {k: {c: any(d[k][c] == 'y' for d in S.values()) for c in CODES} for k in a}
print('the same with all sets:', [k for k in a if all(best[k][c] for c in 'SVF')])
with (H / 'reading_evidence_pt.csv').open(encoding='utf-8') as f:
    ev = list(csv.DictReader(f))
for r in ev:
    assert (r['value_researcher1'], r['value_researcher2']) == (r1[r['key']][r['code']], r2[r['key']][r['code']])
    assert all(r[f'value_{q}'] == 'n' or (r[f'location_{q}'] and r[f'justification_{q}']) for q in ('researcher1', 'researcher2'))
with (H / 'reading_differences.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, list(ev[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(r for r in ev if r['value_researcher1'] != r['value_researcher2'])
ratio = [difflib.SequenceMatcher(None, r['justification_researcher1'], r['justification_researcher2']).ratio()
         for r in ev if r['justification_researcher1'] and r['justification_researcher2']]
print(len(ratio), 'pairs of justifications; similarity above 0.7:', sum(x > .7 for x in ratio), f'; highest {max(ratio):.2f}')
words = lambda t: re.findall(r'\w+', t.lower())
runs = lambda t: {tuple(t[i:i + 6]) for i in range(len(t) - 5)}
print('pairs with six or more identical words in a row:', sum(bool(runs(words(r['justification_researcher1'])) & runs(words(r['justification_researcher2']))) for r in ev))
with (H / 'reading_against_reconciled.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow('key study code both_researchers reconciled_from_models'.split())
    out = [(k, r1[k]['study'], c, r1[k][c], final[k][c]) for k in a for c in CODES if r1[k][c] == r2[k][c] != final[k][c]]
    w.writerows(out)
print(len(out), 'codes on which both researchers differ from the reconciled codes:', [(o[0], *o[2:]) for o in out])
