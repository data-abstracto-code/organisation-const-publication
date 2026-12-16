import json
from itertools import product
def dependencies(records,keys):
    result={}
    for left,right in product(keys,repeat=2):
        seen={};witness=None
        for i,r in enumerate(records):
            # Schema available to every observation, compared within like domains.
            a=(r['n'],r['q'],json.dumps(r[left])); b=json.dumps(r[right])
            if a in seen and seen[a][0]!=b:
                witness=[seen[a][1],i];break
            seen.setdefault(a,(b,i))
        result[left+'>'+right]=witness
    return result
