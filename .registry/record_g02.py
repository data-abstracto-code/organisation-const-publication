"""Record the G02 acceptance checks from the current files and saved observations."""

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from resolver import R, ROOT, Resolver, digest, rows

PROVENANCE = ROOT / ".provenance/G02"
INVENTORY_FILES = (
    "inventory.jsonl", "unregistered.jsonl", "duplicates.jsonl",
    "missing-targets.jsonl", "classification.jsonl", "publication-review.jsonl",
)


def document(path):
    return json.loads(path.read_bytes())


def require(condition, description):
    if not condition:
        raise ValueError(description)


def main():
    resolver = Resolver()
    manifest = resolver.manifest
    inventory = rows(PROVENANCE / "inventory.jsonl")
    decisions = rows(PROVENANCE / "classification.jsonl")
    baseline = manifest["researchCommit"]
    tree = subprocess.check_output(["git", "ls-tree", "-r", baseline], cwd=ROOT, text=True)
    blobs = {line.split("\t")[1]: line.split()[2] for line in tree.splitlines()}
    require(len(blobs) == len(inventory) == 266, "Baseline file count")
    for item in inventory:
        blob = blobs[item["currentPath"]]
        data = subprocess.check_output(["git", "cat-file", "blob", blob], cwd=ROOT)
        require(blob == item["gitBlob"] and hashlib.sha256(data).hexdigest() == item["sha256"],
                item["currentPath"])
    require({d["fileId"] for d in decisions} == {item["fileId"] for item in inventory}, "File decisions")
    missing = rows(PROVENANCE / "missing-targets.jsonl")
    require(not missing, "Unresolved baseline targets")

    code = rows(R / "code.jsonl")
    require({i["path"] for i in code} == {p for p in blobs if p.startswith("b_CODE/")}, "CODE coverage")
    for item in code:
        require(digest(ROOT / item["path"]) == resolver.files[item["id"]]["sha256"], item["id"])

    research = rows(R / "research.jsonl")
    variants = rows(R / "research-variants.jsonl")
    study_ids = {study["researchId"] for study in research}
    require(len(study_ids) == len(research), "Duplicate research identity")
    for study in research:
        require(study["contributionToConstant"], study["researchId"])
        require(all(k in resolver.objects for k in study["sourceReferences"] + study["codeReferences"]),
                study["researchId"])
    require(all(v["researchId"] in study_ids for v in variants), "Unbound research variant")

    identity = document(R / "identity.json")
    require(identity["centralSubject"] == "AC-II-05", "Central object")
    require(resolver.objects[identity["centralFormula"]]["definition"] == identity["centralDefinition"],
            "Central formula")
    formulas = rows(R / "formulas.jsonl")
    counts = Counter(o["type"] for o in resolver.objects.values())
    require(len(formulas) == counts["FRM"] == 38, "Formula catalogue")
    require(counts["DEF"] == 20 and counts["THM"] == counts["PRF"] == 15, "Mathematical inventory")
    for formula in formulas:
        require(all(k in resolver.objects for k in formula["theoremRefs"] + formula["proofRefs"]
                    + formula["operationRefs"]), formula["id"])
    require({o["objectId"] for o in rows(R / "subject-links.jsonl")} == resolver.objects.keys(),
            "Mathematical relationships")

    pdf = document(R / "doku-evidence.json")
    for edition in pdf["editions"]:
        require(digest(ROOT / edition["path"]) == edition["sha256"], edition["path"])
        require(edition["proofPagesPreserved"] == 24 and edition["subjects"] == 20, edition["path"])
        require(edition["links"]["pinned"] >= len(resolver.objects), edition["path"])
    require(pdf["byteIdenticalRebuild"], "Independent PDF build")

    runs = rows(R / "g02-runs.jsonl")
    contracts = rows(R / "execution.jsonl")
    verified = {r["experiment"] for r in runs if r["state"] == "VERIFIED"}
    reproduced = [r for r in runs if r["state"] == "REPRODUCED"]
    require(verified == {c["id"] for c in contracts}, "Verification coverage")
    require({r["experiment"] for r in reproduced} == {c["id"] for c in contracts if c["historicalReference"]},
            "Reproduction coverage")
    for run in runs:
        require(not run["deviations"], run["runId"])
        contract = next(c for c in contracts if c["id"] == run["experiment"])
        require(digest(ROOT / contract["path"]) == run["configurationSha256"], run["runId"])
        require(digest(R / "ac_runtime.py") == run["runnerSha256"], run["runId"])
        for key, sha in run["programRevisions"].items():
            require(digest(ROOT / resolver.resolve(key, "archive")) == sha, key)
    comparisons = [c for r in reproduced for c in r["comparisons"]]
    require(len(comparisons) == 31 and all(c["matches"] for c in comparisons), "Historical results")

    archive_evidence = document(ROOT.parent / "G02/archive-evidence.json")
    require(archive_evidence["source"] == baseline and archive_evidence["offlineResolutions"] == 464, "Archive evidence")
    online = rows(R / "resolved-targets.jsonl")
    require({r["id"] for r in online} == resolver.objects.keys(), "GitHub snapshot coverage")
    reader = document(R / "g02-reader.json")
    meta = document(R / "zenodo.json")
    require(meta["title"] == manifest["title"] and meta["version"] == manifest["documentVersion"], "Zenodo metadata")
    results = [
        ("PASSED", {"baseline": baseline, "files": len(inventory), "registers": INVENTORY_FILES}),
        ("PASSED", {"files": len(code), "operationScripts": counts["COD"], "testScripts": counts["TST"], "register": ".registry/code.jsonl"}),
        ("PASSED", {"unchangedNativeCodeFiles": len(code), "suffixes": sorted({i["format"] for i in code})}),
        ("PASSED", {"verifiedConfigurations": len(verified), "coverage": "registered configurations and their recorded checks"}),
        ("PASSED", {"researchEntries": len(research), "historicalVariants": len(variants), "register": ".registry/research.jsonl"}),
        ("PASSED", {"subject": identity["centralSubject"], "formula": identity["centralFormula"], "location": "Titelblatt, Abschnitt I"}),
        ("PASSED", {"subjects": counts["DEF"], "formulas": len(formulas), "theorems": counts["THM"], "scope": "registered baseline"}),
        ("PASSED", {"originalProofPagesPerEdition": 24, "editions": ["de", "en"]}),
        ("PASSED", {"researchVariants": len(variants), "register": ".registry/research-variants.jsonl", "scope": "available sources; P01 reconstructed in P02"}),
        ("PASSED", {"resolvedObjectIds": len(resolver.objects), "evidence": ".registry/doku-evidence.json"}),
        ("NOT_TESTED", {"readers": reader["readers"], "automatedEvidence": ".registry/doku-evidence.json"}),
        ("PASSED", {"commit": baseline, "matchedRemoteTargets": len(online), "scope": "private repository, fixed paths and code line ranges"}),
        ("PASSED", {"offlineResolutions": archive_evidence["offlineResolutions"], "executed": archive_evidence["offlineCommands"], "readerInteraction": "NOT_TESTED"}),
        ("PASSED", {"editions": pdf["editions"], "byteIdenticalIndependentBuild": True, "proofAppendixLanguage": "de"}),
        ("PASSED", {"verified": len(verified), "reproduced": len(reproduced), "matchingComparisons": len(comparisons), "register": ".registry/g02-runs.jsonl"}),
        ("PASSED", {"verification": "ZIP CRC, per-file SHA-256, document hashes and offline resolution", "evidence": "archive-evidence.json (sidecar)"}),
        ("REVIEW_REQUIRED", {"archiveScope": "private draft; allowlist of active research files", "open": ["patent review", "source rights", "license", "publication clearance"]}),
        ("PASSED", {"prepared": ".registry/zenodo.json", "openApprovalFields": meta["openApprovalFields"]}),
    ]
    content = [{"id": f"G02-T{number:02}", "status": state, "evidence": evidence}
               for number, (state, evidence) in enumerate(results, 1)]
    (R / "g02-acceptance.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in content),
        encoding="utf-8", newline="\n",
    )
    print(dict(Counter(item["status"] for item in content)))


if __name__ == "__main__":
    main()
