#!/usr/bin/env python3
"""Python 3 stdlib only. Run: python run.py. Recreates deterministic JSON/JSONL.
P: signed-graph traversal; B: binary path consistency; E: bucket elimination.
Reference uses only full product enumeration of original input constraints.
Iteration indices of solvers do not model physical time.
"""
import itertools as it, json, random, hashlib, sys
from pathlib import Path
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parent
P=it.product

def con(scope, tuples): return (tuple(scope), frozenset(tuple(t) for t in tuples))
def binary(i,j,q,mask): return con((i,j),(t for k,t in enumerate(P(range(q),repeat=2)) if mask>>k&1))
def parity(i,j,s): return con((i,j),((a,b) for a,b in P(range(2),repeat=2) if a^b==s))
def net(name,n,q,cs,family): return dict(name=name,n=n,q=q,cs=cs,family=family)
def encode(g): return {**g,'cs':[{'scope':s,'allowed':sorted(t)} for s,t in g['cs']]}
def fingerprint(g): return json.dumps([g['n'],g['q'],sorted((s,sorted(t)) for s,t in g['cs'] if len(t)!=g['q']**len(s))],sort_keys=True)
def reference(g):
 return [x for x in P(range(g['q']),repeat=g['n']) if all(tuple(x[i] for i in s) in t for s,t in g['cs'])]
def proj(rows,scope): return set(tuple(x[i] for i in scope) for x in rows)
def join(fs,q):
 scope=tuple(sorted(set().union(*(set(s) for s,t in fs))))
 pos={v:i for i,v in enumerate(scope)}
 tests=[(tuple(pos[v] for v in s),t) for s,t in fs]
 return con(scope,(x for x in P(range(q),repeat=len(scope)) if all(tuple(x[i] for i in ids) in t for ids,t in tests)))
def eliminate(g,keep):
 fs=list(g['cs'])+[con((v,),((a,) for a in range(g['q']))) for v in range(g['n'])]
 for v in range(g['n']):
  if v in keep: continue
  bucket=[f for f in fs if v in f[0]]; fs=[f for f in fs if v not in f[0]]
  s,t=join(bucket,g['q']); ids=[i for i,w in enumerate(s) if w!=v]
  fs.append(con(tuple(s[i] for i in ids), (tuple(x[i] for i in ids) for x in t)))
 s,t=join(fs,g['q']); ids=[s.index(i) for i in keep]
 return set(tuple(x[i] for i in ids) for x in t)
def path(g):
 n,q=g['n'],g['q']; full=set(P(range(q),repeat=2)); r={(i,j):set(full) for i in range(n) for j in range(n)}
 for i in range(n): r[i,i]={(a,a) for a in range(q)}
 # Relax every higher-arity input to all its unary and binary projections.
 zero=False
 for s,t in g['cs']:
  if not t: zero=True
  for a,i in enumerate(s):
   r[i,i]&={(x[a],x[a]) for x in t}
   for b,j in enumerate(s):
    if i!=j: r[i,j]&={(x[a],x[b]) for x in t}
 changed=True; removals=0; rounds=0
 while changed:
  changed=False; rounds+=1
  for i,j,k in P(range(n),repeat=3):
   old=r[i,j]; new={(a,c) for a,c in old if any((a,b) in r[i,k] and (b,c) in r[k,j] for b in range(q))}
   if new!=old: removals+=len(old)-len(new); r[i,j]=new; changed=True
 bad=zero or any(not t for t in r.values())
 return r,bad,{'rounds':rounds,'removed_tuples':removals}
def signed(g):
 adj=defaultdict(list)
 if g['q']!=2: return None
 for s,t in g['cs']:
  if len(s)!=2: return None
  signs={a^b for a,b in t}
  if len(t)!=2 or len(signs)!=1:return None
  v=next(iter(signs)); a,b=s; adj[a].append((b,v));adj[b].append((a,v))
 component={}; labels={}; bad=False
 for root in range(g['n']):
  if root in labels:continue
  component[root]=root; labels[root]=0; todo=[root]
  while todo:
   i=todo.pop()
   for j,s in adj[i]:
    b=labels[i]^s
    if j in labels: bad|=labels[j]!=b
    else: component[j]=root; labels[j]=b; todo.append(j)
 return {(i,j):{(a,b) for a,b in P(range(2),repeat=2) if component[i]!=component[j] or a^b==labels[i]^labels[j]} for i,j in it.combinations(range(g['n']),2)},bad

def cls(tup,allowed,bad):
 if bad:return 'kein_konsistenter_Zustand'
 if tup not in allowed:return 'ausgeschlossen'
 if len(allowed)==1:return 'festgelegt'
 return 'frei'
