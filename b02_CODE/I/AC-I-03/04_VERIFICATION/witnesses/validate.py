"""Validate persisted outputs and calibration separation, independently of summary totals."""
import json,itertools as it,hashlib
from pathlib import Path
import run
R=Path(__file__).resolve().parent
s=json.loads((R/'summary.json').read_text())
tr={run.fingerprint(g) for st,g in run.datasets() if st=='training'}
assert not any(run.fingerprint(g) in tr for st,g in run.datasets() if st=='holdout')
ns=[json.loads(l) for l in (R/'networks.jsonl').read_text().splitlines()]
rs=[json.loads(l) for l in (R/'results.jsonl').read_text().splitlines()]
assert len(ns)==len(rs)==sum(v['networks'] for v in s['summary'].values())
checks=0
for n,x in zip(ns,rs):
 assert n['name']==x['name']
 good={tuple(t) for t in x['solutions']};bad={tuple(t) for t in x['excluded_full_assignments']}
 assert not good&bad and good|bad==set(it.product(range(n['q']),repeat=n['n']))
 cs=[(c['scope'],{tuple(t) for t in c['allowed']}) for c in n['cs']]
 for w in good: assert all(tuple(w[i] for i in sc) in ts for sc,ts in cs)
 for w in bad: assert any(tuple(w[i] for i in sc) not in ts for sc,ts in cs)
 checks+=len(good)+len(bad)
assert s['protocol_sha256']==hashlib.sha256((R/'protocol.json').read_bytes()).hexdigest()
(R/'VALIDATION.json').write_text(json.dumps({'networks_verified':len(ns),'full_assignments_verified':checks,'training_holdout_fingerprint_overlap':0,'partition_disjoint_complete':True,'protocol_hash_matches':True},indent=2))
print('Validated',len(ns),'networks and',checks,'full assignments')
