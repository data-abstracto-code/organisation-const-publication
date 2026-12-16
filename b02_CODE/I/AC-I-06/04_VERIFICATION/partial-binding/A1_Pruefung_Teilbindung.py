from itertools import product, combinations
from collections import Counter

def subsets(xs):
    items = sorted(xs)
    for k in range(len(items)+1):
        for part in combinations(items, k):
            yield frozenset(part)

def classes(S):
    # Komponenten, dargestellt durch ihre Gesamtbelegungen
    parts = []
    for s in sorted(S):
        hits = [b for b in parts if any(
                s[0] == t[0] or s[1] == t[1] for t in b)]
        parts = [b for b in parts if b not in hits]
        parts.append(frozenset([s]).union(*hits))
    return parts

def readable(S, i):
    return {frozenset(s for s in S if s[i] in a)
            for a in subsets({s[i] for s in S})}

def check():
    n = Counter()
    for S in subsets(product(range(2), repeat=3)):
        if not S:
            continue
        n['S'] += 1
        Q = classes(S)
        both = readable(S, 0) & readable(S, 1)
        assert both == {frozenset().union(*v)
                        for v in subsets(Q)}
        for T in subsets(S):
            if not T:
                continue
            n['T'] += 1
            split = any(sum(c <= b for c in classes(T)) > 1
                        for b in Q)
            old = {f & T for f in both}
            new = readable(T, 0) & readable(T, 1)
            assert old <= new and split == (old < new)
            assert not (T in both and split)
            n['split'] += split
        Z = {s[2] for s in S}
        predicates = list(product(range(2), repeat=2))
        for p,q in product(predicates, repeat=2):
            bad = {z for a,b,z in S if p[a] != q[b]}
            H = Z - bad
            for J in subsets(Z):
                n['J'] += 1
                chosen = [(p[a], q[b]) for a,b,z in S if z in J]
                assert (J <= H) == all(x == y for x,y in chosen)
    print(dict(n))

if __name__ == '__main__':
    check()
