#!/usr/bin/env python3
"""NRN-NET-02; fixed pre-test rules, Python stdlib only. Run: python3 run.py"""
import itertools, json, collections
from pathlib import Path

B=(0,1)
# Absent edge is None. A present partial function has up to one image per input.
FUNCS=[frozenset((x,y) for x,y in enumerate(f) if y is not None)
       for f in itertools.product((None,0,1), repeat=2)]
CHOICES=[None]+FUNCS
I=frozenset({(0,0),(1,1)}); N=frozenset({(0,1),(1,0)})

def local(n,edges,s):
    # Model-level implementation, not a claim about a particular n-R-n implementation.
    # Each source state is an independent initial event; co-present states are retained.
    reach=[set() for _ in range(n)]
    todo=collections.deque((s,x,x) for x in B)
    while todo:
        v,x,origin=todo.popleft()
        if (origin,x) in reach[v]: continue
        reach[v].add((origin,x))
        for (u,w),r in edges.items():
            if u==v:
                for a,b in r:
                    if a==x: todo.append((w,b,origin))
    return reach

def kstar(n,edges):
    # Independent Boolean-matrix transitive closure over (vertex,state).
    # Fixed observation operation: relational union and composition; no global solutions.
    size=2*n
    M=[[False]*size for _ in range(size)]
    T=[[False]*n for _ in range(n)]
    for i in range(size): M[i][i]=True
    for i in range(n): T[i][i]=True
    for (u,v),r in edges.items():
        T[u][v]=True
        for a,b in r: M[2*u+a][2*v+b]=True
    for k in range(size):
        for i in range(size):
            if M[i][k]:
                for j in range(size): M[i][j] |= M[k][j]
    for k in range(n):
        for i in range(n):
            if T[i][k]:
                for j in range(n): T[i][j] |= T[k][j]
    return [[{(a,b) for a,b in itertools.product(B,repeat=2) if M[2*i+a][2*j+b]}
             if T[i][j] else None for j in range(n)] for i in range(n)]

def global_solutions(n,edges):
    return [x for x in itertools.product(B,repeat=n)
            if all((x[u],x[v]) in r for (u,v),r in edges.items())]

def desc(n,edges,i,j,L,K,G):
    return {'nodes':n,'edges':[{'from':u,'to':v,'relation':[list(z) for z in sorted(r)]}
                               for (u,v),r in sorted(edges.items())],
            'query':[i,j],'local_pairs':[list(p) for p in sorted(L)],
            'kstar_pairs': None if K is None else [list(p) for p in sorted(K)],
            'global_solutions':[list(x) for x in G],
            'global_pairs':[list(p) for p in sorted({(x[i],x[j]) for x in G})]}

def rank(d):
    return (d['nodes'],len(d['edges']),json.dumps(d['edges'],sort_keys=True),d['query'])

