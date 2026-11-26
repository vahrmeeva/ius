# Матрица трассируемости

EARS-требование → функциональное требование → элемент модели процессов ARIS (процесс / функция eEPC / событие-триггер) → будущий элемент архитектуры (plan.md, A01–A17) → задачи (tasks.md) → KPI.

| EARS | FR | Элемент модели (ARIS) | Событие-триггер eEPC | Элемент архитектуры | Задачи | KPI |
|---|---|---|---|---|---|---|
| EARS-01 (U) | FR-07 | П2 / F2.1; объект «Ячейка» | — (инвариант) | A01 Topology & MDM | T020, T040, T046, T121 | K6 |
| EARS-02 (U) | FR-08 | П2 / F2.1 | — (инвариант) | A03 Putaway / Replenishment; A14 Inventory Ledger | T020, T040, T046, T121 | K6, K13 |
| EARS-03 (E) | FR-02 | П1 / F1.2 | «Поступление зарегистрировано» | A02 Inbound; A16 Android TSD | T004, T025, T031, T039, T120 | K1, K2 |
| EARS-04 (E) | FR-04, FR-05, FR-06 | П1 / F1.3, F1.4, F1.5 | «Расхождений нет» / «Расхождения оформлены», «Товар оприходован» | A02 Inbound; A09 Docs & Print | T027, T033, T035, T039 | K1, K3 |
| EARS-05 (W) | FR-03, FR-04 | П1 / F1.2 → F1.3 | «Выявлены расхождения (срок годности)» | A02 Inbound | T026, T032, T034, T039 | K2 |
| EARS-06 (E) | FR-08 | П2 / F2.1 | «Товар к размещению» | A03 Putaway / Replenishment | T041, T047 | K4, K6 |
| EARS-07 (W) | FR-09, FR-12 | П2 / F2.2 | «Задание на размещение создано» | A16 Android TSD; A14 Inventory Ledger | T010, T011, T017, T023, T042, T048, T057, T058 | K13 |
| EARS-08 (S) | FR-10 | П2 / F2.3, F2.4 | «Остаток в месте отбора ниже минимального уровня…» | A03 Putaway / Replenishment; A11 AI-Forecast; A17 Proposal Service | T043, T049, T050, T073, T086, T087 | K5 |
| EARS-09 (E) | FR-13, FR-15 | П3 / F3.1, F3.2, F3.4 | «Заказ клиента поступил», «Товар есть в буферной зоне» | A04 Picking | T055, T061 | K7, K9 |
| EARS-10 (W) | FR-16, FR-17 | П4 / F4.1, F4.2, F4.3 | «Выявлено расхождение» | A05 Shipping Control | T056, T064 | K8, K10 |
| EARS-11 (S) | FR-22 | П7 / F7.1 | «Приём заказов на следующий день закрыт» | A09 Docs & Print | T002, T069, T075, T114 | K14 |
| EARS-12 (E) | FR-23, FR-24 | П7 / F7.2, F7.3, F7.4 | «Проект плана готов», «План утверждён» | A08 Dock Planner; A17 Proposal Service | T070, T077, T078, T079, T114 | K10, K14 |
| EARS-13 (O) | FR-26 | П8 / F8.1, F8.2 | «Скан загружен» | A10 AI-Certificate; A17 Proposal Service | T071, T081, T082 | K15 |
| EARS-14 (W) | FR-26, FR-27 | П8 / F8.2 → F8.4 | «Низкая уверенность или сервис недоступен» | A10 AI-Certificate; A17 Proposal Service | T072, T083, T084, T112 | K15 |
| EARS-15 (E) | FR-30 | П9 / F9.1, F9.2 | «Окончание смены или запрос руководителя» | A12 Reporting; A13 ERP/1С Integration | T092, T093, T099, T100, T102, T114, T120 | K7, K11, K12, K16, K17 |

## Обратная проверка покрытия

