"""Does the stock that enters each later operation change after an earlier cutter is revised? usage: revisao_estoque.py ROUTE OP"""
from baseline import *
r,k=sys.argv[1],int(sys.argv[2]); h=.2; key='S4r' if r=='S4' else r
base=read_cl(ROOT/f'cl/base_{key}.csv'); rev=read_cl(ROOT/f'cl/rev_{r}_op{k}.csv')
rec=json.load(open(ROOT/f'dados/rev_{r}_op{k}.json')); A,Bk=Stock(BOX,h),Stock(BOX,h); rows=[]
revop=next(o for o in rev if o['op']==k)
for i,o in enumerate(base,1):
    if i>k:
        d=np.abs(A.H-Bk.H).sum()*h*h/1000
        rows.append(dict(route=r,revised_op=k,later_op=i,strategy=o['strategy'],input_stock_change_cm3=round(float(d),3),flag_after_edit=rec['flags_after_edit'][i-1],flag_after_regeneration=rec['flags_after_regeneration'][i-1]))
    A.cut(o); Bk.cut(revop if i==k else o)
json.dump(rows,open(ROOT/f'dados/estoque_{r}_op{k}.json','w'),indent=1); print(*rows,sep='\n')
