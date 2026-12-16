"""R-BT. Vollständige endliche Kontrolle. Python ab 3.10, nur Standardbibliothek."""
import json, csv
from collections import Counter
from itertools import combinations, product
from pathlib import Path
out=Path(__file__).resolve().parent
# Zeichenfolge UV + optionale weitere Koordinate. Die ersten beiden Zeichen sind U und V.
# Die drei letzten Masken stehen für linke und rechte Faser und Ziel A.
cases={
 'P01':('000 011 101 110','03','12','03'),
 'P02':('00 01 11 12 22','0124','0234','0'),
 'P03':('ac1 ac2','0','1','0'),
 'P04':('00 01 11 22 33 44 45','0123','3456','01356'),
 'P05':('a0r a1s b1r b2s c2r d3s','024','135','024')}
def sub(T):
    a=sorted(T)
    for k in range(len(T)+1):
        for v in combinations(a,k): yield frozenset(v)
def key(T):return ''.join(map(str,sorted(T)))
def mini(f):return frozenset(x for x in f if not any(t<x for t in f))
def plus(a,b):return mini(a|b)
def mult(a,b):return mini({x|y for x in a for y in b})
def kernel(S,edge):
    # Floyd-Warshall mit minimalen Zeugenmengen, inklusive Endpunkte
    h={(a,b):frozenset([frozenset([a,b])]) if edge(a,b) else frozenset()
       for a,b in product(S,repeat=2)}
    for k in sorted(S):
        old=h
        h={(a,b):plus(old[a,b],mult(old[a,k],old[k,b])) for a,b in old}
    return h
def evaluate(case,record):
    rows,l,r,a=record
    rows=rows.split()
    L,R,A=[frozenset(map(int,t)) for t in (l,r,a)]
    S=frozenset(range(len(rows))); n=Counter()
    def edge(i,j):return any(rows[i][k]==rows[j][k] for k in (0,1))
    h=kernel(S,edge)
    Q={};UP={};BN={};stats={};closures={};ts=list(sub(S))
    for T in ts:
        # Unabhängige Referenz: alle aus U bzw. V lesbaren Mengen
        def events(i):
            return {frozenset(j for j in T if rows[j][i] in b)
                    for b in sub({rows[j][i] for j in T})}
        exact=events(0)&events(1)
        def C(B):return T.intersection(*(b for b in exact if B<=b))
        c={x:C({x}) for x in T}
        Q[T]=frozenset(c.values())
        def prime(B):
            return frozenset(x for x in T if all(x not in c[b] for b in B))
        n['Teilbestaende']+=1
        for x,y in product(S,repeat=2):
            assert any(p<=T for p in h[x,y])==(x in T and y in c[x])
            n['Kernwerte']+=1
        for B in sub(T):
            u=C(B); lo=T-C(T-B)
            assert prime(prime(B))==u and prime(T-B)==lo
            bn=u-lo
            assert bn==u&C(T-B) and lo<=B<=u and (u==B)==(B in exact)
            assert (lo==B)==(not bn)
            UP[T,B]=u;BN[T,B]=bn
            n['Formen']+=1
            if len(B)==1: assert (B|bn)==u
            if B==A&T: stats[T]=[len(Q[T]),len(exact),key(lo),key(bn),key(T-u)]
            # Berechne d über die A1-RD-Rekursion, sowie unabhängig über den Nichtinzidenzkontext
            d=max((closures[J,B]+int(bool((J&u)-UP[J,B])) for x in T-B for J in [T-{x}]),default=0)
            closures[T,B]=d
            H={tuple(rows[x][:2]) for x in u if all(not edge(x,b) for b in B)}
            U={i for i,j in H};V={j for i,j in H}
            maxsum=0
            for M in sub(U):
                N=V-{j for i,j in H if i in M}
                if M==U-{i for i,j in H if j in N}: maxsum=max(maxsum,len(M)+len(N))
            assert d==len(U)+len(V)-maxsum
            n['Tiefen']+=1
        for P in sub(T):
            for B in sub(T):
                b=B&P
                d1=(P&UP[T,B])-UP[P,b]
                d2=(P&UP[T,T-B])-UP[P,P-b]
                assert not d1&d2 and ((P&BN[T,B])-BN[P,b])==(d1|d2)
                assert BN[P,b]<=BN[T,B]
                n['Grenzzerlegungen']+=1
    for x,y in product(S,repeat=2):
        probe=mini({T for T in ts if x in T and y in ({x}|BN[T,frozenset([x])])})
        assert h[x,y]==probe
        n['Rekonstruktionen']+=1
    def image(P):return {q for q in Q[S] if q&P}
    a1,a2=image(L),image(R)
    bcode=[len(Q[L])-len(a1),len(Q[S])-len(a1|a2),len(Q[R])-len(a2),
           len(a1-a2),len(a2-a1),len(a1&a2)]
    assert [bcode[0]+bcode[3]+bcode[5],sum(bcode[3:])+bcode[1],bcode[2]+sum(bcode[4:])]==[len(Q[X]) for X in [L,S,R]]
    # Direkt alle verträglichen Klassenwahlen im Dreierdiagramm.
    count=sum(1 for c in sub(S) if UP[S,c]==c and UP[L,c&L]==c&L and UP[R,c&R]==c&R)
    assert count==2**len(Q[S])
    return {'Zeilen':rows,'A':key(A),'L':key(L),'R':key(R),'Tests':dict(n),
         'Balken_L_M_R_LM_MR_LMR':bcode,'Vertraegliche_Wahlen':count,
         'Klassen_fuer_LMR':[[key(q) for q in sorted(Q[t],key=key)] for t in (L,S,R)],
         'Kern':{str(x)+str(y):sorted(map(key,f)) for (x,y),f in h.items()},
         'Bezug_0_Tiefe':closures[S,frozenset([0])],
         'Tabelle_LMR':[stats[t] for t in (L,S,R)]},stats
