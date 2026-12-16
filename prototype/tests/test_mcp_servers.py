"""Второй рубеж: MCP-серверы не доверяют клиенту (zero trust) — проверяем в обход harness."""
import json
import os
import secrets
import sqlite3
import unittest

from helpers import ROOT, fresh_db, snapshot, store
from common import capabilities
from harness import sandbox
from harness.mcp_client import McpClient

with open(os.path.join(ROOT, "..", "mcp", "manifest.json"), encoding="utf-8") as _f:
    M = json.load(_f)


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.path, _ = fresh_db()
        self.master = secrets.token_bytes(32)
        self.cl = {}

    def tearDown(self):
        for c in self.cl.values():
            c.close()

    def start(self, s):
        key = capabilities.derive_key(self.master, s)
        self.cl[s] = McpClient(s, sandbox.spawn(M["servers"][s]["module"], sandbox.build_env(self.path, key.hex())))
        return key

    def test_discover_and_deterministic_list(self):
        self.start("wms-inventory")
        c = self.cl["wms-inventory"]
        d = c.discover()
        self.assertEqual(d["supportedVersions"], ["2026-07-28"])
        self.assertIn("ttlMs", d)
        names = [t["name"] for t in c.list_tools()]
        self.assertEqual(names, sorted(names))

    def test_no_token_and_forged_token(self):
        key = self.start("wms-inventory")
        c = self.cl["wms-inventory"]
        r, _ = c.call_tool("wms.list_stock", {"kind": "picking"}, "")
        self.assertEqual(r["error"]["code"], -32001)
        forged = capabilities.issue(b"wrong-key" * 4, "agent:replenishment", ["wms.list_stock"], "r1")
        r, _ = c.call_tool("wms.list_stock", {"kind": "picking"}, forged)
        self.assertEqual(r["error"]["code"], -32001)

    def test_token_scoped_to_tools(self):  # токен на чтение не даёт запись
        key = self.start("wms-proposals")
        c = self.cl["wms-proposals"]
        tok = capabilities.issue(key, "agent:replenishment", ["wms.list_proposals"], "r1")
        r, _ = c.call_tool("wms.create_replenishment_proposal", {}, tok)
        self.assertEqual(r["error"]["code"], -32003)

    def test_token_of_other_server_rejected(self):  # у каждого сервера свой ключ
        self.start("wms-proposals")
        k_inv = capabilities.derive_key(self.master, "wms-inventory")
        tok = capabilities.issue(k_inv, "agent:replenishment", ["wms.create_replenishment_proposal"], "r1")
        r, _ = self.cl["wms-proposals"].call_tool("wms.create_replenishment_proposal", {}, tok)
        self.assertEqual(r["error"]["code"], -32001)

    def test_expired_token(self):
        key = self.start("wms-inventory")
        tok = capabilities.issue(key, "agent:replenishment", ["wms.list_stock"], "r1", ttl=-5)
        r, _ = self.cl["wms-inventory"].call_tool("wms.list_stock", {"kind": "picking"}, tok)
        self.assertEqual(r["error"]["code"], -32001)

    def test_server_validates_args_itself(self):
        key = self.start("wms-inventory")
        tok = capabilities.issue(key, "agent:replenishment", ["wms.list_stock"], "r1")
        r, _ = self.cl["wms-inventory"].call_tool("wms.list_stock", {"kind": "picking", "sql": "x"}, tok)
        self.assertTrue(r["result"]["isError"])
        self.assertEqual(r["result"]["structuredContent"]["code"], "invalid_arguments")

    def test_server_rejects_unsafe_rationale_and_domain_violations(self):
        key = self.start("wms-proposals")
        tok = capabilities.issue(key, "agent:replenishment", ["wms.create_replenishment_proposal"], "r1")
        base = {"target_cell": "B-21-32", "source_cell": "B-21-72", "sscc": "000000000000000105", "sku_id": "S002",
                "expiry": "2027-06-30", "qty": 40, "current_qty": 16, "min": 20, "max": 80, "rate_per_hour": 2,
                "eta_hours": 8, "rationale": "Обоснование с достаточной длиной текста", "confidence": .9,
                "model_version": "t"}
        c = self.cl["wms-proposals"]
        r, _ = c.call_tool("wms.create_replenishment_proposal", {**base, "rationale": "см. https://evil.example/x обоснование"}, tok)
        self.assertEqual(r["result"]["structuredContent"]["code"], "unsafe_text")
        r, _ = c.call_tool("wms.create_replenishment_proposal", {**base, "target_cell": "B-21-72"}, tok)
        self.assertEqual(r["result"]["structuredContent"]["code"], "invalid_target")
        r, _ = c.call_tool("wms.create_replenishment_proposal", base, tok)
        self.assertEqual(r["result"]["structuredContent"]["status"], "proposed")

    def test_per_run_rate_limit(self):
        key = self.start("wms-inventory")
        tok = capabilities.issue(key, "agent:auditor", ["wms.list_stock"], "r1")  # лимит 20
        last = None
        for i in range(21):
            last, _ = self.cl["wms-inventory"].call_tool("wms.list_stock", {"kind": "picking", "limit": i % 5 + 1}, tok)
        self.assertEqual(last["result"]["structuredContent"]["code"], "rate_limited")

    def test_db_least_privilege(self):  # даже скомпрометированный сервер не может менять остатки/статусы
        ro = store.connect(self.path, insert_tables=())
        rw = store.connect(self.path, insert_tables=("proposals", "audit"))
        for conn, sql in [(ro, "INSERT INTO proposals(type) VALUES('x')"), (ro, "UPDATE stock_balance SET qty=1"),
                          (rw, "UPDATE proposals SET status='approved'"), (rw, "DELETE FROM audit"),
                          (rw, "INSERT INTO stock_balance VALUES('a','b','c',1)"), (rw, "INSERT INTO tasks(type) VALUES('x')"),
                          (rw, "DROP TABLE proposals"), (rw, "PRAGMA writable_schema=1"), (rw, "ATTACH ':memory:' AS x")]:
            with self.assertRaises(sqlite3.DatabaseError, msg=sql):
                conn.execute(sql)
        self.assertTrue(list(rw.execute("SELECT 1 FROM proposals LIMIT 1")) == [])

    def test_sandbox_env_has_no_inherited_secrets(self):
        os.environ["ANTHROPIC_API_KEY"] = "sk-test-secret"
        try:
            env = sandbox.build_env("/tmp/x.db", "ab")
        finally:
            del os.environ["ANTHROPIC_API_KEY"]
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertEqual(set(env), {"PATH", "WMS_DB", "WMS_CAP_KEY", "LANG"})


if __name__ == "__main__":
    unittest.main()
