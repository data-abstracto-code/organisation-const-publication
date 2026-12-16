"""Ergänzungsversuche. Python 3.10+, Standardbibliothek."""
from p02 import *
from math import gcd
def closure(t,edges):
    blocks=[1<<x for x in members(t)]
    for x,y in edges:
        h=(1<<x)|(1<<y)
        same=[b for b in blocks if b&h]
        blocks=[b for b in blocks if not b&h]+[sum(same)]
    return frozenset(p for b in blocks for p in pairs(b,False)),sorted(blocks)
def essential(n):
    S=(1<<n)-1
    inputs=sorted(range(S+1),key=int.bit_count)
    choices={t:sorted(set(closure(t,[ps[i] for i in members(c)])[0]
                   for ps in [pairs(t,False)] for c in range(1<<len(ps))), key=lambda x:sorted(x)) for t in inputs}
    Q={};R={}; C=Counter()
    def step(i,arity,extra):
        if i==len(inputs):
            assert Q==R
            C[arity,extra]+=1
            return
        t=inputs[i]
        old,blocks=closure(t,set().union(*(Q[t^(1<<j)] for j in members(t))))
        for z in choices[t]:
            if old<=z:
                Q[t]=z
                joins=[]
                for b in closure(t,z)[1]:
                    reps=[members(x)[0] for x in blocks if le(x,b)]
                    joins+=list(zip(reps,reps[1:]))
                R[t]=closure(t,set(joins).union(*(R[t^(1<<j)] for j in members(t))))[0]
                step(i+1,max(arity,t.bit_count() if joins else 0),extra+(len(joins) if t.bit_count()>2 else 0))
    step(0,0,0)
    return [[a,e,count] for (a,e),count in sorted(C.items())]
def folding():
    counts=Counter()
    with (OUT/'fold.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['n','code','phi','a','b','image','quotient'])
        for n in range(1,5):
            for code,E in objects('U',n):
                M=matrix(n,E,'U')
                for m in range(1,n+1):
                    for p in product(range(m),repeat=n):
                        if len(set(p))<m:continue
                        counts['maps']+=1
                        F={tuple(sorted((p[x],p[y]))) for x,y in E if p[x]!=p[y]}
                        Z=matrix(m,F,'U')
                        connected=all(visit(sum(1<<j for j in range(n) if p[i]==p[j]),E,'U',i)==
                                      {j for j in range(n) if p[j]==p[i]} for i in range(n))
                        counts['connected']+=int(connected)
                        bad=False
                        for a,b in combinations(range(m),2):
                            counts['families']+=1
                            images=minimal(sum(1<<v for v in {p[z] for z in members(t)}) for x in range(n)
                              for y in range(n) if p[x]==a and p[y]==b for t in M[x][y])
                            if images!=Z[a][b]:
                                assert not connected
                                w.writerow([n,code,p,a,b,images,Z[a][b]])
                                counts['bad_families']+=1;bad=True
                        counts['bad_maps']+=int(bad)
    return counts
def dynamics():
    c=Counter()
    with (OUT/'dynamics.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['f','monotone','inflationary','orbit_from_empty','period','fixed_points'])
        for fn in product(range(4),repeat=4):
            mon=all(le(fn[i],fn[j]) for j in range(4) for i in subsets(j))
            ext=all(le(i,fn[i]) for i in range(4))
            r=[];x=0
            while x not in r:r.append(x);x=fn[x]
            per=len(r)-r.index(x)
            fixed=[i for i in range(4) if fn[i]==i]
            if mon:assert per==1 and all(le(x,y) for y in fixed)
            c.update(maps=1,monotone=int(mon),inflationary=int(ext),both=int(mon and ext),cycles=int(per>1),
                     no_fixed=int(not fixed),many_fixed=int(len(fixed)>1))
            w.writerow([fn,int(mon),int(ext),r+[x],per,fixed])
    return c
def F(x):return x//2 if x%2==0 else (3*x+1)//2
def label(x,k):
    bits=0
    for _ in range(k):
        bits=bits*2+x%2;x=F(x)
    return bits,x
def arithmetic():
    graphs={}
    for name in ['gcd','divides','W1','W2','W3','W4','W5','W6']:
        numbers=list(range(1,9))
        k='D' if name=='divides' else 'U'
        def edge(i,j):
            x,y=numbers[i],numbers[j]
            if name=='gcd':return gcd(x,y)>1
            if name=='divides':return y%x==0
            a,b=label(x,int(name[1:]));c,d=label(y,int(name[1:]))
            return a==c or b==d
        E=[p for p in base(8,k) if edge(*p)]
        _,_,_,_,K,C=observe(k,8,0,E)
        A=matrix(8,E,k)
        assert K==[A[i][j] for i,j in pairs(255,k=='D')]
        graphs[name]=dict(edges=E,K=K,counts=C)
    save('arithmetic.json',graphs)
    # Affine images of full t-residue classes. At depth d the argument is t=r+2^d*j.
    results={}
    def child(u,v,i):
        if (u+i*v)%2:return (3*(u+i*v)+1)//2,3*v
        return (u+i*v)//2,v
    hist=[Counter() for _ in range(21)]
    records=bytearray(1<<20)
    def walk(k,r,a,h,b,g,first=None):
        if a==b and h==g:
            if first==None:first=(a>3*r+2,h>3*(1<<k))
            hist[k]['first_base_higher']+=int(first[0])
            hist[k]['first_slope_higher']+=int(first[1])
            hist[k]['first_all_higher']+=int(all(first))
            hist[k]['equal']+=1
            if a>3*r+2:hist[k]['higher']+=1
        elif h==g:hist[k]['parallel']+=1
        if k==20:
            records[r]=1 if (a,h)==(b,g) else 2 if h==g else 0
            return
        for i in (0,1):
            walk(k+1,r+(i<<k),*child(a,h,i),*child(b,g,i),first)
    walk(0,0,2,3,20,27)
    for k in range(1,21):
        z=hist[k];z['classes']=1<<k;z['remaining']=(1<<k)-z['equal']
        results[str(k)]=dict(z)
    (OUT/'collatz20.bin').write_bytes(records)
    for k,r in [(6,36),(9,212)]:
        for j in range(1000):
            t=r+(1<<k)*j
            assert label(3*t+2,k)[1]==label(27*t+20,k)[1]==(47+81*j if k==6 else 911+2187*j)
    save('collatz.json',results)
    return results['20']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    all_results=dict(generators={str(n):essential(n) for n in range(5)},fold=folding(),dynamics=dynamics(),arithmetic=arithmetic())
    save('supplement.json',all_results)
    print(all_results)