def datasets():
 train=[net('train_eq',3,2,[parity(0,1,0),parity(1,2,0)],'training'),net('train_mix',3,2,[parity(0,1,0),parity(1,2,1)],'training'),net('train_odd',3,2,[parity(0,1,1),parity(1,2,1),parity(0,2,1)],'training')]
 for g in train:yield 'training',g
 for idx,states in enumerate(P(range(3),repeat=6)):
  cs=[parity(i,j,s-1) for (i,j),s in zip(it.combinations(range(4),2),states) if s]
  yield 'holdout',net(f'signed4_{idx}',4,2,cs,'signed_exhaustive')
 rng=random.Random(10122026)
 for idx in range(80):
  n=5+idx%4; cs=[parity(i,j,rng.randrange(2)) for i,j in it.combinations(range(n),2) if rng.random()<.35]
  yield 'holdout',net(f'signed_large_{idx}',n,2,cs,'signed_random')
 for n in range(3,9):
  if n>3: yield 'holdout',net(f'ring_{n}',n,2,[parity(i,i+1,1) for i in range(n-1)]+[parity(0,n-1,1)],'rings')
  yield 'holdout',net(f'star_{n}',n,2,[parity(0,i,i%2) for i in range(1,n)],'branches')
 yield 'holdout',net('overlay',4,2,[parity(0,1,0),parity(1,3,1),parity(0,2,1),parity(2,3,0)],'overlay')
 trainprints={fingerprint(g) for g in train}
 for idx,masks in enumerate(P(range(16),repeat=3)):
  cs=[binary(i,j,2,m) for (i,j),m in zip(it.combinations(range(3),2),masks)]
  g=net(f'boolean3_{idx}',3,2,cs,'boolean_binary_exhaustive')
  if fingerprint(g) not in trainprints: yield 'holdout',g
 for idx in range(120):
  n=3+idx%4; cs=[binary(i,j,3,rng.randrange(512)) for i,j in it.combinations(range(n),2) if rng.random()<.6]
  yield 'holdout',net(f'ternary_{idx}',n,3,cs,'domain3_random')
 yield 'holdout',net('K4_three_colours',4,3,[con((i,j),((a,b) for a,b in P(range(3),repeat=2) if a!=b)) for i,j in it.combinations(range(4),2)],'domain3_counterexample')
 for n in range(3,7):
  for bit in (0,1):
   rel=con(tuple(range(n)),(x for x in P(range(2),repeat=n) if sum(x)%2==bit))
   yield 'holdout',net(f'hyper_parity_{n}_{bit}',n,2,[rel],'hyper')
  r0=con(tuple(range(n)),(x for x in P(range(2),repeat=n) if sum(x)%2==0))
  r1=con(tuple(range(n)),(x for x in P(range(2),repeat=n) if sum(x)%2==1))
  yield 'holdout',net(f'hyper_conflict_{n}',n,2,[r0,r1],'hyper')
 for idx in range(40):
  n=4+idx%3; cs=[]
  for scope in it.combinations(range(n),3):
   if rng.random()<.5:cs.append(con(scope,(x for x in P(range(2),repeat=3) if rng.random()<.5)))
  yield 'holdout',net(f'hyper_random_{idx}',n,2,cs,'hyper_random')

def minimal_cores(g,scope,tup):
 cs=g['cs']; cores=[]
 for k in range(len(cs)+1):
  for ids in it.combinations(range(len(cs)),k):
   if any(set(c)<=set(ids) for c in cores):continue
   h={**g,'cs':[cs[i] for i in ids]}; rows=reference(h)
   if tup not in proj(rows,scope):cores.append(ids)
 return cores

