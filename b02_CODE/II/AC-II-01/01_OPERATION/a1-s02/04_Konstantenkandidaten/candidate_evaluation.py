from schema import transitions
def extract(g):
    """Tarjan components, then irredundant covers of the component order."""
    edges=transitions(g);count=g['n']*g['q']
    adj=[[] for _ in range(count)]
    for i,j in sorted(edges):adj[i].append(j)
    index={};low={};stack=[];active=set();blocks=[]
    def visit(i):
        low[i]=index[i]=len(index);stack.append(i);active.add(i)
        for j in adj[i]:
            if j not in index:
                visit(j);low[i]=min(low[i],low[j])
            elif j in active:low[i]=min(low[i],index[j])
        if low[i]==index[i]:
            block=[]
            while True:
                j=stack.pop();active.remove(j);block.append(j)
                if i==j:break
            blocks.append(sorted(block))
    for i in range(count):
        if i not in index:visit(i)
    blocks.sort()
    part={x:i for i,b in enumerate(blocks) for x in b}
    dag=[set() for _ in blocks]
    for i,j in edges:
        if part[i]!=part[j]:dag[part[i]].add(part[j])
    def above(i):
        found=set();todo=list(dag[i])
        while todo:
            j=todo.pop()
            if j not in found:
                found.add(j);todo.extend(dag[j])
        return found
    covers=[sorted(row-set().union(*(above(j) for j in row))) for row in dag]
    loops=[i for i,b in enumerate(blocks) if len(b)==1 and (b[0],b[0]) in edges]
    return dict(blocks=blocks,covers=covers,loops=loops)
