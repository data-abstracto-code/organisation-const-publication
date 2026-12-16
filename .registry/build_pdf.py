
"""Build both editions from the maintained TeX prose and the live AC registry."""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / ".registry"


TERMS = {
    "de": ("Konstante der natürlichen Ordnung", "Über die Findung der relationalen Ordnung\\\\ und die Rekursivität ihrer Differenzbestimmung",
           "Mathematische Grundlegung", "Private Forschungsfassung", "Vollständiges Forschungs- und Rechenregister", "Historische Beweisabhandlung",
           "Der Beweisanhang erhält die deutsche Originalfassung AC-PP-001 v0.5. Die Registereinträge führen zur jeweils einschlägigen Seite.",
           "Definition", "Quellen", "Code und Prüfung", "Ergebnisse", "Herkunft"),
    "en": ("Constant of Natural Order", "On the discovery of relational order\\\\ and the recursivity of its determination of difference",
           "Mathematical foundations", "Private research edition", "Complete research and computation register", "Historical proof paper",
           "The proof appendix preserves the original German AC-PP-001 v0.5. Register entries lead directly to the relevant page.",
           "Definition", "Sources", "Code and verification", "Results", "Provenance"),
}


from resolver import Resolver, rows
resolver = Resolver()
EDITIONS = {lang:resolver.resolve('DOKU-'+lang, 'archive') for lang in ('de','en')}

def escape(text):
    return re.sub(r"[#%&_{}]", lambda match: "\\" + match[0], text)

def link(lang, key, label=None, online=False, raw=False):
    uri = resolver.resolve(key, 'github' if online else 'offline', lang)
    return r"\href{" + escape(uri) + "}{" + (label if raw else escape(label or key)) + "}"

def create_index(lang):
    de=lang=='de'
    items=resolver.objects
    studies=rows(REGISTRY/'research.jsonl')
    code=rows(REGISTRY/'code.jsonl')
    def pair(k):
        return r"\mbox{"+link(lang,k)+r"\,\scriptsize["+link(lang,k,'Git',True)+"]}"
    buf=[r"\hypertarget{research}{}\small",
         (r"Jede Kennung öffnet die lokale Datei im entpackten Archiv. Git führt zum privaten Forschungsstand. Bei gesperrten Dateilinks löst \texttt{python .registry/resolver.py AC-II-05-TST-001} die Kennung im Paket auf." if de else
          r"Select an identifier to open a local file in the extracted archive. Git opens the private research snapshot. If file links are blocked, run \texttt{python .registry/resolver.py AC-II-05-TST-001} in the package."),
         r"\par\medskip\noindent\hyperlink{math}{MATH}\quad\hyperlink{code}{CODE}\quad\hyperlink{proof.1}{AC-PP-001}\par"]
    for study in studies:
        rid=study['researchId']
        title=study['title' if de else 'englishTitle']
        text=study['contributionToConstant' if de else 'englishContribution']
        subjects=[r"\hyperlink{ac-"+s+"}{"+s+"}" for s in study['mathematicalObjects']]
        programs=study['codeReferences']
        variants=[v['originalId'] for v in rows(REGISTRY/'research-variants.jsonl') if v['researchId']==rid]
        if variants and rid!='COL':
            text+=r" ("+", ".join(variants)+")"
        src=study['sourceReferences'][0]
        if rid=='A1':buf.append(r"\clearpage")
        buf.extend([r"\par\bigskip\noindent\begin{minipage}{\linewidth}\textbf{"+escape(rid+" · "+title)+r"}\par "+escape(text)+r"\par\footnotesize ",
            r"\quad ".join(subjects)+r"\quad "+link(lang,src)+
            (r"\quad\hyperlink{op-"+programs[0]+r"}{CODE ("+str(len(programs))+")}" if programs else ''),
            r"\end{minipage}\par"])
    buf.extend([r"\clearpage\normalsize\hypertarget{math}{}\pdfbookmark[1]{MATH}{math-index}\section*{MATH}"])
    defs=sorted([x for x in items.values() if x['type']=='DEF'],key=lambda x:(x['subject']!='AC-II-05',x['subject']))
    for d in defs:
        s=d['subject']
        title=d['title' if de else 'englishTitle']
        buf.append(r"\par\medskip\noindent\begin{minipage}{\linewidth}\hypertarget{ac-"+s+r"}{}\textbf{"+s+" · "+escape(title)+r"}\par\smallskip\scriptsize ")
        buf.append(r"\fbox{"+link(lang,d['id'],'MATH')+r"}\enspace "+pair(d['id']))
        for k in d['proofRefs']:
            pr=json.loads((ROOT/items[k]['path']).read_bytes())
            buf.append(r"\quad\hyperlink{proof."+str(pr['page'])+"}{"+('Beweis' if de else 'Proof')+" · "+str(pr['page'])+"}")
        buf.append(r"\par\normalsize")
        for k in d['formulaRefs']:
            buf.append(r"\hypertarget{formula-"+k+"}{}")
            if s=='AC-III-07':
                buf.append(r"\scriptsize "+pair(k)+r"\quad ")
            else:
                buf.append(r"\begin{equation*}"+link(lang,k,items[k]['expression'],raw=True)+r"\tag*{\scriptsize\fbox{"+link(lang,k,'MATH')+r"}\enspace "+k+r"\,["+link(lang,k,'Git',True)+r"]}\end{equation*}")
        buf.append(r"\par\scriptsize ")
        for x in items.values():
            if x['subject']==s and x['type'] in ('PRF','THM','HYP','SRC'):
                buf.append(pair(x['id'])+r"\quad\allowbreak ")
        for k in d.get('operationRefs',[]):
            buf.append(r"\mbox{\hyperlink{op-"+k+"}{"+k+r"}}\quad\allowbreak ")
        buf.append(r"\end{minipage}\par")
    buf.extend([r"\clearpage\hypertarget{code}{}\pdfbookmark[1]{CODE}{code-list}\section*{CODE}",
      r"\noindent\texttt{python ac.py list}\quad\texttt{python ac.py verify AC-II-05}\par\medskip",
      (r"COD Operation · TST Prüfung · CFG Konfiguration · DAT Eingabe · RES Ergebnis · CEX Gegenbeispiel. Die rechte Spalte führt zum Gegenstand." if de else
       r"COD operation · TST test · CFG configuration · DAT input · RES result · CEX counterexample. The right column links to the subject."),r"\par\smallskip"])
    for study in studies:
        rid=study['researchId']
        group=sorted([x for x in code if x['researchId']==rid],key=lambda x:('COD TST CFG DAT RES CEX'.index(x['type']),x['id']))
        if not group:continue
        buf.append(r"\par\medskip\noindent\textbf{"+escape(('P02 · COL' if rid=='COL' else rid))+r"}\par\nobreak" )
        for x in group:
            k=x['id']
            name=Path(x.get('workspacePath') or x['path']).name
            buf.append(r"\noindent\hbox to\linewidth{\scriptsize\hypertarget{op-"+k+r"}{}\makebox[46mm][l]{"+pair(k)+r"}\texttt{"+escape(name)+r"}\hfil\hyperlink{ac-"+x['subjectId']+"}{"+x['subjectId']+r"}}\par")
    return '\n'.join(buf)


