# Результаты

- `metrics.json` — машиночитаемые метрики по core (130) и full (1 405);
- `metrics.md` — человекочитаемая таблица;
- `mask_audit.json` — аудит маски кандидатов: 170 кандидатов, 65 `ai`, 19 `not_ai`, 86 без решения;
- `corpus_audit.json` — замороженный корпус 1 405 строк, SHA-256 манифеста и живая сверка 21.12.2026 (1 412, 7 post-snapshot);
- `alice_mask_audit_llm.json`, `alice_mask_audit_flash.json`, `deepseek_mask_audit.json` — LLM-триаж 1 235 новостей вне маски через Yandex AI Studio;
- `alice_mask_audit_review.json` — предварительный разбор флагов;
- `hse-spb-mask-audit.json` — holdout-сводка HSE-SPB 2026 (407 новостей, 153 кандидата, 52/52 `is_ai`, 42/42 ручных AI-позитива);
- `hse-spb-alice-llm.json`, `hse-spb-alice-flash.json`, `hse-spb-deepseek.json` — LLM-триаж 254 не-кандидатов HSE-SPB;
- `mask_validation.json` — решение 21.12.2026: маска v0.2 принята рабочей для пилота.

Пересчитать офлайн:

```bash
python benchmark.py demo
```

Пересчитать по живым текстам после `fetch`:

```bash
python benchmark.py rules --split core
python benchmark.py llm --split core --limit 20
```

Метрики в `metrics.json` получены по предвычисленным ответам из
`data/herzen-2026/predictions.csv`; это снимок, а не автоматически
обновляемый результат.
