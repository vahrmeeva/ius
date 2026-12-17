"""Digest описаний инструментов: одинаков для manifest и для ответа tools/list (MCP03)."""
import hashlib
import json

SERVER_SCRIPTS = {
    "wms-inventory": "inventory_server.py",
    "wms-proposals": "proposals_server.py",
    "wms-audit": "audit_server.py",
}


def sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def digest(tools_by_name: dict) -> str:
    canon = {n: {"description": t["description"], "inputSchema": t["inputSchema"],
                 "readOnlyHint": bool(t.get("readOnlyHint", t.get("annotations", {}).get("readOnlyHint")))}
             for n, t in sorted(tools_by_name.items())}
    return hashlib.sha256(json.dumps(canon, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
