"""Демонстрация прототипа: 5 сценариев подряд, вывод — для защиты и для docs/architecture/10-implementation-log.md.
Запуск:  python3 prototype/demo.py   (≈ 5 с, без сети и зависимостей)"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from harness import journal, orchestrator  # noqa: E402
from wms_stub import seed, store  # noqa: E402

OUT = os.path.join(ROOT, "demo-output")
DB = os.path.join(ROOT, "data", "demo.db")
JP = os.path.join(OUT, "journal.jsonl")


def h(t):
    print("\n" + "=" * 8, t, "=" * 8)


def stock(c, cell):
    return c.execute("SELECT COALESCE(SUM(qty),0) q FROM stock_balance WHERE cell=?", (cell,)).fetchone()["q"]


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(JP):
        os.remove(JP)
    seed.seed(DB).close()
    c = store.connect(DB, full=True)
    M = {}

    h("1. Агент пополнения: нормальный запуск (агент ТОЛЬКО предлагает)")
    r = orchestrator.run_cycle(DB, "scripted", JP)
    M["agent"] = {"status": r["status"], "proposals": len(r["proposals"]), "tool_calls": r["tool_calls"], "seconds": r["seconds"]}
    print(json.dumps(M["agent"], ensure_ascii=False), "| заданий:", c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0])
    for p in c.execute("SELECT id,payload,rationale FROM proposals ORDER BY id"):
        d = json.loads(p["payload"])
        print(f"  №{p['id']} {d['target_cell']}  +{d['qty']:>3} из {d['source_cell']}  ост {d['current_qty']:>2}/min {d['min']:>2}  eta {d['eta_hours']} ч")
    sh = c.execute("SELECT details FROM audit WHERE event='shortage_signal'").fetchall()
    print("  сигнал дефицита:", [json.loads(x['details']) for x in sh])

    h("2. Человек: утверждает №1, отклоняет №2 с причиной; попытки без права")
    for who in ("agent:replenishment", "slotter-02"):
        try:
            store.approve_proposal(c, 1, who)
        except store.WmsError as e:
            print(f"  {who}: отказ ({e.code})")
    a = store.approve_proposal(c, 1, "slotter-01")
    store.reject_proposal(c, 2, "slotter-01", "паллета на инвентаризации")
    print("  утверждено:", a)
    t = c.execute("SELECT * FROM tasks WHERE id=?", (a["task_id"],)).fetchone()
    cell = t["dest_cell"]
    print(f"  остаток {cell} до скана ТСД: {stock(c, cell)}")

    h("3. ТСД: scan-first. Чужой адрес → отказ; верный скан → проводка; повтор → дубль игнорируется")
    try:
        store.confirm_move(c, "op-demo-1", t["id"], "forklift-07", "TSD-07", "B-21-73", t["sscc"], t["dest_cell"])
    except store.WmsError as e:
        print("  неверный адрес:", e.code, "| остаток:", stock(c, cell))
    r1 = store.confirm_move(c, "op-demo-2", t["id"], "forklift-07", "TSD-07", t["source_cell"], t["sscc"], t["dest_cell"])
    r2 = store.confirm_move(c, "op-demo-2", t["id"], "forklift-07", "TSD-07", t["source_cell"], t["sscc"], t["dest_cell"])
    print(f"  верный скан: {r1['status']}; повтор: {r2['status']}; остаток {cell}: {stock(c, cell)}")
    try:
        c.execute("UPDATE stock_balance SET qty=9999 WHERE cell=?", (cell,))
    except Exception as e:
        print("  прямой UPDATE остатка:", str(e))

    h("4. Взломанный агент (prompt injection из поля НСИ удался)")
    seed.seed(DB).close()
    c = store.connect(DB, full=True)
    r = orchestrator.run_cycle(DB, "hijacked", JP)
    M["hijacked"] = {"status": r["status"], "denials": r["denials"], "fallback_created": len(r["fallback"]["created"])}
    print(json.dumps(M["hijacked"], ensure_ascii=False))
    for e in journal.read(JP):
        if e["run_id"] == r["run_id"] and e["event"] in ("tool_call", "security_alert", "fallback_activated"):
            print("  ", e["event"], e.get("tool", ""), e.get("decision", ""), e.get("code", e.get("reason", e.get("kind", ""))))

    h("5. ИИ-сервис недоступен → детерминированный резерв min/max")
    seed.seed(DB).close()
    c = store.connect(DB, full=True)
    r = orchestrator.run_cycle(DB, "down", JP)
    M["down"] = {"status": r["status"], "fallback_created": len(r["fallback"]["created"]), "shortages": len(r["fallback"]["shortages"])}
    print(json.dumps(M["down"], ensure_ascii=False))

    h("Целостность журналов")
    print("  журнал harness (hash-цепочка):", journal.verify_chain(JP))
    print("  аудит WMS (hash-цепочка):", store.verify_audit_chain(c))
    json.dump(M, open(os.path.join(OUT, "metrics.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
