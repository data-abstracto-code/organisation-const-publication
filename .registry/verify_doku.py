
"""Check every PDF destination, language pair, and preserved proof page."""
import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / ".registry"
BASE_URL = "github.com"
EDITIONS = {"de": "aDOKU-space_Gast/Amort-const.pdf", "en": ".language/en/Amort-const.pdf"}


def records(file):
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def proof_text(page):
    return re.sub(r"\s+", "", page.extract_text()).removesuffix("DOKUCODEMATHAC")


def local_link(pdf, target):
    path = (pdf.parent / unquote(target)).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"{pdf.name}: unresolved local link: {target}")
    return path


def verify_edition(lang, original, objects, source_files):
    pdf = (ROOT / EDITIONS[lang]).resolve()
    other = (ROOT / EDITIONS["en" if lang == "de" else "de"]).resolve()
    reader = PdfReader(pdf)
    names = reader.named_destinations
    for name in names:
        if not 0 <= reader.get_destination_page_number(names[name]) < len(reader.pages):
            raise ValueError(f"Unresolved named destination: {name}")
    subjects = {obj["subject"] for obj in objects if obj["type"] == "DEF"}
    assert all(f"ac-{subject}" in names for subject in subjects)
    assert all(f"formula-{obj['id']}" in names for obj in objects if obj["type"] == "FRM")
    assert all(f"section.{number}" in names for number in range(1, 10))
    assert len(reader.outline) >= 8
    refs = Counter()
    seen_languages = set()
    from resolver import Resolver
    resolver = Resolver()
    expected = {resolver.resolve(obj["id"], "github") for obj in objects}
    checked_history = set()
    actual = set()
    targets = Counter()
    footer = ["section*.1", "code", "math", "constant"]
    for page in reader.pages:
        buttons = []
        for ref in page.get("/Annots", []):
            link = ref.get_object()
            x, y, right, top = link["/Rect"]
            assert 0 <= x < right <= page.mediabox.width and 0 <= y < top <= page.mediabox.height
            if y < 72 and link.get("/A", {}).get("/D") in footer:
                buttons.append((x, right, link["/A"]["/D"]))
        buttons.sort()
        assert [b[2] for b in buttons] == footer, buttons
        assert all(a[1] < b[0] for a,b in zip(buttons, buttons[1:]))
        for reference in page.get("/Annots", []):
            annot = reference.get_object()
            action = annot.get("/A", {})
            kind = action.get("/S")
            dest = annot.get("/Dest") if not kind else action.get("/D")
            if kind == "/GoTo" or (not kind and dest):
                if isinstance(dest, str) and dest not in names:
                    raise ValueError(f"Broken internal annotation: {dest}")
                refs["internal"] += 1
            if kind == "/GoToR":
                path = local_link(pdf, action["/F"])
                targets[path] += 1
                if path == other:
                    seen_languages.add(path)
                refs["local"] += 1
            if kind == "/URI":
                parts = urlsplit(action["/URI"])
                if parts.netloc:
                    actual.add(action["/URI"])
                    commit_path = unquote(parts.path).split("/", 5)
                    assert parts.netloc == BASE_URL and commit_path[:4] == ["", "data-abstracto-code", "Amort-const", "blob"]
                    commit, path = commit_path[4:6]
                    assert re.fullmatch(r"[a-f0-9]{40}", commit) and path in source_files
                    spec = f"{commit}:{path}"
                    if spec not in checked_history:
                        assert digest(ROOT / path) == hashlib.sha256(subprocess.check_output(["git", "cat-file", "blob", spec])).hexdigest()
                        checked_history.add(spec)
                    if parts.fragment:
                        line_range = re.fullmatch(r"L(\d+)-L(\d+)", parts.fragment)
                        assert line_range and 1 <= int(line_range[1]) <= int(line_range[2])
                        assert int(line_range[2]) <= len(subprocess.check_output(["git", "cat-file", "blob", spec]).splitlines())
                    refs["pinned"] += 1
                else:
                    targets[local_link(pdf, parts.path)] += 1
                    refs["local"] += 1
    for obj in objects:
        assert targets[(ROOT / obj["path"]).resolve()], obj["id"]
        if obj["path"].startswith("b_CODE/"):
            assert "op-"+obj["id"] in names
    assert actual == expected, (actual-expected, expected-actual)
    assert {"constant","research","code","proof.1","section*.1"} <= {x.get_object()["/A"].get("/D") for x in reader.pages[0]["/Annots"] if x.get_object()["/A"]["/S"]=="/GoTo"}
    assert seen_languages == {other}
    for number, old_page in enumerate(original.pages, 1):
        target = reader.get_destination_page_number(names[f"proof.{number}"])
        new_page = reader.pages[target]
        a, b = proof_text(old_page), proof_text(new_page)
        if a != b:
            raise ValueError(f"{lang}: different proof text on original page {number}")
        if not any(reference.get_object().get("/A", {}).get("/D") == "constant"
                   for reference in new_page.get("/Annots", [])):
            raise ValueError(f"{lang}: missing proof return link on page {number}")
    return {"edition": lang, "path": EDITIONS[lang], "pages": len(reader.pages), "sha256": digest(pdf),
            "footerPages": len(reader.pages), "proofPagesPreserved": len(original.pages), "subjects": len(subjects), "namedDestinations": len(names),
            "outlineEntries": len(reader.outline), "links": dict(refs), "historyTargets": len(checked_history)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", type=Path)
    args = parser.parse_args()
    os_info = subprocess.check_output(["tectonic", "--version"], text=True).strip()
    objects = records(REGISTRY / "objects.jsonl")
    inventory = objects
    script = next(obj["path"] for obj in objects if obj["type"] == "SRC" and obj["title"] == "Amort_const_PrePaper_v0.5_original.pdf")
    original = PdfReader(ROOT / script)
    editions = [verify_edition(lang, original, objects, {row["path"] for row in inventory}) for lang in EDITIONS]
    identical = False
    if args.rebuild:
        identical = all(row["sha256"] == digest(args.rebuild.resolve() / row["path"]) for row in editions)
        if not identical:
            raise ValueError("Independent rebuild differs")
    result = {"engine": os_info, "editions": editions, "byteIdenticalRebuild": identical}
    (REGISTRY / "doku-evidence.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
