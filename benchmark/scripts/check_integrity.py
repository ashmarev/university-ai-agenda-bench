#!/usr/bin/env python3
"""Fail-fast integrity checks for the published v1.0 data and metrics."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from benchmark.uab import data, metrics

EXPECTED_METHODS = [
    "mask",
    "mask_v0_2_0",
    "rules",
    "embeddings_0_08",
    "tfidf_logreg",
    "llm_deepseek",
    "llm_alice",
    "llm_glm54",
    "llm_qwen36",
    "llm_qwen4",
]
METRIC_KEYS = {
    "mask_v0.3.3": "mask",
    "mask_v0.2.0": "mask_v0_2_0",
    "rules": "rules",
    "embeddings_0.08": "embeddings_0_08",
    "tfidf_logreg": "tfidf_logreg",
    "llm_deepseek": "llm_deepseek",
    "llm_alice": "llm_alice",
    "llm_glm54": "llm_glm54",
    "llm_qwen36": "llm_qwen36",
    "llm_qwen4": "llm_qwen4",
}
REPORT_FIELDS = [
    "coverage",
    "gold_total",
    "gold_positive",
    "covered_positive",
    "uncovered",
    "uncovered_positive",
    "strict_fn",
    "strict_recall",
    "tp",
    "fp",
    "fn",
    "tn",
    "precision",
    "recall",
    "f1",
]


def main() -> int:
    errors: list[str] = []
    events = data.load_manifest()
    gold = data.gold_from_manifest(events)
    if len(events) != 133:
        errors.append(f"expected 133 events, got {len(events)}")
    if len({row["event_id"] for row in events}) != len(events):
        errors.append("event_id is not unique")
    if len({row["news_id"] for row in events}) != len(events):
        errors.append("news_id is not unique")

    long_rows = data.load_predictions_long()
    method_counts = Counter(row.get("method", "") for row in long_rows)
    unknown_methods = sorted(set(method_counts) - set(EXPECTED_METHODS))
    missing_methods = sorted(set(EXPECTED_METHODS) - set(method_counts))
    if unknown_methods:
        errors.append(f"unexpected prediction methods: {unknown_methods}")
    if missing_methods:
        errors.append(f"missing prediction methods: {missing_methods}")
    for method in EXPECTED_METHODS:
        if method_counts[method] != len(events):
            errors.append(
                f"method {method} has {method_counts[method]} rows, expected {len(events)}"
            )

    wide = data.load_predictions()
    published = json.loads(
        (ROOT / "benchmark" / "results" / "hse-spb-2026-q4-metrics.json").read_text(encoding="utf-8")
    )
    for section, rows in (
        ("full", events),
        ("mask", [row for row in events if row.get("in_mask") == "1"]),
    ):
        section_gold = data.gold_from_manifest(rows)
        for metric_label, column in METRIC_KEYS.items():
            if metric_label not in published.get(section, {}).get("methods", {}):
                errors.append(f"metrics missing {section}/{metric_label}")
                continue
            report = metrics.binary_report(
                data.predictions_from_rows(wide, column), section_gold, metric_label
            )
            stored = published[section]["methods"][metric_label]
            for field in REPORT_FIELDS:
                if stored.get(field) != report.get(field):
                    errors.append(
                        f"metrics mismatch {section}/{metric_label}/{field}: "
                        f"stored={stored.get(field)!r} recomputed={report.get(field)!r}"
                    )

    if errors:
        print("INTEGRITY CHECK FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(
        f"OK: {len(events)} events, {len(EXPECTED_METHODS)} methods, "
        f"metrics match"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