def run():
    assert {(a,b) for a in B for b in B if (a,b) in I} == {(a,b) for a in B for b in B if (a^b)==0}
    assert {(a,b) for a in B for b in B if (a,b) in N} == {(a,b) for a in B for b in B if (a^b)==1}
    # frozen candidate verified on N then N and a partial acceptance {(0,0)}
    compose=lambda A,C:frozenset((a,c) for a,b in A for b2,c in C if b==b2)
    assert compose(N,N)==I
    assert compose(compose(N,N),frozenset({(0,0)}))==frozenset({(0,0)})
    stats={}; examples={}; named={}
    def example(key,d):
        if key not in examples or rank(d)<rank(examples[key]): examples[key]=d
    def test(name,n,edges,tag=None):
        st=stats.setdefault(name,collections.Counter())
        L=[local(n,edges,i) for i in range(n)]; K=kstar(n,edges); G=global_solutions(n,edges)
        st['graphs']+=1;st['assignments_examined']+=2**n
        st['consistent_graphs' if G else 'inconsistent_graphs']+=1
        st['valid_assignments']+=len(G)
        for i in range(n):
            for j in range(n):
                if i==j: continue
                lp=L[i][j]; kp=K[i][j]; gp={(x[i],x[j]) for x in G}
                st['ordered_pair_queries']+=1
                st['local_no_reach' if not lp else 'local_reached']+=1
                st['no_structural_path' if kp is None else 'structural_path']+=1
                if any({b for a,b in lp if a==x}=={0,1} for x in B): st['local_copresent_same_origin']+=1
                if {b for a,b in lp}=={0,1}: st['local_copresent_any_origin']+=1
                # Reachability independently cross-checked whenever path exists.
                if kp is not None and lp!=kp:
                    st['local_vs_kstar_mismatch']+=1;example('local_vs_kstar',desc(n,edges,i,j,lp,kp,G))
                if kp is None and lp: raise AssertionError('reach without structural path')
                if not G:
                    st['global_inconsistent_queries']+=1
                    example('global_inconsistent',desc(n,edges,i,j,lp,kp,G))
                    if lp: example('local_reach_global_inconsistent',desc(n,edges,i,j,lp,kp,G))
                    continue
                st['global_fixed' if len(gp)==1 else 'global_free']+=1
                st['global_possible_pair_statements']+=len(gp)
                st['global_excluded_pair_statements']+=4-len(gp)
                # Conservative prediction: no structural path means unknown/all pairs.
                pred=kp if kp is not None else set(itertools.product(B,repeat=2))
                if pred!=gp:
                    st['kstar_vs_global_mismatch']+=1
                    example('kstar_vs_global',desc(n,edges,i,j,lp,kp,G))
                if gp-pred:
                    st['kstar_unsound_exclusion_queries']+=1
                    example('kstar_unsound_exclusion',desc(n,edges,i,j,lp,kp,G))
                if pred-gp:
                    st['kstar_overprediction_queries']+=1
                    example('kstar_overprediction',desc(n,edges,i,j,lp,kp,G))
                if not lp and gp: example('no_local_reach_but_global_possible',desc(n,edges,i,j,lp,kp,G))
                if kp is not None and not lp and gp: example('connected_no_reach_but_global_possible',desc(n,edges,i,j,lp,kp,G))
                if kp is not None and pred-gp: example('connected_kstar_overprediction',desc(n,edges,i,j,lp,kp,G))
                for a in B:
                    if not any(x==a for x,b in lp):
                        st['local_no_reach_source_events']+=1
                        if any(sol[i]==a for sol in G):
                            st['unreached_source_globally_possible']+=1
                            example('source_not_reached_but_globally_possible',desc(n,edges,i,j,lp,kp,G))
        if tag:
            named[tag]={'nodes':n,'edges':[{'from':u,'to':v,'relation':[list(z) for z in sorted(r)]} for (u,v),r in sorted(edges.items())],
                        'global_solutions':[list(x) for x in G],
                        'queries':[{ 'query':[i,j], 'local_pairs':[list(p) for p in sorted(L[i][j])],
                          'kstar_pairs':None if K[i][j] is None else [list(p) for p in sorted(K[i][j])],
                          'global_pairs':[list(p) for p in sorted({(x[i],x[j]) for x in G})] if G else None}
                          for i in range(n) for j in range(n) if i!=j]}
    # All directed topologies on two nodes, loops included; 10 choices per edge.
    slots=[(0,0),(0,1),(1,0),(1,1)]
    for values in itertools.product(CHOICES,repeat=len(slots)):
        test('all_2_nodes',2,{e:r for e,r in zip(slots,values) if r is not None})
    for slots,name in [([(0,1),(1,2)],'directed_3_chain'), ([(0,1),(1,2),(2,0)],'directed_3_cycle')]:
        for values in itertools.product(CHOICES,repeat=len(slots)):
            test(name,3,{e:r for e,r in zip(slots,values) if r is not None})
    cases={
      'missing_edge':(2,{}),
      'undefined_input':(2,{(0,1):frozenset({(0,0)})}),
      'chain_partial':(3,{(0,1):N,(1,2):frozenset({(0,0)})}),
      'odd_negative_cycle':(3,{(0,1):N,(1,2):N,(2,0):N}),
      'parallel_constraints_cycle':(3,{(0,1):I,(1,2):I,(2,0):N}),
      'edge_blocked_by_cycle':(2,{(0,1):I,(1,0):frozenset({(0,0)})}),
      'global_inconsistent_disconnected':(3,{(0,1):I,(2,2):N}),
      'reverse_constraint':(2,{(1,0):frozenset({(0,0)})}),
    }
    for tag,(n,edges) in cases.items():test('demonstration_cases',n,edges,tag)
    result={'metadata':{'states':[0,1],'present_edge_relation_class':'partial deterministic functions (including empty); edge absence separate',
       'candidate':'directed union of relational compositions of all finite walks; structural absence is unknown',
       'local':'independent source-seeded event reachability; not arc consistency; no global filtering',
       'global':'every present directed edge constrains a shared global assignment',
       'fixed_definition':'one possible ordered state pair','free_definition':'at least two possible ordered state pairs',
       'copresent_definition':'at destination both states reachable, same source origin; additional any-origin count reported',
       'note':'suite totals count graph occurrences, not distinct isomorphism classes; inconsistent queries excluded from global fixed/free/excluded'},
       'suites':{k:dict(v) for k,v in stats.items()},'examples_minimized_within_enumerated_suites':examples,'named_cases':named}
    Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result['suites'],indent=2))
    print(json.dumps(examples,indent=2))
if __name__=='__main__':run()
