"""Детерминированный резерв пополнения min/max (P4, EARS-08). Не использует ИИ.
Формирует те же Proposal (status=proposed) — человек по-прежнему утверждает."""
from wms_stub import store


def run_minmax(conn, run_id, actor="system:minmax"):
    created, shortages, skipped = [], [], []
    for row in store.list_stock(conn, "picking", limit=500):
        if row["qty"] >= row["min_level"]:
            continue
        if store.open_proposal_exists(conn, row["cell"]):
            skipped.append({"cell": row["cell"], "reason": "уже есть предложение"})
            continue
        reserve = store.find_reserve(conn, row["sku_id"])
        if not reserve:
            shortages.append({"cell": row["cell"], "sku_id": row["sku_id"]})
            continue
        pal = reserve[0]  # FEFO
        qty = min(row["max_level"] - row["qty"], pal["qty"])
        payload = {"target_cell": row["cell"], "source_cell": pal["cell"], "sscc": pal["sscc"],
                   "sku_id": row["sku_id"], "expiry": pal["expiry"], "qty": qty,
                   "current_qty": row["qty"], "min": row["min_level"], "max": row["max_level"]}
        why = (f"Правило min/max: остаток {row['qty']} < min {row['min_level']}; "
               f"доукомплектовать до max {row['max_level']} из паллеты {pal['sscc']} (FEFO).")
        pid = store.create_proposal(conn, source="minmax_fallback", run_id=run_id,
                                    model_version="minmax-1.0", payload=payload, rationale=why,
                                    confidence=1.0, actor=actor)
        created.append(pid)
    for s in shortages:
        store.audit(conn, actor, "shortage_signal", s)
    return {"created": created, "shortages": shortages, "skipped": skipped}
