from itertools import combinations
from schema import states,factors
def cores(g):
    """Minimal hitting sets of violated factor sets, conditional on x0=a; includes contradiction provenance."""
    fs=factors(g); q=g['q']; n=len(fs)
    violations=[(x[0],sum(1<<j for j,(s,r) in enumerate(fs) if tuple(x[i] for i in s) not in r)) for x in states(g)]
    out=[]
    for a in range(q):
        blocked=[mask for v,mask in violations if v==a]
        mins=[]
        if 0 not in blocked:
            for size in range(n+1):
                for ids in combinations(range(n),size):
                    m=sum(1<<i for i in ids)
                    if all(m&b for b in blocked) and not any(m&k==k for k in mins): mins.append(m)
        out.append(mins)
    return out
