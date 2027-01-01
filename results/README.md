# Результаты

- `hse-spb-2026-q4-agreement.json` — согласие первой и второй слепой разметки
  Q4: 108/121 (89,3%), Cohen’s κ = 0,669, 13 расхождений;
- `hse-spb-2026-q4-alice-audit.json` — прогон Alice AI LLM: 130/133 покрытие, 3 content-filter отказа;
- `hse-spb-2026-q4-alice-flash-audit.json` — Alice AI LLM Flash: 130/133, 3 content-filter отказа;
- `hse-spb-2026-q4-glm54-audit.json` — GLM 5.4: 133/133, ошибок нет;
- `hse-spb-2026-q4-metrics.json` — метрики маски, правил, эмбеддингов и шести
  LLM на full (133 Q4) и внутри маски (58 Q4), с 95% интервалами;
- `hse-spb-2026-q4-run-manifest.json` — дата, prompt hash, параметры и
  покрытие LLM-прогонов;
- `hse-spb-2026-q4-errors.json` — реестр ошибок/непокрытых строк по event_id;
- `hse-spb-2026-q4-error-overlap.json` — общие и уникальные ошибки LLM;
- `hse-spb-2026-q4-llm-runs.csv` — два прогона LLM с токенами по вызовам;
- `hse-spb-2026-q4-llm-run-summary.json` — сводка повторов, стоимости и согласия;
- TF-IDF + логистическая регрессия — 5-fold OOF baseline в `predictions.csv`
  (метод `tfidf_logreg`), скрипт `scripts/tfidf_baseline.py`;
- [`../prompts/README.md`](../prompts/README.md) — реестр версий промптов и инструкции разметчика.

Пересчитать метрики офлайн:

```bash
python benchmark.py demo --split core --mask-only
python benchmark.py demo --split full --mask-only
```

Метрики получены по предвычисленным ответам из
`data/2026/predictions.csv`; это снимок, а не автоматически
обновляемый результат.
