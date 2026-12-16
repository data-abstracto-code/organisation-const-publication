"""A1-S01. Run with Python 3.9+ from any working directory."""
from itertools import product, combinations
from pathlib import Path
import json
from referenz_20261210 import eliminate

def normalform(equations, p):
    rows = [list(row) for row in equations]
    pivot = 0
    for j in range(len(rows[0]) if rows else 0):
        i = next((i for i in range(pivot,len(rows)) if rows[i][j] % p),None)
        if i is None:
            continue
        rows[pivot],rows[i] = rows[i],rows[pivot]
        unit = pow(rows[pivot][j] % p,-1,p)
        rows[pivot] = [unit*v % p for v in rows[pivot]]
        for k,row in enumerate(rows):
            if k != pivot:
                multiplier = row[j]
                rows[k] = [(a-multiplier*b) % p for a,b in zip(row,rows[pivot])]
        pivot += 1
    return tuple(tuple(r) for r in rows[:pivot])

def satisfies(row, values, p):
    return sum(a*x for a,x in zip(row[:-1],values)) % p == row[-1]

def incompatible(basis):
    return any(not any(r[:-1]) and r[-1] for r in basis)

def run_case(rows,n,p):
    k = normalform(rows,p)
    tuples = list(product(range(p),repeat=n))
    solutions = [x for x in tuples if all(satisfies(row,x,p) for row in rows)]
    factors = []
    for row in rows:
        scope = tuple(i for i in range(n) if row[i])
        allowed = {t for t in product(range(p),repeat=len(scope))
                   if sum(row[i]*v for i,v in zip(scope,t)) % p == row[-1]}
        factors.append((scope,allowed))
    assert k == normalform(list(reversed(rows))+list(rows),p)
    assert incompatible(k) == (not solutions)
    checks = 0
    for width in range(1,n+1):
        for scope in combinations(range(n),width):
            observed = {tuple(x[i] for i in scope) for x in solutions}
            joined = eliminate(dict(cs=factors,n=n,q=p),scope)
            possible = set()
            for query in product(range(p),repeat=width):
                pins = [tuple(int(h==i) for h in range(n))+(v,) for i,v in zip(scope,query)]
                if not incompatible(normalform(k+tuple(pins),p)):
                    possible.add(query)
            for query in product(range(p),repeat=width):
                def verdict(allowed):
                    if not allowed: return 'bottom'
                    if query not in allowed: return 'excluded'
                    return 'fixed' if len(allowed)==1 else 'free'
                assert verdict(observed)==verdict(possible)==verdict(joined)
                checks += 1
    return checks
def main():
    groups=[]
    for n,p in [(3,2),(2,3)]:
        equations = [r for r in product(range(p),repeat=n+1) if any(r[:-1])]
        cases = [rows for size in (0,1,2) for rows in combinations(equations,size)]
        checks=sum(run_case(rows,n,p) for rows in cases)
        groups.append(dict(n=n,p=p,systems=len(cases),queries=checks))
    rings=[]
    for n in (3,4,5,6):
        rows=[tuple(int(j in (i,(i+1)%n)) for j in range(n))+(1,) for i in range(n)]
        rings.append(dict(n=n,queries=run_case(rows,n,2)))
    print(json.dumps(dict(groups=groups,rings=rings),indent=2))
if __name__=='__main__':main()
