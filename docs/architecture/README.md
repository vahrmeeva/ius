# Этап 2. Архитектура решения (WMS-RC)

Входные данные: результат этапа 1 (процессы П1–П9, требования, EARS, constitution P1–P7, spec/plan/tasks). Здесь они не пересматриваются: этап 2 добавляет архитектуру, контур агентов и прототип.

## Соответствие заданию

| Требование задания (этап 2) | Где выполнено |
|---|---|
| Информационная архитектура | [01](01-information-architecture.md) |
| Функциональная архитектура | [02](02-functional-architecture.md) |
| Программно-техническая архитектура | [03](03-technical-architecture.md) |
| Обоснование на основе анализа эффективности | [04](04-architecture-variants.md) |
| Программная архитектура с примерами интерфейса | [05](05-ui-mockups.md), [`ui/mockups.html`](ui/mockups.html) |
| MCP-серверы (заглушки), обоснование N×M → N+M | [06](06-mcp-integration.md), [`mcp/manifest.json`](../../mcp/manifest.json) |
| Прототип с ИИ-агентом: инструменты, guardrails, sandbox, human-gates, журнал tool-calls | [07](07-agent-harness.md), [`prototype/`](../../prototype/) |
| Сценарии «человек утверждает / агент предлагает», журнал решений агента | [05](05-ui-mockups.md), раздел 5.3; работающие экраны ARM-1 и ARM-2 |
| Сравнение «классика против агента» (трудоёмкость, контролируемость, риски) | [08](08-agent-vs-classic.md) |
| Threat modeling, zero trust (агент ↔ инструмент, агент ↔ данные) | [09](09-threat-model.md) |
| Журнал реализации с human-gates | [10](10-implementation-log.md), [`../sdd-log.md`](../sdd-log.md) |
| Трассируемость | [`../traceability-stage2.md`](../traceability-stage2.md) |
| Артефакты SDD-цикла этапа | [`specs/002-agent-prototype/`](../../specs/002-agent-prototype/) |

## Главная идея архитектуры

> Всё, что умеет «думать» (ИИ, агенты), только **предлагает**. Всё, что меняет состояние учёта, исполняется детерминированным кодом после **решения человека** и **скана на ТСД**. Безопасность обеспечивается структурой системы, а не послушанием модели.

![D5](diagrams/d5-agent-harness.png)

## Быстрая проверка

```bash
cd prototype
python3 -m unittest discover -s tests -v   # 50 тестов
python3 demo.py                              # 5 сценариев
python3 ui/server.py                         # http://127.0.0.1:8765
```

## Что реализовано, а что нет

Честная таблица ограничений — в [07, раздел 7.1](07-agent-harness.md) и [10, раздел 10.5](10-implementation-log.md): планировщик агента в прототипе — эмулятор (нет доступа к LLM), sandbox процессный, данные синтетические, остальные экраны — макеты.
Пересборка диаграмм этапа 2: for f in docs/architecture/diagrams/*.dot; do dot -Tpng -Gdpi=110 "$f" -o "${f%.dot}.png"; done
