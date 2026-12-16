
"""Audit tracked history and the private publication candidate without printing values."""
import argparse
import collections
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SECRET_PATTERNS = {
    "private-key-block": re.compile(rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    "github-token": re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{40,255})\b"),
    "aws-access-key": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "credential-in-http-url": re.compile(rb"https?://[^/\s:@]+:[^/\s@]+@[^/\s]+", re.I),
}
REVIEW_PATTERNS = {
    "patent-mention": re.compile(rb"\b(?:patent|patentanmeldung|schutzrecht|offenlegungsschrift)\b", re.I),
    "mail-address": re.compile(rb"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "license-text": re.compile(rb"\b(?:SPDX-License-Identifier|Apache License|MIT License|Creative Commons)\b", re.I),
}
TECHNICAL_PATH = re.compile(r"(?:patent|sandbox|agentic|hostprocess|\.env(?:\.|$)|credentials|id_rsa)", re.I)
MAX_ARCHIVE_BYTES = 90 * 1024 * 1024


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def record(static, label, content, scope, findings, unavailable, depth=0):
    data = content
    if data.startswith(b"%PDF-"):
        try:
            pdf = PdfReader(io.BytesIO(data))
            data += b"\n" + "\n".join(page.extract_text() for page in pdf.pages).encode("utf-8")
        except Exception as error:
            unavailable.append({"scope": scope, "path": label, "reason": type(error).__name__})
    if TECHNICAL_PATH.search(label):
        findings["review"].append({"scope": scope, "path": label, "kind": "technical-or-patent-name"})
    for group, patterns in [("secrets", SECRET_PATTERNS), ("review", REVIEW_PATTERNS)]:
        for kind, pattern in patterns.items():
            if pattern.search(data):
                findings[group].append({"scope": scope, "path": label, "kind": kind})
    if zipfile.is_zipfile(io.BytesIO(content)):
        if depth == 3:
            unavailable.append({"scope": scope, "path": label, "reason": "archive nesting limit"})
            return
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                files = [entry for entry in archive.infolist() if not entry.is_dir()]
                if sum(entry.file_size for entry in files) > MAX_ARCHIVE_BYTES:
                    unavailable.append({"scope": scope, "path": label, "reason": "archive expanded size limit"})
                    return
                for entry in files:
                    static["archiveMembers"] += 1
                    record(static, f"{label}!{entry.filename}", archive.read(entry), scope, findings, unavailable, depth + 1)
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
            unavailable.append({"scope": scope, "path": label, "reason": type(error).__name__})


def run():
    findings, unavailable = collections.defaultdict(list), []
    totals = collections.Counter()
    records = git("rev-list", "--objects", "--all").splitlines()
    with subprocess.Popen(["git", "-C", str(ROOT), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as batch:
        for ref in records:
            oid, _, path = ref.partition(b" ")
            batch.stdin.write(oid + b"\n")
            batch.stdin.flush()
            _, kind, length = batch.stdout.readline().split()
            data = batch.stdout.read(int(length))
            assert batch.stdout.read(1) == b"\n"
            if kind == b"blob":
                totals["historyBlobs"] += 1
                record(totals, path.decode(errors="replace") or oid.decode(), data, "history", findings, unavailable)
            elif kind in {b"commit", b"tag"}:
                totals["historyCommitAndTagRecords"] += 1
                record(totals, oid.decode(), data, "history-metadata", findings, unavailable)
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if ".git" in rel.parts or "__pycache__" in rel.parts or rel.parts[:2] in {(".registry", "runs"), (".registry", "build")}:
            continue
        if rel.as_posix() == ".provenance/publication-audit.json":
            continue
        totals["candidateFiles"] += 1
        record(totals, rel.as_posix(), path.read_bytes(), "candidate", findings, unavailable)
    return {
        "sourceCommit": git("rev-parse", "HEAD").decode().strip(),
        "scope": "all locally reachable Git refs plus the current isolated publication candidate",
        "counts": dict(totals), "signatureFindings": findings["secrets"],
        "contentForManualReview": findings["review"], "unscanned": unavailable,
        "publicReleaseState": "REQUIRES_REVIEW",
        "pending": ["Rights and licences for original research and assets",
                    "Authorisation to publish archived or historically reachable content",
                    "Final human review of patent-related and personal information"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".provenance/publication-audit.json")
    options = parser.parse_args()
    evidence = run()
    options.out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(evidence["counts"], "secret signatures:", len(evidence["signatureFindings"]),
          "review flags:", len(evidence["contentForManualReview"]), "unscanned:", len(evidence["unscanned"]))
