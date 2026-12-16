"""Check finite blocker duality, including the empty support and the zero query."""
from itertools import combinations


def subsets(items):
    items = tuple(items)
    return {frozenset(group) for size in range(len(items) + 1) for group in combinations(items, size)}


def minimal(family):
    return {item for item in family if not any(other < item for other in family)}


def blocker(family, candidates):
    return minimal({candidate for candidate in candidates if all(candidate & item for item in family)})


def verify():
    universe = frozenset(range(3))
    candidates = subsets(universe)
    for family in subsets(candidates):
        if minimal(family) != family:
            continue
        cuts = blocker(family, candidates)
        assert blocker(cuts, candidates) == family
        for portion in candidates:
            positive = any(support <= portion for support in family)
            assert positive == (not any(cut <= universe - portion for cut in cuts))
        for chain in subsets(candidates):
            if all(a <= b or b <= a for a in chain for b in chain) and chain:
                assert any(h <= frozenset().union(*chain) for h in family) == any(
                    h <= member for h in family for member in chain
                )
                assert all(any(h <= member for h in family) for member in chain) == any(
                    h <= frozenset.intersection(*chain) for h in family
                )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with active assertions")
    verify()
    print("Finite blocker duality and chain preservation verified on all antichains of a three-point carrier.")
