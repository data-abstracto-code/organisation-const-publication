from collections import deque
from schema import transitions
def runtime(g,seeds,reverse=False):
    """Finite observer expands each reached carrier/value once. Retains every attempted delivery."""
    edges=sorted(transitions(g),reverse=reverse)
    todo=deque(seeds)
    expanded=set()
    log=[]
    while todo:
        current=todo.pop() if reverse else todo.popleft()
        if current in expanded: continue
        expanded.add(current)
        for origin,target in edges:
            if origin==current:
                log.append((origin,target))
                todo.append(target)
    return expanded,log
def positive(g):
    return [sorted({target for _,target in runtime(g,[s])[1]}) for s in range(g['n']*g['q'])]
