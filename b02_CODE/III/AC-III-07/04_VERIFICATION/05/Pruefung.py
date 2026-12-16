"""Grundgefüge II, Python 3.10+, Standardbibliothek, aktive Assertions."""
from pathlib import Path
from itertools import product,combinations
from fractions import Fraction as Q
from collections import Counter
import json,csv
out=Path(__file__).resolve().parent
def sub(s):
    s=sorted(s)
    for k in range(len(s)+1):
        for v in combinations(s,k): yield frozenset(v)
def key(S): return ','.join(map(str,sorted(S)))
def f(n):return (n if n%2==0 else 3*n+1)//2
def orbit(x,k):
    a=[x]
    for _ in range(k):a.append(f(a[-1]))
    return a
def obs(n,k):
    a=orbit(n,k)
    return ''.join(str(v%2) for v in a[:-1]),a[-1]
def data(w):
    b=o=0
    for i,c in enumerate(w):
        if c=='1':o+=1;b=3*b+2**i
    D=2**len(w); H=3**o
    r=(-b*pow(H,-1,D))%D
    return o,b,r,(H*r+b)//D
def norm(a,p):
    x=abs(a)
    if not x:return Q(0)
    d=1
    while x%p==0:x//=p;d*=p
    return Q(1,d)
def kernel(x):return abs(x)*norm(x,2)*norm(x,3)
def reach(T,x,adj):
    if x not in T:return frozenset()
    a={x}
    while True:
        b=a|{y for y in T if any(adj(i,y) for i in a)}
        if a==b:return frozenset(a)
        a=b
def neighbors(u,v):
    return lambda x,y: u(x)==u(y) or v(x)==v(y)
