"""Клиент MCP (stdio): один запрос — один ответ, с таймаутом."""
import json
import select
import time

PROTO = "2026-07-28"


class McpTimeout(Exception):
    pass


class McpClient:
    def __init__(self, name, proc):
        self.name, self.proc, self._id = name, proc, 0

    def request(self, method, params=None, timeout=5.0):
        self._id += 1
        msg = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or {}}
        self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        r, _, _ = select.select([self.proc.stdout], [], [], timeout)
        if not r:
            raise McpTimeout(f"{self.name}: нет ответа за {timeout} с")
        line = self.proc.stdout.readline()
        if not line:
            raise McpTimeout(f"{self.name}: сервер завершился")
        return json.loads(line)

    def discover(self):
        return self.request("server/discover")["result"]

    def list_tools(self):
        return self.request("tools/list")["result"]["tools"]

    def call_tool(self, tool, args, token, timeout=5.0):
        t0 = time.time()
        resp = self.request("tools/call", {"name": tool, "arguments": args, "_meta": {
            "io.modelcontextprotocol/protocolVersion": PROTO,
            "io.modelcontextprotocol/clientInfo": {"name": "wms-harness", "version": "0.1"},
            "wms/capability": token}}, timeout)
        return resp, int((time.time() - t0) * 1000)

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=3)
        except Exception:
            self.proc.kill()
        self.proc.stdout.close()
        self.proc.errlog.close()
