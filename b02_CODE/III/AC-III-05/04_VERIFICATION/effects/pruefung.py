"""R-BT P03. Python >= 3.10, no dependencies. Run without -O."""
from itertools import combinations, product, permutations
from collections import Counter
import json
from pathlib import Path
assert __debug__
if not __debug__: raise RuntimeError("Run without -O")
results={}
def bits(x):
    while x:
        i=x&-x
        yield i
        x-=i
def le(a,b): return a&b==a
def minima(L):return {x for x in L if all(x-i not in L for i in bits(x))}
def maxima(L,u):return {x for x in L if all(x+i not in L for i in bits(u^x))}
# minima and maxima via one-bit neighbors only on convex domains.
def monotone(n):
    if n==0: return [(0,),(1,)]
    prev=monotone(n-1)
    return [a+b for a in prev for b in prev if all(x<=y for x,y in zip(a,b))]
def check(n):
    u=2**n-1
    V=range(u+1)
    c=Counter()
    spectra=set()
    for f in monotone(n):
        c['functions']+=1
        H=minima({x for x in V if f[x]})
        B=minima({x for x in V if not f[u^x]})
        assert all(f[x]==all(x&b for b in B)==any(le(h,x) for h in H) for x in V)
        D={}
        for i in bits(u):
            P={x for x in V if not x&i and f[x+i]!=f[x]}
            D[i]=P
            if i==1:spectra.add(tuple(sorted(x>>1 for x in P)))
            c['profiles']+=1
            L={h-i for h in H if i&h}
            R={u^b for b in B if i&b}
            assert minima(P)==L and maxima(P,u-i)==R
            assert P=={x for x in V if any(le(h,x) for h in L) and any(le(x,k) for k in R)}
            for j in bits(u-i):
                if i>j:continue
                vals=set()
                for x in V:
                    if x&(i+j):continue
                    a=f[x+i+j]-f[x+i]-(f[x+j]-f[x])
                    assert a==int(x+j in P)-int(x in P)
                    vals.add(a)
                    c['squares']+=1
                    c['sign_'+str(a)]+=1
                assert (1 in vals)==any(i&h and j&h for h in H)
                assert (-1 in vals)==any(i&b and j&b for b in B)
                c['both_signs']+=int({1,-1}<=vals)
        # Reconstruct f from the individual active directions at each base
        for x in V:
            y=0
            s=f[0]
            for i in bits(x):
                s+=int(y in D[i])
                y+=i
            assert s==f[x]
            c['reconstructions']+=1
    c['distinct_first_profiles']=len(spectra)
    if n<=5:
        v=2**(n-1)
        convex=set()
        for z in range(1<<v):
            X=tuple(bits(z))
            A=tuple(t.bit_length()-1 for t in X)
            if all(x in A or not(any(le(a,x) for a in A) and any(le(x,b) for b in A)) for x in range(v)):
                convex.add(A)
        assert spectra==convex
        c['families_tested']=1<<v
    results['monotone_'+str(n)]=dict(c)
def graphs(n,directed):
    pairs=list((permutations if directed else combinations)(range(n),2))
    V=range(1<<n)
    c=Counter()
    for z in range(1<<len(pairs)):
        edges=[(1<<a,1<<b) for j,(a,b) in enumerate(pairs) if z>>j&1]
        c['graphs']+=1
        table={}
        for t in V:
            active=[(a,b) for a,b in edges if t&a and t&b]
            # independent determination through all permitted sides
            sides=[s for s in V if le(s,t) and all((not s&a or s&b) and (directed or not s&b or s&a) for a,b in active)]
            Q={}
            for a in bits(t):
                r=t
                for s in sides:
                    if s&a:r&=s
                Q[a]=r
            if not directed:
                for a in bits(t):
                    boundary=sum(x for x in bits(t) if Q[x]&a and Q[x]&(t-a))
                    assert a|boundary==Q[a]
                    c['singletons']+=1
            table[t]=Q
            for a,b in active:
                # actual deletion, reachability through remaining arcs
                D={x:x for x in bits(t)}
                for v,w in active:
                    if (v,w)==(a,b):continue
                    D[v]|=w
                    if not directed:D[w]|=v
                for k in bits(t):
                    for x in D:
                        if k&D[x]:D[x]|=D[k]
                for x in D:
                    y=D[x]
                    if D[x]&a:y|=D[b]
                    if not directed and D[x]&b:y|=D[a]
                    assert y==Q[x]
                    c['ordered_pairs']+=t.bit_count()
                c['active_deletions']+=1
                if t==(1<<n)-1 and Q==D:c['redundant_full']+=1
                if t==a+b: assert Q!=D
        assert {(a,b) for a,b in [(1<<i,1<<j) for i,j in pairs] if table[a+b][a]&b}==set(edges)
    results[('directed_' if directed else 'symmetric_')+str(n)]=dict(c)
def independent():
    c=Counter()
    partial=list(product((-1,0,1),repeat=2))
    for p,q in product(partial,repeat=2):
        c['compositions']+=1
        actual={(x,z) for x,y,z in product(range(2),repeat=3) if p[x]==y and q[y]==z}
        assert actual=={(x,q[p[x]]) for x in range(2) if p[x]!=-1 and q[p[x]]!=-1}
        if not actual and max(p)>=0 and max(q)>=0:c['incompatible_nonempty']+=1
        if not any(x==y>=0 for x,y in zip(p,q)) and set(p)&set(q)&{0,1}:c['same_value_no_joint_witness']+=1
    full=set(product(range(2),repeat=3))
    for z in range(256):
        F={x for i,x in enumerate(sorted(full)) if z>>i&1}
        proj=[{(x[i],x[j]) for x in F} for i,j in combinations(range(3),2)]
        J={x for x in full if all((x[i],x[j]) in A for (i,j),A in zip(combinations(range(3),2),proj))}
        assert F<=J
        c['ternary']+=1
        c['pair_loss']+=int(F!=J)
        c['full_pairs']+=int(J==full)
    # all subsets of 6 unary implications (no loops) and 3 binary premises on 3 atoms
    V=range(8)
    rules=[(p,1<<i) for i in range(3) for p in V if p and not p&(1<<i)]
    for m in range(1<<len(rules)):
        R=[r for i,r in enumerate(rules) if m>>i&1]
        closed=[x for x in V if all(not le(p,x) or x&q for p,q in R)]
        for t in V:
            x=t
            while True:
                y=x
                for p,q in R:
                    if le(p,x):y|=q
                if x==y:break
                x=y
            w=7
            for s in closed:
                if le(t,s):w&=s
            assert x==w
            c['rule_closures']+=1
    results['native']=dict(c)
if __name__=='__main__':
    check(5)
    graphs(5,False)
    graphs(4,True)
    independent()
    output=json.dumps(results,indent=2,sort_keys=True)+'\n'
    print(output,end='')
    Path(__file__).with_name('daten.json').write_text(output,encoding='utf-8')
