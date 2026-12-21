#!/usr/bin/env python3
"""Validate the frozen 1,405-row corpus and optionally re-check the live listing.

Static mode checks the manifest only. ``--live`` also crawls the public news
listing for the snapshot period and reports drift: items missing from the
manifest or items that appeared on the site after the snapshot.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "data" / "herzen-2026" / "manifest.csv"
EXPECTED_ROWS = 1405
EXPECTED_UNIQUE = 1405
EXPECTED_AI = 65
EXPECTED_NOT_AI = 1340
EXPECTED_CORE = 130
EXPECTED_MIN_DATE = "2026-01-12"
EXPECTED_MAX_DATE = "2026-12-07"
EXPECTED_MANIFEST_SHA256 = (
    "97a9871701080dafef0548f5315c8a452f409eb659d2e0c7f0363a063682b07e"
)
SOURCE_URL = "https://herzen.spb.ru/news-events/news/"
SNAPSHOT_FETCHED_AT = "2026-12-07T13:14:14+00:00"
USER_AGENT = "UniversityAIAgendaBench/0.1 (corpus audit; +https://github.com/ashmarev/university-ai-agenda-bench)"

MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5,
    "июня": 6, "июля": 7, "августа": 8, "сентября": 9, "октября": 10,
    "ноября": 11, "декабря": 12, "янв": 1, "фев": 2, "мар": 3,
    "апр": 4, "май": 5, "июн": 6, "июл": 7, "авг": 8, "сен": 9,
    "сент": 9, "окт": 10, "ноя": 11, "дек": 12,
}
DATE_RE = re.compile(
    r'card-date"><strong>(\d+)\s*</strong>\s*([А-Яа-яЁё]+)\s+(\d{4})'
)
CARD_SPLIT_RE = re.compile(r'(?=<div class="[^"]*news-item)')


def read_manifest(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def static_audit(manifest: list[dict[str, str]], path: Path) -> dict:
    ids = [row["news_id"] for row in manifest]
    dates = sorted(row["published_at"] for row in manifest if row.get("published_at"))
    labels = {}
    for row in manifest:
        labels[row["label"]] = labels.get(row["label"], 0) + 1
    core = sum(1 for row in manifest if str(row.get("in_core")) == "1")
    urls_ok = all(
        row.get("url", "").find(f"ELEMENT_ID={row['news_id']}") != -1
        for row in manifest
    )
    hashes_ok = all(
        re.fullmatch(r"[0-9a-f]{64}", row.get("text_sha256", "")) is not None
        for row in manifest
    )
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    checks = {
        "rows_expected": len(manifest) == EXPECTED_ROWS,
        "unique_news_ids": len(set(ids)) == EXPECTED_UNIQUE,
        "ai_expected": labels.get("ai") == EXPECTED_AI,
        "not_ai_expected": labels.get("not_ai") == EXPECTED_NOT_AI,
        "core_expected": core == EXPECTED_CORE,
        "date_range_expected": bool(dates)
        and dates[0] == EXPECTED_MIN_DATE
        and dates[-1] == EXPECTED_MAX_DATE,
        "url_matches_news_id": urls_ok,
        "text_sha256_present": hashes_ok,
        "manifest_sha256_expected": sha == EXPECTED_MANIFEST_SHA256,
    }
    return {
        "snapshot": {
            "source": SOURCE_URL,
            "published_from": dates[0] if dates else None,
            "published_to": dates[-1] if dates else None,
            "fetched_at_utc": SNAPSHOT_FETCHED_AT,
            "rows": len(manifest),
            "unique_news_ids": len(set(ids)),
            "ai": labels.get("ai", 0),
            "not_ai": labels.get("not_ai", 0),
            "in_core": core,
            "manifest_sha256": sha,
            "expected_manifest_sha256": EXPECTED_MANIFEST_SHA256,
            "checks": checks,
            "status": "frozen_snapshot" if all(checks.values()) else "checks_failed",
        }
    }


def parse_listing(html: str) -> dict[str, str]:
    """Return ``news_id -> ISO date`` for the cards on one listing page."""
    result: dict[str, str] = {}
    for part in CARD_SPLIT_RE.split(html):
        match = re.search(r'news-item[^>]*id="bx_3218110189_(\d+)"', part)
        if not match:
            continue
        date_match = DATE_RE.search(part)
        if not date_match:
            continue
        day, month_name, year = (
            int(date_match.group(1)),
            date_match.group(2).lower(),
            int(date_match.group(3)),
        )
        month = MONTHS.get(month_name)
        if not month:
            continue
        result.setdefault(
            match.group(1), f"{year:04d}-{month:02d}-{day:02d}"
        )
    return result


def live_check(
    manifest: list[dict[str, str]],
    *,
    snapshot_max: str = EXPECTED_MAX_DATE,
    delay: float = 0.15,
) -> dict:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    seen: dict[str, str] = {}
    pages = 0
    for page in range(1, 200):
        url = SOURCE_URL if page == 1 else f"{SOURCE_URL}?PAGEN_1={page}"
        response = None
        for attempt in range(3):
            try:
                response = session.get(url, timeout=30)
                if response.status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(1.5 * (attempt + 1))
        if response is None or response.status_code != 200:
            continue
        page_items = parse_listing(response.text)
        seen.update(page_items)
        pages = page
        dates = list(page_items.values())
        if dates and max(dates) < "2026-01-01":
            break
        time.sleep(delay)
    manifest_ids = {row["news_id"] for row in manifest}
    live_in_scope = {
        news_id: date
        for news_id, date in seen.items()
        if EXPECTED_MIN_DATE <= date <= snapshot_max
    }
    missing = sorted(manifest_ids - set(live_in_scope))
    extra = sorted(set(live_in_scope) - manifest_ids)
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": SOURCE_URL,
        "checked_through_date": snapshot_max,
        "pages_scanned": pages,
        "live_in_scope": len(live_in_scope),
        "missing_from_manifest": missing,
        "extra_in_live": [
            {"news_id": news_id, "published_at": live_in_scope[news_id]}
            for news_id in extra
        ],
        "extra_count": len(extra),
        "note": (
            "Live listing is checked only through the snapshot date. Extra items "
            "are additions/backfills after the frozen snapshot; the 1405-row "
            "manifest is not changed by this audit."
        ),
        "status": "match" if not missing and not extra else "drift_detected",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--out", default=str(ROOT / "results" / "corpus_audit.json"))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--delay", type=float, default=0.15)
    args = parser.parse_args()
    path = Path(args.manifest)
    manifest = read_manifest(path)
    result = static_audit(manifest, path)
    if args.live:
        result["live_check"] = live_check(manifest, delay=args.delay)
    Path(args.out).write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"Аудит: {args.out}")
    return 0 if result["snapshot"]["status"] == "frozen_snapshot" else 1


if __name__ == "__main__":
    raise SystemExit(main())
