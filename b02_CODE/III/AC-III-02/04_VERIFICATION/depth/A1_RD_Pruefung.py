"""A1-RD • Python 3.10+ • keine externen Pakete. Aufruf: python A1_RD_Pruefung.py"""
from itertools import product, combinations
from collections import Counter
import json
from pathlib import Path

def subsets(L):
    L = sorted(L)
    for k in range(len(L)+1):
        for p in combinations(L, k):
            yield frozenset(p)

def partition(T, edge):
    # Direkte Komponentensuche, auch für den Graphen der Teilklassen
    left, out = set(T), []
    while left:
        comp = {left.pop()}
        todo = list(comp)
        while todo:
            x = todo.pop()
            new = {y for y in left if edge(x,y)}
            left -= new
            todo.extend(new)
            comp.update(new)
        out.append(frozenset(comp))
    return frozenset(out)

def check(rows):
    # Jede Zeile ist eine eigene Gesamtbelegung, selbst bei gleichem Randpaar.
    I = frozenset(range(len(rows)))
    eq = lambda x,y: any(rows[x][i]==rows[y][i] for i in (0,1))
    Q, C, n = {}, {}, Counter()
    for S in subsets(I):
        Q[S] = partition(S,eq)
        # Referenz durch den Schnitt aller einseitig darstellbaren Wirkungen
        def events(i):
            return {frozenset(x for x in S if rows[x][i] in A)
                    for A in subsets({rows[x][i] for x in S})}
        common = events(0) & events(1)
        assert len(common) == 2**len(Q[S])
        n['Bereiche'] += 1
        for B in subsets(S):
            b = B
            while True:
                u,v = ({rows[x][i] for x in b} for i in (0,1))
                ext = frozenset(x for x in S if rows[x][0] in u or rows[x][1] in v)
                if ext == b: break
                b = ext
            C[S,B] = b
            assert b == S.intersection(*(F for F in common if B<=F))
            n['Abschluesse'] += 1
    for S in subsets(I):
        for T in subsets(S):
            n['Inklusionen'] += 1
            X = S-T
            blocks = Q[T] | Q[X]
            outer = partition(blocks,lambda a,b:any(eq(x,y) for x in a for y in b))
            assert frozenset(frozenset().union(*c) for c in outer)==Q[S]
            splits = any(sum(t<=s for t in Q[T])>=2 for s in Q[S])
            assert splits == any((T & C[S,frozenset([x])]) != C[T,frozenset([x])] for x in T)
            n['Aufspaltungen'] += splits
            if len(X)==1:
                x = next(iter(X))
                contacts = {b for b in Q[T] if any(eq(x,y) for y in b)}
                assert len(contacts)<=2
                assert len(Q[S])-len(Q[T])==1-len(contacts)
                n['Kontakte_'+str(len(contacts))]+=1
            for R in subsets(T):
                for B in subsets(R):
                    direct = (R & C[S,B])-C[R,B]
                    a = (R & C[T,B])-C[R,B]
                    b = R & ((T & C[S,B])-C[T,B])
                    assert a.isdisjoint(b) and direct == a|b
                    n['Kompositionen'] += 1
                    n['beide_Beitraege'] += bool(a and b)
    # Tiefe gegen unabhängige Optimierung über alle Einzellöschungen.
    # Bei mehreren Löschungen mit nichtleerem Beitrag ist mindestens
    # eine der Einzellöschungen wirksam (disjunkte Komposition).
    depth, histogram = {}, Counter()
    for S in subsets(I):
        for B in subsets(S):
            depth[S,B] = max((depth[T,B]+bool((T & C[S,B])-C[T,B])
                             for x in S-B for T in (S-{x},)),default=0)
            free = {x for x in C[S,B] if all(not eq(x,b) for b in B)}
            m = max(len(F) for F in subsets(free)
                    if all(not eq(x,y) for x,y in combinations(F,2)))
            ends = {x:{(i, rows[x][i]) for i in (0,1)} for x in free}
            V = set().union(*ends.values())
            cover = next(len(A) for A in subsets(V)
                         if all(A & e for e in ends.values()))
            blocks = max(sum(not b&B for b in Q[T])
                         for T in subsets(C[S,B]) if B<=T)
            assert depth[S,B] == m == cover == blocks
            histogram['Tiefe_'+str(depth[S,B])] += 1
            if len(B)==1:
                histogram['Einzel_'+str(depth[S,B])] += 1
    n.update(histogram)
    # Minimale innere Wegzeugen durch Aufzählung einfacher Wege.
    for a,b in combinations(sorted(I),2):
        inside = I-{a,b}
        paths = set()
        def visit(x,used):
            if eq(x,b):
                paths.add(used)
                return
            for y in inside-used:
                if eq(x,y): visit(y,used|{y})
        visit(a,frozenset())
        P = {p for p in paths if not any(t<p for t in paths)}
        for L in subsets(inside):
            assert (b not in C[I-L,frozenset([a])])==all(bool(L&p) for p in P)
            n['Wegtests'] += 1
            for X in subsets(inside-L):
                residual = {p-X for p in P if not p&L}
                rest = {p for p in residual if not any(t<p for t in residual)}
                # Alle freien weiteren Auswahlen, einschließlich der leeren
                for Y in subsets(inside-L-X):
                    assert any(p<=Y for p in rest)==(b in C[X|Y|{a,b},frozenset([a])])
                    n['Resttests'] += 1
    return dict(n)

def main():
    if not __debug__:
        raise SystemExit('Bitte ohne -O starten.')
    grids={'Binaer':list(product(range(2),repeat=3)),
           'Ring':[(i,(i+j)%4) for i in range(4) for j in (0,1)]}
    results={name:dict(Zeilen=A,Tests=check(A)) for name,A in grids.items()}
    text=json.dumps(results,indent=2,ensure_ascii=False)
    print(text)
    Path(__file__).with_name('A1_RD_Ergebnisse.json').write_text(text+'\n',encoding='utf-8')
if __name__=='__main__': main()
