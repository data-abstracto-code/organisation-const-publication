"""Vergleiche Ergebnisse der neuen Versuche in einem leeren Verzeichnis."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,shutil,json,csv
base=Path(__file__).resolve().parent
def read(p):
    if p.suffix=='.json':
        return json.loads(p.read_bytes())
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter=';'))
with TemporaryDirectory() as work:
    t=Path(work)
    programs=['mittel.py','position.py','pruefung.py','mischung.py','spitzen.py']
    for f in programs+['dfk.py','beispiel.json']:shutil.copy2(base/f,t/f)
    def run(*cmd):
        return subprocess.run([sys.executable,'-E','-X','utf8',*cmd],
                              cwd=t,check=True,stdout=subprocess.PIPE).stdout
    for f in programs:
        run(f)
        print(f,'OK')
    run('dfk.py','demo')
    (t/'demo_ergebnis.json').write_bytes(run('dfk.py','beispiel.json'))
    for f in ['B_Ergebnis.json','C_Konjunktionen.csv','G_Ergebnis.json','G_Mischung.json','H_Ergebnis.json','demo_ergebnis.json']:
        if read(base/f)!=read(t/f):raise RuntimeError('Abweichung '+f)
        print(f,'OK')
