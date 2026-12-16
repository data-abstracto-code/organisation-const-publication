"""Vier getrennte Grundversuche. Python 3.10+ mit Standardbibliothek."""
from itertools import product,combinations
from collections import Counter
import json
from pathlib import Path
def I():
    # Alle einfachen Graphen. Wirkung innen, an zwei festen Polen, bei jeder Entnahme.
    E=list(combinations(range(4),2))
    def closure(mask):
        r=[1,2,4,8]
        for j,(a,b) in enumerate(E):
            if (mask>>j)&1:r[a]|=1<<b;r[b]|=1<<a
        for k in range(4):
            for i in range(4):
                if r[i]>>k&1:r[i]|=r[k]
        return tuple(r)
    v=[closure(m) for m in range(64)]
    ports=[tuple(bool(v[m&t][0]&8) for t in range(64)) for m in range(64)]
    assert len(set(tuple(v[m&t] for t in range(64)) for m in range(64)))==64
    return dict(graphs=64,closures=len(set(v)),connected=v.count((15,)*4),
                ports_full=len(set(p[-1] for p in ports)),ports_variable=len(set(ports)))
def II():
    P=[p for p in product(range(4),repeat=4) if all(x<=1+max(p[:j],default=-1) for j,x in enumerate(p))]
    rel=[frozenset((i,j) for i in range(4) for j in range(4) if p[i]==p[j]) for p in P]
    def join(a,b):
        return frozenset.intersection(*(e for e in rel if a|b<=e))
    cnt=Counter()
    for E,F,G in product(rel,repeat=3):
        J=join(E,F&G);D=join(E,F)&join(E,G)
        assert E<=J<=D
        cnt['triples']+=1
        cnt['strict']+=J!=D
        cnt['exact_joint']+=E==J
        cnt['joint_only']+=E==J and E!=D
        cnt['hidden_all']+=E==J and E!=D and len(D)==16
    return dict(cnt)
def III():
    # Antiketten auf 4 Ressourcen. Stützen werden in der zweiten Frage selbst zu Trägern.
    allsets=range(16)
    def minsets(S):return tuple(x for x in sorted(S) if not any(y!=x and y&x==y for y in S))
    def cut(H):return minsets({x for x in allsets if all(x&s for s in H)})
    fam={minsets({a for a in allsets if (i>>a)&1}) for i in range(65536)}
    n=changes=dependent=0
    for H in fam:
        B=cut(H)
        assert cut(B)==H
        dependent+=any(a&b for a,b in combinations(H,2))
        for t in allsets:
            for a in (1,2,4,8):
                if t&a:continue
                n+=1
                diff=sum(s&~t==a for s in H)>0 and all(s&~t for s in H)
                critical=any(s&~t==a and c&t==0 and s&c==a for s,c in product(H,B))
                assert diff==critical
                changes+=diff
    H=(3,5,10) # ab, ac, bd
    B=cut(H)
    return dict(families=len(fam),dependent=dependent,cases=n,changes=changes,
                supports=H,cuts=B,second_level_edges=[(s,c,s&c) for s,c in product(H,B) if (s&c).bit_count()==1])
def IV():
    # Funktionale Vorschriften. Trennung durch simultane Färbungen.
    X=range(4)
    colors=list(product([0,1],repeat=4))
    data=Counter(tuple(c for c in colors if all(c[x]==c[f[x]] for x in X))
                 for f in product(X,repeat=4))
    def solvable(clauses):
        return [v for v in product([0,1],repeat=4) if all(v[i]^v[(i+1)%4]==b for i,b in clauses)]
    bad=0;parts=0
    for bits in colors:
        C=list(enumerate(bits))
        S=solvable(C)
        assert len(S)==(2 if sum(bits)%2==0 else 0)
        bad+=not S
        for j in (1,2,3):
            for A in combinations(C,j):
                assert solvable(A);parts+=1
    return dict(functions=sum(data.values()),classes=len(data),one_component=sum(v for k,v in data.items() if len(k)==2),cycles=16,no_solution=bad,proper_parts=parts)
if __name__=='__main__':
    out={f.__name__:f() for f in [I,II,III,IV]}
    data=json.dumps(out,indent=2)
    print(data);Path("B_Ergebnis.json").write_text(data+"\n")
