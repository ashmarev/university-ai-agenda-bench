"""Deterministic keyword baseline for AI-news relevance on HSE-SPB 2026 Q4.

Rules are intentionally transparent: an AI term in the title is enough;
otherwise an AI term in the lead (first 300 characters) plus at least three
distinct AI terms in the text.
"""

from __future__ import annotations

import re

_SHORT_LEFT = r"(?<![a-zа-я0-9_])"
_SHORT_RIGHT = r"(?![a-zа-я0-9_])"

PATTERNS = [
    ('ии', '(?<![a-zа-я0-9_])ии(?![a-zа-я0-9_])'),
    ('ии-слово', '(?<![а-яa-z])ии(?=[а-я])'),
    ('искусственный интеллект', 'искусственн\\w*\\s+интеллект'),
    ('нейросет', 'нейросет'),
    ('нейронная сеть', 'нейронн\\w*\\s+сет'),
    ('gpt', '(?<![а-яa-z])gpt(?![а-яa-z])'),
    ('llm', '(?<![а-яa-z])llm(?![а-яa-z])'),
    ('машинное обучение', 'машинн\\w*\\s+обучен'),
    ('machine learning', 'machine\\s+learning'),
    ('ml', '(?<![a-zа-я0-9_])ml(?![a-zа-я0-9_])'),
    ('ai', '(?<![a-zа-я0-9_])ai(?![a-zа-я0-9_])'),
    ('artificial intelligence', 'artificial\\s+intelligence'),
    ('artificial', '(?<![a-z])artificial(?![a-z])'),
    ('нейроморфн', 'нейроморфн'),
    ('гигачат', 'гигачат|gigachat'),
    ('chatgpt', 'chatgpt'),
    ('языковая модель', 'языков\\w*\\s+модел'),
    ('OCR/NLP/RAG', '(?<![a-z])(ocr|nlp|rag)(?![a-z])'),
    ('нейромодернизм', 'нейромодернизм'),
    ('deepfake', 'deepfake|дипфейк'),
    ('генератив', '(?<![а-яa-z])генератив'),
    ('сгенерирован', 'сгенерирован'),
    ('промпт', 'промпт'),
    ('компьютерное зрение', 'компьютерн\\w*\\s+зрен'),
    ('распознавание', 'распознаван'),
    ('датасет', 'датасет'),
    ('трансформер', 'трансформер'),
]
COMPILED = [(label, re.compile(pattern, re.IGNORECASE)) for label, pattern in PATTERNS]


def hits(text: str) -> set[str]:
    low = (text or "").lower().replace("ё", "е")
    return {label for label, rx in COMPILED if rx.search(low)}


def is_ai_relevant(title: str, text: str) -> tuple[bool, list[str]]:
    title_hits = hits(title)
    lead_hits = hits((text or "")[:300])
    text_hits = hits(text)
    found = sorted(title_hits | text_hits)
    if title_hits:
        return True, found
    if lead_hits and len(text_hits) >= 3:
        return True, found
    return False, found
