from itertools import product
from schema import graph
def choices(q):
    return [None]+[[(a,b) for a,b in enumerate(f) if b>=0] for f in product(range(-1,q),repeat=q)]
def exploration():
    for q in (1,2,3):
        for slot in ((0,0),(0,1)):
            for r in choices(q):
                yield graph(1+slot[1],q,[] if r is None else [(*slot,r)])
    slots=list(product(range(2),repeat=2))
    for tables in product(choices(2),repeat=4):
        yield graph(2,2,[(i,j,r) for (i,j),r in zip(slots,tables) if r is not None])
    for mask in range(16):
        yield graph(2,2,[(0,1,[t for k,t in enumerate(slots) if mask>>k&1])])
