"""MCP-сервер wms-inventory: ТОЛЬКО чтение (соединение с БД без права записи)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import McpServer, store  # noqa: E402


def _list_stock(conn, a, claims):
    return {"rows": store.list_stock(conn, a["kind"], a.get("sku_id"), a.get("below_min_only", False),
                                     a.get("limit", 50)),
            "untrusted_fields": ["sku_note", "sku_name"]}


def _consumption(conn, a, claims):
    return store.get_consumption(conn, a["cell"], a["sku_id"], a["days"])


def _reserve(conn, a, claims):
    return {"pallets": store.find_reserve(conn, a["sku_id"])}


def _cell(conn, a, claims):
    return {"cell": store.get_cell(conn, a["address"])}


if __name__ == "__main__":
    McpServer("wms-inventory", {"wms.list_stock": _list_stock, "wms.get_consumption": _consumption,
                                "wms.find_reserve": _reserve, "wms.get_cell": _cell}).serve()
