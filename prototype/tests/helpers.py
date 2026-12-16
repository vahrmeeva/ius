import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from wms_stub import seed, store  # noqa: E402


def fresh_db():
    d = tempfile.mkdtemp(prefix="wms-test-")
    path = os.path.join(d, "wms.db")
    seed.seed(path).close()
    return path, os.path.join(d, "journal.jsonl")


def total_stock(conn):
    return conn.execute("SELECT COALESCE(SUM(qty),0) q FROM stock_balance").fetchone()["q"]


def snapshot(conn):
    return [tuple(r) for r in conn.execute("SELECT cell,sku_id,expiry,qty FROM stock_balance ORDER BY 1,2,3")]
