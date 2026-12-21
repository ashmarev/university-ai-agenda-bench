# Результаты

- `metrics.json` — машиночитаемые метрики по core (130) и full (1 405);
- `metrics.md` — человекочитаемая таблица.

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
