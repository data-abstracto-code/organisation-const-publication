from start import *
from generator import exploration
from local_runtime import positive
from global_enumeration import solutions
from existence import existence
from self_relation import self_profile
from continuation import branches
from complementation import cores
from clipping import projections
from recurrence import recurrence
from boundary import boundary
from invariance_search import symmetries
from category_relations import dependencies
def observe(g):
    reach=positive(g);sol=solutions(g)
    ker=cores(g)
    return dict(n=g['n'],q=g['q'],exist=existence(g),self=self_profile(g),reach=reach,cores=ker,
                clipping=projections(g,sol),recur=recurrence(reach),boundary=boundary(g,sol),sym=symmetries(g),
                joint=[reach,sol],multiplicity=branches(g,reach),overlaps=[[(a,b,a&b) for j,a in enumerate(group) for b in group[j+1:]] for group in ker])
def main():
    rows=[]
    with (DATA/'exploration.jsonl').open('w') as gf,(DATA/'observations.jsonl').open('w') as rf:
        for i,g in enumerate(exploration()):
            r=observe(g);rows.append(r);line(gf,dict(id=i,**g));line(rf,dict(id=i,**r))
    keys=['exist','self','reach','cores','clipping','recur','boundary','sym','joint']
    result=dependencies(rows,keys)
    dump(REG/'matrix.json',result)
    with (DATA/'counterexamples.jsonl').open('w') as out:
        for pair,w in result.items():
            if w:line(out,dict(direction=pair,exploration_ids=w))
    print(len(rows),{k:v for k,v in result.items() if k.startswith('reach>')})
if __name__=='__main__':main()
