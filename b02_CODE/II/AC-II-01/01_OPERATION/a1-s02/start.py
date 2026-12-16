"""Shared module paths for the staged research scripts."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
for folder in sorted(ROOT.glob('[0-9][0-9]_*')):
    sys.path.insert(0,str(folder))
DATA=ROOT/'06_Versuchsdaten'
REG=ROOT/'07_Erkenntnisregister'
import json
def dump(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def line(file,value):
    file.write(json.dumps(value,separators=(',',':'),ensure_ascii=False)+'\n')
