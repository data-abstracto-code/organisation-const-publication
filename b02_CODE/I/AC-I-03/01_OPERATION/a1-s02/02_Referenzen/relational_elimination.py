from schema import factors
from itertools import product
def project(g,keep):
    q=g['q']
    fs=[]
    for scope,allowed in factors(g):
        unique=tuple(dict.fromkeys(scope))
        ids=[unique.index(i) for i in scope]
        fs.append((unique,{x for x in product(range(q),repeat=len(unique)) if tuple(x[k] for k in ids) in allowed}))
    fs.extend(((i,),{(v,) for v in range(q)}) for i in range(g['n']))
    def combine(bucket,keep):
        cols=sorted(set().union(*(s for s,_ in bucket)))
        tests=[([cols.index(i) for i in s],r) for s,r in bucket]
        return {tuple(x[cols.index(i)] for i in keep) for x in product(range(q),repeat=len(cols)) if all(tuple(x[j] for j in js) in r for js,r in tests)}
    for v in range(g['n']):
        if v in keep:continue
        bucket=[f for f in fs if v in f[0]]
        fs=[f for f in fs if v not in f[0]]
        cols=tuple(sorted(set.union(*(set(s) for s,_ in bucket))-{v}))
        fs.append((cols,combine(bucket,cols)))
    return combine(fs,keep)
