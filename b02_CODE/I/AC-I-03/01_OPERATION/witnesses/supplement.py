"""Additional effect and dependency certificates; no candidate changes."""
import json,itertools as it
from pathlib import Path
from run import net,parity,reference,proj,minimal_cores,eliminate,path
R=Path(__file__).resolve().parent
# Shared initial condition: minimal proofs overlap, they are not disjoint paths.
g=net('shared_stem',5,2,[parity(0,1,0),parity(1,2,0),parity(2,4,1),parity(1,3,0),parity(3,4,1)],'effect')
sol=reference(g);base=proj(sol,(0,4));effects=[]
for i in range(len(g['cs'])):
 rows=reference({**g,'cs':[c for k,c in enumerate(g['cs']) if k!=i]})
 effects.append({'constraint':i,'new_AE_tuples':sorted(proj(rows,(0,4))-base)})
# Distinct literal parities, identical cycle invariant.
label_example={'before':{'AB':0,'BC':1,'AC':1},'flip_B':{'AB':1,'BC':0,'AC':1},'cycle_xor_before':0,'cycle_xor_after':0}
confusions={}
from collections import Counter
counter=Counter()
for rec in map(json.loads,(R/'results.jsonl').read_text().splitlines()):
 if rec['stage']=='holdout':
  for q in rec['queries']:
   if q['F']!=q['B']:counter[q['F']+' -> '+q['B']]+=1
# Query higher arity explicitly; B binary projection never stores this information.
hyper=[]
for n in range(3,7):
 for b in (0,1):
  cs=[(tuple(range(n)),frozenset(t for t in it.product(range(2),repeat=n) if sum(t)%2==b))]
  h=net('higher',n,2,cs,'hyper');rows=reference(h)
  assert eliminate(h,tuple(range(n)))==set(rows)
  r,bad,_=path(h)
  relaxed={x for x in it.product(range(2),repeat=n) if all((x[i],x[j]) in r[i,j] for i,j in it.combinations(range(n),2))}
  hyper.append({'n':n,'parity':b,'exact_allowed':len(rows),'binary_relaxation_allowed':len(relaxed),'wrongly_retained':len(relaxed-set(rows))})
output={'shared_stem_minimal_cores_for_A0_E0':minimal_cores(g,(0,4),(0,0)),'shared_stem_relaxation_effects':effects,'state_relabel':label_example,'B_confusions':dict(counter),'higher_arity_queries':hyper}
(R/'supplement.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
print(json.dumps(output,ensure_ascii=False,indent=2))
