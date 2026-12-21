#!/usr/bin/env python3
"""High-recall triage of news outside the mask with a Yandex AI Studio LLM.

Supported via --model: aliceai-llm, aliceai-llm-flash, deepseek-v4.1-flash, etc.
The historical filename alice_mask_audit.py is kept for compatibility.

This is an independent LLM screen, not a proof of recall. It only reports items
that the model thinks are AI-agenda news. Every flagged item still needs a human
decision.

Credentials: YANDEX_API_KEY / YANDEX_FOLDER_ID (or API_KEY / FOLDER_ID).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uab.masks import load_definition, match_names  # noqa: E402

ENDPOINT = "https://ai.api.cloud.yandex.net/v1/responses"
DEFAULT_MODEL = "aliceai-llm"
DEFAULT_PROMPT_VERSION = "1"

PROMPT_HEADER = """Ты проверяешь полноту поисковой маски по новостям вуза.
Для каждой новости реши, относится ли она к ИИ-повестке: главный повод —
искусственный интеллект, нейросети, машинное обучение, генеративные модели,
ИИ-продукты, ИИ-политика или ИИ-образование. Если ИИ упомянут попутно или
новость про цифровые сервисы без ИИ — false. Смежная цифровая повестка без
ИИ — false.
Верни строго JSON-объект вида
{"results":[{"news_id":"...","ai":true,"confidence":0.0}]}
без пояснений и без код-блока.

Список новостей:
"""


def read_texts(path: Path) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    with path.open(encoding="utf-8") as handle:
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


def credentials() -> tuple[str, str]:
    key = (os.environ.get("YANDEX_API_KEY") or os.environ.get("API_KEY") or "").strip()
    folder = (
        os.environ.get("YANDEX_FOLDER_ID") or os.environ.get("FOLDER_ID") or ""
    ).strip()
    return key, folder


def parse_results(raw: str) -> dict[str, dict]:
    match = re.search(r"\{.*\}", raw or "", re.S)
    if not match:
        raise ValueError("в ответе нет JSON-объекта")
    payload = json.loads(match.group(0))
    rows = payload.get("results")
    if not isinstance(rows, list):
        raise ValueError("в JSON нет массива results")
    result: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict) or not row.get("news_id"):
            continue
        try:
            confidence = float(row.get("confidence", 0.0))
        except (TypeError, ValueError):
            confidence = 0.0
        result[str(row["news_id"])] = {
            "ai": bool(row.get("ai")),
            "confidence": max(0.0, min(1.0, confidence)),
        }
    return result


def ask(
    session: requests.Session,
    key: str,
    folder: str,
    model: str,
    batch: list[dict[str, str]],
) -> dict[str, dict]:
    prompt = PROMPT_HEADER + json.dumps(batch, ensure_ascii=False, indent=2)
    response = session.post(
        ENDPOINT,
        headers={
            "Authorization": f"Api-Key {key}",
            "x-folder-id": folder,
            "Content-Type": "application/json",
        },
        json={
            "model": f"gpt://{folder}/{model}",
            "input": prompt,
            "temperature": 0.0,
        },
        timeout=180,
    )
    response.raise_for_status()
    payload = response.json()
    raw = ""
    for item in payload.get("output", []):
        for content in item.get("content") or []:
            if content.get("type") == "output_text":
                raw += content.get("text", "")
    return parse_results(raw)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument(
        "--texts",
        default=str(ROOT / "cache" / "texts_full.jsonl"),
        help="полный локальный кэш текстов (1405 строк)",
    )
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "data" / "herzen-2026" / "manifest.csv"),
        help="манифест проверяемого корпуса (news_id в первой колонке)",
    )
    parser.add_argument("--definition", default="")
    parser.add_argument("--out", default=str(ROOT / "results" / "alice_mask_audit.json"))
    parser.add_argument("--checkpoint", default=str(ROOT / "cache" / "alice_mask_audit.json"))
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--lead-chars", type=int, default=700)
    parser.add_argument("--delay", type=float, default=0.3)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    key, folder = credentials()
    if not key or not folder:
        print("Нет YANDEX_API_KEY/YANDEX_FOLDER_ID", file=sys.stderr)
        return 1
    definition = load_definition(args.definition or None)
    texts = read_texts(Path(args.texts))
    manifest = list(csv.DictReader(Path(args.manifest).open(encoding="utf-8-sig")))
    candidates: list[dict[str, str]] = []
    for row in manifest:
        news_id = row["news_id"]
        record = texts.get(news_id)
        if not record:
            continue
        title = record.get("title") or ""
        text = record.get("text") or ""
        if match_names(title, text, section="core", definition=definition):
            continue
        lead = " ".join(text.split("\n", 1)[0].split())[: args.lead_chars]
        candidates.append({"news_id": news_id, "title": title, "lead": lead})
    if args.limit:
        candidates = candidates[: args.limit]

    checkpoint_path = Path(args.checkpoint)
    done: dict[str, dict] = {}
    if checkpoint_path.exists():
        try:
            done = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            done = {}

    to_check = [row for row in candidates if row["news_id"] not in done]
    total = len(candidates)
    errors: list[str] = []
    batches = [
        to_check[start : start + args.batch_size]
        for start in range(0, len(to_check), args.batch_size)
    ]

    def run_batch(batch: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict[str, dict]]:
        local_session = requests.Session()
        return batch, ask(local_session, key, folder, args.model, batch)

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [pool.submit(run_batch, batch) for batch in batches]
        for future in as_completed(futures):
            try:
                batch, result = future.result()
                expected = {row["news_id"] for row in batch}
                missing = expected - set(result)
                if missing:
                    raise ValueError(f"модель не вернула news_id: {sorted(missing)[:5]}")
                done.update(result)
            except Exception as exc:
                errors.append(f"{type(exc).__name__}: {exc}")
                print(f"  ошибка батча: {errors[-1]}", file=sys.stderr)
            checkpoint_path.write_text(
                json.dumps(done, ensure_ascii=False, sort_keys=True), encoding="utf-8"
            )
            processed = min(total, len(done))
            print(
                f"  {processed}/{total} проверено, ошибок батчей: {len(errors)}",
                flush=True,
            )
    if args.delay:
        time.sleep(args.delay)
    flagged = [
        {"news_id": news_id, "confidence": row["confidence"]}
        for news_id, row in sorted(done.items())
        if row.get("ai")
    ]
    report = {
        "model": args.model,
        "provider": "Yandex AI Studio",
        "prompt_version": DEFAULT_PROMPT_VERSION,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "новости, не попавшие в core-маску v0.2",
        "input": f"title + first {args.lead_chars} chars of text",
        "batch_size": args.batch_size,
        "checked": len(done),
        "eligible": total,
        "errors": errors,
        "flagged_ai": flagged,
        "flagged_count": len(flagged),
        "note": (
            "LLM-триаж, не доказательство полноты. Каждый flagged-пункт "
            "требует ручного решения; отсутствие флагов не исключает пропуск."
        ),
    }
    Path(args.out).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Проверено: {len(done)}/{total}; flagged: {len(flagged)}; ошибок батчей: {len(errors)}")
    print(f"Отчёт: {args.out}")
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
