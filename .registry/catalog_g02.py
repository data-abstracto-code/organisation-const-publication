"""G02. Generate research, formula, file and operation catalogues from the pinned G01 inputs."""
from pathlib import Path as P
import ast, json, re, hashlib, subprocess, collections
from urllib.parse import quote
R=P('.registry')
def rows(name):return [json.loads(l) for l in P(str(name)+'.jsonl').read_text('utf8').splitlines()]
def write(name,data):P(str(name)+'.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in data),'utf8',newline='\n')
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
base='8a606c50dc33214870a542bbc94821ad2893f302'
O={x['id']:x for x in rows(R/'objects')}
E=rows(R/'execution')
I={x['objectId']:x for x in rows('.provenance/G02/inventory')}
D={x['subject']:x for x in O.values() if x['type']=='DEF'}
C='AC-II-05'
identity=json.loads((R/'identity.json').read_bytes())
identity.update(centralSubject=C,centralDefinition=C+'-DEF-001',centralFormula=C+'-FRM-001',scientificStates='DEFINITION PROVEN_THEOREM LEMMA DERIVATION EXPERIMENTAL_RESULT COUNTEREXAMPLE MODEL_ASSUMPTION OPEN_HYPOTHESIS POSSIBLE_APPLICATION'.split())
save(R/'identity.json',identity)
# Research links describe scope, not logical implications.
data="""R-BT|II-05 II-03 II-04 II-02|II-05-002|Kanonische Stützenmatrix|Canonical support matrix|Welche Voraussetzungen tragen einen Weg?|Antiketten für Alternativen und Verkettungen minimieren|Der kleinste Fixpunkt bewahrt alle minimalen Wegstützen.|The least fixed point retains all minimal path supports.
R-BT I|I-05|II-05-002|Zigzag|Zigzag|Was bleibt beim Bestandswechsel?|Einfügungen und Entnahmen vergleichen|Der Wechsel zeigt, welche Klassen eine Einschränkung überstehen.|Changing the carrier reveals which classes survive restriction.
R-BT II|II-01|II-05-002|Begriffsanalyse|Concept analysis|Was ist gemeinsam lesbar?|Sättigungen schneiden|Gemeinsam lesbare Seiten sind Vereinigungen ganzer Klassen.|Jointly readable sets are unions of entire classes.
R-BT III|I-06 II-02|II-05-002|Grenzen|Rough sets|Wie wird eine Klasse sichtbar?|Einzelgrenzen auswerten|Eine Einzelgrenze und ihr Bezugspunkt bestimmen die Klasse.|A singleton boundary and its point determine the class.
R-BT IV|II-03 II-04|II-05-002|Provenienz|Provenance|Wie werden Zeugen verknüpft?|Alternative und Produkt auswerten|Minimierung entfernt entbehrliche Voraussetzungen aus den Wegen.|Minimisation removes redundant prerequisites from paths.
R-BT V|II-05|II-05-002|Bestimmbarkeitsterm|Determinacy term|Welche Lösung ist ausgezeichnet?|Ab der leeren Matrix iterieren|Die nichtleeren Potenzen bestimmen den kleinsten Abschluss.|The nonempty powers determine the least closure.
NRN-NET|I-01 I-02 I-03|I-03-001|Relationale Ausgangsstellung|Relational starting point|Wann genügen lokale Bindungen?|Lokale und gemeinsame Lösungen vergleichen|Der Vergleich begründet die Frage nach simultanen Zeugen.|The comparison motivates the search for simultaneous witnesses.
NRN-NET-01|I-01 I-02|I-03-001|Parität|Parity|Wann setzt sich eine Übersetzung fort?|Binäre Wege komponieren|Parität liefert einen kontrollierbaren Fall der Wegkomposition.|Parity gives a test case for path composition.
NRN-NET-02|I-03 I-04|I-03-001|Partielle Übersetzung|Partial translation|Wann scheitert die gemeinsame Belegung?|Fortsetzungen und Projektionen vergleichen|Lokale Fortsetzung allein sichert keine gemeinsame Belegung.|Local continuation alone does not ensure a joint assignment.
PBE|I-03|I-03-001|Gemeinsame Zeugenschaft|Joint witnesses|Welche Projektionen sind realisierbar?|Belegungen eliminieren und enumerieren|Eine gemeinsame Ergänzung bindet die sichtbaren Antworten.|A joint extension binds the visible answers.
A1|II-01 I-06|I-05-001|Organisationsbestimmung|Organisational determination|Was bleibt bei wechselnder Auswertung?|Innere Bestimmung und Auswertung trennen|Das allgemeine Schema unterscheidet den Träger seiner Ordnung von der einzelnen Auswertung.|The general scheme distinguishes the underlying order from a single evaluation.
A1-S01|I-05|I-05-001|Affine Klassen|Affine classes|Welche Belegungen sind äquivalent?|Affine Normalformen prüfen|Affine Beispiele grenzen die Voraussetzungen gemeinsamer Klassen ein.|Affine examples test the assumptions behind joint classes.
A1-S02|II-01 I-03 I-05|I-05-001|Kandidatenprüfung|Candidate tests|Was unterscheidet konkurrierende Kriterien?|Getrennte Prüfmenge und Gegenbeispiele verwenden|Gegenproben trennen lokale Kriterien von simultaner Erfüllbarkeit.|Counterexamples separate local criteria from joint satisfiability.
A1-RD|III-01 III-02|III-02-001|Trennungstiefe|Separation depth|Wie viele Trennungen sind möglich?|Klassenbreite mit Paarungen vergleichen|Die Tiefe misst Trennbarkeit im freien Zweilesartenmodell.|Depth measures separability in the free two-reading model.
Grundgefüge II|II-06 II-03|II-06-001|Erhaltung und Endlichkeit|Preservation and finiteness|Wann bleibt eine positive Antwort erhalten?|Gerichtete Vereinigungen und absteigende Folgen prüfen|Endliche Zeugenschaft unterscheidet die beiden Grenzübergänge.|Finite witnesses distinguish two kinds of limit.
R-CE|II-07|II-07-001|Komplementierte Existenz|Complemented existence|Welche Entzüge verhindern jede Stütze?|Minimale Treffermengen bilden|Die Blockerdualität erschließt die Stützen aus den Entzügen.|Blocker duality recovers supports from minimal removals.
D-FK|III-03 III-01|III-03-001|Faltraumkaskade|Folding cascade|Welche Ordnung lässt sich zurückgewinnen?|Faltprofile und ihre Verluste vergleichen|Das Ausgangsgefüge gibt dem Differenzprofil seinen Bezug.|The initial structure supplies the reference for a difference profile.
R-BT P01|III-04|III-04-001|Rekonstruktion in P02|Reconstruction in P02|Wie wird die primitive Stellung geprüft?|Reproduktion in P02 lesen|P02 überliefert die Prüfung der Vorstufe. Ein eigenes P01-Original fehlt.|P02 preserves the earlier test. No separate P01 original is available.
P02|III-04|III-04-001|Primitive Stellung|Primitive position|Welche Bindungen sind wesentlich?|Entfernung einzelner Bindungen prüfen|Die primitive Stellung verbindet den Wegabschluss mit der Wirkung einzelner Relationen.|Primitive position relates closure to the effect of individual relations.
P03|III-04 III-05 III-06|III-05-001|Eigenbedeutung|Intrinsic significance|Wann passen Einzelwirkungen zusammen?|Ergänzungsquadrate und höhere Differenzen bilden|Verträgliche Wirkungen und Grundwert erschließen die Antwort.|Compatible effects and the initial value recover the answer.
COL|III-07|III-04-001|Anwendungsmöglichkeit|Possible application|Wann treffen zwei arithmetische Wege zusammen?|Endliche Differenzspuren vergleichen|Eine mögliche Anwendung prüft gemeinsame Endwerte. Die Vermutung bleibt offen.|A possible application tests common endpoints. The conjecture remains open."""
purposes="""Lokale Fortsetzung und globale Projektion
Gemeinsame Belegungen durch Enumeration und Elimination
Zusatzzeugnisse der Wirkung und Abhängigkeit
Gespeicherte Belegungen und Kalibrierung unabhängig prüfen
Lesbarkeit aller Teilbindungen vergleichen
Affine Normalformen und Unverträglichkeit testen
Referenzprojektionen für affine Fälle bilden
Binäre Parität gegen Enumeration prüfen
Historische NET-02-Kontrolle im A1-S02-Lauf
Historische PBE-Kontrolle im A1-S02-Lauf
Affine Kontrollfälle in A1-S02 ausführen
Referenzprojektion im S01-Kontrollpaket
Grenzfälle des Suchraums erzeugen
Zustände und Übergänge eines Graphen definieren
Träger aus dem Testgraphen entfernen
Gemeinsame Lösungen vollständig aufzählen
Erreichbare lokale Zustände fortschreiben
Zulässige Teilbelegungen projizieren
Referenzklassen der Erreichbarkeit bestimmen
Grenzen der Suchkategorien prüfen
Abhängigkeiten zwischen Kategorien bestimmen
Teilprojektionen erzeugen
Minimale Kerne der Komplementierung gewinnen
Fortsetzungszweige bestimmen
Existenz gemeinsamer Belegungen prüfen
Symmetrien unter Transformationen suchen
Wiederkehrende Zustände erkennen
Selbstbezug profilieren
Kandidatenmerkmale extrahieren
Differenzmuster klassifizieren
Kandidaten durch Differenzierung trennen
Ergänzende Fälle auswerten
Minimale Gegenbeispiele als Kontrollen suchen
Explorationsdaten durch Beobachtung gewinnen
Befunde aus Ergebnismatrizen ableiten
Festgelegte Kandidaten an zurückgehaltenen Fällen prüfen
Vergleichsmatrizen registrieren
Vorläufer und Kontrollserien erneut ausführen
Versuchsdaten initialisieren und serialisieren
Trennungstiefe gegen Breite prüfen
Minimale Wegstützen, Fixpunkt und Auswertungen prüfen
Faltprofile und Blocker berechnen
Mischungen von Profilen vergleichen
Grundversuche I bis IV auswerten
Stellungen im Faltprofil prüfen
Faltversuche unabhängig auf Gegenbeispiele prüfen
Faltversuche in leerem Verzeichnis reproduzieren
Spitzen und inverse Verzweigungen vergleichen
Verletzte Schnitte nachrechnen
Primitive Stellungen und ihre Stützenmatrix bestimmen
Kantenwirkungen in Graphen zählen
Monotone Funktionen und Graphen prüfen
Ergänzungsquadrate auswerten
Doppelblocker und Kettenerhaltung prüfen
Grundgefüge, Brücken, Wörter und Präfixe prüfen
Affine Restklassen und Faltungen berechnen
Endwerte und Steigungen direkt gegenrechnen""".splitlines()

assert len(purposes)==57
programs=[x for x in O.values() if x['path'].endswith('.py')]
jobs=dict(zip([x['id'] for x in programs],purposes,strict=True))
runs=[]
for f in sorted((R/'runs/G02').glob('*/run.json')):
 a=json.loads(f.read_bytes())
 for cmd in a['commands']:cmd['logSha256']=sha(f.parent/cmd['log'])
 runs.append(a)
if runs:write(R/'g02-runs',runs)
else:runs=rows(R/'g02-runs')
checks=json.loads((R/'additional-checks.json').read_bytes())
code=[]
for k,i in O.items():
 if not i['path'].startswith('b_CODE/'):continue
 pack=[a for a in E if k==a['id'] or any(f['objectId']==k for f in a['files'])]
 refs=[a['id'] for a in pack]
 files={f['objectId']:f['workspacePath'] for a in pack for f in a['files']}
 row=dict(id=k,researchId=I[k]['researchId'],subjectId=i['subject'],type=i['type'],format=P(i['path']).suffix[1:],path=i['path'],purpose=jobs.get(k,i['title']),configurationRefs=refs,originRefs=i.get('originRefs',[]),workspacePath=i.get('workspacePath'),verificationRefs=sorted({x for a in pack for x in a['verificationRefs']}),resultRefs=[x for x in files if O[x]['type'] in ['RES','CEX']],inputRefs=[x for x in files if O[x]['type'] in ['DAT','CFG']],comparedRefs=[f['objectId'] for a in pack for f in a['outputs']],formulaRefs=[],runRefs=[r['runId'] for r in runs if r['experiment'] in refs])
 row['bindings']=[dict(configuration=a['id'],workspacePath=f['workspacePath'],role='COMPARISON' if any(v['objectId']==k for v in a['outputs']) else 'WORKSPACE') for a in pack for f in a['files'] if f['objectId']==k]
 if k in jobs:
  tree=ast.parse(P(i['path']).read_bytes())
  funcs=[dict(name=n.name,start=n.lineno,end=n.end_lineno,arguments=ast.unparse(n.args)) for n in tree.body if isinstance(n,ast.FunctionDef)]
  imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.module}|{name.name for n in ast.walk(tree) if isinstance(n,ast.Import) for name in n.names}
  literals={n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)}
  direct=[x for x,p in files.items() if x!=k and (P(p).stem in imports or P(p).name in literals or p in literals)]
  entry=any(c[0]==f['workspacePath'] for a in pack for f in a['files'] if f['objectId']==k for c in a['commands']+checks.get(a['id'],[]))
  row.update(functions=funcs,imports=sorted(imports),directFileRefs=direct,assertions=sum(isinstance(n,ast.Assert) for n in ast.walk(tree)),verificationLevel='COMMAND' if entry else 'PACKAGE_ONLY',ioScope='contract; directFileRefs are static import or literal matches',lineRange=[1,len(P(i['path']).read_bytes().splitlines())])
  # Explicit mathematical scopes. Auxiliary code has no inferred formula.
  scope={'net01':['I-01','I-02'],'net02':['I-03','I-04'],'witnesses':['I-03'],'supports':['I-05','II-03','II-04','II-05'],'finite-blocker':['II-07'],'depth':['III-01','III-02'],'COL-08':['III-07'],'effects':['III-04','III-05','III-06']}.get(i['package'],[])
  if i['package']=='a1-s02' and P(i['path']).name in ['global_enumeration.py','relational_elimination.py']:scope=['I-03']
  if k=='AC-III-07-TST-001':scope=['III-07']
  if k in ['AC-I-03-COD-002','AC-I-03-TST-001']:scope=[]
  row['formulaRefs']=[f for s in scope for f in D['AC-'+s]['formulaRefs']]
  row['formulaScope']='Related mathematical question; no assertion of a general proof'
 code.append(row)