def source_text(lang, out, index):
    title, subtitle, category, status, register, appendix, description, *_ = TERMS[lang]
    if lang == "de":
        languages = r"\textbf{DEUTSCH} \enspace|\enspace " + link(lang, "DOKU-en", "English")
        contents = r"\renewcommand{\contentsname}{Leseordnung}"
    else:
        languages = link(lang, "DOKU-de", "DEUTSCH") + r" \enspace|\enspace \textbf{English}"
        contents = ""
    return r"""\documentclass[11pt,a4paper]{article}
\usepackage{amsmath,amssymb,hyperref,pdfpages}
\setlength{\textwidth}{150mm}
\setlength{\oddsidemargin}{4.65mm}
\setlength{\textheight}{237mm}
\setlength{\topmargin}{-13mm}
\setlength{\parskip}{3pt}
\setlength{\emergencystretch}{3em}
\renewcommand{\thesection}{\Roman{section}}
\setcounter{tocdepth}{1}
\makeatletter
\renewcommand*\l@section{\@dottedtocline{1}{0em}{3.1em}}
\newcommand{\navlinks}{\hyperref[reader]{DOKU}\quad\hyperlink{code}{CODE}\quad\hyperlink{math}{MATH}\quad\hyperlink{constant}{AC}}
\def\ps@amort{\def\@oddhead{}\def\@evenhead{}\def\@oddfoot{\vbox{\hrule height .55pt\kern3pt\hbox to\textwidth{\small\textsc{COMID Neuron}\hfil\navlinks\hfil\thepage}}}\let\@evenfoot\@oddfoot}
\makeatother
\hypersetup{colorlinks=true,linkcolor=black,urlcolor=black,filecolor=black,pdfauthor={Marc Amort},pdftitle={Amort-const — """ + title + r"""}}
\newcommand{\formula}[1]{\hyperlink{formula-#1}{\fbox{MATH}\enspace #1}}
\newcommand{\subject}[1]{\hyperlink{ac-#1}{\fbox{MATH}\enspace #1}}
\makeatletter
\newcommand{\subjects}[1]{\par\noindent\small\@for\code:=#1\do{\subject{\code}\quad}\normalsize\par\smallskip}
\makeatother
\begin{document}
""" + contents + r"""
\hypersetup{pageanchor=false}
\begin{titlepage}\thispagestyle{amort}
\begin{flushright}
""" + languages + r"""
\end{flushright}
\vspace*{9mm}
\noindent\rule{\linewidth}{0.45pt}\par\vspace{7mm}
\noindent\textsc{""" + category + r"""}\par\vspace{8mm}
{\Huge\noindent AMORT-CONST\par}\vspace{3mm}
{\Large\noindent\textsc{""" + title + r"""}\par}\vspace{7mm}
{\large\raggedright\noindent """ + subtitle + r""".\par}\vspace{14mm}
\noindent Marc Amort\par\medskip
\noindent """ + status + r""" · G02\par\bigskip
\noindent\rule{\linewidth}{0.45pt}\par\medskip
\noindent\textbf{AC-II-05 · """ + ('Rekursive Differenzbestimmung relationaler Gefüge' if lang=='de' else 'Recursive determination of difference in relational structures') + r"""}\par
\[
\hyperlink{formula-AC-II-05-FRM-001}{K=\mu Z.(M\oplus MZ)}
\]
\noindent """ + ('Im endlichen R-BT-Modell ist die Amort-const die kanonische Stützenmatrix. Jeder Eintrag enthält die minimalen Zeugenbestände, die ein Paar verbinden. Der kleinste Fixpunkt bestimmt diese Familien vor der Wahl eines Teilbestands.' if lang=='de' else 'In the finite R-BT model, Amort-const is the canonical support matrix. Each entry contains the minimal sets of witnesses connecting a pair. The least fixed point determines these families before a subset is selected.') + r"""
\vfill
\noindent\hyperlink{constant}{AC-II-05}\quad\hyperref[reader]{""" + ('Leseordnung' if lang=='de' else 'Contents') + r"""}\quad\hyperlink{research}{""" + ('Forschungsregister' if lang=='de' else 'Research register') + r"""}\quad\hyperlink{proof.1}{""" + ('Beweisabhandlung' if lang=='de' else 'Proof paper') + r"""}\quad\hyperlink{code}{CODE}
\end{titlepage}
\setcounter{page}{2}
\hypersetup{pageanchor=true}
\pagestyle{amort}
\phantomsection\label{reader}
\tableofcontents
\clearpage
\input{body.tex}
\clearpage
\section{""" + register + r"""}\label{registry}
""" + index + r"""
\clearpage
\phantomsection
\pdfbookmark[1]{""" + appendix + r"""}{historical-proof}
\section*{""" + appendix + r"""}
""" + description + r"""
\medskip

\noindent \hyperlink{proof.1}{AC-PP-001 v0.5}\quad \hyperref[registry]{""" + register + r"""}
\includepdf[pages=-,pagecommand={\thispagestyle{empty}},picturecommand={\put(322,40){\small\navlinks}},link=true,linkname=proof]{proof-source.pdf}
\end{document}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT)
    parser.add_argument("--only-cached", action="store_true")
    parser.add_argument("--lang", choices=EDITIONS)
    opts = parser.parse_args()
    objects = list(resolver.objects.values())
    proof = next(obj for obj in objects if obj["type"] == "SRC" and obj["title"] == "Amort_const_PrePaper_v0.5_original.pdf")
    env = dict(os.environ, SOURCE_DATE_EPOCH="1797292800", TZ="UTC")
    for lang in ([opts.lang] if opts.lang else EDITIONS):
        path = ROOT / EDITIONS[lang]
        dest = opts.out.resolve() / EDITIONS[lang]
        with tempfile.TemporaryDirectory(prefix="amort-latex-") as directory:
            work = Path(directory)
            shutil.copyfile(REGISTRY / f"doku/{lang}.tex", work / "body.tex")
            shutil.copyfile(ROOT / proof["path"], work / "proof-source.pdf")
            index = create_index(lang)
            (work / "Amort-const.tex").write_text(source_text(lang, path, index), encoding="utf-8", newline="\n")
            command = ["tectonic", "--untrusted", "--keep-logs"]
            if opts.only_cached:
                command.append("--only-cached")
            subprocess.run([*command, "Amort-const.tex"], cwd=work, env=env, check=True)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(work / "Amort-const.pdf", dest)
            log = REGISTRY / "build" / f"{lang}.log"
            log.parent.mkdir(exist_ok=True)
            shutil.copyfile(work / "Amort-const.log", log)
            print(dest)


if __name__ == "__main__":
    main()
