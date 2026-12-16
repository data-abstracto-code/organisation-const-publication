
"""Execute the registered mathematical experiments with isolated inputs and outputs."""
import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / ".registry"
STATES = {"ARCHIVED", "IMPORTED", "NORMALISED", "EXECUTABLE", "VERIFIED", "REPRODUCED", "FAILED", "OPEN", "SUPERSEDED"}


def records(file):
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line]


def safe_path(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Path outside the workspace: {relative}")
    return path


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_result(path, kind):
    if kind == "json":
        return json.loads(path.read_text(encoding="utf-8-sig"))
    if kind == "jsonl":
        return records(path)
    if kind in {"csv", "semicolon-csv"}:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.reader(stream, delimiter=";" if kind == "semicolon-csv" else ","))
    return path.read_bytes()


def validate():
    import re
    identity = json.loads((REGISTRY / "identity.json").read_text(encoding="utf-8"))
    objects = records(REGISTRY / "objects.jsonl")
    lookup = {item["id"]: item for item in objects}
    if len(lookup) != len(objects):
        raise ValueError("Duplicate AC identities")
    paths = {item["path"] for item in objects}
    provenance = records(ROOT / ".provenance/migration.jsonl")
    inventory = records(ROOT / ".provenance/inventory.jsonl")
    if len(inventory) != len(provenance) or {item["sourcePath"] for item in inventory} != {item["sourcePath"] for item in provenance}:
        raise ValueError("Incomplete source inventory")
    for item in provenance:
        id_ = item["objectId"]
        if id_ is not None and (id_ not in lookup or checksum(safe_path(ROOT, lookup[id_]["path"])) != item["sha256"]):
            raise ValueError(f"Invalid origin mapping: {item['sourcePath']}")
    digests = {item["blob"] for item in inventory}
    for item in objects:
        id_ = item["id"]
        if (not re.fullmatch(identity["idPattern"], id_) or not id_.startswith(item["subject"] + "-" + item["type"])
                or not safe_path(ROOT, item["path"]).is_file() or item["revision"] < 1):
            raise ValueError(f"Invalid object: {id_}")
        for field in ("proofRefs", "formulaRefs", "originRefs", "operationRefs", "counterexampleRefs", "dependencyRefs"):
            if any(ref not in lookup and (field != "originRefs" or ref not in digests) for ref in item.get(field, [])):
                raise ValueError(f"Unresolved {field}: {id_}")
        if item["type"] == "THM" and (not item.get("proofRefs") or any(lookup[p]["type"] != "PRF" for p in item["proofRefs"])):
            raise ValueError(f"Missing proof: {id_}")
    relations = records(REGISTRY / "relations.jsonl")
    allowed = {"DEFINES", "DEPENDS_ON", "DERIVES_FROM", "PROVES", "IMPLEMENTS", "TESTS", "PRODUCES",
               "REFERENCES", "COUNTEREXAMPLE_TO", "ORIGINATES_FROM", "SUPERSEDES"}
    for edge in relations:
        if edge["from"] not in lookup or edge["to"] not in lookup or edge["type"] not in allowed:
            raise ValueError(f"Invalid relation: {edge}")
    for formula in records(REGISTRY / "formulas.jsonl"):
        if lookup[formula["definition"]]["type"] != "DEF" or lookup[formula["id"]]["type"] != "FRM":
            raise ValueError(f"Invalid formula: {formula['id']}")
    experiments = records(REGISTRY / "execution.jsonl")
    for entry in experiments:
        if lookup[entry["id"]]["type"] != "CFG" or any(subject + "-DEF-001" not in lookup for subject in entry["subjects"]):
            raise ValueError(f"Invalid execution contract: {entry['id']}")
        if not entry["commands"] or any(item["path"] not in paths for item in entry["files"]):
            raise ValueError(f"Invalid execution files: {entry['id']}")
        members = {item["workspacePath"] for item in entry["files"]}
        if any(command[0] not in members for command in entry["commands"]):
            raise ValueError(f"Unregistered entry point: {entry['id']}")
        if any(item["path"] not in paths or item["workspacePath"] not in members for item in entry["outputs"]):
            raise ValueError(f"Unregistered reference result: {entry['id']}")
    for state in records(REGISTRY / "status.jsonl"):
        if state["objectId"] not in lookup or state["state"] not in STATES:
            raise ValueError(f"Invalid status: {state}")
    print(f"{len(objects)} objects, {len(relations)} relations, {len(experiments)} experiments, {len(inventory)} source files")
    return 0


