from pathlib import Path as P
from resolver import Resolver,rows,digest,ROOT,R
import json,subprocess,hashlib,sys,zipfile,tempfile
from urllib.parse import unquote
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
def lines(p,seq):p.write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in seq),'utf8',newline='\n')
def check(v,message):
 if not v:raise ValueError(message)
def git(*args):return subprocess.check_output(['git',*args])
def pack(remote,out,summary=None):
 r=Resolver();m=r.manifest
 out.mkdir(exist_ok=True)
 commit=m['researchCommit']
 tree={l.split('\t')[1]:l.split()[2] for l in git('--git-dir='+str(remote),'ls-tree','-r',commit).decode().splitlines()}
 evidence=[]
 for k,o in r.objects.items():
  p=r.resolve(k,'archive')
  buf=(ROOT/p).read_bytes()
  check(tree[p]==hashlib.sha1(b'blob '+str(len(buf)).encode()+b'\0'+buf).hexdigest()==r.files[k]['blob'],p)
  evidence.append(dict(id=k,url=r.resolve(k,'github'),gitBlob=tree[p],offline=p,sha256=digest(ROOT/p)))
 lines(R/'resolved-targets.jsonl',evidence)
 for lang in ['de','en']:
  k='DOKU-'+lang
  p=r.resolve(k,'archive')
  m['documents'][lang]=dict(path=p,sha256=digest(ROOT/p))
 save(R/'release-manifest.json',m)
 meta=dict(title=m['title'],englishTitle=m['englishTitle'],creator='Amort, Marc',resourceType='Publication / Preprint',version=m['documentVersion'],language=['de','en'],
 description='Die Amort-const bestimmt im endlichen R-BT-Modell, welche minimalen Zeugenbestände eine Verbindung tragen. Ihre kanonische Stützenmatrix entsteht als kleinster Fixpunkt der Wegkomposition. Die Schrift unterscheidet die allgemeine Organisationsfrage von dieser konkreten Realisation. Sie führt die Bestimmung durch Einzelgrenzen, die rekursive Trennung und die Eigenbedeutung einer Relation auf die Bedingungen zurück, unter denen ein Weg besteht oder entfällt. Beweise und endliche Rechenprüfungen sind getrennt ausgewiesen. Eine universelle Übertragung auf natürliche Gefüge bleibt offen.',
 keywords=['Amort-const','relationale Gefüge','rekursive Differenzbestimmung','Stützenmatrix','Antiketten','Wegabschluss','Fixpunkt','Blockerdualität','relationale Provenienz'],
 publicationDate=None,license=None,githubRelease=None,doi=None,relatedIdentifiers=[{'relation':'research snapshot','identifier':m['repository']+'/tree/'+commit}],openApprovalFields=['publicationDate','license','githubRelease','doi','patent review','source clearance'],status='LOCAL_PRIVATE_CANDIDATE')
 save(R/'zenodo.json',meta)
 files={f['path'] for f in r.files.values()}
 files.update(['README.md','ac.py','.provenance/migration.jsonl','.provenance/inventory.jsonl'])
 for item in ('identity.json families.json ac_runtime.py additional-checks.json objects.jsonl execution.jsonl relations.jsonl status.jsonl formulas.jsonl proofs.jsonl references.jsonl resolver.py code.jsonl research.jsonl research-variants.jsonl subject-links.jsonl files.jsonl release-manifest.json zenodo.json g02-runs.jsonl resolved-targets.jsonl doku-evidence.json g02-acceptance.jsonl g02-reader.json build_pdf.py doku/de.tex doku/en.tex requirements-pdf.txt').split():files.add('.registry/'+item)
 for name in files:check(P(name).suffix not in ['.zip','.bundle','.exe'] and (ROOT/name).is_file(),name)
 payload={f:(ROOT/f).read_bytes() for f in files}
 if summary is not None:
  check(summary.suffix=='.pdf' and summary.name not in payload,'Summary filename')
  payload[summary.name]=summary.read_bytes()
 archive=out/m['archive']
 with zipfile.ZipFile(archive,'w',8) as z:
  checksums=''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n' for name,data in sorted(payload.items()))
  for name,data in sorted({**payload,'SHA256SUMS':checksums.encode('utf8')}.items()):
   z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as d:
  check(z.testzip() is None,'ZIP CRC')
  z.extractall(d)
  for name,data in payload.items():check(digest(P(d)/name)==hashlib.sha256(data).hexdigest(),name)
  check((P(d)/'SHA256SUMS').read_bytes()==checksums.encode('utf8'),'Checksum manifest')
  for lang,doc in m['documents'].items():
   for k in r.files:
    p=(P(d)/doc['path']).parent/unquote(r.resolve(k,'offline',lang))
    check(p.is_file() and p.resolve()==(P(d)/r.resolve(k,'archive')).resolve(),k)
  for cmd in [['validate'],['list'],['verify','AC-II-05']]:
   res=subprocess.run([sys.executable,'ac.py',*cmd],cwd=d,capture_output=True,check=True)
   if cmd==['list']:check(len(res.stdout.splitlines())==14,'list')
 result=dict(sha256=digest(archive),files=len(payload),targets=len(evidence),offlineResolutions=2*len(r.files),offlineCommands=['validate','list','verify AC-II-05'],source=commit)
 save(out/'archive-evidence.json',result)
 print(result)
if __name__=='__main__':pack(P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]) if len(sys.argv)>3 else None)
