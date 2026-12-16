from classification import classify
def differentiate(k):
    blocks=k['blocks']
    part={x:i for i,row in enumerate(blocks) for x in row}
    order=[]
    for i in range(len(blocks)):
        todo=list(k['covers'][i]);seen=set()
        while todo:
            j=todo.pop()
            if j not in seen:
                seen.add(j);todo.extend(k['covers'][j])
        order.append(seen)
    return [[classify(a,b,x==y,len(blocks[a])>1 or a in k['loops'],order) for y,b in sorted(part.items())] for x,a in sorted(part.items())]
