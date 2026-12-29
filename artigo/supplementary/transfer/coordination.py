"""Role allocation test on Plate B. No CAM calls or language-model invocations.
The same predicates and the same repair options are available in either deployment.
The supervisor sends versioned local evidence. No variant labels or target outcome
classes are passed to a worker. The stock comparison is recomputed after edits.
"""
import argparse,json,multiprocessing as mp
from dataclasses import asdict,replace
from transfer import HERE,graphs,decisions,extract,evaluate,orbits,alternatives,save
ROLES=('strategy','tooling','parameter')
def propose(role,item):
    f,plan,flags,stage,excess,loss=item
    actions=[]
    if role=='strategy':
        if stage=='stock' and loss>1.e-3 and len(plan)>1:
            if plan[0].diameter>f.d:actions.append(('suppress',0,True))
        if stage=='review':
            for i,(op,flag) in enumerate(zip(plan,flags)):
                if op.dx:actions.append(('dx',i,0.))
                if op.mode=='L' and not flag[3]:actions.append(('rings',i,orbits(f.d)))
    elif role=='tooling' and stage=='review':
        if not any(x[1] for x in flags):
            actions.append(('diameter',len(plan)-1,f.d))
    elif role=='parameter' and stage=='review':
        for i,o in enumerate(plan):
            if o.depth<f.h or (f.blind and o.depth>f.h):
                actions.append(('depth',i,f.h))
    return actions
def worker(role,ch):
    while True:
        req=ch.recv()
        if req is None:break
        v,item=req
        ch.send((v,role,propose(role,item)))
    ch.close()
def start_workers():
    ctx=mp.get_context('spawn')
    links={}
    for role in ROLES:
        src,dst=ctx.Pipe()
        proc=ctx.Process(target=worker,args=(role,dst),daemon=True)
        proc.start()
        links[role]=(proc,src)
    return links
def collect(links,v,item):
    one={r:propose(r,item) for r in ROLES}
    for p,ch in links.values():ch.send((v,item))
    many={}
    for p,ch in links.values():
        if not ch.poll(90):raise RuntimeError('Timeout')
        reply,role,commands=ch.recv()
        assert v==reply and role not in many
        many[role]=commands
    assert many==one
    return many
def merge(plan,ops,omit=None):
    data=list(plan);delete=[];keys=set()
    for role,actions in ops.items():
        if role==omit:continue
        for key,i,val in actions:
            assert (i,key) not in keys
            keys.add((i,key))
            if key=='suppress':delete.append(i)
            else:data[i]=replace(data[i],**{key:val})
    return tuple(op for i,op in enumerate(data) if i not in delete)
def run(path):
    target,holes=extract(path/'Plate_B.step')
    cases={h.name+'_'+k:(h,ops) for h in holes for k,ops in alternatives(h).items()}
    signals=graphs(cases)
    links=start_workers()
    log=[];results=[]
    try:
        for v,(label,(h,plan)) in enumerate(cases.items()):
            decision=decisions(h,plan,signals[label])[-1]
            msg=(h,plan,signals[label],'review',0.,0.)
            actions=collect(links,(v,0),msg) if not decision else {}
            log.append(dict(case=label,round=0,referral=not decision,proposals=actions))
            after=merge(plan,actions)
            e,g,ok=evaluate(h,after,target)
            row=dict(case=label,first_match=int(ok))
            for role in ROLES:
                without=merge(plan,actions,role)
                row['without_'+role]=int(ok if without==after else evaluate(h,without,target)[2])
            if not ok:
                msg=(h,after,None,'stock',e,g)
                response=collect(links,(v,1),msg)
                log.append(dict(case=label,round=1,referral=True,proposals=response))
                after=merge(after,response)
                e,g,ok=evaluate(h,after,target)
            row['final_match']=int(ok)
            results.append(row)
    finally:
        for proc,ch in links.values():
            ch.send(None)
            proc.join(timeout=10)
            ch.close()
    save(path/'roles.csv',results)
    (path/'messages.json').write_text(json.dumps(log,indent=2)+'\n')
    print('matched referrals',sum(int(item['referral']) for item in log))
    for key in results[0]:
        if key!='case':print(key,sum(r[key] for r in results))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=__import__('pathlib').Path,default=HERE/'output')
    run(ap.parse_args().out)
