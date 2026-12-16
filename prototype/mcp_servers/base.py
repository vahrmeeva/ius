"""Базовый MCP-сервер-заглушка (stdio, JSON-RPC 2.0 по строке на сообщение), stateless как в ревизии
MCP 2026-07-28: нет initialize/сессий; есть server/discover, tools/list (ttlMs, cacheScope, детерминированный
порядок), tools/call (resultType). Это УЧЕБНАЯ заглушка, а не сертифицированная реализация спецификации.

Безопасность на стороне сервера (второй рубеж после harness):
  1) проверка подписи/срока capability-токена и принадлежности инструмента токену;
  2) валидация аргументов по inputSchema из манифеста;
  3) лимит вызовов на run_id; 4) ограниченное соединение с БД (authorizer)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from common import capabilities, jsonschema_lite  # noqa: E402
from wms_stub import store  # noqa: E402

PROTO = "2026-07-28"
META_PV = "io.modelcontextprotocol/protocolVersion"


class McpServer:
    def __init__(self, name, handlers, insert_tables=()):
        self.name = name
        with open(os.environ.get("WMS_MANIFEST") or os.path.join(ROOT, "..", "mcp", "manifest.json"),
                  encoding="utf-8") as f:
            manifest = json.load(f)
        self.tools = manifest["servers"][name]["tools"]
        self.limits = {r: v["limits"] for r, v in manifest["roles"].items()}
        self.handlers = handlers
        self.key = bytes.fromhex(os.environ["WMS_CAP_KEY"])
        self.conn = store.connect(os.environ["WMS_DB"], full=False, insert_tables=insert_tables)
        self.calls = {}

    # --- JSON-RPC ---
    def _ok(self, rid, result):
        return {"jsonrpc": "2.0", "id": rid, "result": result}

    def _err(self, rid, code, msg):
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": msg}}

    def handle(self, req):
        rid, method, params = req.get("id"), req.get("method"), req.get("params") or {}
        if method == "server/discover":
            return self._ok(rid, {"resultType": "complete", "supportedVersions": [PROTO],
                                  "capabilities": {"tools": {}}, "serverInfo": {"name": self.name, "version": "0.1.0"},
                                  "ttlMs": 60000, "cacheScope": "private"})
        if method == "tools/list":
            tl = [{"name": n, "description": t["description"], "inputSchema": t["inputSchema"],
                   "annotations": {"readOnlyHint": t["readOnlyHint"]}} for n, t in sorted(self.tools.items())]
            return self._ok(rid, {"resultType": "complete", "tools": tl, "ttlMs": 60000, "cacheScope": "private"})
        if method == "tools/call":
            return self._call(rid, params)
        return self._err(rid, -32601, f"метод {method} не поддерживается")

    def _call(self, rid, params):
        name, args, meta = params.get("name"), params.get("arguments") or {}, params.get("_meta") or {}
        if meta.get(META_PV) != PROTO:
            return self._err(rid, -32602, f"UnsupportedProtocolVersion: нужен {PROTO}")
        if name not in self.tools:
            return self._err(rid, -32602, f"неизвестный инструмент {name}")
        try:
            claims = capabilities.verify(self.key, meta.get("wms/capability"), name)
        except capabilities.CapabilityError as e:
            self.log("denied", name, e.message)
            return self._err(rid, e.code, e.message)
        errs = jsonschema_lite.validate(args, self.tools[name]["inputSchema"])
        if errs:
            return self._ok(rid, self._tool_error("invalid_arguments", "; ".join(errs)))
        n = self.calls.get(claims["run_id"], 0) + 1
        self.calls[claims["run_id"]] = n
        role_limit = self.limits.get(claims["sub"], {}).get("max_tool_calls", 0)
        if n > role_limit:
            return self._ok(rid, self._tool_error("rate_limited", "превышен лимит вызовов на запуск"))
        try:
            data = self.handlers[name](self.conn, args, claims)
        except store.WmsError as e:
            return self._ok(rid, self._tool_error(e.code, e.message))
        self.log("ok", name, claims["sub"])
        return self._ok(rid, {"resultType": "complete", "isError": False,
                              "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
                              "structuredContent": data})

    def _tool_error(self, code, msg):
        d = {"code": code, "message": msg}
        return {"resultType": "complete", "isError": True,
                "content": [{"type": "text", "text": json.dumps(d, ensure_ascii=False)}], "structuredContent": d}

    def log(self, status, tool, detail):  # логи сервера — в stderr (MCP08), собирает оркестратор
        sys.stderr.write(json.dumps({"server": self.name, "status": status, "tool": tool, "detail": detail},
                                    ensure_ascii=False) + "\n")
        sys.stderr.flush()

    def serve(self):
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                resp = self.handle(json.loads(line))
            except Exception as e:  # сервер не падает от мусора
                resp = self._err(None, -32603, f"внутренняя ошибка: {type(e).__name__}")
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
