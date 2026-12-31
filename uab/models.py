"""Local rule baseline and optional YandexGPT relevance classifier."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Iterable

import requests

from . import rules

YANDEX_ENDPOINT = "https://ai.api.cloud.yandex.net/v1/responses"
DEFAULT_MODEL = "yandexgpt-5.1"
DEFAULT_PROMPT_TEMPLATE = """Ты аналитик Центра практического использования ИИ.

Реши, попадает ли новость вуза в ИИ-повестку:
- искусственный интеллект;
- нейросети;
- машинное обучение;
- генеративные модели;
- ИИ-продукты;
- ИИ-политика;
- ИИ-образование.

Смежная цифровая повестка без ИИ (цифровой приём,
обычные ИТ-программы, электронные сервисы) — НЕ ИИ-повестка.

Правила:
- Оценивай содержание новости, а не только отдельные слова.
- Не считай обычную автоматизацию доказательством использования ИИ.
- Если упоминается ИИ только в нерелевантном контексте,
  не включай новость в ИИ-повестку.
- Не додумывай отсутствующие в тексте сведения.

Верни строго JSON:
{{
  "relevant": true,
  "confidence": 0.0,
  "quote": "фрагмент до 200 знаков или пустая строка"
}}

Заголовок: {title}

Текст: {text}
"""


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


def _extract_json(text: str) -> dict[str, Any] | None:
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return None
    try:
        value = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


class YandexLLM:
    """Small client for Yandex AI Studio ``/v1/responses``.

    Credentials are read from ``YANDEX_API_KEY`` / ``YANDEX_FOLDER_ID`` (or
    the historical ``API_KEY`` / ``FOLDER_ID`` names). They are never written
    to the repository or to the prediction output.
    """

    def __init__(
        self,
        api_key: str | None = None,
        folder_id: str | None = None,
        model: str = DEFAULT_MODEL,
        timeout: int = 60,
        session: requests.Session | None = None,
        prompt_template: str | None = None,
        temperature: float = 0.0,
    ) -> None:
        self.api_key = (
            api_key or os.environ.get("YANDEX_API_KEY") or os.environ.get("API_KEY") or ""
        ).strip()
        self.folder_id = (
            folder_id
            or os.environ.get("YANDEX_FOLDER_ID")
            or os.environ.get("FOLDER_ID")
            or ""
        ).strip()
        self.model = model
        self.timeout = timeout
        self.session = session or requests.Session()
        self.prompt_template = prompt_template or DEFAULT_PROMPT_TEMPLATE
        self.temperature = temperature

    @property
    def available(self) -> bool:
        return bool(self.api_key and self.folder_id)

    def classify(self, title: str, text: str) -> dict[str, Any] | None:
        if not self.available:
            return None
        prompt = self.prompt_template.format(title=title, text=text[:5000])
        response = self.session.post(
            YANDEX_ENDPOINT,
            headers={
                "Authorization": f"Api-Key {self.api_key}",
                "x-folder-id": self.folder_id,
                "Content-Type": "application/json",
            },
            json={
                "model": f"gpt://{self.folder_id}/{self.model}",
                "input": prompt,
                "temperature": self.temperature,
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        payload = response.json()
        output = payload.get("output") or []
        raw = ""
        for item in output:
            for content in item.get("content") or []:
                if content.get("type") == "output_text":
                    raw += content.get("text", "")
        if not raw:
            raw = payload.get("output_text", "")
        parsed = _extract_json(raw)
        if parsed is None:
            return None
        try:
            confidence = float(parsed.get("confidence", 0.5))
        except (TypeError, ValueError):
            confidence = 0.5
        return {
            "relevant": bool(parsed.get("relevant")),
            "confidence": max(0.0, min(1.0, confidence)),
        }

    def predict(
        self,
        records: Iterable[dict[str, str]],
        *,
        limit: int = 0,
        delay: float = 1.0,
        progress: Any = print,
    ) -> tuple[dict[str, bool], dict[str, float], int]:
        """Return predictions, confidences, and the number of failed calls."""
        rows = list(records)
        if limit:
            rows = rows[:limit]
        predictions: dict[str, bool] = {}
        confidences: dict[str, float] = {}
        failed = 0
        for position, record in enumerate(rows, start=1):
            news_id = str(record.get("news_id") or "")
            if not news_id:
                continue
            try:
                result = self.classify(
                    record.get("title") or "", record.get("text") or ""
                )
            except Exception:
                result = None
            if result is None:
                failed += 1
            else:
                predictions[news_id] = bool(result["relevant"])
                confidences[news_id] = float(result["confidence"])
            if progress and (position % 10 == 0 or position == len(rows)):
                progress(
                    f"  LLM {position}/{len(rows)}: ok={len(predictions)} failed={failed}",
                    flush=True,
                )
            if delay and position < len(rows):
                time.sleep(delay)
        return predictions, confidences, failed
