"""Binary classification metrics used by the benchmark.

All functions work on ``{news_id: truth_or_prediction}`` mappings, where
``news_id`` is a string. Predictions missing for a gold item are treated as
uncovered, not as a negative prediction.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

import math
import random


def binary_counts(
    predictions: Mapping[str, bool], gold: Mapping[str, bool]
) -> dict[str, int]:
    """TP/FP/FN/TN over items that have both a prediction and a gold label."""
    tp = fp = fn = tn = 0
    for news_id, truth in gold.items():
        if news_id not in predictions:
            continue
        guess = bool(predictions[news_id])
        if truth and guess:
            tp += 1
        elif truth and not guess:
            fn += 1
        elif guess:
            fp += 1
        else:
            tn += 1
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}


def binary_report(
    predictions: Mapping[str, bool],
    gold: Mapping[str, bool],
    label: str = "",
) -> dict[str, Any]:
    """Precision, recall, F1 and coverage against a binary reference."""
    counts = binary_counts(predictions, gold)
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    covered = tp + fp + fn + counts["tn"]
    gold_positive = sum(1 for value in gold.values() if value)
    covered_positive = tp + fn
    uncovered = len(gold) - covered
    uncovered_positive = gold_positive - covered_positive
    strict_recall = tp / gold_positive if gold_positive else 0.0
    return {
        "label": label,
        "coverage": covered,
        "gold_total": len(gold),
        "gold_positive": gold_positive,
        "covered_positive": covered_positive,
        "uncovered": uncovered,
        "uncovered_positive": uncovered_positive,
        "strict_fn": fn + uncovered_positive,
        "strict_recall": round(strict_recall, 3),
        **counts,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
    }


def best_threshold(
    scores: Mapping[str, float],
    gold: Mapping[str, bool],
    step: float = 0.005,
    low: float = 0.0,
    high: float = 0.3,
) -> dict[str, Any]:
    """Find the best F1 threshold on the same set.

    This is reported for transparency only. Because the threshold is selected
    and evaluated on the same rows, the number is optimistic and should not be
    compared directly with a fixed-threshold baseline.
    """
    best: dict[str, Any] = {
        "threshold": 0.0,
        "f1": -1.0,
        "precision": 0.0,
        "recall": 0.0,
    }
    value = low
    while value <= high + 1e-9:
        predictions = {key: score >= value for key, score in scores.items()}
        report = binary_report(predictions, gold)
        if report["f1"] > best["f1"]:
            best = {
                "threshold": round(value, 3),
                "f1": report["f1"],
                "precision": report["precision"],
                "recall": report["recall"],
            }
        value += step
    return best


def format_report(report: Mapping[str, Any]) -> str:
    return (
        f"{report['label']}: P={report['precision']:.2f} "
        f"R={report['recall']:.2f} F1={report['f1']:.2f} "
        f"(покрытие {report['coverage']}/{report['gold_total']}; "
        f"непокрытых positive={report['uncovered_positive']}; "
        f"strict R={report['strict_recall']:.2f}; "
        f"TP={report['tp']} FP={report['fp']} FN={report['fn']} TN={report['tn']})"
    )


def sample_gold(
    positives: Iterable[str], negatives: Iterable[str], sample: int = 0
) -> dict[str, bool]:
    """Reference set for a sampled evaluation: all positives plus N negatives."""
    gold = {news_id: True for news_id in positives}
    negatives = list(negatives)
    if sample and sample < len(negatives):
        step = len(negatives) / sample
        negatives = [negatives[int(index * step)] for index in range(sample)]
    gold.update({news_id: False for news_id in negatives})
    return gold


def confusion_table(report: Mapping[str, Any]) -> str:
    """Compact human-readable confusion matrix for one method."""
    return (
        f"| {report['label']} | {report['precision']:.2f} | "
        f"{report['recall']:.2f} | {report['f1']:.2f} | "
        f"{report['coverage']}/{report['gold_total']} | "
        f"{report['tp']}/{report['fp']}/{report['fn']}/{report['tn']} |"
    )

def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denom
    margin = z * math.sqrt(
        p * (1.0 - p) / total + z * z / (4.0 * total * total)
    ) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def bootstrap_f1(
    predictions: Mapping[str, bool],
    gold: Mapping[str, bool],
    *,
    resamples: int = 2000,
    seed: int = 42,
) -> tuple[float, float]:
    """Percentile bootstrap interval for F1 on covered items."""
    items = [(gold[key], predictions[key]) for key in gold if key in predictions]
    if not items:
        return (0.0, 0.0)
    rng = random.Random(seed)
    values: list[float] = []
    for _ in range(resamples):
        sample = [items[rng.randrange(len(items))] for _ in items]
        tp = sum(1 for truth, guess in sample if truth and guess)
        fp = sum(1 for truth, guess in sample if not truth and guess)
        fn = sum(1 for truth, guess in sample if truth and not guess)
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
        values.append(f1)
    values.sort()
    lo = values[int(0.025 * resamples)]
    hi = values[min(resamples - 1, int(0.975 * resamples))]
    return (lo, hi)


def confidence_report(
    predictions: Mapping[str, bool],
    gold: Mapping[str, bool],
    *,
    resamples: int = 2000,
    seed: int = 42,
) -> dict[str, tuple[float, float]]:
    """95% CIs for precision, covered recall, strict recall and F1."""
    report = binary_report(predictions, gold)
    return {
        "precision": wilson_interval(report["tp"], report["tp"] + report["fp"]),
        "recall": wilson_interval(report["tp"], report["tp"] + report["fn"]),
        "strict_recall": wilson_interval(report["tp"], report["gold_positive"]),
        "f1": bootstrap_f1(predictions, gold, resamples=resamples, seed=seed),
    }

