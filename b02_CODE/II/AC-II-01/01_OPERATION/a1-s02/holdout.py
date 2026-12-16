from start import *
from explore import observe
from generator import choices
from schema import graph
from transformationen import remove
from local_runtime import runtime
from global_enumeration import solutions
from relational_elimination import project
from candidate_evaluation import extract
from universal import differentiate
from verification import reference_classes
from itertools import product,combinations
from random import Random
from collections import Counter
import hashlib,platform

def cases():
    rng=Random(26121002)
    for n,q in product(range(3,7),(2,3,4)):
        ident=[(v,v) for v in range(q)]
        advance=[(v,(v+1)%q) for v in range(q)]
        chain=[(i,i+1,advance) for i in range(n-1)]
        yield 'chain',graph(n,q,chain)
        yield 'ring',graph(n,q,chain+[(n-1,0,advance)])
        yield 'branch',graph(n,q,[(0,i,ident) for i in range(1,n)])
        yield 'merge',graph(n,q,[(i,n-1,advance) for i in range(n-1)])
        for k in range(4):
            slots=rng.sample(list(product(range(n),repeat=2)),n)
            edges=[(i,j,[(a,b) for a,b in product(range(q),repeat=2) if rng.random()<.30]) for i,j in slots]
            yield 'mixed',graph(n,q,edges)
    for bit in (0,1):
        yield 'parity'+str(bit),graph(3,2,[],[((0,1,2),[x for x in product(range(2),repeat=3) if sum(x)%2==bit])])
    ident=[(0,0),(1,1)]
    for extra in ([],[(0,2,ident)],[(2,0,ident)]):
        yield 'shortcuts',graph(3,2,[(0,1,ident),(1,2,ident)]+extra)
    yield 'diamond',graph(4,2,[(0,1,ident),(0,2,ident),(1,3,ident),(2,3,ident)])

def check_freeze():
    for record in (ROOT/'04_Konstantenkandidaten/freeze.sha256').read_text().splitlines():
        digest,name=record.split()
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest

def main():
    check_freeze()
    classes=Counter()
    total=Counter()
    holdrows=[]
    with (DATA/'holdout.jsonl').open('w') as f:
        for i,(tag,g) in enumerate(cases()):
            k=extract(g); predicted=differentiate(k);ref=reference_classes(g)
            assert predicted==ref
            classes.update(value for row in ref for value in row)
            sol=solutions(g)
            # Every proper nonempty boundary of at most three carriers, plus entire universe.
            scopes={tuple(range(g['n']))}
            for w in range(1,min(3,g['n'])+1):
                scopes.update(combinations(range(g['n']),w))
            for s in scopes:assert project(g,s)=={tuple(x[j] for j in s) for x in sol}
            total['projection_checks']+=len(scopes)
            summary=observe(g);holdrows.append(summary)
            trials=[]
            for seeds in ([0],[1],[0,1],[0,g['q']+1]):
                support,log=runtime(g,seeds)
                rev,rlog=runtime(g,seeds,reverse=True)
                retained=[s for s in support if s//g['q']!=0]
                res,_=runtime(g,retained)
                clear,_=runtime(g,[])
                assert rev==support and not clear and res<=support
                total['seed_trials']+=1
                total['order_log_changed']+=log!=rlog
                total['partial_reset_changed']+=res!=support
                trials.append(dict(seeds=seeds,support=sorted(support),delivery_log=log,reverse_delivery_log=rlog,partial_reset=sorted(res),full_reset=[]))
            line(f,dict(id=i,tag=tag,graph=g,code=k,predicted=predicted,observations=summary,reset_trials=trials))
    from category_relations import dependencies
    keys=['exist','self','reach','cores','clipping','recur','boundary','sym','joint']
    dump(REG/'holdout_matrix.json',dependencies(holdrows,keys))
    dump(DATA/'summary.json',dict(exploration=10172,holdout=len(holdrows),pair_queries=sum(classes.values()),classes=classes,checks=total,python=platform.python_version(),local_errors=0,projection_errors=0))
if __name__=='__main__':main()
