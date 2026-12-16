from start import *
from itertools import product
from candidate_evaluation import extract
from collections import Counter
import hashlib
def main():
    m=json.load(open(REG/'matrix.json'));h=json.load(open(REG/'holdout_matrix.json'));restrict=json.load(open(REG/'restricted_matrix.json'))
    keys=['exist','self','reach','cores','clipping','recur','boundary','sym','joint']
    def table(mat):
        def cell(a,b):
            w=mat[a+'>'+b]
            return '·' if a==b else '✓' if w is None else '/'.join(map(str,w))
        return '\n'.join(['| Quelle / Ziel | '+' | '.join(keys)+' |','|'+'---|'*10]+['| '+a+' | '+' | '.join(cell(a,b) for b in keys)+' |' for a in keys])
    (REG/'kategorienmatrix.md').write_text('# Abhängigkeit bei bekanntem Schema (n,q)\n\nEine Zeile fragt, ob gleicher Quellwert gleichen Zielwert erzwingt. Zahlenpaare sind widerlegende Datensatz-IDs. ✓ bedeutet kein Gegenbeispiel in dieser Familie. Zwei scheiternde Richtungen belegen gegenseitige Nichtbestimmbarkeit, keine statistische Unabhängigkeit. Bijektive Gleichwertigkeit verlangt beide Richtungen.\n\n## Exploration\n\n'+table(m)+'\n\n## Grenzprüfung\n\n'+table(h)+'\n\n## Beschränkung auf Gleichheit/Verschiedenheit\n\n'+table(restrict['matrix'])+'\n\nHier sind IDs lokale Zeilenindizes der gefilterten Stichprobe ('+str(restrict['count'])+' Vorkommen, Code in controls.py). In predicate_matrix.json stehen für jedes geordnete Kategorienpaar zusätzlich die Anzahlen 00,01,10,11. Fehlende Schlüssel zählen als null. Eine Implikation wird durch 10 widerlegt. Die neun konkret operationalisierten Prädikate in dieser Reihenfolge sind Schnittstelle vorhanden, fixer Selbstwert, positiver Weg, zusammengesetzter Ausschlusskern am Träger 0, mindestens eine verbotene Belegung, Rückkehr, Unterschied bei Randlöschung, nichttriviale gemeinsame Zustandssymmetrie und gemeinsames Auftreten einer Lösung und eines Weges.\n')
    obs=[json.loads(l) for l in (DATA/'observations.jsonl').open()]; gs=[json.loads(l) for l in (DATA/'exploration.jsonl').open()]
    groups={};ans=None
    for g,r in zip(gs,obs):
        sol=r['clipping'][-1][1]
        if g['n']!=2 or g['q']!=2 or not sol or not all(t for i,j,t in g['edges']):continue
        key=(str(extract(g)),tuple((i,j) for i,j,t in g['edges']))
        for old,os in groups.get(key,[]):
            if os!=sol:
                weight=len(g['edges'])+sum(len(t) for i,j,t in g['edges']+old['edges'])
                if ans is None or weight<ans[0]:ans=weight,old,g,os,sol
        if not any(prev==sol for _,prev in groups.get(key,[])):groups.setdefault(key,[]).append((g,sol))
    dump(DATA/'same_slots_counterexample.json',ans)
    d=ROOT/'00_Grundlagen/repro'
    a=json.load(open(d/'NET01/results.json'))['all_holdout'];b=json.load(open(d/'NET02/results.json'))['suites']
    sums=lambda k:sum(v.get(k,0) for z,v in b.items() if z!='demonstration_cases')
    p=json.load(open(d/'PBE/summary.json'))['summary'];p=[v for k,v in p.items() if k.startswith('holdout')];s=json.load(open(d/'S01/log'))
    summary={'NET01':a,'NET02':{k:sums(k) for k in ['graphs','structural_path','ordered_pair_queries','global_inconsistent_queries','kstar_vs_global_mismatch']},'PBE':{k:sum(v[k] for v in p) for k in ['networks','queries','P_queries','P_mismatches','B_mismatches','E_mismatches']},'S01':s}
    assert a['queries']==8366 and sums('kstar_vs_global_mismatch')==3060 and summary['PBE']['queries']==84486
    dump(ROOT/'00_Grundlagen/vorreiterregister.json',summary)
if __name__=='__main__':main()
