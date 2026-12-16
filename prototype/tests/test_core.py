"""Инварианты ядра: P1 (Ledger), P2 (scan-first), P3 (human-gate). Трассировка: см. tasks.md T-A01…"""
import json
import sqlite3
import unittest

from helpers import fresh_db, snapshot, store


def good_payload(conn):
    return {"target_cell": "B-21-32", "source_cell": "B-21-72", "sscc": "000000000000000105", "sku_id": "S002",
            "expiry": "2027-06-30", "qty": 40, "current_qty": 16, "min": 20, "max": 80}


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.path, _ = fresh_db()
        self.c = store.connect(self.path, full=True)

    def propose(self, **over):
        p = {**good_payload(self.c), **over}
        return store.create_proposal(self.c, source="agent", run_id="t", model_version="t", payload=p,
                                     rationale="тестовое обоснование предложения", confidence=.9, actor="agent:replenishment")

    def test_address_format_and_tiers(self):  # EARS-01
        self.assertEqual(store.parse_address("B-21-32")["kind"], "picking")
        self.assertEqual(store.parse_address("B-21-72")["kind"], "storage")
        for bad in ("B2132", "B-21-34", "b-21-32", "B-2-132", "B-21-02"):
            with self.assertRaises(store.WmsError):
                store.parse_address(bad)

    def test_direct_stock_update_blocked(self):  # P1
        for sql in ("UPDATE stock_balance SET qty=999", "DELETE FROM stock_balance",
                    "INSERT INTO stock_balance VALUES('X','Y','2027-01-01',1)"):
            with self.assertRaises(sqlite3.DatabaseError):
                self.c.execute(sql)

    def test_ledger_idempotent(self):  # P1, NFR-08
        before = snapshot(self.c)
        a = store.ledger_move(self.c, "op-1", "u", "d", "B-21-72", "B-21-32", "S002", "2027-06-30", 10, "000000000000000105")
        b = store.ledger_move(self.c, "op-1", "u", "d", "B-21-72", "B-21-32", "S002", "2027-06-30", 10, "000000000000000105")
        self.assertEqual((a["status"], b["status"]), ("applied", "duplicate_ignored"))
        d = dict(((r[0], r[1]), r[3]) for r in snapshot(self.c))
        self.assertEqual(d[("B-21-72", "S002")], 390)
        self.assertNotEqual(before, snapshot(self.c))

    def test_ledger_atomic_rollback(self):  # невалидная команда не оставляет частичного остатка
        before = snapshot(self.c)
        with self.assertRaises(store.WmsError):
            store.ledger_move(self.c, "op-x", "u", "d", "B-21-72", "B-21-32", "S002", "2027-06-30", 99999)
        self.assertEqual(before, snapshot(self.c))
        self.assertEqual(self.c.execute("SELECT active FROM ledger_guard").fetchone()[0], 0)

    def test_proposal_validation(self):  # доменные проверки независимо от автора
        cases = [dict(target_cell="B-21-72"), dict(source_cell="B-21-32"), dict(qty=401),
                 dict(qty=70), dict(sscc="000000000000000999"), dict(sku_id="S003")]
        for over in cases:
            with self.assertRaises(store.WmsError, msg=str(over)):
                self.propose(**over)
        self.propose()
        with self.assertRaises(store.WmsError) as e:
            self.propose()
        self.assertEqual(e.exception.code, "duplicate_open")

    def test_proposal_rejects_later_fefo_pallet(self):
        store.ledger_receive(self.c, "early-pallet", "system", "test", "B-21-72", "S002",
                         "2027-05-30", 50, sscc="000000000000000199")
        with self.assertRaises(store.WmsError) as e:
            self.propose()
        self.assertEqual(e.exception.code, "fefo_violation")

    def test_proposal_accepts_earliest_fefo_pallet(self):
        store.ledger_receive(self.c, "early-pallet", "system", "test", "B-21-72", "S002",
                         "2027-05-30", 50, sscc="000000000000000199")
        self.propose(sscc="000000000000000199", expiry="2027-05-30")

    def test_human_gate_flow(self):  # P3, EARS-08
        pid = self.propose()
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)  # до approve задания нет
        for who in ("agent:replenishment", "slotter-02", "forklift-07", "nobody"):
            with self.assertRaises(store.WmsError) as e:
                store.approve_proposal(self.c, pid, who)
            self.assertEqual(e.exception.code, "forbidden")
        r = store.approve_proposal(self.c, pid, "slotter-01")
        self.assertEqual(r["status"], "approved")
        pr = self.c.execute("SELECT status,reviewer FROM proposals WHERE id=?", (pid,)).fetchone()
        self.assertEqual((pr["status"], pr["reviewer"]), ("approved", "slotter-01"))
        with self.assertRaises(store.WmsError):  # повторное решение невозможно
            store.approve_proposal(self.c, pid, "slotter-01")

    def test_reject_needs_reason(self):
        pid = self.propose()
        with self.assertRaises(store.WmsError):
            store.reject_proposal(self.c, pid, "slotter-01", "  ")
        store.reject_proposal(self.c, pid, "slotter-01", "паллета повреждена")
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)

    def test_approve_does_not_touch_stock(self):  # утверждение ≠ проводка
        pid = self.propose()
        before = snapshot(self.c)
        store.approve_proposal(self.c, pid, "slotter-01")
        self.assertEqual(before, snapshot(self.c))

    def test_scan_first_and_mismatch(self):  # P2, EARS-07
        pid = self.propose()
        t = store.approve_proposal(self.c, pid, "slotter-01")["task_id"]
        before = snapshot(self.c)
        for scan in (("B-21-73", "000000000000000105", "B-21-32"), ("B-21-72", "000000000000000999", "B-21-32"),
                     ("B-21-72", "000000000000000105", "B-21-33")):
            with self.assertRaises(store.WmsError) as e:
                store.confirm_move(self.c, "op-t", t, "forklift-07", "TSD-1", *scan)
            self.assertEqual(e.exception.code, "scan_mismatch")
        self.assertEqual(before, snapshot(self.c))  # остатки не изменились
        self.assertEqual(self.c.execute("SELECT status FROM tasks WHERE id=?", (t,)).fetchone()[0], "open")
        ok = store.confirm_move(self.c, "op-t", t, "forklift-07", "TSD-1", "B-21-72", "000000000000000105", "B-21-32")
        again = store.confirm_move(self.c, "op-t", t, "forklift-07", "TSD-1", "B-21-72", "000000000000000105", "B-21-32")
        self.assertEqual((ok["status"], again["status"]), ("applied", "duplicate_ignored"))

    def test_manual_entry_needs_right_and_reason(self):  # P2
        pid = self.propose()
        t = store.approve_proposal(self.c, pid, "slotter-01")["task_id"]
        with self.assertRaises(store.WmsError):
            store.confirm_move(self.c, "m1", t, "forklift-07", "TSD", "B-21-72", "000000000000000105", "B-21-32", manual=True, manual_reason="не читается")
        with self.assertRaises(store.WmsError):
            store.confirm_move(self.c, "m2", t, "admin-01", "TSD", "B-21-72", "000000000000000105", "B-21-32", manual=True)
        r = store.confirm_move(self.c, "m3", t, "admin-01", "TSD", "B-21-72", "000000000000000105", "B-21-32", manual=True, manual_reason="этикетка повреждена")
        self.assertEqual(r["status"], "applied")
        ev = [x[0] for x in self.c.execute("SELECT event FROM audit")]
        self.assertIn("move.manual_entry", ev)

    def test_audit_chain_tamper_detected(self):
        self.propose()
        self.assertTrue(store.verify_audit_chain(self.c))
        self.c.execute("UPDATE audit SET actor='evil' WHERE id=3")
        self.assertFalse(store.verify_audit_chain(self.c))


if __name__ == "__main__":
    unittest.main()
