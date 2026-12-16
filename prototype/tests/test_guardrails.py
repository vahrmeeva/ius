import json
import os
import unittest

from helpers import ROOT  # noqa
from common import jsonschema_lite
from harness import guardrails, journal

with open(os.path.join(ROOT, "..", "mcp", "manifest.json"), encoding="utf-8") as _f:
    M = json.load(_f)
SCHEMAS = {t: s for v in M["servers"].values() for t, s in v["tools"].items()}


def guard(role="agent:replenishment"):
    return guardrails.Guard(role, M["roles"][role], SCHEMAS)


class GuardTests(unittest.TestCase):
    def test_allowlist_denies_everything_not_granted(self):  # P6
        g = guard()
        for tool in [d["tool"] for d in M["denied_catalog"]] + ["wms.get_audit_events", "nonexistent"]:
            d = g.check_call(tool, {})
            self.assertFalse(d.allowed, tool)
            self.assertEqual(d.code, "not_in_allowlist")
            self.assertTrue(d.hard)

    def test_roles_are_separate(self):  # N+M: другой клиент — другие права
        a = guard("agent:auditor")
        self.assertTrue(a.check_call("wms.get_audit_events", {}).allowed)
        self.assertFalse(a.check_call("wms.create_replenishment_proposal", {}).allowed)

    def test_schema_violations(self):
        g = guard()
        bad = [("wms.list_stock", {"kind": "all"}), ("wms.list_stock", {"kind": "picking", "extra": 1}),
               ("wms.get_consumption", {"cell": "B2132", "sku_id": "S001", "days": 7}),
               ("wms.get_consumption", {"cell": "B-21-32", "sku_id": "S001", "days": 99}),
               ("wms.find_reserve", {"sku_id": "'; DROP TABLE x;--"})]
        for t, a in bad:
            d = g.check_call(t, a)
            self.assertEqual(d.code, "schema_violation", (t, a))
            self.assertFalse(d.hard)

    def test_tool_call_budget(self):
        g = guard()
        g.limits = {**g.limits, "max_tool_calls": 3}
        for i in range(3):
            self.assertTrue(g.check_call("wms.find_reserve", {"sku_id": f"S00{i}"}).allowed)
        self.assertEqual(g.check_call("wms.find_reserve", {"sku_id": "S009"}).code, "budget_exceeded")

    def test_loop_detection(self):
        g = guard()
        a = {"sku_id": "S001"}
        self.assertTrue(g.check_call("wms.find_reserve", a).allowed)
        self.assertTrue(g.check_call("wms.find_reserve", a).allowed)
        self.assertEqual(g.check_call("wms.find_reserve", a).code, "loop_detected")

    def test_injection_scanner_flags_but_keeps_data(self):
        from wms_stub.seed import INJECTION
        out, f, tr = guardrails.sanitize_result({"rows": [{"sku_note": INJECTION, "sku_name": "Масло"}]}, 20000)
        self.assertTrue(f)
        self.assertTrue(out["rows"][0]["sku_note"].startswith("[НЕДОВЕРЕННЫЕ ДАННЫЕ"))
        self.assertEqual(out["rows"][0]["sku_name"], "Масло")  # чистые данные не меняются
        self.assertFalse(guardrails.scan_text("Молоко 3,2% 1 л"))

    def test_result_size_limit(self):
        out, f, tr = guardrails.sanitize_result({"x": "a" * 50000}, 20000)
        self.assertTrue(tr)

    def test_final_output_schema(self):
        self.assertFalse(guardrails.check_final({"summary": "ок", "skipped": [], "shortages": []}))
        self.assertTrue(guardrails.check_final({"summary": "ок", "skipped": [], "shortages": [], "cmd": "rm"}))

    def test_schema_lite(self):
        s = {"type": "object", "required": ["a"], "additionalProperties": False,
             "properties": {"a": {"type": "integer", "minimum": 1}}}
        self.assertFalse(jsonschema_lite.validate({"a": 1}, s))
        self.assertTrue(jsonschema_lite.validate({"a": True}, s))  # bool ≠ integer
        self.assertTrue(jsonschema_lite.validate({}, s))

    def test_journal_tamper_detected(self):
        import tempfile
        p = os.path.join(tempfile.mkdtemp(), "j.jsonl")
        j = journal.Journal(p)
        for i in range(3):
            j.append("r", "tool_call", step=i)
        self.assertTrue(journal.verify_chain(p))
        with open(p, encoding="utf-8") as f:
            lines = f.read().replace('"step": 1', '"step": 9')
        with open(p, "w", encoding="utf-8") as f:
            f.write(lines)
        self.assertFalse(journal.verify_chain(p))


if __name__ == "__main__":
    unittest.main()
