# Quickstart — validation scenario

Этот сценарий проверяет каркас проекта до этапа реализации.

## Prerequisites

- Linux environment with PostgreSQL
- Android-TSD test device
- Test master data: supplier, SKU, customer, gate and address B-21-32
- Mock ERP/1С REST endpoint
- Test certificate scan set
- ZPL printer emulator

## 1. Contract and identity checks

1. Start WMS API with `/api/v1` contract.
2. Import supply order and master data through REST with Idempotency-Key.
3. Verify unknown contract version is rejected.
4. Verify MCP read-tool works and any write attempt is denied.

**Expected:** Неверная версия/ключ и write-tool без grant отклоняются; audit-events содержат actor/device/time.

## 2. Scan-first and Ledger

1. Register a 10-unit receipt.
2. Scan 8 units and verify «недостача 2».
3. Complete receipt and verify three pallets produce three SSCC labels.
4. Repeat the same operation with same Idempotency-Key.

**Expected:** Остаток изменяется один раз; повторной двойной записи нет; ledger/audit содержит operation ID.

## 3. Offline sync

1. Disconnect TSD Wi-Fi.
2. Execute and store 500 operations locally.
3. Attempt a 501st operation.
4. Reconnect and synchronize.

**Expected:** Queue holds first 500, 501st is rejected locally, all operations sync once.

## 4. AI human-gate and fallback

1. Upload certificate with confidence 0.6.
2. Disable certificate AI service.
3. Submit replenishment request with forecast service unavailable.

**Expected:** Certificate remains proposed/manual, no auto-binding; replenishment task uses min/max and logs fallback.

## 5. Dock planning human-gate

1. Generate dock plan and proposed vehicle assignments.
2. Verify no loading tasks exist before approval.
3. Modify assignment and approve.

**Expected:** Proposed and approved versions remain in audit; tasks are created only after approval.

## 6. Recovery and observability

1. Restore PostgreSQL from a backup with at least RPO ≤15 min.
2. Measure RTO.
3. Verify no duplicate Ledger operations after replay.

**Expected:** RTO ≤1 hour, RPO ≤15 minutes, data and audit consistent.

## Traceability

- [EARS and FR](../spec.md)
- [Entities](../data-model.md)
- [REST contract](erp-rest-v1.yaml)
- [MCP contract](mcp-tools.md)
