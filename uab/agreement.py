"""Inter-annotator agreement for the binary `ai` / `not_ai` reference."""

from __future__ import annotations

import csv
import random
from pathlib import Path
from typing import Any, Mapping

LABELS = ("ai", "not_ai")


def read_annotations(path: str | Path) -> dict[str, dict[str, str]]:
    """Read ``news_id,label,note`` rows; labels must be ``ai`` or ``not_ai``."""
    result: dict[str, dict[str, str]] = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            news_id = (row.get("news_id") or "").strip()
            label = (row.get("label") or "").strip().lower()
            if not news_id:
                continue
            if label not in LABELS:
                raise ValueError(
                    f"строка {news_id}: нужен label 'ai' или 'not_ai', получено {label!r}"
                )
            if news_id in result:
                raise ValueError(f"дубль news_id: {news_id}")
            result[news_id] = {
                "label": label,
                "note": (row.get("note") or "").strip(),
            }
    return result


def _kappa_from_pairs(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    if not n:
        return 0.0
    observed = sum(1 for left, right in pairs if left == right) / n
    left_positive = sum(1 for left, _ in pairs if left == "ai") / n
    right_positive = sum(1 for _, right in pairs if right == "ai") / n
    expected = left_positive * right_positive + (1 - left_positive) * (
        1 - right_positive
    )
    if expected >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - expected) / (1 - expected)


def cohen_kappa(first: Mapping[str, str], second: Mapping[str, str]) -> float:
    """Cohen's kappa for two maps ``{news_id: label}`` with the same keys."""
    ids = sorted(first)
    return _kappa_from_pairs([(first[news_id], second[news_id]) for news_id in ids])


def bootstrap_kappa_ci(
    pairs: list[tuple[str, str]],
    *,
    resamples: int = 2000,
    seed: int = 20261221,
) -> tuple[float, float]:
    """Percentile bootstrap 95% CI for kappa over paired labels."""
    if not pairs:
        return 0.0, 0.0
    rng = random.Random(seed)
    values: list[float] = []
    for _ in range(resamples):
        sample = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        values.append(_kappa_from_pairs(sample))
    values.sort()
    low = values[int(0.025 * (len(values) - 1))]
    high = values[int(0.975 * (len(values) - 1))]
    return round(low, 3), round(high, 3)


def agreement_report(
    first: Mapping[str, Mapping[str, str]],
    second: Mapping[str, Mapping[str, str]],
    *,
    resamples: int = 2000,
    seed: int = 20261221,
) -> dict[str, Any]:
    """Agreement report plus a list of disagreements for adjudication."""
    first_ids = set(first)
    second_ids = set(second)
    if first_ids != second_ids:
        missing = sorted(first_ids - second_ids)
        extra = sorted(second_ids - first_ids)
        raise ValueError(
            f"наборы news_id не совпадают: не размечено {len(missing)}, "
            f"лишних {len(extra)}"
        )
    ids = sorted(first_ids)
    pairs = [
        (first[news_id]["label"], second[news_id]["label"]) for news_id in ids
    ]
    n = len(pairs)
    agreement = sum(1 for left, right in pairs if left == right) / n if n else 0.0
    kappa = _kappa_from_pairs(pairs)
    ci = bootstrap_kappa_ci(pairs, resamples=resamples, seed=seed)
    disagreements = [
        {
            "news_id": news_id,
            "annotator1": first[news_id]["label"],
            "annotator2": second[news_id]["label"],
            "note1": first[news_id].get("note", ""),
            "note2": second[news_id].get("note", ""),
        }
        for news_id in ids
        if first[news_id]["label"] != second[news_id]["label"]
    ]
    return {
        "n": n,
        "agreement": round(agreement, 3),
        "kappa": round(kappa, 3),
        "kappa_ci95": list(ci),
        "annotator1_ai": sum(
            1 for value in first.values() if value["label"] == "ai"
        ),
        "annotator2_ai": sum(
            1 for value in second.values() if value["label"] == "ai"
        ),
        "disagreements": disagreements,
    }


def format_report(report: Mapping[str, Any]) -> str:
    return (
        f"N={report['n']}; согласие={report['agreement']:.3f}; "
        f"Cohen's κ={report['kappa']:.3f} "
        f"(95% bootstrap CI {report['kappa_ci95'][0]:.3f}–{report['kappa_ci95'][1]:.3f}); "
        f"расхождений={len(report['disagreements'])}"
    )


def write_disagreements(
    path: str | Path, disagreements: list[Mapping[str, str]]
) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "news_id",
                "annotator1",
                "annotator2",
                "note1",
                "note2",
                "adjudicated",
                "adjudication_note",
            ],
        )
        writer.writeheader()
        for row in disagreements:
            writer.writerow(
                {
                    "news_id": row["news_id"],
                    "annotator1": row["annotator1"],
                    "annotator2": row["annotator2"],
                    "note1": row.get("note1", ""),
                    "note2": row.get("note2", ""),
                    "adjudicated": "",
                    "adjudication_note": "",
                }
            )
