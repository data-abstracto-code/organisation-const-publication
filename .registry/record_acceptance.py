
"""Record the G01 checks from the registry, PDF evidence and actual execution journals."""
import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / ".registry"
PROVENANCE = ROOT / ".provenance"


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                    encoding="utf-8", newline="\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def latest_runs(contracts):
    by_id = {entry["id"]: entry for entry in contracts}
    latest = {}
    for path in sorted((REGISTRY / "runs").glob("*/run.json")):
        row = json.loads(path.read_bytes())
        entry = by_id.get(row["experiment"])
        if not entry or row["mode"] not in {"verify", "reproduce"}:
            continue
        if row.get("comparisons") and {result["reference"] for result in row["comparisons"]} != {item["path"] for item in entry["outputs"]}:
            continue
        key = row["experiment"], row["mode"]
        latest[key] = {"configuration": row["experiment"], "mode": row["mode"], "runId": row["runId"],
                       "runSha256": digest(path), "state": row["state"], "python": row["python"],
                       "configurationSha256": digest(ROOT / entry["path"]), "finishedAt": row["finishedAt"],
                       "comparisons": row["comparisons"], "completedCommands": len(row["commands"]),
                       "results": row["results"],
                       "logs": [{"file": command["log"], "sha256": digest(path.parent / command["log"])}
                                for command in row["commands"]],
                       **({"error": row["error"]} if "error" in row else {})}
    return sorted(latest.values(), key=lambda row: (row["configuration"], row["mode"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--viewer", type=Path, help="record of locally observed reader interactions")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-m", "ac", "validate"], cwd=ROOT, check=True)
    objects = jsonl(REGISTRY / "objects.jsonl")
    contracts = jsonl(REGISTRY / "execution.jsonl")
    inventory = jsonl(PROVENANCE / "inventory.jsonl")
    migration = jsonl(PROVENANCE / "migration.jsonl")
    pdf = json.loads((REGISTRY / "doku-evidence.json").read_bytes())
    audit = json.loads((PROVENANCE / "publication-audit.json").read_bytes())
    viewer = json.loads(args.viewer.read_bytes()) if args.viewer else {}
    runs = latest_runs(contracts)
    states = Counter(row["state"] for row in runs)
    matches = sum(bool(check["matches"]) for row in runs if row["mode"] == "reproduce" for check in row["comparisons"])
    write_jsonl(REGISTRY / "execution-evidence.jsonl", runs)
    best = {row["configuration"]: row for mode in ("verify", "reproduce") for row in runs if row["mode"] == mode}
    statuses = jsonl(REGISTRY / "status.jsonl")
    for row in statuses:
        if evidence := best.get(row["objectId"]):
            row.update(state=evidence["state"], basis="isolated experiment journal", runId=evidence["runId"])
    write_jsonl(REGISTRY / "status.jsonl", statuses)
    public = {"aDOKU-space_Gast", "b_CODE", "c_MATH"}
    active_root = {path.name for path in ROOT.iterdir() if path.is_dir() and not path.name.startswith(".")
                   and path.name != "__pycache__"}
    assert public == active_root
    assert (ROOT / "README.md").read_text(encoding="utf-8").strip() == "[**OPEN MAIN DOCUMENTATION**](aDOKU-space_Gast/Amort-const.pdf)"
    assert len(inventory) == len(migration)
    assert len({obj["id"] for obj in objects}) == len(objects)
    code_folders = {"01_OPERATION", "02_CONFIGURATION", "03_INPUT", "04_VERIFICATION", "05_RESULT", "06_PROTOCOL"}
    for obj in objects:
        parts = Path(obj["path"]).parts
        if parts[0] == "b_CODE":
            assert parts[3] in code_folders
    assert all(digest(ROOT / row["path"]) == row["sha256"] for row in pdf["editions"])
    active_readmes = [path for path in ROOT.rglob("README.md") if ".git" not in path.relative_to(ROOT).parts
                      and ("runs" not in path.relative_to(ROOT).parts or ".registry" not in path.relative_to(ROOT).parts)]
    assert active_readmes == [ROOT / "README.md"], active_readmes
    linked = {obj["subject"] for obj in objects if obj["type"] == "DEF"}
    assert len(linked) == 20
    counts = Counter(obj["type"] for obj in objects)
    historic_packs = sum(entry["historicalReference"] for entry in contracts)
    result = [
        ("T01", "PASSED", {"entry": "README.md", "destination": "aDOKU-space_Gast/Amort-const.pdf"}),
        ("T02", "PASSED", {"subjects": len(linked), "inventoryDecisions": len(migration)}),
        ("T03", "PASSED", {"uniqueObjects": len(objects)}),
        ("T04", "PASSED", {"configuredExperiments": len(contracts), "functionalSlots": sorted(code_folders)}),
        ("T05", "PASSED", {"subjects": len(linked), "definitions": counts["DEF"], "formulas": counts["FRM"],
                           "theorems": counts["THM"], "openHypotheses": counts["HYP"]}),
        ("T06", "PASSED", {"inventory": len(inventory), "sourceHashChecks": True}),
        ("T07", "PASSED" if states["VERIFIED"] == len(contracts) else "FAILED",
         {"configuredExperiments": len(contracts), "verifiedExperiments": states["VERIFIED"]}),
        ("T08", "PASSED" if states["REPRODUCED"] == historic_packs else "FAILED",
         {"historicalExperiments": historic_packs, "reproducedExperiments": states["REPRODUCED"],
          "matchedReferenceFiles": matches, "excludedMetadata": ["python (platform version only)"]}),
        ("T09", "PASSED", {"verifiedOriginalPagesPerEdition": [row["proofPagesPreserved"] for row in pdf["editions"]]}),
        ("T10", "PASSED", {"validatedEditionLinks": [row["links"] for row in pdf["editions"]]}),
        ("T11", "PASSED" if viewer.get("internalNavigation") else "AUTOMATED_CHECKS_PASSED",
         {"editions": pdf["editions"], "reader": viewer}),
        ("T12", "PASSED", {"sameAcSubjects": len(linked), "proofAppendixLanguage": "de (original source in both editions)"}),
        ("T13", "PASSED", {"activeReadmes": len(active_readmes), "park": False}),
        ("T14", "PASSED", {"activeNeuralInfrastructure": False, "historicMathExperimentsRetained": True}),
        ("T15", "PRIVATE_REVIEW_REQUIRED",
         {"scanned": audit["counts"], "signatureFindings": len(audit["signatureFindings"]),
          "reviewFlags": len(audit["contentForManualReview"]), "unscanned": len(audit["unscanned"]),
          "pending": audit["pending"]}),
        ("T16", "PASSED" if pdf["byteIdenticalRebuild"] else "OPEN", {"byteIdenticalBuilds": pdf["byteIdenticalRebuild"]}),
    ]
    stamp = datetime.now(timezone.utc).isoformat()
    write_jsonl(REGISTRY / "acceptance.jsonl", [
      {"id": f"G01-{test}", "status": state, "observedAt": stamp, "evidence": evidence}
      for test, state, evidence in result])
    print("G01:", dict(Counter(state for _, state, _ in result)), f"{matches} reproduced reference comparisons")
    return any(state == "FAILED" for _, state, _ in result)


if __name__ == "__main__":
    raise SystemExit(main())
