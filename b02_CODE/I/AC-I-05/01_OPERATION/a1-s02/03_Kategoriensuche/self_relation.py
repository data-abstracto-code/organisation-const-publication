def self_profile(g):
    return [(i,sorted(a for a,b in r if a==b),sorted({(a,c) for a,b in r for d,c in r if b==d})) for i,j,r in g['edges'] if i==j]
