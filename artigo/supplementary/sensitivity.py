"""Date-dependent pooling and unequal weighting of complete catalogues."""
from pathlib import Path
from itertools import product
from fractions import Fraction as F
from decimal import Decimal as D, ROUND_HALF_UP
import csv
from collections import defaultdict

data = Path(__file__).resolve().parent/'data'

def read(name):
    with (data/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

def save(name,rows):
    with (data/name).open('w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,list(rows[0]))
        out.writeheader()
        out.writerows(rows)

def fmt(v,n):
    return format((D(v.numerator)/D(v.denominator)).quantize(D(1).scaleb(-n),rounding=ROUND_HALF_UP),'f')

def main():
    dates = {r['scenario']:r['exported_at_as_reported'].split()[0] for r in read('scenario_summary.csv')}
    requirements = {(r['scenario'],r['tool']) for r in read('operation_details.csv')}
    rows=[]
    for scope,f in [('route',lambda s:s),('export day',lambda s:dates[s]),('portfolio',lambda s:'all')]:
        groups=defaultdict(set)
        for s,t in sorted(requirements):
            groups[f(s)].add(t)
        n=sum(map(len,groups.values()))
        rows.append(dict(scope=scope,groups=' / '.join(k+' '+' '.join(sorted(v)) for k,v in groups.items()),
                        lookups=n,reduction_pct=fmt(100*(1-F(n,len(requirements))),1)))
    save('pooling.csv',rows)
    # Locate the unique start with all records withheld.
    tools=sorted({t for _,t in requirements})
    keys=[r['state'] for r in read('query_states.csv') if all(r[t]=='unconfirmed' for t in tools)]
    assert len(keys)==1
    paths=[r for r in read('query_paths.csv') if r['state'] in keys]
    assert len(paths)==2**len(tools)
    assert len({tuple(r[t] for t in tools) for r in paths})==len(paths)
    results=[]
    for pct in range(0,101):
        p=F(pct,100)
        mean={'catalogue':F(0),'shared':F(0)}
        weights=F(0)
        for r in paths:
            a=sum(r[t]=='available' for t in tools)
            w=p**a*(1-p)**(len(tools)-a)
            weights+=w
            for field in mean: mean[field]+=w*len(r[field].split())
        a,b=mean.values()
        assert weights==1 and a==2+p+p*p and b==1+p+p*p+p**3
        results.append(dict(availability_pct=pct,catalogue=fmt(a,6),shared=fmt(b,6),
                reduction_pct=fmt(100*(1-b/a),1)))
    save('query_weights.csv',results)
    print(rows,[results[i] for i in (50,90,95,100)])

if __name__=='__main__':
    main()
