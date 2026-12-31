"""Loading the public benchmark files and local text caches."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable, Mapping

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "2026"
EVENTS_PATH = DATA_DIR / "events.csv"
PREDICTIONS_PATH = DATA_DIR / "predictions.csv"
MANIFEST_PATH = EVENTS_PATH
LABELS_PATH = EVENTS_PATH
DEFAULT_TEXTS_PATH = ROOT / "cache" / "texts.jsonl"


def read_csv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_manifest(path: str | Path | None = None) -> list[dict[str, str]]:
    """Load the yearly event table (currently stage-1 HSE SPb Q4)."""
    return read_csv(path or MANIFEST_PATH)


def load_events(path: str | Path | None = None) -> list[dict[str, str]]:
    return load_manifest(path)


def load_labels(path: str | Path | None = None) -> list[dict[str, str]]:
    return read_csv(path or LABELS_PATH)


def load_predictions_long(path: str | Path | None = None) -> list[dict[str, str]]:
    """Load the long-format prediction table."""
    return read_csv(path or PREDICTIONS_PATH)


def load_predictions(path: str | Path | None = None) -> list[dict[str, str]]:
    """Load predictions as the historical wide row shape for CLI/tests.

    Canonical storage is long-format ``event_id, method, ...``.  The helper
    pivots it back to ``news_id`` plus one column per method (and the
    ``embedding_score`` column) so existing evaluation code keeps working.
    A wide CSV is still accepted for backwards compatibility.
    """
    rows = read_csv(path or PREDICTIONS_PATH)
    if not rows or "method" not in rows[0]:
        return rows
    events = load_manifest()
    event_to_news = {row["event_id"]: row["news_id"] for row in events}
    by_news: dict[str, dict[str, str]] = {}
    result: list[dict[str, str]] = []
    for event in events:
        row = {"news_id": event["news_id"]}
        by_news[event["news_id"]] = row
        result.append(row)
    for prediction in rows:
        news_id = event_to_news.get(prediction.get("event_id", ""))
        if news_id is None:
            continue
        row = by_news[news_id]
        method = prediction.get("method", "")
        value = str(prediction.get("prediction", "")).strip()
        if value in ("0", "1"):
            row[method] = value
        elif value.lower() in ("true", "false"):
            row[method] = "1" if value.lower() == "true" else "0"
        confidence = str(prediction.get("confidence", "")).strip()
        if confidence:
            row[method + "_confidence"] = confidence
        if method == "embeddings_0_08":
            score = str(prediction.get("score", "")).strip()
            if score:
                row["embedding_score"] = score
    return result


def select_split(
    rows: Iterable[dict[str, str]], split: str = "core"
) -> list[dict[str, str]]:
    """Return the double-blind core (121) or the full Q4 snapshot (133)."""
    rows = list(rows)
    if split == "full":
        return rows
    if split == "core":
        return [row for row in rows if str(row.get("in_core", "")).strip() == "1"]
    raise ValueError("split must be 'core' or 'full'")


def gold_from_manifest(rows: Iterable[dict[str, str]]) -> dict[str, bool]:
    """Binary gold: ``ai`` is positive, everything else is ``not_ai``."""
    return {
        row["news_id"]: row["label"].strip() == "ai"
        for row in rows
        if row.get("news_id")
    }


def predictions_from_rows(
    rows: Iterable[dict[str, str]], column: str
) -> dict[str, bool]:
    """Boolean predictions from a CSV column; empty cells are skipped."""
    result: dict[str, bool] = {}
    for row in rows:
        value = str(row.get(column, "")).strip()
        if value in ("", "0", "1"):
            if value in ("0", "1"):
                result[row["news_id"]] = value == "1"
            continue
        if value.lower() in ("true", "false"):
            result[row["news_id"]] = value.lower() == "true"
    return result


def scores_from_rows(
    rows: Iterable[dict[str, str]], column: str = "embedding_score"
) -> dict[str, float]:
    result: dict[str, float] = {}
    for row in rows:
        value = str(row.get(column, "")).strip()
        if not value:
            continue
        try:
            result[row["news_id"]] = float(value)
        except ValueError:
            continue
    return result


def load_texts(path: str | Path | None = None) -> list[dict[str, str]]:
    """Load locally fetched article records from a JSONL cache.

    The cache is intentionally gitignored: it contains full source texts and
    must not be published.
    """
    path = Path(path or DEFAULT_TEXTS_PATH)
    if not path.exists():
        return []
    records: list[dict[str, str]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def texts_by_news(rows: Iterable[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["news_id"]: row for row in rows if row.get("news_id")}


def write_predictions(
    path: str | Path, predictions: Mapping[str, bool]
) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["news_id", "prediction"])
        writer.writeheader()
        for news_id in sorted(predictions):
            writer.writerow(
                {"news_id": news_id, "prediction": "1" if predictions[news_id] else "0"}
            )
