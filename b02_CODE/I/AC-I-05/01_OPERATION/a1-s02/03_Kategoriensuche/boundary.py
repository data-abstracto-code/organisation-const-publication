from global_enumeration import solutions
from transformationen import remove
def boundary(g,sol):
    old=sorted({x[:-1] for x in sol})
    removed=sorted(solutions(remove(g,g['n']-1)))
    return [old,removed]
