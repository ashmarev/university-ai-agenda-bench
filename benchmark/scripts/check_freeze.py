#!/usr/bin/env python3
"""Validate a holdout freeze record when one exists.

The record is a JSON file following docs/holdout-freeze.template.json.  The
check fails if a present record is incomplete or if its hashes do not match
the current dataset, mask, prompt or protocol.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

REQUIRED_FIELDS = [
    "freeze_id",
    "date_utc",
    "commit_sha",
    "dataset_version",
    "dataset_sha256",
    "mask_version",
    "mask_sha256",
    "prompt_version",
    "prompt_sha256",
    "protocol_sha256",
    "test_corpus",
    "signer",
]
HASH_FILES = {
    "dataset_sha256": "data/2026/events.csv",
    "mask_sha256": "data/2026/mask_definition.json",
    "prompt_sha256": "benchmark/prompts/llm-prompt-v1.txt",
    "protocol_sha256": "benchmark/docs/holdout-protocol.md",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(record: dict, *, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        if not str(record.get(field, "")).strip():
            errors.append(f"missing field: {field}")
    commit_sha = str(record.get("commit_sha", "")).strip()
    if commit_sha and (len(commit_sha) != 40 or any(c not in "0123456789abcdef" for c in commit_sha.lower())):
        errors.append("commit_sha must be a full 40-character SHA")
    for field, relative in HASH_FILES.items():
        expected = str(record.get(field, "")).strip()
        if expected:
            actual = _sha256(root / relative)
            if expected != actual:
                errors.append(f"{field} mismatch: record={expected} current={actual}")
    if commit_sha:
        result = subprocess.run(
            ["git", "-C", str(root), "cat-file", "-e", commit_sha + "^{commit}"],
            capture_output=True,
        )
        if result.returncode != 0:
            errors.append(f"commit_sha not found in git: {commit_sha}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", default=str(ROOT / "benchmark" / "docs" / "holdout-freeze.json"))
    parser.add_argument("--require", action="store_true", help="fail if the record does not exist")
    args = parser.parse_args()
    path = Path(args.record)
    if not path.exists():
        if args.require:
            print(f"FREEZE CHECK FAILED: record not found: {path}")
            return 1
        print(f"freeze record not present; skipped: {path}")
        return 0
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        print(f"FREEZE CHECK FAILED: invalid JSON: {error}")
        return 1
    errors = validate(record)
    if errors:
        print("FREEZE CHECK FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"OK: freeze record {record.get('freeze_id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
