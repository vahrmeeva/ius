# Модель ТЭО: как воспроизвести

В каталоге — исходники финансовой модели, которая выдаёт `../teo-model.xlsx` и числа для документов ТЭО.

| Файл | Назначение |
|---|---|
| `params.py` | все допущения: значения для трёх сценариев, единицы, источник |
| `calc.py` | независимая реализация расчёта на Python (эталон для проверки) |
| `build_xlsx.py`, `build_xlsx_part2.py` | построение Excel-модели с формулами (openpyxl) |
| `verify.py` | сверка Excel и Python по 168 показателям |
| `results.py`, `results.json` | сводка всех результатов для документов |
| `charts.py` | графики в `../charts/` |

## Порядок запуска (Python 3.10+, `openpyxl`, `matplotlib`; LibreOffice для пересчёта)

```bash
cd docs/economics/model
python3 build_xlsx.py                                  # создаёт _build/teo-model.xlsx (формулы без значений)
soffice --headless --convert-to xlsx --outdir _build/recalc _build/teo-model.xlsx   # пересчёт формул
python3 verify.py _build/recalc/teo-model.xlsx         # сверка: ожидаем «mismatches 0»
python3 results.py && python3 charts.py                # результаты и графики
```

Готовый пересчитанный файл лежит в `../teo-model.xlsx`: его можно открыть в Excel и менять значения на листе «Параметры». Все вводимые значения — синий шрифт; жёлтая заливка — ключевые допущения.

## Что менять первым

Лист «Параметры»: `real` и `real_ai` (доля реализации целевых KPI), `r_worker` (ставка склада), `tsd_price`, `late_cost`, `disc`. После замера базовой линии (ворота B0) подставьте фактические значения и перепроверьте решение.