def run():
    assert __debug__
    n=Counter(); rows=[]
    # P01. Gemeinsame Lesbarkeit aus allen einseitigen Auswahlmengen.
    S=frozenset(['00','01','11','12','22'])
    E=neighbors(lambda x:x[0],lambda x:x[1])
    for T in sub(S):
        def sel(i):return {frozenset(x for x in T if x[i] in h) for h in sub({x[i] for x in T})}
        C=sel(0)&sel(1)
        for X in sub(T):
            pos=T.intersection(*(z for z in C if X<=z));neg=T.intersection(*(z for z in C if T-X<=z))
            assert pos==frozenset().union(*(reach(T,x,E) for x in X))
            assert neg==frozenset().union(*(reach(T,x,E) for x in T-X))
            assert pos|neg==T and pos^neg==T-(pos&neg)
            for x in T:
                if X=={x}: assert reach(T,x,E)==X|(pos&neg)
            rows.append([key(T),key(X),key(pos-neg),key(pos&neg),key(neg-pos)])
            n['P01_Formen']+=1
    # P02/P03. Zwei Enden und sechs verschiedene Brücken
    V=frozenset(['x','y']+['a'+str(i) for i in range(6)]+['b'+str(i) for i in range(6)])
    def u(x):return 'L' if x[0] in 'xa' else 'R'
    def v(x):return x if len(x)==1 else x[1:]
    ed=neighbors(u,v)
    for T in sub(V-{'x','y'}):
        ok=any({'a'+str(i),'b'+str(i)}<=T for i in range(6))
        assert ('y' in reach(T|{'x','y'},'x',ed))==ok
        n['P02_Bruecken']+=1
    # k=2, x=1, y=2, f^2(8)=2. Die Auswahl der beiden Familien ist frei.
    adj=neighbors(lambda x:obs(x,2)[0],lambda x:obs(x,2)[1])
    extras={i:(4*i+1,4*(3*i+1)) for i in range(1,7)}
    for T in sub(set().union(*extras.values())):
        for B in [set(),{8}]:
            assert (2 in reach(T|B|{1,2},1,adj))==(bool(B) and any(set(p)<=T for p in extras.values()))
            n['P03_Collatz_Bruecken']+=1
    # P04. Direkte Iteration vs. arithmetische Wortformeln.
    with (out/'Woerter.csv').open('w',newline='') as h:
        wr=csv.writer(h);wr.writerow(['k','Wort','o','b','r','s','erste_positive_Ausgabe'])
        byk={}
        for k in range(1,13):
            D=2**k;res=set();words=[]
            for w in map(''.join,product('01',repeat=k)):
                o,b,r,s=data(w);H=3**o
                wr.writerow([k,w,o,b,r,s,s if r else s+H])
                assert r not in res;res.add(r)
                for t in (0,1,2,7,31):
                    assert obs(r+D*t,k)==(w,s+H*t)
                    n['P04_Wortwerte']+=1
                for c in '01':
                    oo,bb,rr,ss=data(w+c)
                    assert rr%D==r and ss==f(s+H*((rr-r)//D))
                    n['P04_Verfeinerungen']+=1
                words.append((w,r,s,H));n['P04_Woerter']+=1
            byk[k]=words
            assert len(res)==D
        for k in range(1,8):
            # Direkter Vergleich mit allen möglichen Vorgängern bei festem Ziel
            for z in range(1,41):
                pred={r+2**k*((z-s)//H) for w,r,s,H in byk[k] if z>=s and (z-s)%H==0}
                assert pred=={a for a in range(1,2**k*z+1) if orbit(a,k)[-1]==z}
                n['P04_Fasern']+=1
            for (w,r,s,H),(v,q,t,J) in combinations(byk[k],2):
                start=max(s+H*(r==0),t+J*(q==0))
                small=min(H,J);large=max(H,J)
                assert ((s-t)%small==0)==(any((z-s)%H==0 and (z-t)%J==0 for z in range(start,start+large)))
                n['P04_Synchronisation']+=1
    a,b=15,79;dif=[]
    for j,(x,y) in enumerate(zip(orbit(a,9),orbit(b,9))):
        d=y-x
        dif.append([j,x,y,d,str(norm(d,2)),str(norm(d,3)),str(kernel(d))])
    assert [r[3] for r in dif[:8]]==[64,96,144,216,324,162,81,142]
    for a,b in combinations(range(1,257),2):
        x,y=a,b;d=b-a;k=0
        while x%2==y%2:
            x,y=f(x),f(y);k+=1
            assert kernel(y-x)==kernel(d)
            n['P05_gleiche_Schritte']+=1
        assert norm(d,2)==Q(1,2**k)
        n['P05_Paare']+=1
        x,y=f(x),f(y)
        n['P05_Wechsel_mit_Aenderung']+=kernel(y-x)!=kernel(d)
    for k in range(1,257):
        assert obs(2**k-1,k)==('1'*k,3**k-1)
        n['P06_Praefixe']+=1
    # C-F.05: unendlich fortsetzbare Konstruktion, je drei Beispielfolgen
    for k in range(1,7):
        g='0'*k
        for x,y in combinations(range(1,33),2):
            p,a=obs(x,k);q,b=obs(y,k)
            if p==q or a==b:continue
            if p==g:p,q,a,b,x,y=q,p,b,a,y,x
            n['CF_Paare']+=1
            taken={a,b};used=set()
            def fresh(w):
                o,_,r,s=data(w)
                z=s if r else s+3**o
                while z in taken:z+=3**o
                taken.add(z)
                return z
            def decode(w,z):
                o,_,r,s=data(w)
                assert (z-s)%3**o==0
                t=(z-s)//(3**o)
                return r+(2**k)*t
            for _ in range(3):
                c=fresh(p)
                pairlist=[(p,a),(p,c),(g,c)]
                if q!=g:
                    d=fresh(q);pairlist.extend([(g,d),(q,d)])
                pairlist.append((q,b))
                path=[decode(w,z) for w,z in pairlist]
                assert path[0]==x and path[-1]==y
                assert not used.intersection(path[1:-1])
                used.update(path[1:-1])
                labels={j:obs(j,k) for j in path}
                assert list(labels.values())==pairlist and min(path)>0
                edge=neighbors(lambda j:labels[j][0],lambda j:labels[j][1])
                assert y in reach(set(path),x,edge)
                for j in path[1:-1]:
                    assert y not in reach(set(path)-{j},x,edge)
                n['CF_Stuetzen_'+str(len(path))]+=1
    # P07: alle partiellen Funktionen auf vier Zuständen
    V=set(range(4))
    for g in product(range(-1,4),repeat=4):
        R={}
        for x in V:
            y=x;seen=set()
            while y!=-1 and y not in seen:seen.add(y);y=g[y]
            R[x]=seen
        und=lambda i,j:g[i]==j or g[j]==i
        u={x:reach(V,x,und) for x in V}
        assert all(R[x]==u[x] for x in V)==all(x in R[g[x]] for x in V if g[x]!=-1)
        n['P07_Funktionen']+=1
        # Gerichtete Reflexivität aus Schicht 0 bis 3 mittels bipartiter Relation.
        for x in V:
            states={(x,0)}
            for j in range(3):
                states|={(t,j+1) for t,h in states if h==j}
                states|={(g[t],j+1) for t,h in states if h==j and g[t]!=-1}
            assert {y for y,j in states if j==3}==R[x]
    with (out/'Formen.csv').open('w',newline='') as h:
        wr=csv.writer(h);wr.writerow(['T','X','positiv','offen','negativ']);wr.writerows(rows)
    result={'Pruefungen':n,'P05_Spalten':['k','F^k(15)','F^k(79)','Delta','Norm2','Norm3','Produkt'],'P05':dif}
    (out/'Ergebnis.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Bitte ohne -O starten')
    run()
