"""Re-run all original and new experiments; use Python with assertions enabled."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parent
def run():
    if not __debug__:raise RuntimeError('Assertions must be enabled.')
    repro=ROOT/'00_Grundlagen/repro'
    for family,script in [('NET01','network_test.py'),('NET02','run.py'),('PBE','run.py'),('S01','pruefung.py')]:
        with (repro/family/'log').open('w') as log:
            subprocess.run([sys.executable,str(repro/family/script)],stdout=log,check=True)
    for script in ('explore.py','holdout.py','controls.py','additions.py','register.py','findings.py'):
        subprocess.run([sys.executable,str(ROOT/script)],check=True)
if __name__=='__main__':run()
