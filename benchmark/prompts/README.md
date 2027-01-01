# Prompt registry

Версии промптов и инструкции разметчика разделены и зафиксированы хешами.
Машиночитаемая версия — [`manifest.json`](manifest.json).

| ID | Тип | Файл | SHA-256 | Где использован |
|---|---|---|---|---|
| `annotation-instruction-v1` | инструкция человеку | `docs/annotation-instructions.md` | `5c952e8481a28abd9da2d4d461da7fe5772303d158517eba3f439401e044de9d` | Q4 blind-разметка |
| `llm-prompt-v1` | prompt LLM | `benchmark/prompts/llm-prompt-v1.txt` | `b58f3bb4ee9bc34333e0466794f1224ea368b80836f9cdfcd1bd0834f1ce6602` | канонические LLM-прогоны v1.0.0 |

`annotation-instruction-v1` — кодекс для человека, а не prompt LLM. Он требует,
чтобы ИИ был основной темой. `llm-prompt-v1` выведен из этой инструкции и также
требует, чтобы ИИ был основной темой, а не случайным упоминанием. Старый
prompt v1 удалён; отдельного prompt v2 в v1.0.0 нет.
