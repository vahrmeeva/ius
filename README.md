# wms-rc — ИУС складского комплекса (Вариант 1), Этап 1
Spec Kit с Copilot.
Репозиторий в структуре GitHub Spec Kit.

```text
.specify/memory/constitution.md    # 7 принципов, машиночитаемый YAML-заголовок
specs/001-warehouse-automation/                  # артефакты SDD: spec → plan → tasks (+ research, data-model, checklist)
docs/model/                        # модель ARIS: org, VAD, 9 eEPC (.dot исходники + .png/.svg)
docs/requirements/                 # FR, NFR, KPI, EARS, требования к ИИ
docs/traceability.md               # матрица EARS → модель → архитектура → задачи
docs/sdd-log.md                    # журнал human-gates
```

Пересборка диаграмм: `for f in docs/model/*.dot; do dot -Tpng "$f" -o "${f%.dot}.png"; done` (VAD: `neato -n`).
