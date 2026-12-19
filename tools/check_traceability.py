#!/usr/bin/env python3
"""Проверка трассируемости «требование -> тест» (SDD-backfill и контроль дрейфа спецификации).

Что проверяет:
  1. В таблице требований спецификации (строки вида «| AR-01 | ...») указаны тесты в обратных кавычках: `test_...`.
  2. Каждый указанный тест реально определён в каталоге тестов (def test_...).
  3. (предупреждение) у требования нет ни одного теста; (предупреждение) тест не привязан ни к одному требованию.
Код выхода: 0 — ошибок нет; 1 — есть ссылки на несуществующие тесты (или любые предупреждения при --strict).

Пример (из корня репозитория):
  python3 tools/check_traceability.py --spec specs/002-agent-prototype/spec.md --tests prototype/tests
"""
import argparse
import glob
import os
import re
import sys


def collect_tests(tests_dir):
    names = {}
    for path in sorted(glob.glob(os.path.join(tests_dir, "test_*.py"))):
        with open(path, encoding="utf-8") as f:
            for name in re.findall(r"^\s*def (test_\w+)\(", f.read(), flags=re.M):
                names[name] = os.path.basename(path)
    return names


def collect_requirements(spec_path, prefix):
    reqs = {}
    with open(spec_path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^\|\s*(%s-\d+)\s*\|" % re.escape(prefix), line)
            if m:
                reqs[m.group(1)] = sorted(set(re.findall(r"`(test_\w+)`", line)))
    return reqs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", required=True, help="файл спецификации с таблицей требований")
    ap.add_argument("--tests", required=True, help="каталог с test_*.py")
    ap.add_argument("--prefix", default="AR", help="префикс идентификаторов требований (по умолчанию AR)")
    ap.add_argument("--strict", action="store_true", help="считать предупреждения ошибками")
    a = ap.parse_args()
    tests = collect_tests(a.tests)
    reqs = collect_requirements(a.spec, a.prefix)
    if not reqs:
        print(f"Не найдено ни одного требования с префиксом {a.prefix}- в {a.spec}")
        return 1
    errors, warnings, used = [], [], set()
    for rid, names in reqs.items():
        if not names:
            warnings.append(f"{rid}: нет ссылок на автотесты (допустимо только для требований, проверяемых демонстрацией)")
        for t in names:
            used.add(t)
            if t not in tests:
                errors.append(f"{rid}: тест {t} не найден в {a.tests}")
    for t, f in tests.items():
        if t not in used:
            warnings.append(f"тест {t} ({f}) не привязан ни к одному требованию {a.prefix}-xx")
    print(f"Требований: {len(reqs)}; тестов в каталоге: {len(tests)}; привязанных тестов: {len(used)}")
    covered = sum(1 for n in reqs.values() if n)
    print(f"Покрытие требований автотестами: {covered}/{len(reqs)} ({100 * covered // len(reqs)}%)")
    for e in errors:
        print("ОШИБКА:", e)
    for w in warnings:
        print("Предупреждение:", w)
    if errors or (a.strict and warnings):
        return 1
    print("Проверка пройдена.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
