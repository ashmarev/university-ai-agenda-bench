# v0.2 — слепая вторая разметка

Рабочая ветка: `issue-1-blind-annotation`. Задача и критерии готовности —
в [issue #1](https://github.com/ashmarev/university-ai-agenda-bench/issues/1).

## Что здесь

- `annotator2_template.csv` — шаблон ответов на 130 core-новостей: только
  `position`, `news_id`, пустые `label` и `note`. Заголовков и текстов нет.
- `../../../tools/build_blind_sheet.py` — собирает слепую таблицу с заголовком
  и лидом **локально**, в gitignored `cache/`.
- `../../../tools/agreement.py` — считает согласие, Cohen's κ и 95% bootstrap
  CI, выгружает расхождения для арбитража.

## Инструкция разметчику

1. Не открывать `data/herzen-2026/labels_manual.csv`, `predictions.csv`,
   `results/`, коммиты с первой разметкой и ответы моделей до сдачи своей
   таблицы.
2. Разметить все 130 строк по кодовой книге из
   [`docs/method.md`](../../docs/method.md).
   Класс ставится по предмету новости: `ai` — если ИИ, нейросети, машинное
   обучение, генеративные модели, ИИ-продукт, исследование, политика, этика
   или образование с ИИ являются главным поводом; иначе `not_ai`. Цифровые
   сервисы и ИТ без ИИ — `not_ai`.
3. Источник для решения — заголовок и лид. Лид в слепой таблице — первый абзац
   текста, обрезанный до 700 знаков. Если лида не хватает, это повод
   поставить `note`, но не открывать полный текст без согласования.
4. Заполнить `label` (`ai` / `not_ai`) и по желанию `note` в
   `annotator2_template.csv` **после** генерации таблицы: строки должны идти
   в том же порядке `position`, что и в слепой таблице.
5. Не совещаться с первым разметчиком до фикsaции ответов. Raw-файл не
   переписывать задним числом.

## Как собрать слепую таблицу

```bash
python benchmark.py fetch --split core
python tools/build_blind_sheet.py
```

Получится:

```text
cache/annotation_sheet_v2.csv      # title + lead; НЕ коммитить (чужие тексты)
annotation/v2/annotator2_template.csv  # только ID; можно коммитить
```

Порядок строк одинаковый: `position` — связка между таблицей и шаблоном.
`cache/` уже в `.gitignore`.

## После сдачи разметки

```bash
python tools/agreement.py \
  --annotator1 data/herzen-2026/labels_manual.csv \
  --annotator2 annotation/v2/annotator2_template.csv \
  --json-out results/agreement.json \
  --disagreements-out annotation/v2/disagreements.csv
```

Скрипт проверит, что размечены все 130 core-строк, и посчитает:

- процент согласия;
- Cohen's κ и 95% bootstrap CI;
- число расхождений и файл для арбитража.

Целевой ориентир — κ ≥ 0.80. Если ниже, разобрать расхождения и при
необходимости уточнить кодовую книгу. После арбитража появляется
adjudicated-набор; raw-файлы обоих аннотаторов сохраняются отдельно.

## Что коммитить в ветку

- raw-разметку второго аннотатора (без текстов новостей);
- `results/agreement.json`;
- `annotation/v2/disagreements.csv` после арбитража (без текстов);
- обновлённые `docs/method.md`, README и `results/metrics.*`.

Заголовки, лиды и полные тексты новостей в ветку и PR не коммитятся.
