from start import *
from generator import choices
from itertools import product
from collections import Counter
def main():
    graphs=[json.loads(l) for l in (DATA/'exploration.jsonl').open()]
    obs=[json.loads(l) for l in (DATA/'observations.jsonl').open()]
    # The contiguous four-slot block follows all single-slot suites.
    offset=sum(2*len(choices(q)) for q in (1,2,3))
    cases=obs[offset:offset+10000]
    counts=Counter();consistent=Counter();examples={};datasets=[]
    for i,digits in enumerate(product(range(10),repeat=4)):
        old=cases[i]
        for s,opt in enumerate(digits):
            if opt:continue
            u,v=divmod(s,2)
            for k,relation in enumerate(choices(2)[1:],1):
                j=i+k*10**(3-s);new=cases[j]
                assert [u,v,[list(t) for t in relation]] in graphs[offset+j]['edges']
                preserves_local=all(2*v+b in old['reach'][2*u+a] for a,b in relation)
                oldsol=old['clipping'][-1][1]
                preserves_global=all((x[u],x[v]) in relation for x in oldsol)
                assert preserves_local==(old['reach']==new['reach'])
                assert preserves_global==(oldsol==new['clipping'][-1][1])
                kind=('gleich' if preserves_local else 'erweitert')+'/'+('gleich' if preserves_global else 'beschnitten')
                counts[kind]+=1
                if oldsol:consistent[kind]+=1
                pair=[offset+i,offset+j]
                examples.setdefault(kind,pair)
                datasets.append([*pair,s,k,kind])
    dump(DATA/'addition_summary.json',dict(counts=counts,consistent_input=consistent,first=examples))
    with (DATA/'additions.jsonl').open('w') as f:
        for record in datasets:line(f,record)
    print(counts)
if __name__=='__main__':main()
