"""Deterministic keyword baseline for AI-news relevance.

The rule is intentionally simple and transparent: it is a baseline, not a
claim that keywords are the best possible detector. It is the same rule family
used for the Herzen 2026 evaluation: an AI term in the title is enough; without
a title hit, the rule requires an AI term in the lead (first 300 characters)
and at least three distinct AI terms in the text.
"""

from __future__ import annotations

import re

PATTERNS = [
    ("ии", r"(?<![а-яa-z])ии(?![а-яa-z])"),
    # Stylised «ИИллюзИИ»: starts with ИИ but is not the abbreviation.
    ("ии-слово", r"(?<![а-яa-z])ии(?=[а-я])"),
    ("искусственный интеллект", r"искусственн\w*\s+интеллект"),
    ("нейросет", r"нейросет"),
    ("нейронная сеть", r"нейронн\w*\s+сет"),
    ("gpt", r"(?<![а-яa-z])gpt(?![а-яa-z])"),
    ("llm", r"(?<![а-яa-z])llm(?![а-яa-z])"),
    ("машинное обучение", r"машинн\w*\s+обучен"),
    ("machine learning", r"machine\s+learning"),
    ("ml", r"(?<![a-z])ml(?![a-z])"),
    ("ai", r"(?<![a-z])ai(?![a-z])"),
    ("artificial intelligence", r"artificial\s+intelligence"),
    ("artificial", r"(?<![a-z])artificial(?![a-z])"),
    ("нейроморфн", r"нейроморфн"),
    ("гигачат", r"гигачат|gigachat"),
    ("chatgpt", r"chatgpt"),
    ("языковая модель", r"языков\w*\s+модел"),
    ("OCR/NLP/RAG", r"(?<![a-z])(ocr|nlp|rag)(?![a-z])"),
    ("модели", r"deepseek|qwen|yandexgpt|kandinsky|кандинск|stable\s+diffusion|midjourney|(?<![a-z])sora(?![a-z])"),
    ("нейромодернизм", r"нейромодернизм"),
    ("deepfake", r"deepfake|дипфейк"),
    ("генератив", r"генератив"),
    ("сгенерирован", r"сгенерирован"),
    ("промпт", r"промпт"),
    ("чат-бот", r"чат-?бот"),
    ("компьютерное зрение", r"компьютерн\w*\s+зрен"),
    ("распознавание", r"распознаван"),
    ("датасет", r"датасет"),
    ("трансформер", r"трансформер"),
]
COMPILED = [(label, re.compile(pattern, re.IGNORECASE)) for label, pattern in PATTERNS]


def hits(text: str) -> set[str]:
    """Return distinct AI-term labels found in ``text``."""
    low = (text or "").lower().replace("ё", "е")
    return {label for label, rx in COMPILED if rx.search(low)}


def is_ai_relevant(title: str, text: str) -> tuple[bool, list[str]]:
    """Decision and the AI-term labels that caused it."""
    title_hits = hits(title)
    lead_hits = hits((text or "")[:300])
    text_hits = hits(text)
    found = sorted(title_hits | text_hits)
    if title_hits:
        return True, found
    if lead_hits and len(text_hits) >= 3:
        return True, found
    return False, found
