from schema import graph
def remove(g,v):
    shift=lambda i:i-(i>v)
    return graph(g['n']-1,g['q'],[(shift(i),shift(j),r) for i,j,r in g['edges'] if v not in (i,j)],[(tuple(shift(i) for i in s),r) for s,r in g['factors'] if v not in s])
