"""Direkte Gegenrechnung ohne affine Baumrekursion. Mit python check.py nach extra.py ausführen."""
from pathlib import Path
from collections import Counter
import json
path=Path(__file__).resolve().parent/'data'
def direct(t):
    x=3*t+2;y=9*x+2;u=v=0
    for _ in range(20):
        u+=x&1;v+=y&1
        x=(3*x+1)>>1 if x&1 else x>>1
        y=(3*y+1)>>1 if y&1 else y>>1
    return x,y,3**(u+1),3**(v+3)
c=Counter()
data=(path/'collatz20.bin').read_bytes()
assert len(data)==1<<20
for t,b in enumerate(data):
    x,y,h,g=direct(t)
    a=3*t+2
    assert b==(0 if h!=g else 1 if x==y else 2)
    if b==1:
        c['equal']+=1
        c['base_higher']+=int(x>a)
        c['slope_higher']+=int(h>3*(1<<20))
        c['always_higher']+=int(x>a and h>=3*(1<<20))
        c['always_lower']+=int(x<a and h<=3*(1<<20))
        c['base_equal']+=int(x==a)
    if b==2:c['parallel']+=1
    if b==0 and (y-x)%(h-g)==0 and (y-x)//(h-g)>=0:
        c['isolated_root']+=1
        print('Einzeltreffer',t,(y-x)//(h-g),x,y,h,g)
print(c)
(path/'direct.json').write_text(json.dumps(c,indent=2,sort_keys=True)+'\n',encoding='utf8')