- Все процессы VAD П1–П9 имеют хотя бы одно EARS-требование: П1 (03–05), П2 (01, 02, 06–08), П3 (09), П4 (10), П7 (11, 12), П8 (13, 14), П9 (15). П5 (брак) и П6 (инвентаризация) покрыты обычными FR-19…FR-21 и задачами T090–T098 — в EARS-ядро они не вошли как менее рискованные.
- Все точки human-gate модели (F2.4, F2.6, F7.3, F8.3) реализуются через A17 Proposal Service (принцип P3).
- Все ИИ-функции (F2.3, F8.2) имеют резерв (EARS-08 через min/max, EARS-14) и общий тест T050 (принцип P4).

## Трассируемость NFR

| NFR | Архитектурный элемент из plan.md | Задачи |
|---|---|---|
| NFR-01 | A16 Android TSD; дополнительно A02 Inbound и A04 Picking для скан-сценариев | T004, T023, T025, T031, T113 |
| NFR-02 | A03 Putaway / Replenishment; A08 Dock Planner; A09 Docs & Print | T069, T075, T114 |
| NFR-03 | A12 Reporting | T092, T093, T102, T114 |
| NFR-04 | A04 Picking; оговорённый запас ТСД/АРМ A16 | T113 |
| NFR-05 | A14 Inventory Ledger как ядро WMS; контроль готовности в общей архитектуре | T006, T024, T123 |
| NFR-06 | A14 Inventory Ledger; резервное копирование PostgreSQL и процедуры восстановления | T115, T123 |
| NFR-07 | A10 AI-Certificate; A11 AI-Forecast; A16 Android TSD; A17 Proposal Service | T022, T023, T044, T053, T054, T117 |
| NFR-08 | A05 Shipping Control; A07 Inventory & Cycle Count; A14 Inventory Ledger | T010, T011, T012, T017, T027, T058, T066, T098, T122 |
| NFR-09 | A01 Topology & MDM; A15 Audit, IAM & Secrets; элементы Ledger и audit | T007, T013, T014, T074, T088, T089, T116, T119, T124, T125, T126 |
| NFR-10 | A15 Audit, IAM & Secrets | T013, T015, T081, T116 |
| NFR-11 | A13 ERP/1С Integration | T016, T029, T036, T038, T067, T105, T106, T107, T108 |
| NFR-12 | A09 Docs & Print; A12 Reporting для импорта данных | T076, T094, T118 |
| NFR-13 | A16 Android TSD | T003, T028, T037, T052, T059, T063, T127 |
| NFR-14 | A16 Android TSD | T127 |
| NFR-15 | Серверная реализация вокруг A14 Inventory Ledger и A13 ERP/1С Integration; A15 Audit, IAM & Secrets | T001, T002, T005, T015 |
| NFR-16 | A06 Defect & Rework; A09 Docs & Print; A12 Reporting; A14 Inventory Ledger | T014, T080, T101, T116 |
| NFR-17 | A01 Topology & MDM; A03 Putaway / Replenishment | T020, T021, T041, T047, T121 |
| NFR-18 | A08 Dock Planner; A10 AI-Certificate; A11 AI-Forecast; A12 Reporting | T008, T024, T054, T071, T081, T085, T086, T109, T111 |

## FR-28

| FR | Элемент модели (ARIS) | Элемент архитектуры | Задачи |
|---|---|---|---|
| FR-28 | П9 / F9.1, F9.2 для расчёта выхода по сменам; явной отдельной F для учёта закрепления участков в eEPC нет (данные сотрудников/смен относятся к П7 и П9) | A01 Topology & MDM; A12 Reporting | T021, T050, T104, T125, T126 |

## Строки без задач

- Для всех строк EARS-01…EARS-15, NFR-01…NFR-18 и FR-28 найдены задачи из `specs/001-warehouse-automation/tasks.md`.
- Строки со статусом «нет задачи» отсутствуют.
