#!/usr/bin/env python3
"""Build a blind annotation sheet for the second coder.

The sheet contains the title and lead of each of the 130 core news items, but
not the old labels, URLs, model predictions, or the first annotator's notes.
It is written to the gitignored ``cache/`` directory and must not be committed.
The empty answer template can be committed because it contains IDs only.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "data" / "herzen-2026" / "manifest.csv"),
    )
    parser.add_argument(
        "--texts",
        default=str(ROOT / "cache" / "texts.jsonl"),
        help="локальный кэш, созданный benchmark.py fetch --split core",
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "cache" / "annotation_sheet_v2.csv"),
        help="gitignored CSV с заголовком и лидом для разметчика",
    )
    parser.add_argument(
        "--template",
        default=str(ROOT / "annotation" / "v2" / "annotator2_template.csv"),
        help="шаблон ответов без текстов; его можно коммитить",
    )
    parser.add_argument("--seed", type=int, default=20261221)
    parser.add_argument(
        "--lead-chars",
        type=int,
        default=700,
        help="длина лида: первый абзац текста, обрезанный до N знаков",
    )
    args = parser.parse_args()

    with Path(args.manifest).open(encoding="utf-8-sig", newline="") as handle:
        core = [
            row for row in csv.DictReader(handle)
            if str(row.get("in_core", "")).strip() == "1"
        ]
    ids = {row["news_id"] for row in core}

    texts: dict[str, dict[str, str]] = {}
    text_path = Path(args.texts)
    if text_path.exists():
        with text_path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("status") == "ok":
                    texts[str(record.get("news_id"))] = record
    missing = sorted(ids - set(texts))
    if missing:
        print(
            f"Не хватает {len(missing)} текстов в {text_path}. "
            "Сначала: python benchmark.py fetch --split core",
            file=sys.stderr,
        )
        return 1

    rng = random.Random(args.seed)
    rng.shuffle(core)
    with Path(args.out).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["position", "news_id", "title", "lead"]
        )
        writer.writeheader()
        for position, row in enumerate(core, start=1):
            record = texts[row["news_id"]]
            lead = (record.get("text") or "").split("\n", 1)[0]
            lead = " ".join(lead.split())[: args.lead_chars]
            writer.writerow(
                {
                    "position": position,
                    "news_id": row["news_id"],
                    "title": record.get("title", ""),
                    "lead": lead,
                }
            )
    with Path(args.template).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["position", "news_id", "label", "note"]
        )
        writer.writeheader()
        for position, row in enumerate(core, start=1):
            writer.writerow(
                {
                    "position": position,
                    "news_id": row["news_id"],
                    "label": "",
                    "note": "",
                }
            )
    print(f"Слепая таблица: {args.out}")
    print(f"Шаблон ответов: {args.template}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
