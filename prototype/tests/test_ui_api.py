import json
import os
import threading
import unittest
import urllib.error
import urllib.request

from helpers import fresh_db, store
import ui.server as srv
from harness import journal as jr, orchestrator


def req(port, path, method="GET", user="slotter-01", body=None):
    r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=json.dumps(body or {}).encode() if method == "POST" else None,
                               headers={"X-User": user, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


class UiApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path, cls.jp = fresh_db()
        srv.DB, srv.JOURNAL = cls.path, cls.jp
        cls.httpd = srv.make_server(0)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_flow_and_rights(self):
        s, r = req(self.port, "/api/run", "POST", body={"brain": "scripted"})
        self.assertEqual(s, 200)
        s, ps = req(self.port, "/api/proposals")
        pid = ps[0]["id"]
        for who in ("agent:replenishment", "slotter-02"):
            s, r = req(self.port, f"/api/proposals/{pid}/approve", "POST", who)
            self.assertEqual((s, r["error"]), (403, "forbidden"))
        s, r = req(self.port, f"/api/proposals/{pid}/reject", "POST", body={"reason": ""})
        self.assertEqual(s, 409)
        s, r = req(self.port, f"/api/proposals/{pid}/approve", "POST")
        self.assertEqual((s, r["status"]), (200, "approved"))
        s, r = req(self.port, f"/api/proposals/{pid}/approve", "POST")
        self.assertEqual(s, 409)
        s, ts = req(self.port, "/api/tasks")
        self.assertEqual(len(ts), 1)

    def test_index_served_with_csp(self):
        r = urllib.request.urlopen(f"http://127.0.0.1:{self.port}/")
        self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
        self.assertIn("textContent", r.read().decode())  # UI собирает DOM без innerHTML (LLM05)

    def test_metrics_api(self):
        req(self.port, "/api/reset", "POST")
        conn = store.connect(self.path, full=True)
        conn.executemany(
            "INSERT INTO proposals(type,status,proposed_at,reviewed_at) VALUES('replenishment',?,?,?)",
            [
                ("approved", "2026-12-01T00:00:00+00:00", "2026-12-01T00:01:00+00:00"),
                ("rejected", "2026-12-01T00:00:00+00:00", "2026-12-01T00:02:00+00:00"),
                ("proposed", "2026-12-01T00:00:00+00:00", None),
            ],
        )
        conn.close()
        journal = jr.Journal(self.jp)
        journal.append("fallback-run", "run_end", fallback_used=True)
        journal.append("normal-run", "run_end", fallback_used=False)
        journal.append("denied-run", "tool_call", decision="denied", code="not_in_allowlist")
        journal.append("denied-run", "security_alert", kind="allowlist_violation")

        status, metrics = req(self.port, "/api/metrics")
        self.assertEqual(status, 200)
        self.assertEqual(metrics, {
            "approval_rate": 0.5,
            "median_review_seconds": 90.0,
            "fallback_runs": 1,
            "allowlist_denials": 1,
        })

    def test_run_end_includes_metrics(self):
        req(self.port, "/api/reset", "POST")
        status, result = req(self.port, "/api/run", "POST", body={"brain": "down"})
        self.assertEqual(status, 200)
        run_end = next(
            e for e in jr.read(self.jp)
            if e["run_id"] == result["run_id"] and e["event"] == "run_end"
        )
        for field in ("tool_calls", "seconds", "usage"):
            self.assertIn(field, run_end)
            self.assertEqual(run_end[field], result[field])


if __name__ == "__main__":
    unittest.main()
