# wms-rc — ИУС складского комплекса (Вариант 1), Этап 1
Spec Kit с Copilot.
Репозиторий в структуре GitHub Spec Kit.

```text
.specify/memory/constitution.md    # 7 принципов, машиночитаемый YAML-заголовок
specs/001-warehouse-automation/                  # артефакты SDD: spec → plan → tasks (+ research, data-model, checklist)
docs/model/                        # модель ARIS: org, VAD, 9 eEPC (.dot исходники + .png/.svg)
docs/requirements/                 # FR, NFR, KPI, EARS, требования к ИИ
docs/traceability.md               # матрица EARS → модель → архитектура → задачи
docs/sdd-log.md                    # журнал human-gates (этапы 1 и 2)
docs/architecture/                 # ЭТАП 2: архитектура (01–10), диаграммы D1–D6, макеты UI
mcp/                               # ЭТАП 2: MCP-манифест интеграций + lock (digest описаний инструментов)
prototype/                         # ЭТАП 2: прототип агента в harness (Python stdlib), тесты, демо
specs/002-agent-prototype/         # ЭТАП 2: артефакты SDD: spec → plan → tasks
docs/traceability-stage2.md        # ЭТАП 2: матрица AR → модель → архитектура → код → тест → угроза
```

Пересборка диаграмм: `for f in docs/model/*.dot; do dot -Tpng "$f" -o "${f%.dot}.png"; done` (VAD: `neato -n`).

## Этап 2

Индекс и соответствие заданию: `docs/architecture/README.md`. Запуск прототипа (50 тестов): `cd prototype && python3 -m unittest discover -s tests -v && python3 demo.py`.

## Этап 3

ТЭО: `docs/economics/README.md` (метод оценки, TCO, сценарии, SLO/SLI, план эксплуатации, карта рисков NIST AI RMF); модель `docs/economics/teo-model.xlsx`; спецификация `specs/003-economic-case/`.
