"""Enumerate all binary candidate fields on the 3-dimensional cube."""
from itertools import product,combinations
from pathlib import Path
import json
if not __debug__: raise RuntimeError("Run without -O")
U=(1,2,4)
E=[(x,i) for x in range(8) for i in U if not x&i]
def run():
    # Build true realizable fields independently from all truth tables.
    ground=set()
    for f in product(range(2),repeat=8):
        if all(f[x]<=f[x+i] for x,i in E):
            ground.add((f[0],tuple(f[x+i]-f[x] for x,i in E)))
    candidates=set()
    closed=0
    for v in product(range(2),repeat=len(E)):
        p=dict(zip(E,v))
        if not all(p[x,i]+p[x+i,j]==p[x,j]+p[x+j,i] for i,j in combinations(U,2)
                   for x in range(8) if not x&(i+j)):continue
        closed+=1
        for a in range(2):
            if a+p[0,1]+p[1,2]+p[3,4]<=1:candidates.add((a,v))
    assert candidates==ground
    data={'fields':2**len(E),'closed':closed,'fields_with_initial_value':2**(len(E)+1),
          'realizable_with_initial_value':len(candidates)}
    out=json.dumps(data,sort_keys=True,indent=2)+'\n'
    print(out,end='')
    Path(__file__).with_name('quadrat.json').write_text(out,encoding='utf-8')
if __name__=='__main__':run()
