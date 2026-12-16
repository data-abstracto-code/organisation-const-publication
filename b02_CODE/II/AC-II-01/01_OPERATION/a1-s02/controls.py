from start import *
from schema import graph
from transformationen import remove
from relational_elimination import project
from global_enumeration import solutions
from candidate_evaluation import extract
from itertools import product,combinations
from explore import observe
from category_relations import dependencies
from collections import Counter
import hashlib

def minimal(g,scope,target):
    edges=g['edges']; result=[]
    for size in range(len(edges)+1):
        for ids in combinations(range(len(edges)),size):
            if any(set(c)<=set(ids) for c in result):continue
            h=graph(g['n'],g['q'],[edges[i] for i in ids])
            if target not in project(h,scope):result.append(ids)
    return result

def main():
    e=[(0,0),(1,1)];d=[(0,1),(1,0)]
    chain=graph(3,2,[(0,1,e),(1,2,d)])
    whole=graph(4,2,chain['edges']+[(2,3,d)])
    block=sorted(project(chain,(0,2)))
    boxed=graph(3,2,[(0,1,block),(1,2,d)])
    assert project(whole,(0,3))==project(boxed,(0,2))
    stem=graph(5,2,[(0,1,e),(1,2,e),(2,4,d),(1,3,e),(3,4,d)])
    kernels=minimal(stem,(0,4),(0,0));assert kernels==[(0,1,2),(0,3,4)]
    opts={'initial':chain,'isolated':graph(4,2,chain['edges']),'removed':remove(chain,1),'replaced':graph(3,2,[(0,1,e),(1,2,e)]),'shortcut':graph(3,2,chain['edges']+[(0,2,d)])}
    edge_delta={key:{'code':extract(g),'outer_projection':sorted(project(g,(0,1 if key=='removed' else 2)))} for key,g in opts.items()}
    assert edge_delta['initial']['code']==edge_delta['shortcut']['code']
    a=graph(1,2,[(0,0,[(0,0),(1,0)])]);b=graph(1,2,[(0,0,[(0,0)])])
    assert solutions(a)==solutions(b) and extract(a)!=extract(b)
    parts=[sorted(tuple(x) for x in product(range(2),repeat=3) if sum(x)%2==i) for i in (0,1)]
    assert all({(x[i],x[j]) for x in parts[0]}=={(x[i],x[j]) for x in parts[1]} for i,j in combinations(range(3),2))
    groups=[{(0,0),(1,1)},{(0,1),(1,0)}]
    assert set(map(frozenset,groups))==set(map(frozenset,groups[::-1])) and groups[0]!=groups[::-1][0]
    ren=graph(3,2,[(2,1,e),(1,0,d)])
    from universal import differentiate
    orig=differentiate(extract(chain));moved=differentiate(extract(ren))
    perm=lambda index:(2-index//2)*2+index%2
    assert all(orig[i][j]==moved[perm(i)][perm(j)] for i,j in product(range(6),repeat=2))
    # Small boundary-change suite from the historical specification.
    legacy=[]
    for n,slots in [(6,[(i,(i+1)%6,d) for i in range(6)]),(5,[(i,(i+1)%5,d) for i in range(5)]),(6,[(0,1,d),(1,2,d),(2,3,d),(3,4,e)])]:
        g=graph(n,2,slots); sol=solutions(g)
        for i,j in combinations(range(n),2):
            assert project(g,(i,j))=={(x[i],x[j]) for x in sol}
        legacy.append(dict(n=n,valid=len(sol),relation_queries=2*n*(n-1)//2))
    assert sum(x['relation_queries'] for x in legacy)==80
    dump(DATA/'controls.json',dict(shared_kernels=kernels,boundaries=edge_delta,block=block,external_composed=sorted(project(boxed,(0,2))),different_hidden_states=True,static_same_local_different=[extract(a),extract(b)],hyper=parts,historical_boundary=legacy,label_permutation_verified=True))
    sysrows=[json.loads(l) for l in (DATA/'exploration.jsonl').open()]
    obs=[json.loads(l) for l in (DATA/'observations.jsonl').open()]
    keys=['exist','self','reach','cores','clipping','recur','boundary','sym','joint']
    tiny=[r for g,r in zip(sysrows,obs) if g['q']==2 and g['n']==2 and all(sorted(map(tuple,tab)) in [e,d] for i,j,tab in g['edges'])]
    dump(REG/'restricted_matrix.json',dict(count=len(tiny),matrix=dependencies(tiny,keys)))
    # All categories as observed predicates: joint truth and conditional implication, incl. vacuity.
    def predicates(r):
        allsol=r['clipping'][-1][1]
        return [bool(r['exist']),any(f for i,f,s in r['self']),any(r['reach']),any(any(mask.bit_count()>1 for mask in group) for group in r['cores']),len(allsol)<r['q']**r['n'],bool(r['recur']),r['boundary'][0]!=r['boundary'][1],len(r['sym'])>1,bool(allsol) and any(r['reach'])]
    truths=[predicates(r) for r in obs]
    matrix={}
    for i,j in product(range(9),repeat=2):
        counts=Counter(str(int(v[i]))+str(int(v[j])) for v in truths)
        matrix[keys[i]+'>'+keys[j]]=dict(counts)
    dump(REG/'predicate_matrix.json',matrix)
if __name__=='__main__':main()