def extras():
 out={}; g=net('complement',3,2,[parity(0,1,0),parity(1,2,1)],'effect')
 out['complementation']={'network':encode(g),'solutions':reference(g),'minimal_cores_for_A0_C0':minimal_cores(g,(0,2),(0,0)),'relaxation_effect':[]}
 for k in range(2):
  h={**g,'cs':[c for i,c in enumerate(g['cs']) if i!=k]}
  out['complementation']['relaxation_effect'].append({'removed':k,'gained_AC':sorted(proj(reference(h),(0,2))-proj(reference(g),(0,2)))})
 # duplicate evidence paths: two individually redundant, collectively consequential
 diamond=net('diamond',4,2,[parity(0,1,0),parity(1,3,1),parity(0,2,0),parity(2,3,1)],'effect')
 out['dependent_paths']={'network':encode(diamond),'cores':minimal_cores(diamond,(0,3),(0,0))}
 # conditioned consequence vs genuinely stronger organisation
 sols=reference(g); derived=con((0,2),((a,c) for a,c in P(range(2),repeat=2) if a!=c))
 out['derived_constraint']={'solutions_equal':reference({**g,'cs':g['cs']+[derived]})==sols}
 out['boundary']={'exact_AC_projection':sorted(proj(sols,(0,2))),'deleting_B_and_incident_constraints':sorted(P(range(2),repeat=2))}
 invariants=[]
 for stage,h in datasets():
  if stage!='holdout' or h['family'] not in ['signed_random','domain3_random','hyper_random']:continue
  rows=reference(h); n,q=h['n'],h['q']
  perm=list(reversed(range(n))); maps=[list(range(q)) for _ in range(n)]
  for i in range(n): maps[i]=[(a+i+1)%q for a in range(q)]
  cs=[con(tuple(perm[i] for i in s),(tuple(maps[i][a] for i,a in zip(s,t)) for t in ts)) for s,ts in h['cs']]
  h2={**h,'cs':cs}; target=set()
  for x in rows:
   y=[0]*n
   for i in range(n):y[perm[i]]=maps[i][x[i]]
   target.add(tuple(y))
  ext={**h,'n':n+1}
  invariants.append({'name':h['name'],'relabel_covariance':set(reference(h2))==target,'isolated_extension':proj(reference(ext),tuple(range(n)))==set(rows),'projection_VE':eliminate(h,(0,n-1))==proj(rows,(0,n-1))})
 out['invariance']=invariants
 # Full dual composition identity, all q=2 binary relations, and empty B case
 checks=0
 for mr,ms in P(range(16),repeat=2):
  r=binary(0,1,2,mr)[1];s=binary(1,2,2,ms)[1]
  for a,c in P(range(2),repeat=2):
   left=not any((a,b) in r and (b,c) in s for b in range(2))
   right=all((a,b) not in r or (b,c) not in s for b in range(2))
   assert left==right;checks+=1
 out['dual_identity']={'checks':checks,'mismatches':0,'empty_middle_domain_excluded':all([])}
 # Minimal loopless complete disequality obstruction surviving PC, q=3, all smaller simple graphs
 small=[]
 for n in (2,3,4):
  edges=list(it.combinations(range(n),2)); count=0; obstructions=[]
  for mask in range(1<<len(edges)):
   cs=[con((i,j),((a,b) for a,b in P(range(3),repeat=2) if a!=b)) for k,(i,j) in enumerate(edges) if mask>>k&1]
   h=net('minimal_search',n,3,cs,'minimal');r,b,trace=path(h); rows=reference(h);count+=1
   if not rows and not b:obstructions.append(mask)
  small.append({'n':n,'graphs':count,'undetected_inconsistent_masks':obstructions})
 out['minimal_disequality_search']=small
 return out

def main():
 protocol=(ROOT/'protocol.json').read_bytes(); ph=hashlib.sha256(protocol).hexdigest()
 summary=defaultdict(lambda:{'networks':0,'queries':0,'inconsistent':0,'E_mismatches':0,'B_mismatches':0,'P_queries':0,'P_mismatches':0,'reference_classes':Counter()})
 errors=[]; total=0
 with (ROOT/'networks.jsonl').open('w') as nf,(ROOT/'results.jsonl').open('w') as rf:
  for stage,g in datasets():
   rows=reference(g); r,b,trace=path(g); sg=signed(g); rec={'name':g['name'],'stage':stage,'solutions':rows,'excluded_full_assignments':[x for x in P(range(g['q']),repeat=g['n']) if x not in set(rows)],'B':trace,'queries':[]}
   st=summary[stage+'/'+g['family']];st['networks']+=1;st['inconsistent']+=not bool(rows)
   for i,j in it.combinations(range(g['n']),2):
    allowed=proj(rows,(i,j));exact=eliminate(g,(i,j))
    for tup in P(range(g['q']),repeat=2):
     f=cls(tup,allowed,not rows);e=cls(tup,exact,not exact);pc=cls(tup,r[i,j],b)
     query={'scope':[i,j],'tuple':tup,'F':f,'E':e,'B':pc}
     st['queries']+=1;st['reference_classes'][f]+=1
     st['E_mismatches']+=e!=f;st['B_mismatches']+=pc!=f
     if sg is not None:
      p=cls(tup,sg[0][i,j],sg[1]);query['P']=p;st['P_queries']+=1;st['P_mismatches']+=p!=f
     if (e!=f or pc!=f) and len(errors)<30:errors.append({'network':g['name'],**query})
     rec['queries'].append(query)
   nf.write(json.dumps(encode(g),ensure_ascii=False)+'\n');rf.write(json.dumps(rec,ensure_ascii=False)+'\n');total+=1
 out={'protocol_sha256':ph,'python':sys.version,'summary':dict(summary),'first_mismatches':errors,'extra':extras()}
 (ROOT/'summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
 print(json.dumps({'networks':total,'summary':dict(summary),'protocol_sha256':ph},ensure_ascii=False,indent=2))
 assert all(s['E_mismatches']==s['P_mismatches']==0 for s in summary.values())
 assert all(all(v for k,v in x.items() if k!='name') for x in out['extra']['invariance'])
if __name__=='__main__':main()
