# Prompt registry

Версии промптов и инструкции разметчика разделены и зафиксированы хешами.
Машиночитаемая версия — [`manifest.json`](manifest.json).

| ID | Тип | Файл | SHA-256 | Где использован |
|---|---|---|---|---|
| `annotation-instruction-v1` | инструкция человеку | `docs/annotation-instructions.md` | `5c952e8481a28abd9da2d4d461da7fe5772303d158517eba3f439401e044de9d` | Q4 blind-разметка |
| `llm-prompt-v1` | prompt LLM | `prompts/llm-prompt-v1.txt` | `01f4ae6a7eb7aa442cf3f196769a24ccce3a4ebcd1005aee75d4935e47fd75e4` | канонические LLM-прогоны v1.0.0 |
| `llm-prompt-instruction-v2` | prompt LLM | `prompts/llm-prompt-instruction-v2.txt` | `b58f3bb4ee9bc34333e0466794f1224ea368b80836f9cdfcd1bd0834f1ce6602` | эксперимент с промптом по инструкции |

`annotation-instruction-v1` — кодекс для человека, а не prompt LLM. Он требует,
чтобы ИИ был основной темой. `llm-prompt-v1` такого требования буквально не
содержит; `llm-prompt-instruction-v2` выводит его из инструкции и добавляет
условие «главная тема, а не случайное упоминание». Это различие фиксируется
как отдельный фактор эксперимента, а не скрывается.
