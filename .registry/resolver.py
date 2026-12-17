"""Resolve stable object IDs to the exact research snapshot and the offline tree."""
import json, hashlib, os, subprocess, ast
from pathlib import Path
from urllib.parse import quote
PUBLIC_REPO = 'https://github.com/data-abstracto-code/organisation-const-publication'
PUBLIC_SOURCE_COMMIT = 'fd3bb0e2a57729dabec0df99a179d213b57a9b2a'

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.registry'
def rows(p):return [json.loads(l) for l in p.read_text('utf8').splitlines() if l]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def generate():
    base='8a606c50dc33214870a542bbc94821ad2893f302'
    inventory={i['objectId']:i for i in rows(ROOT/'.provenance/G02/inventory.jsonl')}
    files=[]
    for o in rows(R/'objects.jsonl'):
        i=inventory[o['id']]
        assert i['currentPath']==o['path'] and digest(ROOT/o['path'])==i['sha256']
        link={'id':o['id'],'fileId':i['fileId'],'path':o['path'],'sha256':i['sha256'],'blob':i['gitBlob']}
        if o['path'].endswith('.py'):
            nodes=[n for n in ast.parse((ROOT/o['path']).read_bytes()).body if isinstance(n,ast.FunctionDef)]
            fn=next((n for n in nodes if n.name in ['kernel','fold','observe','check','predict','direct','arithmetic','verify','partition','matrix']),None)
            if fn:link.update(lines=[fn.lineno,fn.end_lineno],function=fn.name)
            else:link['lines']=[1,len((ROOT/o['path']).read_bytes().splitlines())]
        files.append(link)
    for lang,p in [('de','a01_DOKU/Amort-const.pdf'),('en','.language/en/Amort-const.pdf')]:
        files.append(dict(id='DOKU-'+lang,fileId='DOC-'+lang,path=p))
    (R/'files.jsonl').write_text(''.join(json.dumps(f)+'\n' for f in files),'utf8',newline='\n')
    manifest=dict(title='Amort-const — Konstante der natürlichen Ordnung',englishTitle='Amort-const — Constant of Natural Order',
        researchCommit=base,repository='https://github.com/data-abstracto-code/Amort-const',
        documentVersion='G02.20261216-rc1',centralSubject='AC-II-05',archive='organisation-const.zip',
        archiveStatus='LOCAL_PRIVATE_CANDIDATE',zenodoDraft='25302291',targetDraftVersion='G02.20261216-rc1',
        doi=None,license=None,release=None,publicationDate=None,access='PRIVATE_REVIEW_REQUIRED',
        researchFiles={f['fileId']:f['blob'] for f in files if 'blob' in f},documents={})
    (R/'release-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')

class Resolver:
    def __init__(self):
        self.manifest=json.loads((R/'release-manifest.json').read_bytes())
        self.files={i['id']:i for i in rows(R/'files.jsonl')}
        self.objects={i['id']:i for i in rows(R/'objects.jsonl')}
    def resolve(self,key,mode='offline',lang='de'):
        f=self.files[key]
        if key in self.objects:
            assert self.objects[key]['path']==f['path']
            assert self.manifest['researchFiles'][f['fileId']]==f['blob']
        path=ROOT/f['path']
        if mode=='offline':
            src=ROOT/self.files['DOKU-'+lang]['path']
            return quote(Path(os.path.relpath(path,src.parent)).as_posix(),safe='/.-_')
        if mode=='archive':return f['path']
        if mode=='github':
            ref = 'main' if key in ('DOKU-de', 'DOKU-en') else PUBLIC_SOURCE_COMMIT
            url=PUBLIC_REPO+'/blob/'+ref+'/'+quote(f['path'])
            if 'lines' in f:url+='#L%d-L%d'%tuple(f['lines'])
            return url
        raise ValueError(mode)
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--generate']:generate()
    else:
        r=Resolver()
        print(r.resolve(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else 'archive'))
