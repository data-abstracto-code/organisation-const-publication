from itertools import permutations
def symmetries(g):
    """Carrier-preserving common permutations of state labels at every carrier."""
    result=[]
    for p in permutations(range(g['q'])):
        if all({(p[a],p[b]) for a,b in r}==set(map(tuple,r)) for i,j,r in g['edges']) and all({tuple(p[a] for a in x) for x in r}==set(map(tuple,r)) for s,r in g['factors']): result.append(p)
    return result
