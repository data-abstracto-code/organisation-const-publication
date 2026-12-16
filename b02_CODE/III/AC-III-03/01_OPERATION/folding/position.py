"""Alle Teilfamilien des Viererbeispiels mit identischem Zeugenraum."""
from itertools import product,combinations
from dfk import Profile,fold,show
import csv
keys="I II III IV".split()
xy=[('x','y'),('y','z'),('z','w'),('w','x')]
with open('C_Konjunktionen.csv','w',encoding='utf-8-sig',newline='') as f:
    q=csv.writer(f,delimiter=';')
    q.writerow(['Variante','Mittel','Anzahl gemeinsamer Zeugen','Zeugen xyzw','Minimale Konflikte'])
    for b in (1,0):
        mods=[Profile.factor(p,[(0,t),(1,1-t)],[keys[j]]) for j,(p,t) in enumerate(zip(xy,[0,0,0,b]))]
        for L in (1,2,3,4):
            for ids in combinations(range(4),L):
                ok=[''.join(map(str,v)) for v in product([0,1],repeat=4)
                    if all(v[i]^v[(i+1)%4]==(b if i==3 else 0) for i in ids)]
                rows=fold([mods[i] for i in ids],[]).rows[()]
                assert bool(ok)==(not rows)
                q.writerow(['Gegenprobe' if b else 'Kontrolle',','.join(keys[i] for i in ids),len(ok),' '.join(ok),show(rows)])
