# University AI Agenda Dataset with Methods Benchmark

Открытый исследовательский проект по разработке и оценке методов обнаружения
ИИ-повестки в университетских новостных потоках. Первая версия — HSE-SPB 2026
Q4: 133 события, из них 121 double-blind и 12 single-human. Текущий релиз — v1.0.0; правила подписи и выпуска: [`docs/release.md`](docs/release.md).

Методы, пример использования и результаты v1.0.0 — в отдельном отчёте
[`docs/benchmark-v1.md`](docs/benchmark-v1.md).

## Уровни оценки

| Уровень | Задача | Что измеряется |
|---|---|---|
| L1 | Классификация новости | Precision / Recall / F1 на покрытых строках |
| L2 | Обнаружение по потоку | Recall полного потока и маски |
| L3 | Экономика обработки | Число кандидатов, доля потока, токены и оценка стоимости |

## Датасет

### 1. Сбор данных

Источник: публичный новостной поток `spb.hse.ru`. Q4 зафиксирован срезом по
состоянию на 30.12.2026; события после этой даты в снимок не входят.

| Квартал | Период | Событий |
|---|---|---:|
| Q4 2026 | 01.10–30.12 | 133 |

Q1–Q3 размечены первым аннотатором; double blind по ним ещё не выполнена
([issue #1](https://github.com/ashmarev/university-ai-agenda-bench/issues/1)).
Q4 — 133 события: 121 `double_blind` и 12 `single_human`. Полный снимок выбранного источника:
[`data/2026/events.csv`](data/2026/events.csv). Текущий issue #1 описывает
полный double blind всех 302 событий Q1–Q3; внутри маски Q4 — 58 событий
(29 `ai`, 29 `not_ai`).

### 2. Двойная слепая разметка (частичная) за Q4

В Q4 2026 ВШЭ СПб:

- **133 события**: 29 `ai`, 104 `not_ai`;
- **121 строка `double_blind`** — две независимые слепые человеческие разметки
  и adjudication первым аннотатором;
- **12 строк `single_human`** — события, появившиеся после blind-среза
  22.12.2026 (23–30.12.2026), размечены только первым аннотатором;
- согласие первой и второй разметки на 121 строке: **108/121 (89,3%)**,
  Cohen’s κ = **0,669**, расхождений — **13**;
- после adjudication: 27 `ai` и 94 `not_ai` на double-blind core; одно
  финальное решение (`news_id` 8873) пересмотрено с `ai` на `not_ai`;
- adjudication выполнял первый аннотатор — это ограничение, зафиксированное
  в данных. До adjudication: 18 общих positive, 90 общих negative, 3 случая
  «первый positive / второй negative» и 10 — наоборот; первый аннотатор
  относительно финального gold даёт P/R/F1 = 1,00/0,78/0,88, второй —
  0,86/0,89/0,87. Эти цифры описательные: финальный gold разрешал первый
  аннотатор, поэтому они не являются независимой оценкой.

Внутри полной маски Q4 — **58 событий** (29 `ai`, 29 `not_ai`): 54
`double_blind` (27 `ai`, 27 `not_ai`) и 4 `single_human` (2 `ai`, 2 `not_ai`).
Остальные 75 событий Q4 лежат вне маски.

Единый файл событий:
[`data/2026/events.csv`](data/2026/events.csv).
Поля: `event_id`, `news_id`, `university_id`, `university_name`,
`university_role`, `year`, `quarter`, `url`, `published_at`, `label`,
`label_source`, `label_note`, `annotation_provenance`, `in_core`, `in_mask`,
`mask_version`, `text_sha256`. Согласие и метрики:
[`results/hse-spb-2026-q4-agreement.json`](results/hse-spb-2026-q4-agreement.json).
Инструкция разметчика: [`docs/annotation-instructions.md`](docs/annotation-instructions.md).



### Политика данных

В репозиторий входят только метаданные, метки, маска и предвычисленные ответы
методов. Полные тексты, заголовки, лиды и HTML не публикуются; для живого
прогона пользователь загружает тексты к себе скриптом `benchmark.py fetch`.



## Использование

Тексты новостей в репозиторий не входят; для локального прогона:

```bash
python benchmark.py fetch --split full
```

Описание методов, пример использования датасета и результаты —
[`docs/benchmark-v1.md`](docs/benchmark-v1.md). Полный паспорт проекта —
[`docs/passport.md`](docs/passport.md).

## Ограничения

- датасет покрывает HSE-SPB Q4 2026 (133 события), а не весь университетский поток;
- 12 из 133 Q4-строк размечены одним аннотатором;
- Q1–Q3 размечены одним аннотатором и ещё не прошли double blind;
- Q4 участвовал в настройке маски v0.3.3, поэтому recall маски на Q4 — in-sample;
- adjudication в Q4 выполнял первый аннотатор;
- полные тексты и заголовки не публикуются по `docs/DATA_POLICY.md`.

## Документация

- [`docs/benchmark-v1.md`](docs/benchmark-v1.md) — методы, результаты и пример использования;
- [`docs/passport.md`](docs/passport.md) — паспорт решения;
- [`docs/presentation.pptx`](docs/presentation.pptx) — презентация;
- [`data/2026/README.md`](data/2026/README.md) — схема файлов и полей;
- [`docs/annotation-instructions.md`](docs/annotation-instructions.md) — инструкция разметчика;
- [`docs/holdout-protocol.md`](docs/holdout-protocol.md) — протокол независимого теста;
- [`docs/DATA_POLICY.md`](docs/DATA_POLICY.md) — политика данных;
- [`docs/release.md`](docs/release.md) — релизный процесс;
- [`CITATION.cff`](CITATION.cff) — цитирование.
