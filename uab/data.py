"""Loading the public benchmark files and local text caches."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable, Mapping

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "2026"
EVENTS_PATH = DATA_DIR / "events.csv"
PREDICTIONS_PATH = ROOT / "benchmark" / "predictions.csv"
MANIFEST_PATH = EVENTS_PATH
LABELS_PATH = EVENTS_PATH
DEFAULT_TEXTS_PATH = ROOT / "cache" / "texts.jsonl"


def read_csv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_manifest(path: str | Path | None = None) -> list[dict[str, str]]:
    """Load the yearly event table (currently stage-1 HSE SPb Q4)."""
    rows = read_csv(path or MANIFEST_PATH)
    seen_event: set[str] = set()
    seen_news: set[str] = set()
    for row in rows:
        event_id = str(row.get("event_id", "")).strip()
        news_id = str(row.get("news_id", "")).strip()
        if not event_id or not news_id:
            raise ValueError("manifest row without event_id or news_id")
        if event_id in seen_event or news_id in seen_news:
            raise ValueError(f"duplicate event_id/news_id in manifest: {event_id}/{news_id}")
        seen_event.add(event_id)
        seen_news.add(news_id)
        label = str(row.get("label", "")).strip()
        if label not in ("ai", "not_ai"):
            raise ValueError(f"invalid gold label for {news_id}: {label!r}")
    return rows


def load_events(path: str | Path | None = None) -> list[dict[str, str]]:
    return load_manifest(path)


def load_labels(path: str | Path | None = None) -> list[dict[str, str]]:
    return read_csv(path or LABELS_PATH)


def load_predictions_long(path: str | Path | None = None) -> list[dict[str, str]]:
    """Load the long-format prediction table."""
    rows = read_csv(path or PREDICTIONS_PATH)
    if rows and "method" in rows[0]:
        _validate_prediction_rows(rows, load_manifest())
    return rows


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
    _validate_prediction_rows(rows, events)
    event_to_news = {row["event_id"]: row["news_id"] for row in events}
    by_news: dict[str, dict[str, str]] = {}
    result: list[dict[str, str]] = []
    for event in events:
        row = {"news_id": event["news_id"]}
        by_news[event["news_id"]] = row
        result.append(row)
    for prediction in rows:
        news_id = event_to_news[prediction["event_id"]]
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


def _validate_prediction_rows(
    rows: Iterable[dict[str, str]], events: Iterable[dict[str, str]]
) -> None:
    known = {row["event_id"] for row in events}
    seen: set[tuple[str, str]] = set()
    for row in rows:
        event_id = str(row.get("event_id", "")).strip()
        method = str(row.get("method", "")).strip()
        if not event_id:
            raise ValueError("prediction row without event_id")
        if event_id not in known:
            raise ValueError(f"unknown event_id in predictions: {event_id}")
        if not method:
            raise ValueError(f"prediction row without method for {event_id}")
        key = (event_id, method)
        if key in seen:
            raise ValueError(f"duplicate prediction for {event_id} / {method}")
        seen.add(key)
        value = str(row.get("prediction", "")).strip()
        if value not in ("", "0", "1", "true", "false"):
            raise ValueError(f"invalid prediction for {event_id}/{method}: {value!r}")


def gold_from_manifest(rows: Iterable[dict[str, str]]) -> dict[str, bool]:
    """Binary gold: only ``ai`` and ``not_ai`` are accepted."""
    result: dict[str, bool] = {}
    for row in rows:
        if not row.get("news_id"):
            continue
        label = str(row.get("label", "")).strip()
        if label not in ("ai", "not_ai"):
            raise ValueError(f"invalid gold label for {row['news_id']}: {label!r}")
        result[row["news_id"]] = label == "ai"
    return result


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
        else:
            raise ValueError(
                f"invalid prediction value for {row.get('news_id', '')}: {value!r}"
            )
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