def universality():
    # 4 Zeugen, alle Zuordnungen binärer Paare samt Wiederholungen.
    # Erlaubt sind alle Nicht-Zweiermengen und eine variable Auswahl an Paaren.
    I=frozenset(range(4)); pairs=list(combinations(sorted(I),2))
    ts=list(sub(I))
    masks=list(sub(range(len(pairs))))
    index=[{} for m in masks]
    for rows in product(list(product(range(2),repeat=2)),repeat=4):
        def adjacent(i,j):return any(rows[i][k]==rows[j][k] for k in (0,1))
        graph=tuple(adjacent(i,j) for i,j in pairs)
        observations=[]
        for T in ts:
            obs=[]
            for x in sorted(T):
                b={x}
                while True:
                    c={y for y in T if any(adjacent(z,y) for z in b)}
                    if c==b:break
                    b=c
                obs.append(key(b) if len(b)>1 else '')
            observations.append(tuple(obs))
        for m,cache in zip(masks,index):
            sig=tuple(z for z,T in zip(observations,ts)
                      if len(T)!=2 or pairs.index(tuple(sorted(T))) in m)
            cache.setdefault(sig,set()).add(graph)
    unique=[all(len(bucket)==1 for bucket in cache.values()) for cache in index]
    assert unique==[len(m)==len(pairs) for m in masks]
    return dict(Zuordnungen=4**4,Familien=len(masks),eindeutig=sum(unique),
                verschiedene_Graphen=len(index[-1]))
def main():
    if not __debug__:raise SystemExit('Aktive Assertions benötigt')
    tests=Counter();results={}
    with (out/'Formen.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f);writer.writerow(['Fall','Bestand','Klassen','exakte_Mengen','sicher_ja','offen','sicher_nein'])
        for name,record in cases.items():
            res,stats=evaluate(name,record)
            results[name]=res;tests.update(res['Tests'])
            for k,v in stats.items():writer.writerow([name,key(k),*v])
            print(name,res['Balken_L_M_R_LM_MR_LMR'],res['Tabelle_LMR'],res['Bezug_0_Tiefe'])
    results['Zweierprobe']=universality()
    print(results['Zweierprobe'])
    results['Gesamt']=dict(tests)
    print(results['Gesamt'])
    (out/'Ergebnis.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
if __name__=='__main__':main()
