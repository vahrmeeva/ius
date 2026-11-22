# Data Model — каркас

Детальную ERM-модель и индексы следует завершать на этапе 2. Ниже фиксируются обязательные сущности, связи и инварианты.

## Основные сущности

| Сущность | Ключевые поля | Связи и инварианты |
|---|---|---|
| Receipt | supplier, supplier_order_id, TTH, status | Создаётся по FR-01; линия ReceiptLine содержит SKU и quantity |
| ReceiptLine | receipt_id, sku_id, ordered_qty, received_qty, expiry_date | Quantity mismatch и shelf-life проверяются до Ledger-команды оприходования |
| Act | type, created_at, actor_id, status, reason | Типы acceptance/discrepancy/return/writeoff |
| Cell | address, aisle, row, pallet_slot, tier, pallet_place, zone, purpose | Address format; tier 1–5 = picking, tier ≥6 = storage |
| Pallet | SSCC, sku_id, expiry_date, quantity | Только один SKU в storage cell tier ≥6 |
| StockBalance | cell_id, sku_id, expiry_date, quantity, version | Уникальна по тройке; изменяется только Ledger |
| LedgerEntry | operation_id, operation_type, actor_id, device_id, payload_hash, before_state, after_state, created_at | Идемпотентный key; атомарная запись остатка и журнала |
| Task | type, source, destination, sku_id, quantity, assignee_id, status, rejection_reason | Статусы открыто/назначено/в работе/завершено/отклонено |
| CustomerOrder | ERP order ID, customer_id, status, vehicle_id, shipping_window | Строки содержат SKU и quantity |
| ShipmentDocument | type, order_id, version, payload, printed_at | накладная/товарный чек/наряд |
| Certificate | document_id, scan_uri, recognized_fields, candidates, confidence, model_version, status | Привязка только через утверждённое решение оператора |
| Proposal | proposal_type, source_service, model_version, payload, status, proposed_at, reviewer_id, reviewed_at, rejection_reason | proposed/approved/rejected; нет прав на Ledger |
| Replenishment | cell_id, min_level, forecast_qty, fallback_rule, task_id | Источник решения: forecast/min-max |
| InventoryCount | type, scope, status, adjustment_status, approver_id | Полная/выборочная/циклическая и повторный пересчёт |
| EmployeeShift | employee_id, role_id, aisle_id, planned_at, actual_at | FR-28 |
| Report | report_type, period, source, generated_at, data_hash, xlsx_uri | Один из 9 типов |
| IntegrationOutbox | external_event_id, contract_version, payload, status, attempt_count | Идемпотентная исходящая ERP/1С-связь |

## Атомарные Ledger-команды

| Команда | Переход | Использование |
|---|---|---|
| ReceiveAccepted | ReceiptLine → StockBalance | Приёмка и оприходование |
| MoveConfirmed | source balance — quantity; destination balance + quantity | Размещение/отбор/перемещение |
| DispatchConfirmed | balance — quantity | Подтвержденная отгрузка |
| WriteOffConfirmed | balance — quantity; Act | Списание брака/истечения |
| InventoryAdjustment | expected balance ↔ counted quantity | Только после утверждения директором |
| Revert/Compensate | reverse LedgerEntry | Коррекция через новую команду, не UPDATE |

Каждая команда получает `operation_id`, проверяет `operation_id` в Ledger и имеет обновление остатка и audit-entry в одной PostgreSQL-транзакции.

## Состояния Proposal

`proposed -> approved | rejected`

- proposed создаётся только AI/optimizer/deterministic service.
- approved и rejected требуют роли с правом; rejected хранит причину.
- approved создаёт отдельную команду назначения задачи/плана/привязки и не может изменить Ledger самостоятельно.

## Состояния критических операций

- **Receipt:** registered -> discrepancy | accepted -> posted.
- **Task:** open -> assigned -> in_progress -> completed | rejected.
- **Shipment:** draft -> checked -> loading -> shipped.
- **Certificate:** scanned -> proposed -> approved/rejected/manual.
- **Plan:** proposed -> approved/rejected -> dispatch_orders.

## Валидационные правила

- Адрес соответствует `Х-ХХ-ХХ`; буква закреплена за типом товара.
- Ярусы 1–5 только picking; ярус ≥6 только storage.
- В ячейке storage — только один pallet/SKU.
- StockBalance хранит expiry_date и не ведёт партионный учёт.
- Физическое перемещение не может применяться с несовпавшим address/SSCC.
- Невалидная Ledger-команда отклоняется целиком и не оставляет частичного остатка.
