"""MCP-сервер wms-proposals: чтение предложений и СОЗДАНИЕ предложений (INSERT в proposals/audit).
UPDATE/DELETE запрещены на уровне БД (authorizer): утвердить/отклонить через этот сервер невозможно."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import McpServer, store  # noqa: E402


def _list(conn, a, claims):
    q, args = "SELECT id,source,status,proposed_at,reviewer,payload FROM proposals", []
    if a.get("status"):
        q += " WHERE status=?"
        args.append(a["status"])
    return {"proposals": [dict(r) for r in conn.execute(q + " ORDER BY id DESC LIMIT 50", args)]}


def _create(conn, a, claims):
    for bad in ("<", ">", "http://", "https://", "```"):  # вывод агента не должен нести разметку/ссылки (LLM05)
        if bad in a["rationale"]:
            raise store.WmsError("unsafe_text", "обоснование содержит запрещённую разметку или ссылку")
    payload = {k: a[k] for k in ("target_cell", "source_cell", "sscc", "sku_id", "expiry", "qty",
                                 "current_qty", "min", "max", "rate_per_hour", "eta_hours")}
    pid = store.create_proposal(conn, source="agent", run_id=claims["run_id"], model_version=a["model_version"],
                                payload=payload, rationale=a["rationale"], confidence=a["confidence"],
                                actor=claims["sub"])
    return {"proposal_id": pid, "status": "proposed", "note": "ожидает решения человека"}


if __name__ == "__main__":
    McpServer("wms-proposals", {"wms.list_proposals": _list, "wms.create_replenishment_proposal": _create},
              insert_tables=("proposals", "audit")).serve()
