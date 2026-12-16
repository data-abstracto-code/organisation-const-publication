"""R-BT P02. Python 3.10+, Standardbibliothek. Start: python p02.py"""
from itertools import combinations, permutations, product
from collections import Counter
from pathlib import Path
import csv, json, hashlib
OUT=Path(__file__).resolve().parent/'data'
OUT.mkdir(exist_ok=True)
def save(file,x):
    (OUT/file).write_text(json.dumps(x,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf8')
def subsets(t):
    x=t
    while True:
        yield x
        if not x:return
        x=(x-1)&t
def members(t):
    return [i for i in range(t.bit_length()) if (1<<i)&t]
def le(s,t):return s&t==s
def pairs(t,d):return list((permutations if d else combinations)(members(t),2))
def base(n,k):
    s=(1<<n)-1
    if k=='H':return [t for t in range(1<<n) if t.bit_count()>=2]
    return pairs(s,k=='D')
def objects(k,n):
    b=base(n,k)
    for code in range(1<<len(b)):
        yield code,[b[i] for i in members(code)]
def separated(T,E,k):
    # All admissible 1-sides, computed from the primitive constraints.
    for l in subsets(T):
        r=T^l
        if k=='H':
            bad=any(le(h,T) and l&h and r&h for h in E)
        elif k=='U':
            bad=any(((l>>x)&(r>>y) | (l>>y)&(r>>x))&1 for x,y in E)
        else:
            bad=any((l>>x)&(r>>y)&1 for x,y in E)
        if not bad:yield l
def visit(T,E,k,a):
    # Independent work list. For H use incidences, not the pair projection.
    seen={a}
    stack=[a]
    active=set(members(T))
    while stack:
        x=stack.pop()
        if k=='H':
            dest={y for h in E if x in members(h) and set(members(h))<=active for y in members(h)}
        else:
            dest={v for u,v in E if u==x}
            if k=='U': dest.update(u for u,v in E if v==x)
        stack.extend((active&dest)-seen)
        seen.update(active&dest)
    return seen
def minimal(L):
    L=set(L)
    return sorted(t for t in L if not any(t!=u and le(u,t) for u in L))
def relation(q,t,a,b,d):
    return a==b or (a,b) in q[t] or (not d and (b,a) in q[t])
def observe(k,n,code,E):
    d=k=='D';s=(1<<n)-1; q={}; cnt=Counter()
    for t in range(s+1):
        ps=pairs(t,d); vs=members(t)
        cuts=list(separated(t,E,k))
        searches={a:visit(t,E,k,a) for a in vs}
        q[t]=set()
        for a,b in ps:
            minus=any((l>>a)&1 and not (l>>b)&1 for l in cuts)
            plus=b in searches[a]
            if plus==minus:raise RuntimeError(('cut',k,n,code,t,a,b))
            if plus:q[t].add((a,b))
        cnt.update(states=1,queries=len(ps),positive=len(q[t]),labels=1<<len(vs),admissible=len(cuts))
    M={p for p in pairs(s,d) if p in q[sum(1<<x for x in p)]}
    for t in q:
        for i in members(s^t):
            u=t|(1<<i)
            for p in pairs(t,d):
                cnt['p2']+=1
                cnt['birth']+=int(p in q[u] and p not in q[t])
                cnt['loss']+=int(p in q[t] and p not in q[u])
        for a,b,c in permutations(members(t),3):
            cnt['p3']+=1
            if (relation(q,t,a,b,d) and relation(q,t,b,c,d) and not relation(q,t,a,c,d)):
                cnt['bad3']+=1
        for l in subsets(t):
            r=t^l
            if not (l and r):continue
            cnt['p4']+=1
            if not any(relation({t:M},t,a,b,d) for a in members(l) for b in members(r)):
                if any(relation(q,t,a,b,d) for a in members(l) for b in members(r)):cnt['bad4']+=1
    K=[minimal([t for t in q if p in q[t]]) for p in pairs(s,d)]
    cnt.update(families=len(K),supports=sum(map(len,K)),graphs=1)
    return [k,n,code,[[list(p) for p in sorted(q[t])] for t in q],K,dict(cnt)]
def phase1():
    # Entire reference file is closed before the first matrix calculation.
    with (OUT/'observations.jsonl').open('w',encoding='utf8') as f:
        for k,last in [('U',5),('D',4),('H',4)]:
            for n in range(last+1):
                for code,E in objects(k,n):
                    print(json.dumps(observe(k,n,code,E),separators=(',',':')),file=f)
def mul(A,B):
    n=len(A)
    return [[minimal(x|y for j in range(n) for x in A[i][j] for y in B[j][h])
             for h in range(n)] for i in range(n)]
def matrix(n,E,k,full=False):
    M=[[[] for _ in range(n)] for _ in range(n)]
    for i in range(n):M[i][i]=[1<<i]
    if k=='H':
        for h in E:
            if full or h.bit_count()==2:
                for i,j in permutations(members(h),2):M[i][j].append(h)
    else:
        for i,j in E:
            M[i][j]=[(1<<i)|(1<<j)]
            if k=='U':M[j][i]=M[i][j][:]
    M=[[minimal(v) for v in row] for row in M]
    Z=[[[] for _ in range(n)] for _ in range(n)]
    for _ in range(n+3):
        W=mul(M,Z)
        W=[[minimal(M[i][j]+W[i][j]) for j in range(n)] for i in range(n)]
        if W==Z:return Z
        Z=W
    raise RuntimeError("no convergence")
def phase2():
    summary={}
    with (OUT/'observations.jsonl').open(encoding='utf8') as f,(OUT/'differences.csv').open('w',newline='') as g:
        w=csv.writer(g);w.writerow(['space','n','code','a','b','observed_min','binary_min','T_with_disagreement'])
        for line in f:
            k,n,code,read,K,C=json.loads(line)
            b=base(n,k);E=[b[i] for i in members(code)]
            s=(1<<n)-1
            ps=pairs(s,k=='D')
            Z=matrix(n,E,k)
            full=matrix(n,E,k,True) if k=='H' else Z
            assert mul(Z,Z)==Z and mul(full,full)==full
            assert all(full[i][i]==[1<<i] for i in range(n))
            c=summary.setdefault(k+str(n),Counter())
            c.update(C)
            bad=False
            for (a,b),A in zip(ps,K):
                B=Z[a][b]
                assert full[a][b]==A
                if k!='D':assert full[b][a]==A
                wrong=[]
                for t,r in enumerate(read):
                    if not(t>>a&1 and t>>b&1):continue
                    y=[a,b] in r
                    assert y==any(le(x,t) for x in A)
                    if y!=any(le(x,t) for x in B): wrong.append(t)
                assert bool(wrong)==(A!=B)
                if wrong:
                    bad=True
                    w.writerow([k,n,code,a,b,A,B,wrong])
                    c.update(different_queries=len(wrong),different_families=1,
                             only_observed=len(set(A)-set(B)),only_binary=len(set(B)-set(A)))
            assert not C.get('loss') and not C.get('bad3')
            assert bad==bool(C.get('bad4'))
            if k=='H':
                connected=all(all(any(le(x,h) for x in Z[i][j]) for i,j in pairs(h,False)) for h in E)
                assert connected==(not bad)
            if bad:c['different_graphs']+=1
    save('counts.json',summary)
    return summary

# Arbitrary observations: simultaneous bit-parallel truth tables. Each bit position
# is one model, assignment number equal to the integer represented by the free bits.
def raw(n,d):
    s=(1<<n)-1
    keys=[(t,a,b) for t in range(s+1) for a,b in pairs(t,d)]
    N=1<<len(keys);one=(1<<N)-1
    def column(i):
        if i<3:return int.from_bytes(bytes([170,204,240][i:i+1])*(N//8),'little') if N>=8 else [170,204,240][i]&one
        k=1<<(i-3)
        return int.from_bytes((bytes(k)+b'\xff'*k)*(N//(16*k)),'little')
    table={key:column(i) for i,key in enumerate(keys)}
    def Q(t,a,b):return table[t,a,b] if d or a<b else table[t,b,a]
    v2=v3=v4=0
    for t in range(s+1):
        for a,b in pairs(t,d):
            for i in members(s^t):v2 |= Q(t,a,b)&~Q(t|(1<<i),a,b)
        for a,b,c in permutations(members(t),3):
            v3 |= Q(t,a,b)&Q(t,b,c)&~Q(t,a,c)
        for l in subsets(t):
            r=t^l
            cross=out=0
            for a in members(l):
                for b in members(r):
                    cross |= Q((1<<a)|(1<<b),a,b)
                    out |= Q(t,a,b)
            v4 |= out&~cross
    hist={};examples={}
    for choice in product((0,1),repeat=3):
        z=one
        for flag,mask in zip(choice,(v2,v3,v4)):z &= ~mask if flag else mask
        tag=''.join(map(str,choice))
        hist[tag]=z.bit_count()
        if z:
            code=(z&-z).bit_length()-1
            examples[tag]=[keys[i] for i in members(code)]
    assert sum(hist.values())==N and hist['111']==1<<len(pairs(s,d))
    return dict(models=N,free_bits=keys,hist=hist,first_positive_entries=examples)
def experiments():
    r={k+str(n):raw(n,k=='D') for k,end in [('U',4),('D',3)] for n in range(end+1)}
    save('independence.json',r)
    for key in r:print(key,r[key]['hist'])
    return r
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    experiments()
    phase1()
    print(phase2())
