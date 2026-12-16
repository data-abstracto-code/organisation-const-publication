def existence(g):
    return [(i,j,sorted({a for a,b in r}),sorted({b for a,b in r})) for i,j,r in g['edges']]
