from schema import states,factors
def solutions(g):
    tests=factors(g)
    return [x for x in states(g) if all(tuple(x[i] for i in scope) in allowed for scope,allowed in tests)]
