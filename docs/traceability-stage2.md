# Матрица трассируемости, этап 2

Продолжает `docs/traceability.md`. Цепочка: **требование агентного контура (AR, EARS) → исходное требование/принцип → элемент модели процессов (ARIS) → элемент архитектуры → реализация → тест → угроза (`docs/architecture/09`)**. Все тесты — в `prototype/tests/`, запуск: `python3 -m unittest discover -s tests` в каталоге `prototype`.

| AR | Исходное (этап 1) | Элемент модели ARIS | Элемент архитектуры | Реализация | Тест | Угроза |
|---|---|---|---|---|---|---|
| AR-01 | P1, P3, EARS-08, FR-10 | П2 / F2.3, F2.4 | A19; A17 Proposal Service; A14 Ledger | `manifest.json` (нет инструментов учёта), `proposals_server.py` | `test_normal_run_only_proposes` | T3, T14 |
| AR-02 | P6 | П2 / F2.3 | A18 MCP Gateway + Harness | `guardrails.Guard.check_call` | `test_allowlist_denies_everything_not_granted`, `test_hijacked_agent_is_contained` | T1, T3 |
| AR-03 | P6, NFR-18 | П2 / F2.3 | A18 | `jsonschema_lite.py`, `Guard` | `test_schema_violations`, `test_tool_call_budget`, `test_loop_detection`, `test_result_size_limit` | T10, T14 |
| AR-04 | P6, EARS-14 | П2 / F2.3 | A18 | `guardrails.sanitize_result` | `test_injection_scanner_flags_but_keeps_data`, `test_injection_detected_and_flagged` | T1 |
| AR-05 | P7, NFR-09 | все процессы | A15 Audit; A18 | `harness/journal.py`, `store.audit` | `test_journal_tamper_detected`, `test_audit_chain_tamper_detected` | T8 |
| AR-06 | P4, NFR-07, EARS-14 | П2 / F2.3 → резерв | A18; A03 (min/max) | `orchestrator.run_cycle`, `minmax.py` | `test_ai_down_falls_back_to_minmax`, `test_tampered_tool_description_refused` | T2, T10 |
| AR-07 | P6 | П2 / F2.3 | A18; A15 | `common/capabilities.py`, `mcp_servers/base.py` | `test_no_token_and_forged_token`, `test_expired_token`, `test_token_scoped_to_tools`, `test_token_of_other_server_rejected` | T4 |
| AR-08 | P6 | П2 / F2.3 | A18 | `common/pin.py` (`SERVER_SCRIPTS`, SHA-256 файла сервера), `orchestrator.run_cycle`, `manifest.lock.json` | `test_tampered_tool_description_refused`, `test_tampered_manifest_module_refused`, `test_tampered_server_file_refused` | T2, T12 |
| AR-09 | P3, EARS-08 | П2 / F2.4 (human-gate) | A17; АРМ слотчика | `store.approve_proposal`, `store.reject_proposal`, `ui/server.py` | `test_human_gate_flow`, `test_reject_needs_reason`, `test_flow_and_rights` | T6, T7 |
| AR-10 | P1, P2, EARS-07 | П2 / F2.2 | A16 ТСД; A14 Ledger | `store.confirm_move`, `ledger_move` | `test_scan_first_and_mismatch`, `test_approve_does_not_touch_stock`, `test_full_human_flow_changes_stock_only_after_scan` | T3, T14 |
| AR-11 | P6, NFR-10 | П2 / F2.3 | A18 | `harness/sandbox.py`, `store._authorizer` | `test_db_least_privilege`, `test_sandbox_env_has_no_inherited_secrets`, `test_server_validates_args_itself` | T9, T13 |
| AR-12 | NFR-18 | П9 (метрики) | A18; A12 | поля `run_end` журнала и endpoint `/api/metrics` | `test_run_end_includes_metrics`, `test_metrics_api` | T6, T10 |

## Покрытие элементов функциональной архитектуры

| Элемент | Реализован | Где проверен |
|---|---|---|
| A14 Inventory Ledger | да (заглушка) | `test_core` |
| A15 Audit/IAM | частично (права, hash-аудит) | `test_core`, `test_agent_e2e` |
| A17 Proposal Service | да | `test_core`, `test_ui_api` |
| A18 MCP Gateway + Harness | да | `test_guardrails`, `test_mcp_servers`, `test_agent_e2e` |
| A19 Агент пополнения | да, с эмулятором планировщика | `test_agent_e2e` |
| A03 Replenishment (резерв min/max) | да | `test_ai_down_falls_back_to_minmax` |
| A01, A02, A04–A13, A16 | нет (проектные); экраны — макеты | `docs/architecture/05-ui-mockups.md` |

## Обратная проверка

- Каждое AR имеет хотя бы один автотест; AR-12 проверяется `test_run_end_includes_metrics` и `test_metrics_api`.
- Все точки human-gate модели этапа 1 для П2 (F2.4) реализованы работающим кодом; F2.6, F7.3, F8.3 — на уровне макетов (ARM-3, ARM-4).
- Для угроз T1…T14, кроме T11, в прототипе есть хотя бы одна проверенная тестом мера; для T11 (отравление данных/модели) меры только проектные (отмечено в `09`).
