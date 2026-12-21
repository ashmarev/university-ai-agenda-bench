# Herzen 2026

Бинарный датасет по новостям РГПУ им. А. И. Герцена за 2026 год.

| Файл | Строк | Что внутри |
|---|---:|---|
| `labels_manual.csv` | 130 | ручная разметка (single-annotator reference): `news_id`, `url`, `published_at`, `label`, `label_source`, `label_note` |
| `manifest.csv` | 1 405 | весь корпус: `news_id`, `url`, `published_at`, `label`, `label_source`, `in_core`, `text_sha256` |
| `predictions.csv` | 1 405 | предвычисленные ответы: `rules`, `embeddings_0_08`, `embedding_score`, `llm`, `llm_confidence` |
| `mask_definition.json` | — | версионированная маска кандидатов: core, adjacent, excluded |
| `mask_candidates.csv` | 170 | кандидаты маски; 65 `ai`, 19 `not_ai`, 86 `unreviewed` |

## Метки

- `ai` — положительный класс;
- `not_ai` — отрицательный класс.

Класс `digital` удалён: бывшие цифровые новости теперь `not_ai`. Категории
`other` и `noise` из исходной рабочей разметки также не публикуются как
отдельные классы.

`label_source`:

- `manual_ai` — ручная метка `ai`;
- `manual_negative` — ручная метка `not_ai` (включая бывшие цифровые, прочие и
  подтверждённый шум правил);
- `assumed_negative` — строка вне ручной разметки; отрицательная метка
  предположительная.

`in_core=1` — новость входит в 130-строчную ручную разметку. `in_core=0` — только в
полный корпус.

## Хэши и тексты

Манифест заморожен на 1 405 строках; SHA-256 файла и живая сверка с сайтом —
в [`docs/corpus.md`](../../docs/corpus.md) и
[`results/corpus_audit.json`](../../results/corpus_audit.json). Тексты в
репозиторий не входят. Загрузка:

```bash
python benchmark.py fetch --split core
```

Кэш кладётся в `cache/texts.jsonl` и не должен коммититься.
