"""MCP-сервер wms-audit: ТОЛЬКО чтение журнала аудита."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import McpServer, store  # noqa: E402


def _events(conn, a, claims):
    q, args = "SELECT id,ts,actor,event,details FROM audit", []
    if a.get("event"):
        q += " WHERE event=?"
        args.append(a["event"])
    return {"events": [dict(r) for r in conn.execute(q + " ORDER BY id DESC LIMIT ?", args + [a.get("limit", 20)])]}


if __name__ == "__main__":
    McpServer("wms-audit", {"wms.get_audit_events": _events}).serve()
