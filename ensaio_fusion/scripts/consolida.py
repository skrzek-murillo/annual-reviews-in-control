from baseline import *
import itertools,glob
D=ROOT/'dados'; J=lambda n:json.load(open(D/n,encoding='utf-8'))
def save(n,rows):
    w=csv.DictWriter(open(D/n,'w',newline='',encoding='utf-8'),list(rows[0])); w.writeheader(); w.writerows(rows); print('\n#',n); [print(list(r.values())) for r in rows[:30]]
# 1 stocks
ORIGINAL={'S1':(207.34,10.28),'S2':(300.97,96.64),'S3':(102.63,5.18),'S4':(304.51,96.64)}
rows=[]
for r in ORIGINAL:
    k='S4r' if r=='S4' else r; L=J(f'base_{k}_0.1.json'); e=L[-1]; c=J(f'compara_{r}.json'); L2=J(f'base_{k}_0.125.json')[-1]
    rows.append(dict(route=r,excess_original_cm3=ORIGINAL[r][0],excess_replay_cm3=round(e['excess_cm3'],2),excess_replay_pitch0125=round(L2['excess_cm3'],2),overstatement_pct=round(100*(ORIGINAL[r][0]/e['excess_cm3']-1),1),band_original=ORIGINAL[r][1],band_replay=round(e['band_cm3'],2),
       fusion_minus_replay_cm3=round(c['more_in_fusion_cm3'],2),share_near_walls_pct=round(c['share_near_walls_pct'],1),rapid_through_stock_cm3=round(sum(o['rapid_cm3'] for o in L),1),rapid_ops=';'.join(o['strategy'] for o in L if o['rapid_cm3']>.05)))
save('T1_estoques.csv',rows)
# 2 bore state by route: section at Z=-110 and base layer
rows=[];x,y=Stock(BOX,.1).grid();X,Y=np.meshgrid(x,y)
for tag,f in [(r,'zmap_%s_0.1.npz'%('S4r' if r=='S4' else r)) for r in ORIGINAL]+[(r+'R','zmap_rep2_%s_0.1.npz'%r) for r in ORIGINAL]:
    H=np.load(D/f)['H'].astype(float)
    for n,bx,by,d in BORES:
        m=(X-bx)**2+(Y-by)**2<=d*d/4
        rows.append(dict(route=tag,bore=n,section_Z110_occupied_pct=round(100*(H[m]>-110).mean(),2),base_closed_pct=round(100*(H[m]>-126.9999).mean(),2),band_occupied_pct=round(100*np.clip(np.minimum(H[m],-93)+127,0,None).mean()/34,3)))
save('T2_furos.csv',rows)
# 3 native flags against rules on all 224 decisions
rec={(t['route'],t['changed']):t for t in J('validade_nativa_S1S3.json')+J('validade_nativa_S4.json') if t['kind']=='diameter'}
seq={r:next(t['tools'] for k,t in rec.items() if k[0]==r) for r in ORIGINAL}
tot=dict(decisions=0,native_invalid=0,direct=0,downstream_only=0,rule=0,native_equals_direct=0,downstream_flagged_native=0)
for k in range(5):
    for S in itertools.combinations(['T1','T2','T3','T4'],k):
        for r,t in seq.items():
            c=[q for q in S if q in t]; aft=rec[(r,'+'.join(c))]['after'] if c else [True]*len(t); seen=False
            for q,v in zip(t,aft):
                dr=q in c; seen|=dr
                tot['decisions']+=1; tot['direct']+=dr; tot['rule']+=seen; tot['downstream_only']+=(seen and not dr); tot['native_invalid']+=(not v); tot['native_equals_direct']+=((not v)==dr); tot['downstream_flagged_native']+=((not v) and seen and not dr)
save('T3_validade_224.csv',[dict(unique_native_trials=len(rec),description_controls=4,**tot)])
E=[]; [E.extend(json.load(open(f))) for f in sorted(glob.glob(str(D/'estoque_*.json')))]
save('T4_revisao_estoque.csv',E)
# 4 repaired routes (seconds: feed time + rapid at 5000 mm/min + 15 s per distinct tool)
hist={'S1':5145,'S2':5684,'S3':10395,'S4':4368}
S={'S1':(1732.9+3382.4+2915.1,2),'S2':(11936.3,3),'S3':(16299.13,2),'S4':(12193.91,4)}
rows=[]
for r in hist:
    e=J(f'sim_rep2_{r}_0.1.json'); z=e[-1]
    rows.append(dict(route=r,original_s=hist[r],repaired_s=round(S[r][0]+15*S[r][1]),excess_cm3=round(z['excess_cm3'],2),bore_columns_cm3=round(z['bore_columns_cm3'],3),elsewhere_cm3=round(z['elsewhere_cm3'],2),band_max_pct=round(max(b['band_occ_pct'] for b in z['bores']),3),rapid_through_stock_cm3=round(sum(o['rapid_cm3'] for o in e),2)))
save('T5_rotas_corrigidas.csv',rows)
# 5 plate
for f in ('placa_nativa_0.05.csv','placa_nativa_ressalto10_0.05.csv'):
    R=list(csv.DictReader(open(D/f))); ex=[float(q['max_error_pct_of_hole'])<.1 for q in R]
    ag=sum(e==(q['ideal_exact']=='1') for e,q in zip(ex,R)); bad=[q['case'] for e,q in zip(ex,R) if not e and q['original_context_accepts']=='1']
    print(f,'match',sum(ex),'agree with the ideal solids',ag,'/60; max among matches',max(float(q['max_error_pct_of_hole']) for e,q in zip(ex,R) if e),'min among faults',min(float(q['max_error_pct_of_hole']) for e,q in zip(ex,R) if not e),'accepted by ORIGINAL screen but wrong',bad)
    for t in ('original_separate','original_joint','original_radial','original_context_accepts'): print('  ',t,sum(q[t]=='1' for q in R),sum(q[t]=='1' and not e for e,q in zip(ex,R)))
# 6 prevalence reweighting of the check savings, detection share fixed at 39/45
save('T6_prevalencia.csv',[dict(fault_share=f,checks_solids_first=round(1+f,3),checks_screened=round(1+f*6/45,3),saving_pct=round(100*f*39/45/(1+f),1)) for f in (.02,.05,.1,.2,.3,.5,.75)])
# 7 facet effect on the drilled hole from Fusion's own exported section
P=list(csv.DictReader(open(D/'stock_profiles_original.csv'))); A={}
for q in P: A.setdefault((q['route'],q['bore']),[]).append((float(q['dx_mm']),float(q['dy_mm'])))
rows=[]
for k,p in A.items():
    p=np.array(p);a=abs(np.dot(p[:,0],np.roll(p[:,1],1))-np.dot(p[:,1],np.roll(p[:,0],1)))/2
    rows.append(dict(route=k[0],bore=k[1],vertices=len(p),area_mm2=round(a,3)))
save('T7_facetas.csv',rows)