def run(entry, mode, run_root, timeout):
    now = datetime.now(timezone.utc)
    run_id = f"{now:%Y%m%dT%H%M%SZ}-{uuid4().hex[:12]}"
    dest = run_root / run_id
    dest.mkdir(parents=True, exist_ok=False)
    report = {"runId": run_id, "experiment": entry["id"], "subjects": entry["subjects"], "mode": mode,
              "startedAt": now.isoformat(), "python": sys.version.split()[0], "commands": [],
              "comparisons": [], "results": [], "state": "FAILED"}
    report.update(environment={"platform": platform.platform(), "implementation": platform.python_implementation()},
                  configurationSha256=checksum(ROOT / entry["path"]), runnerSha256=checksum(Path(__file__)),
                  programRevisions={f["objectId"]: checksum(ROOT / f["path"]) for f in entry["files"] if f["path"].endswith(".py")},
                  deviations=[])
    try:
        if mode == "reproduce" and not entry.get("historicalReference"):
            raise ValueError("No historical reference result is registered")
        if mode in {"verify", "reproduce"} and not entry["outputs"] and not entry.get("selfChecking"):
            raise ValueError("No comparator or self-check is registered")
        with tempfile.TemporaryDirectory(prefix="ac-") as directory:
            workspace = Path(directory)
            inputs = {}
            outputs = {item["workspacePath"]: item for item in entry["outputs"]}
            for item in entry["files"]:
                key = item["workspacePath"]
                if key in outputs and not outputs[key].get("requiredInput"):
                    continue
                target = safe_path(workspace, key)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(safe_path(ROOT, item["path"]), target)
                inputs[key] = checksum(target)
            report["inputs"] = inputs
            env = dict(os.environ, PYTHONHASHSEED="0", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
            env.pop("PYTHONOPTIMIZE", None)
            env.pop("PYTHONPATH", None)
            try:
                commands = list(entry["commands"])
                if mode != "run":
                    checks = json.loads((REGISTRY / "additional-checks.json").read_bytes())
                    commands.extend(checks.get(entry["id"], []))
                for index, command in enumerate(commands, 1):
                    program = safe_path(workspace, command[0])
                    cwd = workspace if entry.get("cwd") == "." else program.parent
                    log = dest / f"{index:02}.log"
                    with log.open("wb") as stream:
                        result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(program), *command[1:]],
                                                cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                                timeout=timeout, check=False)
                    report["commands"].append({"arguments": command, "log": log.name, "exitCode": result.returncode})
                    result.check_returncode()
                if mode != "run":
                    for key, reference in outputs.items():
                        expected = safe_path(ROOT, reference["path"])
                        actual = safe_path(workspace, key)
                        if command := reference.get("stdoutCommand"):
                            actual.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(dest / f"{command:02}.log", actual)
                        codec = reference.get("format", "json")
                        expected_value, actual_value = read_result(expected, codec), read_result(actual, codec)
                        ignored = reference.get("ignoreKeys", [])
                        for field in ignored:
                            if field not in expected_value or field not in actual_value:
                                raise ValueError(f"Missing declared non-scientific comparison key: {field}")
                            del expected_value[field]
                            del actual_value[field]
                        matches = expected_value == actual_value
                        report["comparisons"].append({"path": key, "reference": reference["path"], "matches": matches,
                                                      "ignoredKeys": ignored, "historicalSha256": checksum(expected),
                                                      "actualSha256": checksum(actual), "actualPath": "results/" + key})
                    if any(not outcome["matches"] for outcome in report["comparisons"]):
                        raise ValueError("One or more results differ from the registered references")
            finally:
                for path in workspace.rglob("*"):
                    if not path.is_file() or "__pycache__" in path.parts:
                        continue
                    key = path.relative_to(workspace).as_posix()
                    digest = checksum(path)
                    if key not in outputs and inputs.get(key) == digest:
                        continue
                    target = safe_path(dest, "results/" + key)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, target)
                    report["results"].append({"path": "results/" + key, "sha256": digest, "runId": run_id})
        report["state"] = {"run": "EXECUTABLE", "verify": "VERIFIED", "reproduce": "REPRODUCED"}[mode]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
    report["deviations"] = [c["path"] for c in report["comparisons"] if not c["matches"]]
    if report.get("error"):
        report["deviations"].append(report["error"])
    report["finishedAt"] = datetime.now(timezone.utc).isoformat()
    (dest / "run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{entry['id']}  {report['state']}  {dest / 'run.json'}", flush=True)
    return report["state"] != "FAILED"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--run-root", type=Path, default=REGISTRY / "runs")
    cli.add_argument("--timeout", type=int, default=300, help="seconds per command")
    commands = cli.add_subparsers(dest="action", required=True)
    for name in ("list", "validate", "verify-all"):
        commands.add_parser(name)
    for name in ("run", "verify", "reproduce"):
        action = commands.add_parser(name)
        action.add_argument("id", help="AC subject or execution configuration ID")
    args = cli.parse_args(argv)
    if args.timeout < 1:
        cli.error("--timeout must be positive")
    if args.action == "validate":
        return validate()
    entries = records(REGISTRY / "execution.jsonl")
    if args.action == "list":
        for entry in entries:
            print(f"{entry['id']}  {', '.join(entry['subjects'])}  {entry['title']}")
        return 0
    if args.action == "verify-all":
        selected, mode = entries, "verify"
    else:
        selected = [entry for entry in entries if args.id == entry["id"] or args.id in entry["subjects"] or any(f["objectId"] == args.id for f in entry["files"] if f["path"].endswith(".py"))]
        mode = args.action
    if not selected:
        cli.error(f"No executable experiment registered for {args.id}")
    results = [run(entry, mode, args.run_root.resolve(), args.timeout) for entry in selected]
    return 0 if all(results) else 1
