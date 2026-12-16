"""H. Exakte Wurzelfaltung, unabhängiger Komponentenvergleich und inverse Konstruktion."""
from itertools import product
from pathlib import Path
import random,json
def v(n,p):
    assert n>0
    j=0
    while n%p==0:n//=p;j+=1
    return j
def F(n,p):return (p*n+1)//2 if n%2 else n//2
def rho(n,p):
    w=n>>v(n,2)
    d=p-2
    i=v(d*w+1,p)
    return (((d*w+1)//p**i<<i)-1)//d
def tree(r,p):
    d=p-2
    h=v(d*r+1,2)
    a=(d*r+1)>>h
    assert a%p and r%2
    return [(2**(h-i)*p**i*a-1)//d for i in range(h+1)]
def P(r,p):return rho(tree(r,p)[-1],p)

class Union:
    def __init__(self,n):self.parent=list(range(n+1))
    def root(self,n):
        while self.parent[n]!=n:
            self.parent[n]=self.parent[self.parent[n]]
            n=self.parent[n]
        return n
    def add(self,n,m):
        n,m=sorted((self.root(n),self.root(m)))
        self.parent[m]=n

def compare(p,H,rng):
    # Direkter Graph markiert Gipfel über die Paritäten seiner Kanten.
    fixed=[];optional={}
    for x in range(1,H+1):
        y=F(x,p)
        if y>H:continue
        if x%2 and not y%2:optional[y]=(x,y)
        else:fixed.append((x,y))
    # Gefalteter Graph unabhängig aus der Wurzelformel.
    R=[r for r in range(1,H+1,2) if (2*r-1)%p]
    chords={};base=[0]+[rho(n,p) for n in range(1,H+1)]
    for r in R:
        chain=tree(r,p)
        assert all(F(a,p)==b and a%2 and rho(a,p)==r for a,b in zip(chain,chain[1:]))
        z=chain[-1]
        assert z%2==0
        if z<=H:chords[z]=(r,rho(z,p))
    assert chords.keys()==optional.keys()
    labels=sorted(optional)
    samples=[labels,[],*[ [z for z in labels if rng.randrange(2)] for _ in range(4)]]
    if H<=32:samples=[[z for z,bit in zip(labels,bits) if bit] for bits in product([0,1],repeat=len(labels))]
    for selected in samples:
        full=Union(H);fold=Union(H)
        for a,b in fixed:full.add(a,b)
        for z in selected:full.add(*optional[z]);fold.add(*chords[z])
        for n in range(1,H+1):
            assert full.root(n)==fold.root(base[n])
        if len(selected)==len(labels):cc=len(set(full.root(r) for r in R))
    return dict(p=p,H=H,roots=len(R),peaks=len(labels),components_full=cc,patterns=len(samples))
def inverse(m,j,a0,p,b=1):
    d=p-2;wlist=tree(m,p)[:-1]
    units=[a for a in wlist if a%p]
    assert bool(units)==(m%p!=0 or len(wlist)>1)
    if not units:return
    w=units[0];mod=p**(j+b);period=(p-1)*p**(j+b-1)
    target=(p**j*a0-1)*pow(d*w,-1,mod)%mod
    s=next(e for e in range(1,period+1) if pow(2,e,mod)==target)
    for k in (s+period,s+2*period):
        z=w<<k;a=(d*z+1)//p**j
        r=((a<<j)-1)//d
        assert a%(p**b)==a0 and v(d*r+1,2)==j and rho(r,p)==r
        assert (r%p==0)==(2**j*a0%p==1) and tree(r,p)[-1]==z and P(r,p)==m
        yield r
if __name__=="__main__":
    rng=random.Random(12122026)
    runs=[compare(p,H,rng) for p in (3,5) for H in list(range(1,257))+[512,1024,4096,65536]]
    results={}
    for p in (3,5):
        roots=[n for n in range(1,256) if rho(n,p)==n]
        tests=[r for m in roots for j in (1,2,3) for a0 in range(1,p) for r in inverse(m,j,a0,p)]
        assert len(tests)==len(set(tests))
        extra=[r for m in roots[:10] for j in (1,2) for a0 in range(1,p**2) if a0%p for r in inverse(m,j,a0,p,2)]
        assert len(extra)==len(set(extra))
        results[p]=dict(extra_precision_two=len(extra),targets=len(roots),constructed=len(tests),fixed_below_256=[n for n in roots if P(n,p)==n])
        print(runs[259 if p==3 else -1])
    assert P(1,3)==P(3,3)==P(1,5)==1 and P(5,5)==5
    for p,r,z,target in [(3,85,128,1),(5,5536481,34603008,5)]:
        def mark(x):
            h=v((p-2)*x+1,2)
            return h,(((p-2)*x+1)>>h)%p
        assert rho(r,p)==r and mark(1)==mark(r) and tree(r,p)[-1]==z and P(r,p)==target
    info=dict(cases=len(runs),patterns=sum(r['patterns'] for r in runs),
              vertex_checks=sum(r['patterns']*r['H'] for r in runs),inverse=results,errors=0)
    print(info)
    Path('H_Ergebnis.json').write_text(json.dumps(dict(summary=info,runs=runs),indent=2)+'\n')
