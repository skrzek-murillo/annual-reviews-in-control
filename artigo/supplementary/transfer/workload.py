"""Matched end-to-end verification of alternative virtual plans, without Fusion.
Times measure a batch on the local host. All branches use the same deterministic
edits, the same solid check and the same numerical threshold. No physical cuts.
"""
from transfer import (HERE,extract,alternatives,graphs,procedure,decisions,repair,
                      evaluate,replace,save,asdict)
import time, platform, statistics, json, csv, argparse, sys
def fix(f,plan):
    # Local per-operation size check is used to dispatch the same repair in all arms.
    flags=[]
    for op in plan:
        axial=op.mode=='A'
        suitable=op.diameter==f.d if axial else op.diameter<=f.d
        # Determine connected coverage geometrically from available centre lines.
        r=0.
        for orbit in sorted(op.rings):
            if orbit-op.diameter/2>r:break
            r=orbit+op.diameter/2
        flags.append((None,suitable,None,axial or r==f.d/2))
    # An oversized earlier pass cannot be undone by a later pass.
    if len(plan)>1 and plan[0].diameter>f.d:
        return tuple(plan[1:]),[('strategy','suppress destructive prior pass',0)]
    return repair(f,plan,flags)
def screen(name,items):
    """Forward decision for a batch of (label, feature, plan), and the graph time."""
    if not items or name=='solids':return {label:True for label,_,_ in items},0.
    start=time.perf_counter()
    signs=graphs({label:(f,plan) for label,f,plan in items}) if name=='OWL' else None
    spent=time.perf_counter()-start
    return {label:(decisions(f,plan,signs[label]) if signs else procedure(f,plan))[-1]
            for label,f,plan in items},spent if signs else 0.
def arm(name,options,target):
    # E1: every proposal is screened before it is compared, revised proposals included.
    start=time.perf_counter()
    plans={label:initial for label,(f,initial) in options.items()}
    feature={label:f for label,(f,_) in options.items()}
    edits={label:[] for label in options};n_eval=dict.fromkeys(options,0)
    screened=0;graph=0.;first={};measured={}
    forward,t=screen(name,[(l,feature[l],plans[l]) for l in options]);graph+=t
    screened+=len(options)*(name!='solids')
    early=[l for l in options if not forward[l]]
    for l in early:plans[l],edits[l]=fix(feature[l],plans[l])
    again,t=screen(name,[(l,feature[l],plans[l]) for l in early]);graph+=t
    screened+=len(early)*(name!='solids')
    assert all(again.values())
    failed=[]
    for l in options:
        first[l]=measured[l]=evaluate(feature[l],plans[l],target);n_eval[l]+=1
        if not first[l][2]:failed.append(l)
    for l in failed:plans[l],edits[l]=fix(feature[l],plans[l])
    again,t=screen(name,[(l,feature[l],plans[l]) for l in failed]);graph+=t
    screened+=len(failed)*(name!='solids')
    assert all(again.values())
    for l in failed:measured[l]=evaluate(feature[l],plans[l],target);n_eval[l]+=1
    results=[dict(case=l,arm=name,pre_edit=int(l in early),first_ok=int(first[l][2]),
              excess_first=round(first[l][0],7),loss_first=round(first[l][1],7),
              n_eval=n_eval[l],edit=json.dumps(edits[l]),final_ok=int(measured[l][2]),
              excess=round(measured[l][0],7),loss=round(measured[l][1],7),
              proposal=json.dumps([asdict(op) for op in plans[l]])) for l in options]
    return results,time.perf_counter()-start,graph,screened
def run(out):
    target,holes=extract(out/'Plate_B.step')
    options={f.name+'_'+case:(f,ops) for f in holes for case,ops in alternatives(f).items()}
    assert len(options)==60
    schedule=['solids','procedural','OWL']
    summaries=[];reference=None;traces={}
    # Prime geometric kernels once outside all measured batches.
    for f in holes: evaluate(f,options[f.name+'_direct'][1],target)
    graphs({k:options[k] for k in list(options)[:2]})
    for run in range(3):
        for i,name in enumerate(schedule[run:]+schedule[:run]):
            events,seconds,reasoner,screened=arm(name,options,target)
            final=[(d['case'],d['final_ok'],json.dumps([{k:(round(v,6) if isinstance(v,float) else v) for k,v in o.items()} for o in json.loads(d['proposal'])])) for d in events]
            if reference is None:reference=final
            assert reference==final
            if name in traces:assert traces[name]==events
            traces[name]=events
            n=sum(d['n_eval'] for d in events)
            passes=sum(d['final_ok'] for d in events)
            summary=dict(round=run+1,position=i+1,arm=name,pre_edits=sum(d['pre_edit'] for d in events),
                   first_ok=sum(d['first_ok'] for d in events),matches=passes,screenings=screened,checks=n,
                   checks_per_match=round(n/passes,5),batch_seconds=round(seconds,5),
                   graph_seconds=round(reasoner if name=='OWL' else 0.,5),seconds_per_match=round(seconds/passes,6))
            print(summary,flush=True)
            summaries.append(summary)
            save(out/'runtime.csv',summaries)
    save(out/'workflow_trace.csv',[r for items in traces.values() for r in items])
    for name in schedule:print(name,statistics.median(q['batch_seconds'] for q in summaries if q['arm']==name))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=__import__('pathlib').Path,default=HERE/'output')
    run(ap.parse_args().out)