write(R/'code',code)
def doc(s):return json.loads(P(D[s]['path']).read_bytes())
research=[]
for l in data.splitlines():
 rid,subjects,src,title,en,q,method,contribution,eng=l.split('|')
 subjects=['AC-'+s for s in subjects.split()]
 source='AC-'+src.replace('-00','-SRC-00')
 related={'NRN-NET':['NRN-NET-01','NRN-NET-02','PBE'],'R-BT P01':['P02']}.get(rid,[rid])
 if rid.startswith('R-BT ' ) and rid!='R-BT P01':related=['R-BT']
 refs=[x for x in code if x['researchId'] in related and x['id'] in jobs]
 assert source in O
 research.append(dict(researchId=rid,originalIdentifiers=[rid]+[x for x in {'NRN-NET-01':['NET-01'],'NRN-NET-02':['NET-02'],'R-BT P01':['P01'],'COL':['COL-D0'+str(n) for n in range(1,7)]}.get(rid,[])],title=title,englishTitle=en,researchQuestion=q,initialAssumptions=[doc(s)['assumptions'] for s in subjects],method=method,mathematicalObjects=subjects,establishedResults=[] if rid=='COL' else [j for s in subjects for j in D[s]['proofRefs']],experimentalResults=sorted({j for x in refs for j in x['comparedRefs']}),openQuestions=['Allgemeine Konvergenz offen'] if rid=='COL' else [],contributionToConstant=contribution,englishContribution=eng,sourceReferences=[source,'AC-II-05-SRC-001'] if source!='AC-II-05-SRC-001' else [source],codeReferences=[x['id'] for x in refs],relation='POSSIBLE_APPLICATION' if rid=='COL' else 'REALISATION' if rid=='R-BT' else 'HISTORICAL_OR_METHODICAL',parent='P02' if rid=='COL' else None))
