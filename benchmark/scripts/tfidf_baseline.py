#!/usr/bin/env python3
"""Supervised TF-IDF + logistic-regression baseline (5-fold OOF on Q4)."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from benchmark.uab import data, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--texts", default=str(ROOT / "cache" / "texts.jsonl"))
    parser.add_argument("--out", default=str(ROOT / "cache" / "tfidf_predictions.csv"))
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()

    rows = data.load_manifest()
    gold = data.gold_from_manifest(rows)
    cached = data.texts_by_news(data.load_texts(args.texts))
    records = [cached.get(row["news_id"]) for row in rows]
    if any(record is None or record.get("status") != "ok" for record in records):
        print("Нет полного локального кэша текстов для Q4: сначала запустите "
              "`python benchmark/benchmark.py fetch --split full`.")
        return 1

    ids = [row["news_id"] for row in rows]
    y = [int(gold[news_id]) for news_id in ids]
    x = [
        (record.get("title") or "") + "\n" + (record.get("text") or "")[:5000]
        for record in records
    ]
    folds = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=args.seed)
    probabilities: dict[str, float] = {}
    for train, test in folds.split(x, y):
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=5000,
            sublinear_tf=True,
            lowercase=True,
        )
        train_x = vectorizer.fit_transform([x[i] for i in train])
        test_x = vectorizer.transform([x[i] for i in test])
        classifier = LogisticRegression(
            C=1.0, class_weight="balanced", max_iter=2000, random_state=args.seed
        )
        classifier.fit(train_x, [y[i] for i in train])
        for index, probability in zip(test, classifier.predict_proba(test_x)[:, 1]):
            probabilities[ids[index]] = float(probability)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["news_id", "probability", "prediction"]
        )
        writer.writeheader()
        for news_id in sorted(ids, key=int):
            writer.writerow(
                {
                    "news_id": news_id,
                    "probability": f"{probabilities[news_id]:.6f}",
                    "prediction": "1"
                    if probabilities[news_id] >= args.threshold
                    else "0",
                }
            )

    print(f"TF-IDF + logistic regression, {args.folds}-fold OOF (threshold "
          f"{args.threshold}); Q4 labels are used for training, so this is "
          "not an independent holdout.")
    print(f"Сохранено: {out}")
    for split in ("full", "mask"):
        selected = data.select_split(rows, "full")
        if split == "mask":
            selected = [row for row in selected if row["in_mask"] == "1"]
        selected_gold = data.gold_from_manifest(selected)
        predictions = {
            news_id: probabilities[news_id] >= args.threshold
            for news_id in selected_gold
        }
        report = metrics.binary_report(predictions, selected_gold, "tfidf_logreg")
        print(f"  {split}: " + metrics.format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
