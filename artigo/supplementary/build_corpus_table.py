"""Write the coded comparison (main article) and its counts.

Table 2 and the counts use review_codes.csv, the codes of the two researchers with
the decisions of an author. Table 3 also gives the two readings and the preliminary
codings, which were made by language models. The script stops if review_codes.csv
does not follow from the readings and the decisions, or if a choice between the two
readings could change a combination of codes that the article reports.
"""
import csv
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda n: list(csv.DictReader((H / n).open(encoding='utf-8')))
final = load('review_codes.csv')
info = {r['key']: r for r in final}
add = lambda n: [r | {'status': info[r['key']]['status']} for r in load(n)]
one, two = add('reading_researcher1.csv'), add('reading_researcher2.csv')
first, second, reconciled = (add(n) for n in ('review_corpus.csv', 'second_coder_form.csv',
                                               'review_reconciled.csv'))
assert all([r['key'] for r in x] == [r['key'] for r in one] for x in (two, final, first, second, reconciled))
chosen = {(r['key'], r['code']): r['author'] for r in load('author_check_pt.csv')}
for a, b, z in zip(one, two, final):
    for c in 'SADVCF':
        assert z[c] == (a[c] if a[c] == b[c] else chosen[a['key'], c]), (a['key'], c)
assert all(info[k][c] == v for (k, c), v in chosen.items())
sym = {'y': r'\yes', 'p': r'\parti', 'n': r'\noo'}
body = [f"\\citet{{{a['key']}}} & {info[a['key']]['decision']} & {info[a['key']]['trigger']} & " +
        ' & '.join(sym[a[c]] for c in 'SADVCF') + ' & ' + ('Preprint' if a['status'] == 'preprint' else 'Article') + r' \\'
        for a in final]
(H.parent / 'generated' / 'corpus_rows.tex').write_text('\n'.join(body) + '\n')
word = 'zero one two three four five six seven eight nine ten eleven twelve'.split()
w = lambda n: word[n] if n < len(word) else str(n)
def count(sel, ok, combo): return sum(all(r[c] in ok for c in combo) for r in sel)
published = lambda sel: [r for r in sel if r['status'] == 'published']
combos = ('S', 'A', 'D', 'V', 'C', 'F', 'SVC', 'SVF', 'SADVC')
groups = [('All studies', final), ('Without preprints', published(final)), ('Researcher 1', one), ('Researcher 2', two),
          ('First model', first), ('Second model', second), ('Reconciled', reconciled)]
rows = [f"{n} & {len(sel)} & " + ' & '.join(f"{count(sel, 'y', c)}/{count(sel, 'yp', c)}" for c in combos) + ' \\\\\n' for n, sel in groups]
for i, t in ((4, 'Preliminary coding by language models'), (2, 'The two readings')):
    rows.insert(i, '\\midrule' + r'\multicolumn{11}{@{}l}{\itshape ' + t + r'} \\' + '\n')
(H.parent / 'generated' / 'sensitivity_rows.tex').write_text(''.join(rows) + '\\bottomrule\n')

# any choice between the two readings gives the same combinations
def reach(combo, ok):
    sure = sum(all(a[c] in ok and b[c] in ok for c in combo) for a, b in zip(one, two))
    most = sum(all(a[c] in ok or b[c] in ok for c in combo) for a, b in zip(one, two))
    return sure, most
for combo, ok in (('SV', 'y'), ('SVF', 'y'), ('SVF', 'yp'), ('SVC', 'y'), ('SADVC', 'y'), ('F', 'y')):
    lo, hi = reach(combo, ok)
    print(combo, ok, lo, hi)
    assert lo == hi, combo
num = lambda c: count(final, 'y', c)
N = len(final)
print('chance of no overlap of S+V and F:', round(comb(N - num('SV'), num('F')) / comb(N, num('F')), 3))
defs = {'NStudies': str(N), 'NPub': str(len(published(final))), 'NPre': w(N - len(published(final)))}
for n, c in (('Stock', 'S'), ('Attr', 'A'), ('Pred', 'D'), ('Geom', 'V'), ('Rej', 'C'), ('Formal', 'F'), ('StockGeom', 'SV'),
             ('StockGeomRej', 'SVC'), ('AllFive', 'SADVC'), ('FormalStockGeom', 'SVF')):
    defs['N' + n] = w(num(c))
(H.parent / 'generated' / 'corpus_counts.tex').write_text(
    ''.join(f'\\newcommand{{\\{k}}}{{{v}}}\n' for k, v in defs.items()))
print(defs)
