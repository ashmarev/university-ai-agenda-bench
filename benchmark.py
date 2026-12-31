#!/usr/bin/env python3
"""Command-line entry point for the University AI Agenda Bench.

Examples:
    python benchmark.py demo
    python benchmark.py fetch --split core
    python benchmark.py rules --split core
    python benchmark.py llm --split core --limit 20
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from uab import data, metrics
from uab.fetch import fetch_texts
from uab.models import YandexLLM, predict_rules

ROOT = Path(__file__).resolve().parent
DEFAULT_TEXTS = ROOT / "cache" / "texts.jsonl"


def _print_split(
    manifest: list[dict[str, str]],
    predictions: list[dict[str, str]],
    split: str,
    mask_only: bool = False,
) -> dict[str, dict]:
    selected = data.select_split(manifest, split)
    if mask_only:
        mask_predictions = data.predictions_from_rows(predictions, "mask")
        selected = [
            row for row in selected if mask_predictions.get(row["news_id"])
        ]
    gold = data.gold_from_manifest(selected)
    print(
        f"\n[{split}] новостей: {len(gold)}, "
        f"ai: {sum(1 for value in gold.values() if value)}, "
        f"not_ai: {sum(1 for value in gold.values() if not value)}"
    )
    result: dict[str, dict] = {}
    columns = [
        ("mask", "маска v0.3.3"),
        ("mask_v0_2_0", "маска v0.2.0"),
        ("rules", "правила"),
        ("embeddings_0_08", "эмбеддинги, порог 0.08"),
        ("tfidf_logreg", "TF-IDF + логистическая регрессия"),
        ("llm", "LLM (YandexGPT 5.1)"),
        ("llm_deepseek", "LLM (DeepSeek V4.1 Flash)"),
        ("llm_alice", "LLM (Alice AI)"),
        ("llm_alice_flash", "LLM (Alice AI Flash)"),
        ("llm_glm54", "LLM (GLM 5.4)"),
        ("llm_qwen36", "LLM (Qwen3.6-35B-A3B)"),
        ("llm_qwen4", "LLM (Qwen4-35B-A3B)"),
    ]
    for column, label in columns:
        values = data.predictions_from_rows(predictions, column)
        report = metrics.binary_report(values, gold, label)
        result[column] = report
        print("  " + metrics.format_report(report))
    scores = data.scores_from_rows(predictions)
    scores = {news_id: score for news_id, score in scores.items() if news_id in gold}
    if scores:
        best = metrics.best_threshold(scores, gold)
        result["embeddings_best_threshold"] = best
        print(
            f"  эмбеддинги, лучший порог {best['threshold']}: "
            f"P={best['precision']:.2f} R={best['recall']:.2f} F1={best['f1']:.2f} "
            "(порог подобран на этом же наборе — оптимистично)"
        )
    return result


def cmd_demo(args: argparse.Namespace) -> int:
    manifest = data.load_manifest()
    predictions = data.load_predictions()
    print("University AI Agenda Bench · 2026 (HSE-SPB Q4 stage 1)")
    print(
        "Бинарные метки: ai / not_ai. core = 121 double-blind, full = 133 Q4."
    )
    result: dict[str, dict] = {}
    splits = ["core", "full"] if args.split == "both" else [args.split]
    for split in splits:
        result[split] = _print_split(
            manifest, predictions, split, mask_only=args.mask_only
        )
    if args.json:
        print("\n" + json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    manifest = data.select_split(data.load_manifest(), args.split)
    print(
        f"Загрузка текстов: {len(manifest)} строк ({args.split}); "
        "тексты сохраняются только в локальный gitignored-кэш."
    )
    counters = fetch_texts(
        manifest,
        args.out,
        delay=args.delay,
        limit=args.limit,
        timeout=args.timeout,
        retries=args.retries,
        respect_robots=not args.no_robots,
    )
    print(f"Готово: {counters}")
    print(f"Кэш: {args.out}")
    return 0


def _live_records(
    args: argparse.Namespace,
) -> tuple[list[dict[str, str]], dict[str, bool], list[dict[str, str]]]:
    manifest = data.load_manifest()
    selected = data.select_split(manifest, args.split)
    gold = data.gold_from_manifest(selected)
    texts = data.texts_by_news(data.load_texts(args.texts))
    records = [
        texts[row["news_id"]]
        for row in selected
        if row["news_id"] in texts and texts[row["news_id"]].get("status") == "ok"
    ]
    return records, gold, selected


def cmd_rules(args: argparse.Namespace) -> int:
    records, gold, selected = _live_records(args)
    if not records:
        print(
            f"Нет локальных текстов в {args.texts}. "
            "Сначала: python benchmark.py fetch --split core"
        )
        return 1
    predictions = predict_rules(records)
    report = metrics.binary_report(predictions, gold, "правила (живой прогон)")
    print(
        f"Загружено текстов: {len(records)} из {len(selected)} "
        f"({args.split}); метрика по доступным строкам."
    )
    print(metrics.format_report(report))
    if args.out:
        data.write_predictions(args.out, predictions)
        print(f"Предсказания сохранены: {args.out}")
    return 0


def cmd_llm(args: argparse.Namespace) -> int:
    records, gold, selected = _live_records(args)
    if not records:
        print(
            f"Нет локальных текстов в {args.texts}. "
            "Сначала: python benchmark.py fetch --split core"
        )
        return 1
    client = YandexLLM(model=args.model)
    if not client.available:
        print(
            "Нет ключей: задайте YANDEX_API_KEY и YANDEX_FOLDER_ID "
            "(или API_KEY и FOLDER_ID)."
        )
        return 1
    predictions, confidences, failed = client.predict(
        records, limit=args.limit, delay=args.delay
    )
    report = metrics.binary_report(
        predictions, gold, f"LLM {args.model} (живой прогон)"
    )
    print(
        f"Загружено текстов: {len(records)} из {len(selected)}; "
        f"ошибок API: {failed}; метрика по доступным строкам."
    )
    print(metrics.format_report(report))
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=["news_id", "prediction", "confidence"]
            )
            writer.writeheader()
            for news_id in sorted(predictions):
                writer.writerow(
                    {
                        "news_id": news_id,
                        "prediction": "1" if predictions[news_id] else "0",
                        "confidence": f"{confidences.get(news_id, 0.0):.3f}",
                    }
                )
        print(f"Предсказания сохранены: {out}")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    manifest = data.load_manifest()
    selected = data.select_split(manifest, args.split)
    gold = data.gold_from_manifest(selected)
    rows = data.read_csv(args.predictions)
    values = data.predictions_from_rows(rows, args.column)
    report = metrics.binary_report(values, gold, args.column)
    print(metrics.format_report(report))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="University AI Agenda Bench: binary AI-news relevance on HSE-SPB 2026 Q4."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="показать метрики предвычисленных методов")
    demo.add_argument(
        "--split",
        choices=["core", "full", "both"],
        default="both",
        help="core = 121 double-blind, full = 133 Q4",
    )
    demo.add_argument(
        "--mask-only",
        action="store_true",
        help="оценивать только кандидатов маски",
    )
    demo.add_argument("--json", action="store_true", help="добавить JSON в конец вывода")
    demo.set_defaults(func=cmd_demo)

    fetch = sub.add_parser("fetch", help="скачать тексты в локальный gitignored-кэш")
    fetch.add_argument("--split", choices=["core", "full"], default="core")
    fetch.add_argument("--out", default=str(DEFAULT_TEXTS))
    fetch.add_argument("--delay", type=float, default=0.5)
    fetch.add_argument("--limit", type=int, default=0)
    fetch.add_argument("--timeout", type=int, default=25)
    fetch.add_argument("--retries", type=int, default=2)
    fetch.add_argument("--no-robots", action="store_true")
    fetch.set_defaults(func=cmd_fetch)

    rules_parser = sub.add_parser("rules", help="прогнать правила на локальных текстах")
    rules_parser.add_argument("--split", choices=["core", "full"], default="core")
    rules_parser.add_argument("--texts", default=str(DEFAULT_TEXTS))
    rules_parser.add_argument("--out", default="", help="CSV для предсказаний")
    rules_parser.set_defaults(func=cmd_rules)

    llm = sub.add_parser("llm", help="опционально: прогнать YandexGPT на локальных текстах")
    llm.add_argument("--split", choices=["core", "full"], default="core")
    llm.add_argument("--texts", default=str(DEFAULT_TEXTS))
    llm.add_argument("--model", default="yandexgpt-5.1")
    llm.add_argument("--limit", type=int, default=0)
    llm.add_argument("--delay", type=float, default=1.0)
    llm.add_argument("--out", default=str(ROOT / "cache" / "llm_predictions.csv"))
    llm.set_defaults(func=cmd_llm)

    evaluation = sub.add_parser("eval", help="оценить CSV с колонкой предсказаний")
    evaluation.add_argument("--predictions", required=True)
    evaluation.add_argument("--column", required=True)
    evaluation.add_argument("--split", choices=["core", "full"], default="core")
    evaluation.set_defaults(func=cmd_eval)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
