#!/usr/bin/env python3
"""Compute inter-annotator agreement for two annotation CSVs.

The input files have columns ``news_id,label,note``. The script does not read
news texts or model predictions; it only compares the two blind label sets.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uab.agreement import (  # noqa: E402
    agreement_report,
    format_report,
    read_annotations,
    write_disagreements,
)


def _core_ids(path: Path) -> set[str]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {
            row["news_id"]
            for row in csv.DictReader(handle)
            if str(row.get("in_core", "")).strip() == "1"
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotator1", required=True)
    parser.add_argument("--annotator2", required=True)
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "data" / "herzen-2026" / "manifest.csv"),
        help="манифест для проверки, что размечены все 130 core-строк",
    )
    parser.add_argument("--json-out", default="")
    parser.add_argument(
        "--disagreements-out",
        default=str(ROOT / "annotation" / "v2" / "disagreements.csv"),
    )
    parser.add_argument("--resamples", type=int, default=2000)
    args = parser.parse_args()

    first = read_annotations(args.annotator1)
    second = read_annotations(args.annotator2)
    expected = _core_ids(Path(args.manifest))
    actual = set(first) & set(second)
    if expected and actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        print(
            f"Разметка покрывает не весь core: не хватает {len(missing)}, "
            f"лишних {len(extra)}. Пример: {missing[:5]}",
            file=sys.stderr,
        )
        return 1

    report = agreement_report(
        first,
        second,
        resamples=args.resamples,
        seed=20261221,
    )
    print(format_report(report))
    if args.json_out:
        path = Path(args.json_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Отчёт: {path}")
    if args.disagreements_out:
        write_disagreements(args.disagreements_out, report["disagreements"])
        print(f"Расхождения: {args.disagreements_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
