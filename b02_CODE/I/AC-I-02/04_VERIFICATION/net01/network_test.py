"""n-R-n network test: standalone Python 3, no dependencies.
Binary, total, symmetric translation subset of PDS_NRN_001 v1.0.0.
K is observer-side only; runtime does not use K, global scoring or repair.
"""
from collections import defaultdict, Counter
from itertools import product, combinations
import json, random
from pathlib import Path

# Derive and freeze before test graphs are constructed.
N = (1, 0)  # local translations A->B and B->C
E = tuple(N[N[x]] for x in (0, 1))
TYPES = (E, N)
K = tuple(tuple(TYPES.index(tuple(q[p[x]] for x in (0, 1))) for q in TYPES) for p in TYPES)
assert K == ((0, 1), (1, 0))

def runtime(n, edges, source, bit):
    # Full bit realizations are retained, not averaged or overwritten.
    out = [[] for _ in range(n)]
    for a,b,r in edges:
        t = TYPES[r]
        out[a].append((b,t)); out[b].append((a,t))
    sigma = [set() for _ in range(n)]
    sigma[source].add(bit)
    rounds = transmissions = recurrence = 0
    while True:
        pending = [set() for _ in range(n)]
        for a, body in enumerate(sigma):
            for b,t in out[a]:
                for x in body:
                    y = t[x]; transmissions += 1
                    recurrence += y in sigma[b]
                    pending[b].add(y)
        changed = any(p - s for p,s in zip(pending,sigma))
        for s,p in zip(sigma,pending): s.update(p)
        rounds += 1
        if not changed: break  # observer ends finite saturation run; no local deletion
    return sigma, (rounds, transmissions, recurrence)

def predict(n, edges):
    adj = [[] for _ in range(n)]
    for a,b,r in edges:
        adj[a].append((b,r)); adj[b].append((a,r))
    comp = [-1]*n; parity = [0]*n; inconsistent = False
    for root in range(n):
        if comp[root] != -1: continue
        comp[root] = root; queue = [root]
        for a in queue:
            for b,r in adj[a]:
                p = K[parity[a]][r]
                if comp[b] == -1: comp[b]=root; parity[b]=p; queue.append(b)
                elif parity[b] != p: inconsistent=True
    return {(a,b,r): ('inconsistent' if inconsistent else 'free' if comp[a]!=comp[b] else 'fixed' if K[parity[a]][parity[b]]==r else 'excluded') for a,b in combinations(range(n),2) for r in (0,1)}, inconsistent

def reference(n,edges):
    valid = [s for s in product((0,1), repeat=n) if all((s[a]!=s[b])==bool(r) for a,b,r in edges)]
    ans={}
    for a,b in combinations(range(n),2):
        for r in (0,1):
            hits=sum((s[a]!=s[b])==bool(r) for s in valid)
            ans[a,b,r]='inconsistent' if not valid else 'fixed' if hits==len(valid) else 'excluded' if hits==0 else 'free'
    return ans, len(valid)

def run(name,n,edges):
    pred,bad = predict(n,edges); ref, count = reference(n,edges)
    # Independently infer pairwise relative reachability from actual local propagations.
    traces={}; max_rounds=0; recurrent=0; both=0; complement_errors=0
    for a in range(n):
        z,stats=runtime(n,edges,a,0); o,stats1=runtime(n,edges,a,1)
        traces[a]=z; max_rounds=max(max_rounds,stats[0],stats1[0]); recurrent+=stats[2]+stats1[2]
        both+=sum(len(s)==2 for s in z)+sum(len(s)==2 for s in o)
        complement_errors+=sum({1-x for x in s}!=t for s,t in zip(z,o))
    runtime_bad=any(len(traces[a][a])==2 for a in range(n))
    observed={}
    for a,b,r in ref:
        s=traces[a][b]
        observed[a,b,r]='inconsistent' if runtime_bad else 'free' if not s else 'fixed' if s=={r} else 'excluded'
    result=dict(name=name,nodes=n,edges=len(edges),assignments=2**n,valid=count,queries=len(ref),counts=dict(Counter(ref.values())),k_errors=sum(pred[q]!=v for q,v in ref.items()),runtime_errors=sum(observed[q]!=v for q,v in ref.items()),consistency_errors=int(bad!=(count==0))+int(runtime_bad!=(count==0)),complement_errors=complement_errors,max_rounds=max_rounds,recurrence_transmissions=recurrent,copresent_both=both)
    return result

def main():
    base=[(0,1,1),(1,2,1)]
    ring=lambda n: [(i,(i+1)%n,1) for i in range(n)]
    mesh=ring(8)+[(0,2,0),(2,6,0),(1,5,0),(0,5,1)]
    cases=[('seed',3,base),('even_ring',8,ring(8)),('odd_ring',9,ring(9)),('mesh',8,mesh),('mesh_plus_isolated',9,mesh),('mesh_edge_failure',8,[e for e in mesh if e!=(1,2,1)]),('mesh_wrong_relation',8,mesh+[(0,4,1)]),('disconnected_odd_cycle',8,base+[(3,4,1),(4,5,1),(5,3,1)])]
    rng=random.Random(92126)
    for i in range(120):
        n=rng.randrange(5,13); labels=[0,1,0]+[rng.randrange(2) for _ in range(n-3)]; edges=base.copy()
        for a,b in combinations(range(n),2):
            if (a,b) not in [(0,1),(1,2)] and rng.random()<.25:
                edges.append((a,b,labels[a]^labels[b] if i%2==0 else rng.randrange(2)))
        cases.append((f'random_{i:03}',n,edges))
    results=[run(*c) for c in cases]
    fields=['assignments','valid','queries','k_errors','runtime_errors','consistency_errors','complement_errors','copresent_both']
    def summarize(rs): return {**{k:sum(r[k] for r in rs) for k in fields}, 'cases':len(rs),'inconsistent_cases':sum(r['valid']==0 for r in rs), 'counts':dict(sum((Counter(r['counts']) for r in rs),Counter()))}
    data={'frozen_K':K,'seed':results[0],'named_tests':results[1:8],'random_summary':summarize(results[8:]),'all_holdout':summarize(results[1:]),'random_tests':results[8:]}
    Path(__file__).with_name('results.json').write_text(json.dumps(data,indent=2))
    print(json.dumps({k:v for k,v in data.items() if k!='random_tests'},indent=2))
    assert all(not data['all_holdout'][k] for k in ['k_errors','runtime_errors','consistency_errors','complement_errors'])
if __name__=='__main__': main()
