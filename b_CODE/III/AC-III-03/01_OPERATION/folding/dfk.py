"""D-FK 1.0. Exakte endliche Randprofile für binäre Werte, keine Fremdpakete."""
from dataclasses import dataclass
from itertools import product
from pathlib import Path
import json,sys

ZERO=frozenset()                     # kein Konflikt
ONE=frozenset([frozenset()])         # unbedingter Konflikt

def minimum(sets):
    out=set()
    for s in sorted(set(map(frozenset,sets)),key=len):
        if not any(t<=s for t in out):out.add(s)
    return frozenset(out)

def either(*families):
    return minimum(s for f in families for s in f)

def both(a,b):
    return minimum(x|y for x in a for y in b)

def blocker(family):
    b=ONE
    for s in family:b=both(b,minimum([{a} for a in s]))
    return b

def residual(family,active):
    return minimum(frozenset(s)-set(active) for s in family)

def triggered(family,active):
    return any(s<=set(active) for s in family)

def show(family):
    return sorted(map(sorted,family),key=lambda s:(len(s),s))

def words(n):
    return product((0,1),repeat=n)

@dataclass
class Profile:
    ports:tuple
    rows:dict

    @staticmethod
    def factor(ports,allowed,guard=()):
        """Die Ressourcennamen eines Guards werden gemeinsam benötigt."""
        p=tuple(ports)
        if len(set(p))!=len(p):raise ValueError("Anschlüsse müssen verschieden sein")
        ok=set(map(tuple,allowed))
        if not ok<=set(words(len(p))):raise ValueError("Unzulässige Tabellenzeile")
        guard=frozenset(guard)
        return Profile(p,{w:ZERO if w in ok else frozenset([guard]) for w in words(len(p))})

    def join(self,other):
        p=tuple(dict.fromkeys(self.ports+other.ports))
        i=[p.index(x) for x in self.ports]
        j=[p.index(x) for x in other.ports]
        return Profile(p,{w:either(self.rows[tuple(w[k] for k in i)],
                                 other.rows[tuple(w[k] for k in j)]) for w in words(len(p))})

    def keep(self,ports):
        p=tuple(ports)
        if len(set(p))!=len(p) or not set(p)<=set(self.ports):
            raise ValueError("Rand fehlt oder ist doppelt")
        indices=[self.ports.index(x) for x in p]
        out={w:ONE for w in words(len(p))}
        for w,c in self.rows.items():
            r=tuple(w[i] for i in indices)
            out[r]=both(out[r],c)
        return Profile(p,out)

    def possible(self,active):
        return sorted(w for w,h in self.rows.items() if not triggered(h,active))

    def export(self):
        return dict(ports=self.ports,conflicts={''.join(map(str,w)):show(h) for w,h in self.rows.items()})

    @staticmethod
    def restore(d):
        p=tuple(d['ports'])
        rows={tuple(map(int,k)):minimum(v) for k,v in d['conflicts'].items()}
        if set(rows)!=set(words(len(p))) or len(p)!=len(set(p)):
            raise ValueError("Profil unvollständig")
        return Profile(p,rows)

def fold(modules,ports):
    """Innere Namen erst nach letztem Auftreten entfernen. Die Aufrufer legen die Verkabelung fest."""
    modules=list(modules)
    head=Profile((),{():ZERO})
    for k,module in enumerate(modules):
        needed=set(ports)
        for other in modules[k+1:]:needed.update(other.ports)
        head=head.join(module)
        head=head.keep([v for v in head.ports if v in needed])
    return head.keep(ports)

def eq(x,y,*guard):
    return Profile.factor((x,y),[(0,0),(1,1)],guard)

def arrow(x,y,*guard):
    return Profile.factor((x,y),[(0,0),(0,1),(1,1)],guard)

def split_loss(factors,ports):
    """Gemeinsames Ergebnis, getrennte Existenzprüfung, minimale Ergänzung."""
    parts=list(factors)
    late=fold(parts,ports)
    early=fold([m.keep([x for x in m.ports if x in ports]) for m in parts],ports)
    delta=Profile(tuple(ports),{w:L-early.rows[w] for w,L in late.rows.items()})
    assert early.join(delta)==late
    return late,early,delta

def evaluate(d):
    # Gleiche Namen sind tatsächlich gemeinsam gebundene Variablen bzw. Ressourcen.
    factors=[Profile.restore(m) if 'conflicts' in m else
             Profile.factor(m['ports'],m['allowed'],m.get('guard',[])) for m in d['modules']]
    h,early,delta=split_loss(factors,d['ports'])
    a=set(d.get('active',[]))
    out=h.export()
    out["separate_conflicts"]=early.export()["conflicts"]
    out["delta"]=delta.export()["conflicts"]
    out["possible"]=[''.join(map(str,w)) for w in h.possible(a)]
    out["consistent"]=bool(out["possible"])
    out["remaining"]={k:show(residual(v,a)) for k,v in out['conflicts'].items()}
    out["withdrawals"]={k:show(blocker(minimum(s for s in map(frozenset,v) if s<=a))) for k,v in out['conflicts'].items()}
    return out

def demo():
    # Beweisbare Faltung. Das Zwischenprofil benötigt keine Variable m mehr.
    link=fold([eq("s","m","a"),eq("m","t","b")],["s","t"])
    packet=json.loads(json.dumps(link.export()))
    net=fold([Profile.restore(packet),eq("s","t","c")],["s","t"])
    h=net.rows[0,1]
    assert h==minimum([{'a','b'},{'c'}])
    print("Rand nach der ersten Faltung",json.dumps(packet))
    print("Stützen für s ~ t",show(h),"Minimale Entzüge",show(blocker(h)))
    # Separater Entwicklungsversuch. Lokale Aufnahme gilt nur für die bezeugte Richtung.
    sigma=set()
    for act in (set('a'),set('ab'),set('a')):
        states=net.possible(act)
        witness=[s for s in h if s<=act]
        if states and witness:
            sigma.update(("s=t",tuple(sorted(s))) for s in witness)
        valid=sorted(row for row in sigma if set(row[1])<=act)
        print("Aktiv",sorted(act),"Zeilen",states,"lokale Einträge",sorted(sigma),"gültig",valid)
    print("Die lokale Aufnahme ist eine explizite Annahme. Der Eintrag ist keine neue primitive Kante.")

if __name__=='__main__':
    if len(sys.argv)==1 or sys.argv[1]=='demo':demo()
    else:
        d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(json.dumps(evaluate(d),ensure_ascii=False,indent=2))
