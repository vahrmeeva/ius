"""UI человека (АРМ слотчика): очередь предложений, журнал решений агента, задания, запуск сценариев.
stdlib http.server, только 127.0.0.1. Роль берётся из заголовка X-User (в проде — SSO/бейдж + IAM A15).
Агентской учётке утверждение недоступно ни здесь, ни в MCP (P3)."""
import json
import os
import sys
import statistics
import threading
import datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness import journal as jr, orchestrator  # noqa: E402
from wms_stub import seed, store  # noqa: E402

DB = os.path.join(ROOT, "data", "wms.db")
JOURNAL = os.path.join(ROOT, "data", "journal.jsonl")
HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()


def rows(conn, q, a=()):
    return [dict(r) for r in conn.execute(q, a)]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj, ctype="application/json"):
        b = obj.encode() if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        conn = store.connect(DB, full=True)
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), encoding="utf-8") as f:
                return self._send(200, f.read(), "text/html")
        if p == "/api/proposals":
            out = rows(conn, "SELECT * FROM proposals ORDER BY id DESC")
            for r in out:
                r["payload"] = json.loads(r["payload"])
            return self._send(200, out)
        if p == "/api/tasks":
            return self._send(200, rows(conn, "SELECT * FROM tasks ORDER BY id DESC"))
        if p == "/api/metrics":
            reviewed = conn.execute(
                "SELECT COUNT(*) total, SUM(CASE WHEN status='approved' THEN 1 ELSE 0 END) approved "
                "FROM proposals WHERE status IN ('approved','rejected')").fetchone()
            approval_rate = (reviewed["approved"] or 0) / reviewed["total"] if reviewed["total"] else 0
            durations = [
                (dt.datetime.fromisoformat(r["reviewed_at"]) -
                 dt.datetime.fromisoformat(r["proposed_at"])).total_seconds()
                for r in conn.execute(
                    "SELECT proposed_at,reviewed_at FROM proposals "
                    "WHERE status IN ('approved','rejected') AND reviewed_at IS NOT NULL")
            ]
            events = jr.read(JOURNAL)
            fallback_runs = {
                e["run_id"] for e in events
                if e["event"] == "run_end" and e.get("fallback_used")
            }
            allowlist_denials = sum(
                1 for e in events
                if e["event"] == "tool_call" and e.get("decision") == "denied"
                and e.get("code") == "not_in_allowlist"
            )
            return self._send(200, {
                "approval_rate": approval_rate,
                "median_review_seconds": round(statistics.median(durations), 2) if durations else None,
                "fallback_runs": len(fallback_runs),
                "allowlist_denials": allowlist_denials,
            })
        if p == "/api/journal":
            ev = jr.read(JOURNAL)[-200:]
            return self._send(200, {"events": ev, "chain_ok": jr.verify_chain(JOURNAL)})
        if p == "/api/stock":
            return self._send(200, store.list_stock(conn, "picking"))
        if p == "/api/audit":
            return self._send(200, {"events": rows(conn, "SELECT * FROM audit ORDER BY id DESC LIMIT 30"),
                                    "chain_ok": store.verify_audit_chain(conn)})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        user = self.headers.get("X-User", "")
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        parts = self.path.strip("/").split("/")
        try:
            with LOCK:
                conn = store.connect(DB, full=True)
                if parts[:2] == ["api", "run"]:
                    kind = body.get("brain", "scripted")
                    if kind not in ("scripted", "hijacked", "down"):
                        return self._send(400, {"error": "неизвестный сценарий"})
                    return self._send(200, orchestrator.run_cycle(DB, kind, JOURNAL))
                if parts[:2] == ["api", "reset"]:
                    seed.seed(DB)
                    open(JOURNAL, "w").close()
                    return self._send(200, {"status": "reset"})
                if parts[:2] == ["api", "proposals"] and len(parts) == 4:
                    pid = int(parts[2])
                    if parts[3] == "approve":
                        return self._send(200, store.approve_proposal(conn, pid, user))
                    if parts[3] == "reject":
                        return self._send(200, store.reject_proposal(conn, pid, user, body.get("reason", "")))
                if parts[:2] == ["api", "tsd"] and parts[2:] == ["confirm"]:
                    return self._send(200, store.confirm_move(
                        conn, body["operation_id"], body["task_id"], user, body.get("device", "TSD-01"),
                        body["source"], body["sscc"], body["dest"]))
            self._send(404, {"error": "not found"})
        except store.WmsError as e:
            self._send(403 if e.code == "forbidden" else 409, {"error": e.code, "message": e.message})


def make_server(port=8765):
    return ThreadingHTTPServer(("127.0.0.1", port), H)


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    if not os.path.exists(DB):
        seed.seed(DB)
    print("Открой http://127.0.0.1:8765  (Ctrl+C — выход)")
    make_server().serve_forever()
