"""Retrieval mask for candidate AI-news.

A mask match is not a label: it only marks a news item for manual review.
The canonical definition lives in ``data/herzen-2026/mask_definition.json``.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEFINITION = ROOT / "data" / "herzen-2026" / "mask_definition.json"


def normalize(text: str) -> str:
    return (text or "").lower().replace("ё", "е")


@lru_cache(maxsize=8)
def _load(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_definition(path: str | Path | None = None) -> dict[str, Any]:
    return _load(str(Path(path) if path else DEFAULT_DEFINITION))


def compiled_section(
    definition: Mapping[str, Any], section: str = "core"
) -> list[tuple[str, re.Pattern[str]]]:
    entries = definition.get(section) or []
    return [
        (entry["name"], re.compile(entry["regex"], re.IGNORECASE))
        for entry in entries
    ]


def match_details(
    title: str,
    text: str,
    *,
    section: str = "core",
    definition: Mapping[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Return matched mask names and whether each matched in title or text."""
    definition = definition or load_definition()
    title_norm = normalize(title)
    text_norm = normalize(text)
    found: list[dict[str, str]] = []
    for name, rx in compiled_section(definition, section):
        in_title = bool(rx.search(title_norm))
        in_text = bool(rx.search(text_norm))
        if in_title or in_text:
            found.append(
                {
                    "name": name,
                    "title": "1" if in_title else "0",
                    "text": "1" if in_text else "0",
                }
            )
    return found


def match_names(
    title: str,
    text: str,
    *,
    section: str = "core",
    definition: Mapping[str, Any] | None = None,
) -> list[str]:
    return [
        item["name"]
        for item in match_details(
            title, text, section=section, definition=definition
        )
    ]


def is_candidate(
    title: str,
    text: str,
    *,
    section: str = "core",
    definition: Mapping[str, Any] | None = None,
) -> bool:
    return bool(
        match_names(title, text, section=section, definition=definition)
    )


def title_match_only(
    title: str,
    *,
    section: str = "core",
    definition: Mapping[str, Any] | None = None,
) -> list[str]:
    definition = definition or load_definition()
    title_norm = normalize(title)
    result: list[str] = []
    for name, rx in compiled_section(definition, section):
        if rx.search(title_norm):
            result.append(name)
    return result