write(R/'research',research)
variants=[]
def variants_for(parent,names,labels,source):
 for name,label in zip(names,labels,strict=True):
  variants.append(dict(researchId=parent,originalId=name,title=label,source=source))
variants_for('R-BT',[f'P-0{n}' for n in range(1,6)],['Offene Parität','Intervall und Abtrennung','Alternative Brücken','Getrennte Klassen','Dritte Lesestelle'],'AC-II-05-SRC-002')
variants_for('Grundgefüge II',[f'P-0{n}' for n in range(1,8)],['Lesbarkeit','Brücken','Arithmetische Brücken','Wortwerte','Differenzwechsel','Präfixe','Partielle Funktionen'],'AC-III-07-TST-001')
variants_for('Grundgefüge II',['R-BT '+n for n in 'I II III IV V VI'.split()],['Kern','Endlichkeit','Collatz','Faltung','Konstellationen','Gesetz'],'AC-II-06-SRC-001')
variants_for('COL',['COL-D0'+str(n) for n in range(1,7)],['Historische Bereichsangabe, kein eigenständiges Paket']*6,'D0_SOURCES/00_QUELLENREGISTER.md')
variants_for('D-FK',list('ABCDEFGH'),['Grundversuch I','Grundversuch II','Grundversuch III','Grundversuch IV','Erweiterung','Dimension','Widerlegung und Schnitte','Spitzenbindungen'],'AC-III-03-SRC-001')
write(R/'research-variants',variants)
states={'THM':'PROVEN_THEOREM','PRF':'DERIVATION','CEX':'COUNTEREXAMPLE','RES':'EXPERIMENTAL_RESULT','HYP':'OPEN_HYPOTHESIS','DEF':'DEFINITION'}
derivations="""Binäre Werte durch die Parität der Kante verbinden.
Die Zwischengröße tritt zweimal auf und fällt modulo zwei fort.
Projektion bedeutet Existenz einer Ergänzung auf dem Restträger.
Jede Bedingung auf ihrem eigenen Träger auswerten und alle Urbilder schneiden.
Die Vereinigung beider eingeschränkten Äquivalenzen transitiv schließen.
Klassen auf beiden Seiten der Teilung schneiden.
Innere Bestimmung, Vergleichsraum und Auswertung auseinanderhalten. Gemeinsame Lesbarkeit verlangt Sättigung unter beiden Relationen.
Jede weitere Stelle derselben Klasse trifft die Gegenseite der Einermenge.
Von jeder positiven endlichen Stütze entbehrliche Elemente entfernen. Monotonie liefert die Umkehrung.
Bei Alternative die Familien vereinigen, bei Verkettung je zwei Stützen vereinigen. Danach echte Obermengen streichen.
Jeden Weg nach der ersten Bindung zerlegen. Iteration erzeugt die nichtleeren Potenzen. Die aktive Diagonale ermöglicht Verlängerung ohne neue Zeugen.
Eine endliche Stütze einer gerichteten Vereinigung liegt in einer gemeinsamen Stufe.
Ein Entzug verhindert genau dann jede positive Antwort, wenn er jede Stütze trifft. Zweimaliges Blockieren gewinnt die Antikette zurück.
Die im kleineren Bestand verlorenen Punkte durch Differenz der Abschlüsse isolieren. Bei Zwischenschritt die Verluste disjunkt zerlegen.
Freie Klassen entsprechen unabhängigen Paarungen. Im bipartiten Modell liefert der Paarungssatz die minimale Überdeckung.
Von der Ausgangsklasse genau die unter Einschränkung verlorenen Elemente entfernen.
Die Antwort vor und nach Hinzunahme vergleichen. Minimale Wechsel liefern Stützen, maximale Wechsel die dualen Entzüge.
Die Differenzoperatoren ausmultiplizieren. Jede Teilmenge hat das Vorzeichen der ausgelassenen Schritte.
Entlang eines Aufbauwegs teleskopieren. Vertauschung benachbarter Schritte liefert die Quadratbedingung.
Im geraden und ungeraden Zweig getrennt iterieren. Endwerte für denselben Parameter subtrahieren.""".splitlines()
steps=dict(zip(sorted(D),derivations,strict=True))
form=[]
for f in rows(R/'formulas'):
 i=O[f['id']];s=i['subject'];a=doc(s)
 proofs=D[s]['proofRefs']
 status='POSSIBLE_APPLICATION' if s=='AC-III-07' else 'DEFINITION' if s in ['AC-I-01','AC-I-04','AC-I-05','AC-I-06','AC-II-04'] or f['id'] in ['AC-II-03-FRM-001','AC-III-04-FRM-001','AC-III-04-FRM-002','AC-III-01-FRM-001','AC-II-05-FRM-001'] else 'DERIVATION'
 if s=='AC-II-01' and not f['id'].endswith('005'):status='MODEL_ASSUMPTION';proofs=[]
 form.append(dict(f,role=status,symbolism=f['expression'],assumptions=a['assumptions'],domain=a['domain'],derivation=steps[s],scope=a['statement'],theoremRefs=[j.replace('PRF','THM') for j in proofs],proofRefs=proofs,contextPage=a['sourcePage'],operationRefs=[x['id'] for x in code if f['id'] in x['formulaRefs']],relationToConstant=[r['contributionToConstant'] for r in research if s in r['mathematicalObjects']]))
write(R/'formulas',sorted(form,key=lambda f:(f['definition']!=C+'-DEF-001',f['role'],f['id'])))
write(R/'subject-links',[dict(objectId=k,subjectId=i['subject'],relation='BELONGS_TO',researchIds=[r['researchId'] for r in research if i['subject'] in r['mathematicalObjects']],scientificState=next((x['role'] for x in form if x['id']==k),states.get(i['type'],'SUPPORT'))) for k,i in O.items()])
