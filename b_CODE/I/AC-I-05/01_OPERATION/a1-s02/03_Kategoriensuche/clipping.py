from itertools import combinations
def projections(g,sol):
    return [[list(s),sorted({tuple(x[i] for i in s) for x in sol})] for w in range(1,g['n']+1) for s in combinations(range(g['n']),w)]
