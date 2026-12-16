"""G. Negativtests und unabhängige Vollprüfung, kein Import der Grundversuche."""
import json, random
from itertools import product, permutations, combinations
from pathlib import Path
from collections import Counter
import dfk as d

def powerset(it):
    v=tuple(it)
    return [frozenset(s) for i in range(len(v)+1) for s in combinations(v,i)]

def reference(raw,ports,T):
    names=sorted(set(x for r,_,_ in raw for x in r))
    keep=set()
    for vals in product([0,1],repeat=len(names)):
        env=dict(zip(names,vals))
        if all(not set(guard)<=T or tuple(env[i] for i in scope) in rows for scope,rows,guard in raw):
            keep.add(tuple(env[i] for i in ports))
    return keep

def module(raw):
    return [d.Profile.factor(*m) for m in raw]

def inspect(raw,ports,U,rng,totals):
    # Die Referenz kennt weder Stützen noch Zwischenprofile.
    modules=module(raw)
    h,early,delta=d.split_loss(modules,ports)
    other=modules[:];rng.shuffle(other)
    assert d.fold(other,ports)==h
    assert d.Profile.restore(json.loads(json.dumps(h.export())))==h
    Ts=powerset(U)
    allowed={t:reference(raw,ports,t) for t in Ts}
    for t,ok in allowed.items():
        assert set(h.possible(t))==ok
        local=[(tuple(x for x in ports if x in m[0]),m) for m in raw]
        known=[(tuple(ports.index(x) for x in q),reference([m],q,t)) for q,m in local]
        sep={v for v in product([0,1],repeat=len(ports)) if all(tuple(v[k] for k in q) in A for q,A in known)}
        assert set(early.possible(t))==sep
        assert ok==sep.intersection(delta.possible(t))
        totals["Bestandsvergleiche"]+=1
        totals['leere_Antwort']+=int(not ok)
    for w,proofs in h.rows.items():
        blocks=d.blocker(proofs)
        # Extraktion aus dem echten Belegungswürfel ohne Antikettenoperation.
        ref={t for t in Ts if w not in allowed[t] and all(w in allowed[t-{a}] for a in t)}
        neg={t for t in Ts if w in allowed[U-t] and all(w not in allowed[U-(t-{a})] for a in t)}
        assert proofs==ref and blocks==neg
        totals["Stuetze_und_Blocker"]+=1
        for t in Ts:
            assert d.blocker(d.residual(proofs,t))=={b for b in neg if not b&t}
            totals['Restpruefungen']+=1

def counterexamples():
    # Getrennte Projektion lässt den verborgenen gemeinsamen Eingang verschwinden.
    a=d.eq("x","z","a")
    b=d.Profile.factor(("z","y"),[(1,0),(0,1)],["a"])
    both=d.fold([a,b],["x","y"])
    wrong=d.fold([a.keep(["x"]),b.keep(["y"])],["x","y"])
    assert len(both.possible({'a'}))==2 and len(wrong.possible({'a'}))==4
    # Verbotene Addition einer zwingenden Vorbedingung. Bei mehr Ressourcen wird mehr erlaubt.
    logic=lambda t:"x" not in t
    assert logic(set()) and not logic({"x"})
    # Gleiche Paarprojektionen trotz verschiedener ternärer Gesamtwirkung.
    P=d.Profile.factor("xyz",[v for v in product([0,1],repeat=3) if sum(v)%2==0])
    Q=d.Profile.factor("xyz",product([0,1],repeat=3))
    assert P!=Q and all(P.keep(e)==Q.keep(e) for e in combinations("xyz",2))
    # Richtungsfehler
    assert d.arrow("s","t").possible([])==[(0,0),(0,1),(1,1)]
    # Konstante globale Unmöglichkeit impliziert jede Gleichheit nur vakuos.
    assert not d.fold([d.eq("s","t"),d.Profile.factor("st",[(0,1),(1,0)])],"st").possible([])
    # Unendlicher Fall nur als endliche Ausschnitte.
    for n in range(1,33):
        h=d.minimum([{j} for j in range(n)])
        assert len(d.blocker(h))==1 and len(next(iter(d.blocker(h))))==n
    ex=json.loads(Path("beispiel.json").read_text())
    out=d.evaluate(ex)
    assert out["withdrawals"]["01"]==[["a"],["b"]] and out["remaining"]["10"]==[[]]
    assert out["possible"]==["00","11"]

def main():
    rng=random.Random(12122026)
    totals=Counter()
    for i in range(360):
        raw=[]
        n=5+i%2;U=frozenset("abcde")
        vals="uvwxyz"[:n]
        for j in range(5+i%4):
            port=tuple(rng.sample(vals,rng.randint(1,3)))
            if i%3==0:
                port=tuple(rng.sample(vals,2))
                rows=[(0,0),(1,1)]+([(0,1)] if j%2 else [])
            else:
                rows=[w for w in product([0,1],repeat=len(port)) if rng.randrange(3)]
            guard=rng.sample(sorted(U),rng.choice((0,1,1,2)))
            raw.append((port,rows,guard))
        ports=tuple(rng.sample(sorted(set(t for m,_,_ in raw for t in m)),min(i%4,len(set(t for m,_,_ in raw for t in m)))))
        inspect(raw,ports,U,rng,totals)
    totals["Netze"]=360
    # Vollständige gerichtete Erreichbarkeit mit fehlenden Kanten, unabhängig per Pfadsuche.
    for mask in range(4096):
        E=[e for j,e in enumerate(permutations("pqrs",2)) if mask>>j&1]
        h=d.fold([d.Profile.factor((i,),[(0,),(1,)]) for i in "pqrs"]+[d.arrow(*e) for e in E],"ps")
        reach={'p'}
        for _ in range(3):reach.update({b for a,b in E if a in reach})
        assert ('s' in reach)==((1,0) not in h.possible([]))
    totals['gerichtet']=4096
    counterexamples()
    totals['Abweichungen']=0
    Path("G_Ergebnis.json").write_text(json.dumps(totals,indent=2)+"\n")
    print(totals)

if __name__=="__main__":main()
