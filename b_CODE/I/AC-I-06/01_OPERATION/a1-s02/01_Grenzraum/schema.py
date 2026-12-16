from itertools import product
def graph(n,q,edges=(),factors=()):
    return dict(n=n,q=q,edges=list(edges),factors=list(factors))
def transitions(g):
    q=g['q']
    return {(i*q+a,j*q+b) for i,j,relation in g['edges'] for a,b in relation}
def factors(g):
    return [(tuple(scope),set(map(tuple,rows))) for scope,rows in g['factors']]+[((i,j),set(map(tuple,rows))) for i,j,rows in g['edges']]
def states(g):
    return product(range(g['q']),repeat=g['n'])
