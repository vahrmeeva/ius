# Tasks: Автоматизация складского комплекса РЦ

**Input**: Design documents from `/specs/001-warehouse-automation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Organization**: Tasks are grouped by user story in P1/P2 priority order. Tests and acceptance scenarios for EARS are listed before implementation within each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1-US5)
- Every task includes the requirement IDs and constitution principle IDs it satisfies.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Создать структуру модульного монолита по plan.md в `backend/src/{modules,ledger,proposals,integrations,reporting,audit,api}/`, `backend/tests/{contract,integration,unit}/` и Android/ИИ-каталогах в `android/app/src/`, `android/app/offline-queue/`, `ai/certificate-service/`, `ai/replenishment-service/`; ссылки: NFR-15, P7
- [ ] T002 [P] Инициализировать серверный проект Python 3.12/FastAPI/Pydantic/SQLAlchemy/Alembic в `backend/pyproject.toml` и `backend/src/main.py`; ссылки: EARS-11, NFR-15, P6, P7
- [ ] T003 [P] Инициализировать Android-проект Kotlin/AndroidX/Jetpack/Room в `android/app/build.gradle.kts` и `android/app/src/`; ссылки: FR-02, NFR-13, P5, P7
- [ ] T004 [P] Создать каркас контрактных тестов pytest/Testcontainers в `backend/tests/contract/conftest.py`, `backend/tests/integration/conftest.py`; ссылки: EARS-03, NFR-01, P7
- [ ] T005 [P] Настроить общие lint/type/test-конфигурации проекта в `pyproject.toml`, `backend/pytest.ini`, `.editorconfig`; ссылки: NFR-15, P7
- [ ] T006 Настроить PostgreSQL, миграционный каркас и каталог конфигурации базы в `backend/alembic.ini`, `backend/alembic/`, `backend/src/config.py`; ссылки: FR-12, NFR-05, P1, P7
- [ ] T007 Настроить версионированные маршруты `/api/v1` и базовый middleware акторов/ошибок в `backend/src/api/` и `backend/src/api/middleware.py`; ссылки: FR-31, NFR-09, P6, P7
- [ ] T008 Создать общие модели метрик и журналируемых событий latency/cost/drift/sync/audit в `backend/src/reporting/metrics.py` и `backend/src/audit/events.py`; ссылки: NFR-18, FR-31, P7

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared infrastructure that blocks every user story.

- [ ] T009 Создать миграции и базовые DDL-сущности по `data-model.md` в `backend/alembic/versions/` с полями `ReceiptLine.receipt_id`, `ReceiptLine.sku_id`, `ReceiptLine.ordered_qty`, `ReceiptLine.received_qty`, `ReceiptLine.expiry_date`, `StockBalance.quantity`, `LedgerEntry.operation_id`, `LedgerEntry.payload_hash`; ссылки: FR-12, FR-31, P1, P7
- [ ] T010 Реализовать общий Inventory Ledger application-service и атомарную транзакцию в `backend/src/ledger/service.py`; использовать `LedgerEntry.operation_id` как идемпотентный ключ и обновлять остаток вместе с audit-entry; ссылки: FR-12, FR-18, FR-21, EARS-07, NFR-08, P1, P7
- [ ] T011 Реализовать row-level locks, проверку operation_id и композируемые команды Ledger в `backend/src/ledger/repository.py` и `backend/src/ledger/commands.py`; ссылки: FR-12, FR-21, EARS-07, NFR-08, P1, P7
- [ ] T012 Реализовать запрет прямого UPDATE остатков и компенсирующие команды через новые LedgerEntry в `backend/src/ledger/guards.py` и `backend/src/ledger/commands.py`; `StockBalance.quantity` изменяется только атомарной командой; ссылки: FR-12, FR-21, NFR-08, P1, P7
- [ ] T013 Реализовать IAM-модель ролей и capability-based авторизацию в `backend/src/audit/iam.py`; роли, актор и устройство обязаны для учётных операций; ссылки: FR-31, NFR-09, NFR-10, P6, P7
- [ ] T014 Реализовать неизменяемый audit trail в `backend/src/audit/service.py` и `backend/src/audit/models.py`; хранение минимум 3 года с hash-связкой события и actor/device/time; ссылки: FR-31, NFR-09, NFR-16, P1, P7
- [ ] T015 Реализовать транспортные секреты и защищённый канал конфигурации в `backend/src/config/secrets.py`; ссылки: NFR-10, NFR-15, P6, P7
- [ ] T016 Реализовать общие Pydantic-схемы ошибок, версий контракта и Idempotency-Key в `backend/src/api/contracts.py`; ссылки: FR-29, FR-31, NFR-11, P6, P7
- [ ] T017 Реализовать shared exception/validation map для отклонения невалидной Ledger-команды целиком в `backend/src/api/errors.py`; ссылки: FR-12, EARS-07, NFR-08, P1, P7
- [ ] T018 Реализовать Proposal Service со состояниями proposed/approved/rejected в `backend/src/proposals/service.py`; сохранить reviewer_id/reviewed_at/rejection_reason из `data-model.md Proposal.*`; ссылки: FR-10, FR-23, FR-26, P3, P7
- [ ] T019 Реализовать запрет Proposal Service на Ledger и модели решений с версионностью в `backend/src/proposals/guards.py` и `backend/src/proposals/models.py`; ссылки: FR-10, FR-23, FR-26, P3, P7
- [ ] T020 Реализовать адресные справочники и валидатор формата в `backend/src/modules/topology/service.py`; адрес соответствует `data-model.md Cell.address`; tier/pallet_place из `data-model.md Cell.*`; ссылки: FR-07, EARS-01, EARS-02, NFR-17, P2, P7
- [ ] T021 Реализовать мастер-данные SKU/ячейки/ворота/сотрудника в `backend/src/modules/topology/models.py` и миграции `backend/alembic/versions/`; ссылки: FR-29, FR-07, FR-28, NFR-17, P7
- [ ] T022 Реализовать локальную Android Room-модель и контракт offline-очереди в `android/app/offline-queue/`; поля sequence ID, payload hash и status должны соответствовать `data-model.md LedgerEntry.*`; ссылки: FR-09, NFR-07, P5, P7
- [ ] T023 Реализовать REST-клиент синхронизации ТСД с повторным отправлением operation_id в `android/app/src/sync/SyncClient.kt`; ссылки: EARS-07, NFR-01, NFR-07, P5, P7
- [ ] T024 Реализовать базовые метрики, health/readiness и trace context в `backend/src/reporting/health.py` и `backend/src/reporting/metrics.py`; ссылки: NFR-05, NFR-18, P5, P7

## Phase 3: User Story 1 - Приём и оприходование поставки (Priority: P1)

**Goal**: Кладовщик принимает поставку, выявляет расхождения, формирует акты/SSCC и атомарно оприходует остатки.

**Independent Test**: Тестовая поставка на 10 единиц с вариантами 8/12/товар вне заказа и сроком ниже порога подтверждает акты, три SSCC и ровно одно изменение остатка при повторе операции.

### Tests for User Story 1 (write before implementation)

- [ ] T025 [P] [US1] Добавить unit-тесты расхождений заказа и товаров вне заказа в `backend/tests/unit/test_inbound.py`; покрыть 10→8, 10→12 и SKU вне заказа по EARS-03; ссылки: EARS-03, FR-02, NFR-01, P7
- [ ] T026 [P] [US1] Добавить unit-тест блокировки срока годности в `backend/tests/unit/test_expiry.py`; покрыть порог ниже/выше по EARS-05; ссылки: EARS-05, FR-03, P1, P7
- [ ] T027 [P] [US1] Добавить integration-тест приёмки из трёх паллет и повторного operation_id в `backend/tests/integration/test_inbound_ledger.py`; проверить три SSCC и отсутствие двойного остатка; ссылки: EARS-04, FR-05, FR-06, NFR-08, P1, P7
- [ ] T028 [P] [US1] Добавить Android instrumented-тест сканирования и форм рохода в `android/app/src/test/`, `android/app/src/androidTest/`; проверить недостачу/излишек/вне-заказа до реализации экрана; ссылки: FR-02, NFR-13, P2, P7
- [ ] T029 [P] [US1] Добавить контрактный тест входящей поставки в `backend/tests/contract/test_erp_supply_contract.py`; проверить `/api/v1/supply-orders/import` и обязательный Idempotency-Key по контракту; ссылки: FR-01, FR-29, NFR-11, P6, P7

### Implementation for User Story 1

- [ ] T030 [P] [US1] Реализовать сущности Receipt/ReceiptLine/Act в `backend/src/modules/inbound/models.py`; соблюсти поля `data-model.md Receipt.*`, `ReceiptLine.*`, `Act.*`; ссылки: FR-01, FR-04, FR-05, P7
- [ ] T031 [P] [US1] Реализовать расчёт недостачи/излишка/вне-заказа в `backend/src/modules/inbound/acceptance.py`; поля `ReceiptLine.ordered_qty` и `ReceiptLine.received_qty` брать по канонической модели; ссылки: FR-02, EARS-03, NFR-01, P7
- [ ] T032 [US1] Реализовать проверку expiry и блокировку позиции в `backend/src/modules/inbound/expiry_policy.py`; для `ReceiptLine.expiry_date` не дублировать типовые ограничения из data-model.md; ссылки: FR-03, EARS-05, P1, P7
- [ ] T033 [US1] Реализовать application-сервис приёмки в `backend/src/modules/inbound/service.py` с выдачей ReceiveAccepted только после принятого акта; ссылки: FR-05, EARS-04, P1, P7
- [ ] T034 [US1] Реализовать создание актов расхождений/возврата/приёмки в `backend/src/modules/inbound/documents.py`; поля актов привязать к `Act.type/status/actor_id/reason`; ссылки: FR-04, FR-05, EARS-05, P7
- [ ] T035 [P] [US1] Реализовать печать маркировочного листа и уникального SSCC через ZPL в `backend/src/modules/inbound/sscc.py`; ссылки: FR-06, EARS-04, P7
- [ ] T036 [US1] Реализовать REST endpoints приёмки в `backend/src/api/inbound.py`; использовать `/api/v1` и Idempotency-Key без прямого UPDATE Ledger; ссылки: FR-01, FR-05, NFR-11, P1, P6, P7
- [ ] T037 [US1] Реализовать экран сканирования приёмки и offline-сохранение операции в `android/app/src/features/inbound/`; ссылка на Room-очередь; ссылки: FR-02, FR-09, NFR-13, P2, P5, P7
- [ ] T038 [US1] Подключить приёмку к ERP outbox и исходящему акту в `backend/src/integrations/erp/outbox.py`; ссылаться на `data-model.md IntegrationOutbox.*`; ссылки: FR-04, FR-05, NFR-11, P6, P7
- [ ] T039 [US1] Провести quickstart-сценарий приёмки и проверить EARS-03/04/05 в `specs/001-warehouse-automation/quickstart.md`; сохранить evidence в `docs/traceability.md`; ссылки: EARS-03, EARS-04, EARS-05, P7

## Phase 4: User Story 2 - Размещение, пополнение и перемещение (Priority: P1)

**Goal**: Слотчик получает допустимый адрес и пополнение; перемещение подтверждается только по совпавшим адресу и SSCC/палете.

**Independent Test**: Принятая паллета получает валидный адрес яруса/зоны; при остатке ниже min создаётся задание; чужой адрес/палета отклоняет перемещение без остаточного изменения.

### Tests for User Story 2 (write before implementation)

- [ ] T040 [P] [US2] Добавить unit-тесты валидации Cell.address и EARS-01/EARS-02 в `backend/tests/unit/test_cell_address.py`; проверить валидные/невалидные адреса и tier 1–5/≥6; ссылки: FR-07, EARS-01, EARS-02, P2, P7
- [ ] T041 [P] [US2] Добавить unit-тест размещения с температурой/проходом/одним SKU в `backend/tests/unit/test_putaway.py`; ссылки: FR-08, EARS-06, NFR-17, P2, P7
- [ ] T042 [P] [US2] Добавить integration-тест чужого address/SSCC и сохранения задания в `backend/tests/integration/test_move_confirmation.py`; ссылка на EARS-07; ссылки: FR-09, EARS-07, P1, P2, P7
- [ ] T043 [P] [US2] Добавить тест пополнения ниже min в `backend/tests/integration/test_replenishment.py`; проверить появление предложения в очереди слотчика ≤ 1 мин, отсутствие активного задания до approve, активацию после approve и закрытие после пополнения выше min; ссылки: FR-10, EARS-08, P3, P4, P7
- [ ] T044 [P] [US2] Добавить Android-тест offline 500/501 и повторной синхронизации в `android/app/src/androidTest/offline/QueueTest.kt`; ссылки: NFR-07, P5, P7
- [ ] T045 [P] [US2] Добавить тест Proposal human-gate для pop/place/compress в `backend/tests/unit/test_proposal.py`; убедиться в отсутствии прямой записи Ledger до approval; ссылки: FR-10, FR-11, P3, P7

### Implementation for User Story 2

- [ ] T046 [P] [US2] Реализовать модели `Pallet`, `Cell`, `Task`, `Replenishment` в `backend/src/modules/topology/models.py` и `backend/src/modules/putaway/models.py`; явно соблюдать поля `data-model.md Pallet.*`, `Cell.*`, `Task.*`, `Replenishment.*`; ссылки: FR-08, FR-09, EARS-01, EARS-02, P7
- [ ] T047 [US2] Реализовать детерминированный выбор ячейки хранения в `backend/src/modules/putaway/address_service.py`; соблюдать `Cell.address`, `Cell.aisle`, `Cell.tier`, `Pallet.sku_id`, `Pallet.quantity`; ссылки: FR-08, EARS-06, NFR-17, P2, P7
- [ ] T048 [US2] Реализовать подтверждение перемещения через Match address/SSCC и MoveConfirmed в `backend/src/modules/putaway/service.py`; ссылки: FR-09, EARS-07, P1, P2, P7
- [ ] T049 [US2] Реализовать расчёт min/max и прогноза и создание предложения пополнения со статусом `proposed` в очереди закреплённого слотчика в `backend/src/modules/putaway/replenishment.py`; активное задание до одобрения не создавать; ссылки: FR-10, EARS-08, P3, P4, P7
- [ ] T050 [US2] Реализовать одобрение предложения слотчиком и создание/активацию задания только после статуса `approved` в `backend/src/modules/putaway/task_service.py`; состояния и rejection_reason по `data-model.md Task.*`; ссылки: FR-10, FR-28, EARS-08, P3, P7
- [ ] T051 [US2] Реализовать предложение компрессирования с human-gate в `backend/src/modules/putaway/compression_service.py`; черновик сохраняется как Proposal и approval создаёт отдельное Task/MoveConfirmed; ссылки: FR-11, P3, P1, P7
- [ ] T052 [US2] Реализовать Android scan-first экран перемещения в `android/app/src/features/putaway/MoveConfirmationScreen.kt`; ручной ввод только при полном праве и причине; ссылки: FR-09, FR-31, NFR-13, P2, P7
- [ ] T053 [US2] Реализовать Android offline-очередь до 500 операций с sequence/payload hash/status в `android/app/offline-queue/QueueManager.kt`; 501-я операция отклоняется локально; ссылки: NFR-07, P5, P7
- [ ] T054 [US2] Реализовать sync/end-to-end replay и метрику глубины очереди в `android/app/src/sync/SyncClient.kt`, `backend/src/reporting/metrics.py`; ссылки: NFR-07, NFR-18, P5, P7

## Phase 5: User Story 3 - Отбор, контроль набора и отгрузка (Priority: P1)

**Goal**: Заказ собирается буфер-first, комплект контролируется и отгрузка списывает остатки только после полного совпадения.

**Independent Test**: Для заказа 50 шт. при буфере 30 формируются отборы 30 из буфера и 20 из места; расхождение блокирует погрузку до повторного контроля.

### Tests for User Story 3 (write before implementation)

- [ ] T055 [P] [US3] Добавить integration-тест split-отбора 30/20 в `backend/tests/integration/test_picking.py`; ссылки: FR-13, EARS-09, P7
- [ ] T056 [P] [US3] Добавить integration-тест расхождения набора и блокировки рампы в `backend/tests/integration/test_shipping_control.py`; ссылки: FR-16, EARS-10, P2, P7
- [ ] T057 [P] [US3] Добавить test для route/scan confirmation address+товар в `backend/tests/unit/test_picking_route.py`; ссылки: FR-14, EARS-07, P2, P7
- [ ] T058 [P] [US3] Добавить integration-тест подтверждения отгрузки и списания один раз в `backend/tests/integration/test_dispatch_ledger.py`; повтор operation_id не изменяет остаток повторно; ссылки: FR-18, EARS-07, NFR-08, P1, P7
- [ ] T059 [P] [US3] Добавить Android-тесты сценариев набора/контроля/погрузки в `android/app/src/androidTest/picking/`; ссылки: FR-14, FR-16, FR-17, NFR-13, P2, P7

### Implementation for User Story 3

- [ ] T060 [P] [US3] Реализовать сущности заказа/отгрузочного документа в `backend/src/modules/picking/models.py`; использовать поля `data-model.md CustomerOrder.*`, `ShipmentDocument.*`; ссылки: FR-13, FR-18, P7
- [ ] T061 [US3] Реализовать буфер-first allocation по EARS-09 в `backend/src/modules/picking/allocation_service.py`; недостающее назначать из места отбора; ссылки: FR-13, EARS-09, P7
- [ ] T062 [US3] Реализовать маршрут наборщика и развоз остатка из буфера в `backend/src/modules/picking/task_service.py`; ссылки: FR-14, FR-15, P2, P7
- [ ] T063 [US3] Реализовать Android маршрут набора и подтверждение address+товар в `android/app/src/features/picking/`; ручной ввод с правом и причиной; ссылки: FR-14, NFR-13, P2, P7
- [ ] T064 [US3] Реализовать контроль комплектности и блокировку погрузки в `backend/src/modules/shipping/control_service.py`; ссылки: FR-16, EARS-10, P2, P7
- [ ] T065 [US3] Реализовать сопоставление паллет с нарядом на рампе в `backend/src/modules/shipping/ramp_service.py`; ссылки: FR-17, P2, P7
- [ ] T066 [US3] Реализовать подтверждение отгрузки DispatchConfirmed и выдачу документов в `backend/src/modules/shipping/service.py`; ссылки: FR-18, NFR-08, P1, P7
- [ ] T067 [US3] Реализовать исходящие shipment-акты ERP/1С в `backend/src/integrations/erp/shipments.py`; версионированный `/api/v1/shipments` и Idempotency-Key по contract; ссылки: FR-18, NFR-11, P6, P7
- [ ] T068 [US3] Реализовать REST endpoints отгрузочного контроля в `backend/src/api/shipping.py` без обхода Ledger и Proposal; ссылки: FR-16, FR-18, P1, P6, P7

## Phase 6: User Story 4 - Ночное планирование и сертификация (Priority: P1)

**Goal**: Ночной пакет формирует документы в срок, план машин утверждается диспетчером, сертификаты привязываются оператором или через ручной резерв.

**Independent Test**: До approval нет нарядов; ИИ с confidence<0.8 или тайм-аутом не привязывает сертификат; проект плана готов за ≤5 минут.

### Tests for User Story 4 (write before implementation)

- [ ] T069 [P] [US4] Добавить integration-тест ночного пакетного формирования ≤2000 документов в `backend/tests/integration/test_document_batch.py`; проверить EARS-11/p95 и пакет ≤60 мин; ссылки: FR-22, EARS-11, NFR-02, P7
- [ ] T070 [P] [US4] Добавить contract-тест отказа до approval Dock Planner в `backend/tests/contract/test_dock_plan.py`; задачи не создаются до approved; ссылки: FR-23, EARS-12, P3, P7
- [ ] T071 [P] [US4] Добавить test ранжирования top-1/top-3 для набора 200 сканов в `backend/tests/integration/test_certificate_ai.py`; порог точности по EARS-13; ссылки: FR-26, EARS-13, NFR-18, P4, P7
- [ ] T072 [P] [US4] Добавить тесты timeout ИИ и confidence<0.8 в `backend/tests/integration/test_certificate_fallback.py`; ручная очередь ≤15 с и manual привязка без auto-binding; ссылки: EARS-14, FR-27, P3, P4, P7
- [ ] T073 [P] [US4] Добавить тест детерминированного fallback replenishment при недоступном ИИ в `backend/tests/integration/test_forecast_fallback.py`; проверить переключение на min/max и alert; ссылки: FR-10, EARS-08, P4, P7
- [ ] T074 [P] [US4] Добавить тест MCP read-only и deny-write в `backend/tests/contract/test_mcp_contract.py`; ссылки: FR-31, NFR-09, P6, P7

### Implementation for User Story 4

- [ ] T075 [P] [US4] Реализовать пакетную генерацию накладных/товарных чеков в `backend/src/modules/docs/batch_service.py`; хранить `ShipmentDocument.type/payload/version/printed_at`; ссылки: FR-22, EARS-11, NFR-02, P7
- [ ] T076 [P] [US4] Реализовать печать ZPL/SSCC/сертификатов в `backend/src/modules/docs/print_service.py`; поддержать compatible device input/print; ссылки: FR-06, FR-27, NFR-12, P7
- [ ] T077 [US4] Реализовать детерминированный Dock Planner и сортировку заказов в `backend/src/modules/planning/dock_planner.py`; формирование Proposal, не Ledger-команд напрямую; ссылки: FR-23, FR-24, EARS-12, P3, P4, P7
- [ ] T078 [US4] Реализовать approval/rejection Dock Planner в `backend/src/modules/planning/service.py` и `backend/src/proposals/`; approved создаёт отдельные orders/Task через application-service; ссылки: FR-23, FR-25, EARS-12, P3, P7
- [ ] T079 [US4] Реализовать наряды-задания после approved-плана в `backend/src/modules/planning/task_service.py`; до approval наряды отсутствуют; ссылки: FR-25, EARS-12, P3, P7
- [ ] T080 [P] [US4] Реализовать Certificate entity/service и скан-хранилище в `backend/src/modules/certificates/models.py`, `backend/src/modules/certificates/service.py`; поля `Certificate.*` из data-model.md; ссылки: FR-26, FR-27, NFR-16, P7
- [ ] T081 [P] [US4] Реализовать data ingestion/preprocessing для AI Certificate в `ai/certificate-service/data_pipeline.py`; включить известные поля, маскирующие PII и версионирование датасета; ссылки: FR-26, EARS-13, NFR-10, NFR-18, P7
- [ ] T082 [US4] Реализовать OCR/ranking до трёх кандидатов и confidence/model_version в `ai/certificate-service/service.py`; `Certificate.recognized_fields/candidates/confidence/model_version/status`; ссылки: FR-26, EARS-13, P3, P7
- [ ] T083 [US4] Реализовать Proposal для сертификата и manual-queue fallback в `backend/src/modules/certificates/proposal_service.py`; тайм-аут 10 с и порог confidence 0.8 согласно assumption/spec; ссылки: FR-26, FR-27, EARS-14, P3, P4, P7
- [ ] T084 [US4] Реализовать ручную привязку сертификата оператором в `backend/src/modules/certificates/manual_binding.py`; approved решение хранит reviewer и не привязывает автоматически; ссылки: FR-27, EARS-14, P3, P7
- [ ] T085 [P] [US4] Реализовать data ingestion/feature baseline для AI Forecast в `ai/replenishment-service/data_pipeline.py`; журналировать источник и качество данных для воспроизводимости; ссылки: FR-10, NFR-18, P4, P7
- [ ] T086 [US4] Реализовать AI Forecast Proposal и метрики качества/стоимости/дрейфа в `ai/replenishment-service/service.py`, `ai/replenishment-service/metrics.py`; ссылки: FR-10, EARS-08, NFR-18, P4, P7
- [ ] T087 [US4] Реализовать переключение Forecast на детерминированный min/max и алерт с audit-событием в `backend/src/modules/putaway/replenishment.py`; `Replenishment.min_level/fallback_rule/source`; ссылки: FR-10, EARS-08, P4, P7
- [ ] T088 [US4] Реализовать MCP read-tools каталога по контракту в `backend/src/api/mcp_tools.py`, `specs/001-warehouse-automation/contracts/mcp-tools.md`; разрешить только stock/task/proposals/reports/certificate/audit, no Ledger write; ссылки: FR-31, NFR-09, P6, P7
- [ ] T089 [US4] Реализовать MCP capability grants и deny/audit для отсутствующих или write-tools в `backend/src/audit/mcp_auth.py`; ссылки: P6, FR-31, NFR-09, P7

## Phase 7: User Story 5 - Брак, инвентаризация и отчётность (Priority: P2)

**Goal**: Брак имеет акт годности/списания, инвентаризация проходит repeated count и approval, отчёты объединяют учётные и операционные данные за месяц.

**Independent Test**: Брак переводится в storage или writeoff; расхождение инвентаризации требует repeated count и approval; все девять отчётов проходят эталон за ≤30 с.

### Tests for User Story 5 (write before implementation)

- [ ] T090 [P] [US5] Добавить integration-тест годного возврата и списания брака в `backend/tests/integration/test_defects.py`; ссылки: FR-19, FR-20, P1, P7
- [ ] T091 [P] [US5] Добавить integration-тест repeated count и запрета adjustment до approval в `backend/tests/integration/test_inventory.py`; ссылки: FR-21, P1, P3, P7
- [ ] T092 [P] [US5] Добавить unit-тесты девяти отчётных расчётов в `backend/tests/unit/test_reports.py`; включая столбиковую диаграмму среднего процента отгрузок слотчикам; ссылки: FR-30, EARS-15, NFR-03, P7
- [ ] T093 [P] [US5] Добавить performance-тест девяти месячных отчётов ≤30 с в `backend/tests/integration/test_report_performance.py`; ссылки: EARS-15, NFR-03, P7
- [ ] T094 [P] [US5] Добавить тест CSV/XLSX загрузки и объединения операционных данных в `backend/tests/integration/test_report_sources.py`; ссылки: FR-30, NFR-12, P7
- [ ] T125 [P] [US5] Добавить integration-тест закрепления участка за слотчиком и выхода по смене в `backend/tests/integration/test_staff_assignments.py`; проверить успешную запись уполномоченным руководителем, отказ пользователю без права, наличие планового/фактического выхода и запись автора/времени; ссылки: FR-28, FR-31, NFR-09, P6, P7

### Implementation for User Story 5

- [ ] T095 [P] [US5] Реализовать модели брака/актa и зоны брака в `backend/src/modules/defects/models.py`; поля `Act.*` использовать канонически; ссылки: FR-19, FR-20, P7
- [ ] T096 [US5] Реализовать решение брака годный→перемещение, негодный→WriteOffConfirmed с актом и стоимостью в `backend/src/modules/defects/service.py`; ссылки: FR-19, FR-20, P1, P7
- [ ] T097 [P] [US5] Реализовать сущности InventoryCount и full/partial/cyclic scope в `backend/src/modules/inventory/models.py`; поля `InventoryCount.type/scope/status/adjustment_status/approver_id`; ссылки: FR-21, P3, P7
- [ ] T098 [US5] Реализовать повторный пересчёт и InventoryAdjustment только после approval в `backend/src/modules/inventory/service.py`; изменение записать через Ledger; ссылки: FR-21, NFR-08, P1, P3, P7
- [ ] T099 [P] [US5] Реализовать отчётные источники из Ledger и загруженных операционных таблиц в `backend/src/modules/reporting/sources.py`; ссылки: FR-30, EARS-15, P7
- [ ] T100 [US5] Реализовать расчёт девяти отчётных KPI и bar-chart для FR-30 в `backend/src/modules/reporting/calculations.py`; ссылки: FR-30, EARS-15, P7
- [ ] T101 [US5] Реализовать XLSX/export и data_hash/report metadata в `backend/src/modules/reporting/export_service.py`; поля `Report.*` из data-model.md; ссылки: FR-30, NFR-16, P7
- [ ] T102 [US5] Реализовать REST endpoints отчётности и скачать отчёт в `backend/src/api/reporting.py`; ссылки: FR-30, EARS-15, NFR-03, P6, P7
- [ ] T103 [US5] Реализовать MCP get_report/get_audit_events через read-only инструменты в `backend/src/api/mcp_tools.py`; ссылки: FR-30, FR-31, P6, P7
- [ ] T104 [US5] Реализовать импорт employee shifts/attendance и расчёт K17 в `backend/src/modules/reporting/shift_service.py`; поля `EmployeeShift.*`; ссылки: FR-28, FR-30, P7
- [ ] T126 [US5] Реализовать закрепление участков за слотчиками и учёт планового/фактического выхода по сменам в `backend/src/modules/topology/staff_assignments.py`; проверять права на создание/изменение и журналировать автора и время; ссылки: FR-28, FR-31, NFR-09, P6, P7

## Phase 8: ERP/1С REST Contract and Cross-System Integration

- [ ] T105 Реализовать контрактные schema/response тесты для `/api/v1` ERP/1С в `backend/tests/contract/test_erp_contract.py`; неизвестная версия/невалидный Idempotency-Key отклоняются; ссылки: FR-29, NFR-11, P6, P7
- [ ] T106 Реализовать входящий import supply-orders/master-data с capability scopes в `backend/src/integrations/erp/import_service.py`; учесть `IntegrationOutbox.external_event_id` и `contract_version`; ссылки: FR-01, FR-29, NFR-11, P6, P7
- [ ] T107 Реализовать исходящий outbox acceptance/shipment/writeoff в `backend/src/integrations/erp/outbox.py`; безопасный повтор без дублей и attempt_count; ссылки: FR-04, FR-18, FR-20, NFR-11, P6, P7
- [ ] T108 Реализовать OAuth2-соглашение и минимальные scopes по `contracts/erp-rest-v1.yaml` в `backend/src/integrations/erp/auth.py`; ссылки: NFR-11, P6, P7

## Phase 9: AI Data, Metrics and Fallback

- [ ] T109 Реализовать общую измеримую метрику latency/cost/drift/availability ИИ-сервисов в `ai/certificate-service/metrics.py` и `ai/replenishment-service/metrics.py`; ссылки: NFR-18, P4, P7
- [ ] T110 Реализовать health-сигнал и circuit-breaker переключения ИИ на fallback в `backend/src/integrations/ai/fallback.py`; событие journal/audit обязательное; ссылки: FR-26, FR-10, P4, P7
- [ ] T111 Реализовать data quality/lineage наборы данных ИИ с model_version/dataset_version в `ai/certificate-service/data_contract.py`, `ai/replenishment-service/data_contract.py`; ссылки: FR-26, FR-10, NFR-18, P4, P7
- [ ] T112 Реализовать отказоустойчивые recovery тесты отключения ИИ-сервисов в `backend/tests/integration/test_ai_failover.py`; проверить отсутствие потери учётной целостности и активизацию резервов; ссылки: EARS-14, P4, P5, P7

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T113 [P] Добавить нагрузочный тест 140 одновременных сессий (40% запаса к 100) при профиле данных 1,95× измеренной базы (25% годового сложного роста за 3 года); проверить p95/p99 ТСД по NFR-01 в `backend/tests/integration/test_performance.py`; ссылки: NFR-01, NFR-04, P5, P7
- [ ] T114 [P] Провести performance-тест ночного пакета/плана/отчёта в `backend/tests/integration/test_sla.py`; проверить NFR-02/NFR-03/EARS-11/12/15 и сквозное время ≤ 2 часов от закрытия приёма заказов до выдачи нарядов по SC-009; ссылки: NFR-02, NFR-03, EARS-11, EARS-12, EARS-15, SC-009, P7
- [ ] T115 [P] Провести восстановление PostgreSQL и verify RPO/RTO/идемпотентный replay в `backend/tests/integration/test_recovery.py`; ссылки: NFR-06, P5, P7
- [ ] T116 Проверить audit/IAM 152-ФЗ и 3-летний срок хранения в `backend/tests/integration/test_security.py`; ссылки: FR-31, NFR-09, NFR-10, NFR-16, P6, P7
- [ ] T117 [P] Проверить offline-очередь, 500/501 и повтор sync на Android в `android/app/src/androidTest/offline/`; ссылки: NFR-07, P5, P7
- [ ] T118 [P] Проверить пакетные документы/печать ZPL на emulator в `backend/tests/integration/test_printing.py`; ссылки: FR-22, FR-27, NFR-12, P7
- [ ] T119 [P] Обновить проектную трассировку требований в `docs/traceability.md` и матрицу в `specs/001-warehouse-automation/quickstart.md`; проверить отсутствие задач/тестов без FR/EARS/NFR/P; ссылки: FR-31, NFR-09, P7
- [ ] T120 Провести quickstart validation по всем сценариям в `specs/001-warehouse-automation/quickstart.md`; приложить acceptance evidence в `docs/`; ссылки: EARS-03–EARS-15, P1, P2, P3, P4, P5, P6, P7
- [ ] T121 [P] Проверить форматы адресов/тип прохода/temperature/tier across all modules в `backend/tests/unit/test_topology_rules.py`; ссылки: FR-07, EARS-01, EARS-02, NFR-17, P2, P7
- [ ] T122 Проверить точность остатков и отсутствие direct UPDATE вне Ledger в `backend/tests/integration/test_ledger_integrity.py`; ссылки: FR-12, FR-21, NFR-08, P1, P7
- [ ] T123 [P] Обновить эксплуатационную документацию и безостановочное обновление в `docs/operations.md`; ссылки: NFR-05, NFR-06, P5, P7
- [ ] T124 Провести финальную MCP read-only проверку и capability audit в `backend/tests/contract/test_mcp_contract.py`; ссылки: P6, FR-31, NFR-09, P7
- [ ] T127 [P] Проверить освоение нового сотрудником ролевого сценария на ТСД в пределах одной смены обучения; критерий приёмки: после обучения не дольше одной смены сотрудник самостоятельно выполняет все критические шаги сценария своей роли без критических ошибок; зафиксировать длительность и результат в `backend/tests/integration/test_tsd_training_acceptance.py`; ссылки: NFR-14, P7

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) must complete before Foundational.
- Foundational (Phase 2) blocks all user stories and includes Ledger, IAM, Proposal, topology and offline base.
- US1-US5 depend on Foundational. US1 and US2 should deliver MVP accounting first; US3-US5 can proceed in parallel after shared foundation.
- ERP/MCP/AI cross-cutting phases depend on relevant foundational and story modules.
- Polish depends on all selected story phases.

### User Story Dependencies

- US1: Independent after Phase 2; supplies received stock for later stories.
- US2: Independent after Phase 2; depends on inbound stock for end-to-end acceptance.
- US3: Uses shared Ledger/topology and can be integrated after US1/US2 modules.
- US4: Uses Proposal/Ledger foundation plus US3 shipment documents; Dock and certificates independent where staffed.
- US5: Uses Ledger and proposal foundation; reporting depends on operating data sources.

### Within Each Story

- Tests for EARS acceptance scenarios before implementation.
- Models/entities before services.
- Services before REST/API and Android integration.
- Human-gate before Ledger application for proposals.
- Story complete before priority order moves beyond it.

## Parallel Execution Examples

### Parallel: US1

- T025-T029 test tasks
- T030-T031 model/rules tasks
- T035 SSCC service and T037 Android screen

### Parallel: US2

- T040-T045 test tasks
- T046 models and T052 Android move screen
- T049 replenishment and T053 offline queue

### Parallel: US3

- T055-T059 test tasks
- T060 models and T063 Android picking
- T061 allocation and T065 ramp control

### Parallel: US4

- T069-T074 test tasks
- T081 and T085 independent AI data pipelines
- T075 batch documents and T080 certificate model

### Parallel: US5

- T090-T094 test tasks
- T095 defects and T097 inventory models
- T099 sources and T101 export/report metadata

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 Setup.
2. Complete Phase 2 Foundational, especially Ledger, Proposal, IAM and offline base.
3. Complete Phase 3 US1 tests and implementation.
4. Stop and validate 8/12/unordered goods, expiry, SSCC and single post.
5. Deploy/demo the receiving increment.

### Incremental Delivery

1. Setup + Foundation.
2. Add US1 inbound.
3. Add US2 putaway/replenishment and offline.
4. Add US3 picking/shipping.
5. Add US4 night planning/certificate and AI fallbacks.
6. Add US5 defects/inventory/reporting.
7. Complete ERP/MCP/AI cross-cutting and polish.

### Parallel Team Strategy

1. Team completes Setup and Foundational together.
2. Developer A: US1 and Ledger receipt commands.
3. Developer B: US2 and Android offline/putaway.
4. Developer C: US3 picking/shipping.
5. Developer D: US4 planning/certificates/AI fallbacks.
6. Developer E: US5 defects/inventory/reporting.

## Notes

- [P] tasks are different-file work with no incomplete-task dependency.
- Every task references at least one FR/EARS/NFR ID and at least one P1-P7 principle.
- Tests and acceptance scenarios precede implementation in every user story.
- MCP is read-only by default; write access is not represented as a default task.
