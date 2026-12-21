#!/usr/bin/env python3
"""Audit the retrieval mask against the manifest and local text cache.

A candidate is *not* a label. This script reports how many mask hits exist, how
many are already manually labelled, and how many still need review.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uab.masks import (  # noqa: E402
    load_definition,
    match_details,
    match_names,
    title_match_only,
)


def _read_csv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _read_texts(path: str | Path) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("status") == "ok" and record.get("news_id"):
                result[str(record["news_id"])] = record
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--texts",
        default=str(ROOT / "cache" / "texts.jsonl"),
        help="JSONL-кэш после benchmark.py fetch --split full",
    )
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "data" / "herzen-2026" / "manifest.csv"),
    )
    parser.add_argument(
        "--labels",
        default=str(ROOT / "data" / "herzen-2026" / "labels_manual.csv"),
    )
    parser.add_argument(
        "--definition",
        default=str(ROOT / "data" / "herzen-2026" / "mask_definition.json"),
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "results" / "mask_audit.json"),
    )
    parser.add_argument(
        "--candidates-out",
        default=str(ROOT / "data" / "herzen-2026" / "mask_candidates.csv"),
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="не падать, если загружена только часть корпуса",
    )
    args = parser.parse_args()

    definition = load_definition(args.definition)
    manifest = _read_csv(args.manifest)
    labels = {row["news_id"]: row["label"] for row in _read_csv(args.labels)}
    texts = _read_texts(args.texts)
    missing = [row["news_id"] for row in manifest if row["news_id"] not in texts]
    if missing and not args.allow_partial:
        print(
            f"В кэше нет {len(missing)} из {len(manifest)} текстов. "
            "Для полного аудита: python benchmark.py fetch --split full",
            file=sys.stderr,
        )
        return 1

    candidates: list[dict[str, str]] = []
    title_candidates: set[str] = set()
    adjacent_ids: set[str] = set()
    for row in manifest:
        news_id = row["news_id"]
        record = texts.get(news_id)
        if not record:
            continue
        title = record.get("title") or ""
        text = record.get("text") or ""
        details = match_details(title, text, section="core", definition=definition)
        if details:
            core_names = sorted({item["name"] for item in details})
            matched_in = sorted(
                f"{item['name']} ({'title' if item['title'] == '1' else 'text'})"
                for item in details
            )
            candidates.append(
                {
                    "news_id": news_id,
                    "url": row.get("url", ""),
                    "published_at": row.get("published_at", ""),
                    "label": labels.get(news_id, ""),
                    "review_status": "reviewed" if news_id in labels else "unreviewed",
                    "label_source": row.get("label_source", ""),
                    "in_core": row.get("in_core", ""),
                    "core_masks": "; ".join(core_names),
                    "matched_in": "; ".join(matched_in),
                    "title_masks": "; ".join(
                        title_match_only(
                            title, section="core", definition=definition
                        )
                    ),
                }
            )
        if title_match_only(title, section="core", definition=definition):
            title_candidates.add(news_id)
        if match_names(title, text, section="adjacent", definition=definition):
            adjacent_ids.add(news_id)

    positives = {news_id for news_id, label in labels.items() if label == "ai"}
    candidate_ids = {row["news_id"] for row in candidates}
    full_positive_ids = candidate_ids & positives
    full_unreviewed = {
        row["news_id"] for row in candidates if row["review_status"] == "unreviewed"
    }
    title_positive_ids = title_candidates & positives
    title_unreviewed = {
        row["news_id"] for row in candidates
        if row["news_id"] in title_candidates and row["review_status"] == "unreviewed"
    }
    audit = {
        "definition_version": definition.get("version"),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": {
            "manifest_rows": len(manifest),
            "texts_loaded": len(texts),
            "missing_texts": len(missing),
        },
        "full_text": {
            "candidates": len(candidate_ids),
            "labeled_ai": len(candidate_ids & positives),
            "labeled_not_ai": sum(
                1
                for row in candidates
                if row["label"] and row["label"] != "ai"
            ),
            "unreviewed": len(full_unreviewed),
            "positives_total": len(positives),
            "positives_in_mask": len(full_positive_ids),
            "positives_missed": len(positives - full_positive_ids),
            "adjacent_candidates": len(adjacent_ids),
        },
        "title_only": {
            "candidates": len(title_candidates),
            "labeled_ai": len(title_positive_ids),
            "unreviewed": len(title_unreviewed),
            "positives_missed": len(positives - title_positive_ids),
            "missed_ai_ids": sorted(positives - title_positive_ids),
        },
        "status": (
            "manual_review_complete"
            if not full_unreviewed
            else "manual_review_incomplete"
        ),
    }
    Path(args.out).write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if args.candidates_out:
        candidates.sort(key=lambda row: row["news_id"])
        with Path(args.candidates_out).open(
            "w", encoding="utf-8", newline=""
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=list(candidates[0]))
            writer.writeheader()
            writer.writerows(candidates)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print(f"Кандидаты: {args.candidates_out}")
    print(f"Аудит: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
