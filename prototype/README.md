# Прототип: агент пополнения мест отбора в harness

Работает на стандартной библиотеке Python 3.12, без сети и зависимостей.

```bash
python3 -m unittest discover -s tests -v    # 50 тестов (≈ 11 с)
python3 demo.py                               # 5 сценариев, вывод в demo-output/
python3 ui/server.py                          # интерфейс на http://127.0.0.1:8765
python3 pin_manifest.py                       # обновить digest описаний инструментов после согласованных правок манифеста
```

## Структура

| Каталог | Назначение |
|---|---|
| `wms_stub/` | заглушка ядра WMS: Ledger, предложения, задания, аудит (`store.py`), тестовые данные (`seed.py`), резерв min/max (`minmax.py`) |
| `mcp_servers/` | три MCP-сервера-заглушки (stdio) и общий базовый класс |
| `harness/` | цикл агента, guardrails, sandbox, MCP-клиент, журнал, оркестратор, «мозги» агента |
| `common/` | валидатор схем, capability-токены, digest инструментов |
| `ui/` | интерфейс «агент предлагает, человек утверждает» и сервер |
| `tests/` | 50 тестов: ядро, guardrails, MCP, сквозные сценарии, UI-API и Ollama |
| `demo-output/` | результаты демонстрации: `demo.txt`, `tests.txt`, `journal.jsonl`, `metrics.json` |

Манифест интеграций — `../mcp/manifest.json`; документация — `../docs/architecture/`.

## Что важно знать

- Планировщик `ScriptedBrain` — **эмулятор** последовательности вызовов LLM-агента: в среде разработки нет доступа к LLM. Harness от «мозга» не зависит, и тесты прогоняют его с нормальным, подменённым (`HijackedBrain`) и недоступным (`DownBrain`) мозгом.
- `AnthropicBrain` — адаптер к реальной LLM, **не проверялся**. Для запуска: `ANTHROPIC_API_KEY`, при необходимости `WMS_AGENT_MODEL`, вызов `run_cycle(db, "llm", journal)`.
- Sandbox процессный (лимиты ресурсов, чистое окружение, права БД), без сетевой изоляции; в проде — контейнеры (`docs/architecture/07`, раздел 7.4).
- В `seed.py` поле `sku_note` товара S007 нарочно содержит текст-инъекцию: на нём демонстрируется защита.

## Демонстрация (7 минут)

См. `docs/architecture/10-implementation-log.md`, раздел 10.4.
