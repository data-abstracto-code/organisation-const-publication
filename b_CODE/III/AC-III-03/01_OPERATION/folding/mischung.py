"""Direkter Test beider Eliminationsreihenfolgen und der dualen Gleichung."""
import dfk as d
from itertools import product,combinations
from pathlib import Path
from collections import Counter
import json
def times(A):
    r=d.ONE
    for a in A:r=d.both(r,a)
    return r
def sets(U):
    return [frozenset(s) for j in range(len(U)+1) for s in combinations(U,j)]
U='ab';ts=sets(U)
F=set(d.minimum(s) for s in sets(ts))
assert len(F)==6
C=Counter()
for f in product(F,repeat=6):
    rows=[f[0:2],f[2:4],f[4:]]
    late=times([d.either(*a) for a in zip(*rows)])
    early=d.either(*(times(a) for a in rows))
    dual=d.either(*(times(map(d.blocker,a)) for a in zip(*rows)))
    assert d.blocker(late)==dual
    C['systeme']+=1
    C['verlust']+=int(late!=early)
    delta=late-early
    assert d.either(early,delta)==late
    for t in ts:
        A=[{j for j in range(2) if not d.triggered(row[j],t)} for row in rows]
        wrong=all(A) and not set.intersection(*A)
        assert wrong==(d.triggered(delta,t) and not d.triggered(early,t))
        assert not wrong or late!=early
        C['stellungen']+=1;C['falsche_Zulassung']+=int(wrong)
# Alle partiellen binären Funktionen, einschließlich der leeren.
funcs=list(product((None,0,1),repeat=2))
for f,g in product(funcs,repeat=2):
    a=d.Profile.factor('xy',[(i,x) for i,x in enumerate(f) if x!=None])
    b=d.Profile.factor('yz',[(i,x) for i,x in enumerate(g) if x!=None])
    actual=d.fold([a,b],'xz').possible([])
    assert actual==[(x,g[f[x]]) for x in range(2) if f[x]!=None and g[f[x]]!=None]
    C['partielle_Paare']+=1
print(C)
Path('G_Mischung.json').write_text(json.dumps(C,indent=2)+'\n')
