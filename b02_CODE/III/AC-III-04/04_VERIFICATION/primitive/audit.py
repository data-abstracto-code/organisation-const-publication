"""Nachprüfung der Referenzdatei mit expliziter Ausgabe der verletzten Schnitte."""
import ast,csv,json
from collections import Counter
from p02 import OUT, members, pairs, le, subsets,save
if not __debug__:raise SystemExit('Run without -O')
rows=Counter()
records={}; U={}
with (OUT/'differences.csv').open() as f:
    for o in csv.DictReader(f):
        key=(o['space'],int(o['n']),int(o['code']),int(o['a']),int(o['b']))
        assert key not in records
        records[key]=tuple(ast.literal_eval(o[k]) for k in ('observed_min','binary_min','T_with_disagreement'))
with (OUT/'observations.jsonl').open() as f,(OUT/'cuts.csv').open('w',newline='') as g:
    w=csv.writer(g);w.writerow(['n','code','T','L','R','violating_pairs_from_L_to_R'])
    for line in f:
        k,n,code,Q,K,C=json.loads(line)
        s=(1<<n)-1;rows['objects']+=1
        if k=='U' and n<=4:
            ps=pairs(s,False)
            U[n,tuple((a,b) for a,b in ps if Q[(1<<a)|(1<<b)])]=dict(zip(ps,K))
        if k!='H':continue
        obs=[{tuple(p) for p in list_} for list_ in Q]
        def rel(t,a,b):return tuple(sorted([a,b])) in obs[t]
        def prim(a,b):return rel((1<<a)|(1<<b),a,b)
        cnt=0
        for t in range(s+1):
            for l in subsets(t):
                r=t^l
                across=[(a,b) for a in members(l) for b in members(r)]
                if any(prim(*p) for p in across):continue
                bad=[p for p in across if rel(t,*p)]
                if bad:
                    w.writerow([n,code,t,l,r,bad]);cnt+=1
        assert cnt==C.get('bad4',0)
        rows['violated_cuts']+=cnt
        rows['objects_with_violated_cuts']+=int(cnt>0)
        # Pair projection: use only the independently recorded smaller U space.
        for (a,b),A in zip(pairs(s,False),K):
            key=k,n,code,a,b
            B=U[n,tuple(p for p in pairs(s,False) if prim(*p))][a,b]
            D=[t for t in range(s+1) if rel(t,a,b)!=any(le(d,t) for d in B)]
            if D:
                assert records.pop(key)==(A,B,D)
                rows['differing_families']+=1
                rows['differing_queries']+=len(D)
            else:assert A==B
assert not records
print(rows)
save('audit.json',rows)
