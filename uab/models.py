"""Local rule baseline."""

from __future__ import annotations

from typing import Iterable

from . import rules


def predict_rules(records: Iterable[dict[str, str]]) -> dict[str, bool]:
    result: dict[str, bool] = {}
    for record in records:
        news_id = str(record.get("news_id") or "")
        if not news_id:
            continue
        relevant, _ = rules.is_ai_relevant(
            record.get("title") or "", record.get("text") or ""
        )
        result[news_id] = relevant
    return result
