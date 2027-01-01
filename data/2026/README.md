# 2026

Целевой файл датасета — один файл на год со всеми вузами:
`events.csv`. Сейчас это stage-1 срез HSE-SPB Q4; после этапов 2–4 в него
добавляются HSE-SPB за весь год, СПбГУ и Herzen-2026 (v4.0.0). В файлах нет заголовков, лидов
и полных текстов.

| Файл | Строк | Что внутри |
|---|---:|---|
| `events.csv` | 133 | события Q4 HSE-SPB: `event_id`, `news_id`, вуз, год/квартал, метка, provenance, `in_core`, `in_mask`, `mask_version`, `text_sha256` |
| `predictions.csv` | 1596 | long-format: `event_id`, `method`, модель, версия prompt, параметры запуска, prediction, confidence/score, `run_id` |
| `mask_definition.json` | — | маска кандидатов v0.3.3: версия, нормализация, регулярки |
| `mask_versions/v0.2.0.json` | — | архив маски v0.2.0, восстановлен из git-истории радара |
| `l1_blind_manifest.csv` | 435 | text-free манифест полного 2026 года для L1 blind-разметки: `id`, вуз, дата, URL, `text_sha256` |

## События

- `event_id` — глобальный идентификатор вида `hse-spb:2227`;
- `news_id` — идентификатор события во внутренней базе радара;
- `university_id` / `university_name` / `university_role` — вуз и его роль;
- `year` / `quarter` — год и квартал;
- `label` — `ai` / `not_ai`;
- `label_source` — `manual_ai` / `manual_negative`;
- `label_note` — короткое примечание аннотатора, без цитат из текста;
- `annotation_provenance` — `double_blind` / `single_human`;
- `in_core` — флаг double-blind core;
- `in_mask` — флаг маски v0.3.3;
- `mask_version` — версия маски;
- `text_sha256` — хэш текста для сверки локального кэша.

Итого в stage-1: **133 события**, **29 `ai`**, **104 `not_ai`**;
121 `double_blind`, 12 `single_human`; 58 `in_mask`.

## Предсказания

`predictions.csv` хранится в long-format: одна строка на событие и метод.
Методы: маска v0.3.3, маска v0.2.0 (`mask_v0_2_0`), правила, эмбеддинги,
TF-IDF + логистическая регрессия (`tfidf_logreg`),
YandexGPT 5.1, DeepSeek V4.1 Flash, Alice AI, Alice AI Flash, GLM 5.4,
Qwen3.6-35B-A3B, Qwen4-35B-A3B.
Пустой `prediction` означает отсутствие ответа модели (покрытие).

## L1 blind 2026

`l1_blind_manifest.csv` — публичный text-free индекс 435 событий ВШЭ СПб за 2026 год для двойной слепой разметки L1. Полный рабочий файл с заголовками и текстами не публикуется по `docs/DATA_POLICY.md` и лежит в приватном радаре. В манифесте нет меток и текстов; поле `text_sha256` позволяет сверить локально загруженный текст.

## Ограничения

- HSE-SPB 2026 участвовал в донастройке маски v0.3.3, поэтому этот срез
  не является независимым holdout для неё;
- adjudication выполнял первый аннотатор — возможна привязка к его решениям;
- 12 событий хвоста размечены не double-blind, а single-human;
- срез зафиксирован на 133 событиях по состоянию на 30.12.2026.

## Политика

Полные тексты, заголовки, лиды и HTML в репозиторий не входят. Пользователь
загружает их локально по публичным URL. Разметка и метаданные — CC BY 4.0
(`DATA_LICENSE.md`).
