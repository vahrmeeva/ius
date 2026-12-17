# Задачи: агентный контур и архитектура (этап 2)

Формат: `[x]` выполнено и проверено, `[~]` частично выполнено, `[ ]` проектная задача вне этапа. Ссылки: AR-xx, принципы P1–P7, файлы, тесты.

## Фаза 1. Архитектурные представления
- [x] TA-01 Информационная архитектура, ERD, CRUD-матрица, потоки, объёмы → `docs/architecture/01-information-architecture.md`, D1, D4
- [x] TA-02 Функциональная архитектура A01–A19, роли, сценарии → `02-functional-architecture.md`, D2
- [x] TA-03 Программно-техническая архитектура, расчёты нагрузки, RPO/RTO → `03-technical-architecture.md`, D3
- [x] TA-04 Анализ вариантов, чувствительность, ADR → `04-architecture-variants.md`

## Фаза 2. Ядро и контур доверия (прототип)
- [x] TA-05 Ledger, идемпотентность, триггеры защиты остатков → `prototype/wms_stub/store.py`; AR-10, P1 · `test_core`
- [x] TA-06 Proposal Service, автомат статусов, human-gate, scan-first → `store.py`; AR-09, AR-10 · `test_human_gate_flow`, `test_scan_first_and_mismatch`
- [x] TA-07 Hash-цепочка аудита → `store.audit`; AR-05 · `test_audit_chain_tamper_detected`
- [x] TA-08 Резерв min/max → `prototype/wms_stub/minmax.py`; AR-06 · `test_ai_down_falls_back_to_minmax`

## Фаза 3. MCP и harness
- [x] TA-09 Манифест и пиннинг → `mcp/manifest.json`, `manifest.lock.json`, `common/pin.py`; AR-08
- [x] TA-10 Базовый MCP-сервер и 3 сервера → `prototype/mcp_servers/`; AR-07, AR-11
- [x] TA-11 Capability-токены → `common/capabilities.py`; AR-07
- [x] TA-12 Guardrails G1–G7 → `harness/guardrails.py`; AR-02…AR-04
- [x] TA-13 Sandbox → `harness/sandbox.py`; AR-11
- [x] TA-14 Цикл агента, журнал, оркестратор с резервом → `harness/agent.py`, `journal.py`, `orchestrator.py`; AR-05, AR-06, AR-12
- [x] TA-15 «Мозги»: эмулятор, взломанный, недоступный, адаптеры Anthropic и Ollama (реальные сервисы не проверены) → `harness/brains.py`

## Фаза 4. Интерфейс и демонстрация
- [x] TA-16 UI утверждения и журнала → `prototype/ui/`; AR-09 · `test_ui_api`
- [x] TA-17 Макеты ТСД и АРМ → `docs/architecture/ui/mockups.html`, скриншоты
- [x] TA-18 Сценарии демонстрации → `prototype/demo.py`, `demo-output/`

## Фаза 5. Анализ и безопасность
- [x] TA-19 Сравнение «классика против агента» → `08-agent-vs-classic.md`
- [x] TA-20 Threat model, zero trust → `09-threat-model.md`, D6
- [x] TA-21 Журнал реализации и gates → `10-implementation-log.md`, `docs/sdd-log.md`
- [x] TA-22 Трассируемость этапа 2 → `docs/traceability-stage2.md`

## Частично выполнено
- [~] TA-26 Метрики усталости утверждающего частично реализованы: `/api/metrics` считает долю одобрения, медиану времени решения, резервные запуски и отказы allow-list (`test_metrics_api`, `test_run_end_includes_metrics`); контрольные предложения остаются проектными (T6)

## Не сделано в рамках этапа (проектные задачи)
- [ ] TA-23 Проверка адаптера `AnthropicBrain` на реальной LLM; оценка устойчивости к инъекциям набором атак (R1, R3)
- [ ] TA-24 Контейнерная и сетевая изоляция MCP-серверов (R2)
- [ ] TA-25 Режим «тени» 4 недели на исторических данных; оценка K5 (`08`, раздел 8.5)
- [x] TA-27 Серверная проверка FEFO в `validate_replenishment` (R7); `test_proposal_rejects_later_fefo_pallet`, `test_proposal_accepts_earliest_fefo_pallet`
- [ ] TA-28 MCP-серверы ERP-шлюза и отчётов; проверка соответствия спецификации MCP (R8)
- [x] TA-29 Адаптер локальной Ollama: `/api/chat`, tool calling, преобразование имён и HTTP-mock-тест → `harness/brains.py`, `harness/orchestrator.py`, `tests/test_ollama_brain.py`
