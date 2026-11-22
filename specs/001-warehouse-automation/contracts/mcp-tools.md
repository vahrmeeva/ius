# MCP Contract — read-only by default

## Права

MCP-сессия получает только read-tools. Любой инструмент записи требует отдельного явно выданного grant, audit-записи и утверждённой роли.

## Read-only tools

| Tool | Data scope | Related requirements |
|---|---|---|
| `wms.list_stock` | Агрегированный остаток по ячейкам; запрещён сырой SQL и Ledger mutation | FR-12, NFR-09 |
| `wms.get_task` | Задание, статус, адреса и исполнитель | FR-10, FR-13, EARS-08 |
| `wms.list_proposals` | Предложения и статусы proposed/approved/rejected | P3, FR-10, FR-23, FR-26 |
| `wms.get_report` | Только созданные отчёты и метаданные | FR-30, NFR-03 |
| `wms.get_certificate_metadata` | Реквизиты и статус привязки; нет доступа к учётным командам | FR-26, FR-27 |
| `wms.get_audit_events` | Журнал событий в разрешённом scope | FR-31, NFR-09 |

## Explicitly prohibited default tools

- изменение остатка;
- создание или выполнение учётной Ledger-команды;
- утверждение proposal от имени пользователя;
- изменение справочников;
- прямой SQL;
- печать или отправка документа;
- импорт данных от имени ERP/1С.

Любая попытка вызвать отсутствующий или не выданный tool возвращает denied, записывается в audit и не активирует fallback.
