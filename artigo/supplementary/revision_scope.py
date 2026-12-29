"""Compare rechecking all operations, whole affected routes and operation suffixes."""
from pathlib import Path
from collections import defaultdict
from csv import DictReader, DictWriter
from itertools import groupby
D=Path(__file__).resolve().parent/'data'
records=list(DictReader((D/'recheck_detail.csv').open()))
out=[]
for changed,rows in groupby(records,lambda x:x['changed']):
    rows=list(rows)
    routes={x['route'] for x in rows if int(x['local'])}
    n=sum(r['route'] in routes for r in rows)
    later=sum(int(x['pellet']) for x in rows)
    assert all(not int(x['pellet']) or x['route'] in routes for x in rows)
    out.append(dict(changed=changed,routes=' '.join(sorted(routes)),total=len(rows),
                    outside=len(rows)-n,affected=n,recheck=later,within_retained=n-later))
with open(D/'revision_scope.csv','w',newline='') as f:
    w=DictWriter(f,list(out[0]))
    w.writeheader()
    w.writerows(out)
for group,expected in [(out[1:5],[56,17,39,28,11]),(out[1:],[210,24,186,159,27])]:
    values=[sum(r[k] for r in group) for k in ('total','outside','affected','recheck','within_retained')]
    assert values==expected
    print(values,round(values[-1]/values[2]*100,1))
