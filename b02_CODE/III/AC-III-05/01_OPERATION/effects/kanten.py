"""Independent check of the induced-path / induced-cycle criterion."""
import itertools as it
import json
from collections import Counter
from pathlib import Path
if not __debug__: raise RuntimeError("Run without -O")
n=5
edges=list(it.combinations(range(n),2))
def pairs(L): return it.combinations(sorted(L),2)
def conn(T,E):
    blocks=[{x} for x in T]
    for x,y in E:
        a=next(c for c in blocks if x in c)
        b=next(c for c in blocks if y in c)
        if a!=b:
            a.update(b)
            blocks.remove(b)
    return {p for c in blocks for p in pairs(c)}
def shapes(T,F):
    # All orderings, requiring equality of the entire induced edge set
    line=ring=False
    for p in it.permutations(T):
        path={tuple(sorted(e)) for e in zip(p,p[1:])}
        line |= F==path
        ring |= F==path|{tuple(sorted([p[-1],p[0]]))}
        if line or ring:break
    return line,ring
def run():
    c=Counter()
    for z in range(1<<len(edges)):
        E={e for i,e in enumerate(edges) if z>>i&1}
        P=set()
        C=set()
        A=set()
        B=set()
        c['graphs']+=1
        for size in range(3,n+1):
            for T in it.combinations(range(n),size):
                F={e for e in E if set(e)<=set(T)}
                if len(F)<2:continue
                l,k=shapes(T,F)
                if l:P.update(pairs(F))
                if k:C.update(pairs(F))
                full=conn(T,F)
                minus={r:conn(T,F-{r}) for r in F}
                for r,s in pairs(F):
                    empty=conn(T,F-{r,s})
                    if full-(minus[r]|minus[s]):A.add((r,s))
                    if (minus[r]&minus[s])-empty:B.add((r,s))
                    c['active_pair_contexts']+=1
                    c['question_squares']+=size*(size-1)//2
        assert A==P and B==C,(E,A,P,B,C)
        c['graph_edge_pairs']+=len(list(pairs(E)))
        c['path_only']+=len(P-C)
        c['cycle_only']+=len(C-P)
        c['both']+=len(P&C)
        c['neither']+=len(set(pairs(E))-(P|C))
    data=json.dumps(dict(c),indent=2,sort_keys=True)+'\n'
    print(data,end='')
    Path(__file__).with_name('kanten.json').write_text(data,encoding='utf-8')
if __name__=='__main__':run()
