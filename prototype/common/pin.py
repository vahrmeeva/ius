"""Digest описаний инструментов: одинаков для manifest и для ответа tools/list (MCP03)."""
import hashlib
import json


def digest(tools_by_name: dict) -> str:
    canon = {n: {"description": t["description"], "inputSchema": t["inputSchema"],
                 "readOnlyHint": bool(t.get("readOnlyHint", t.get("annotations", {}).get("readOnlyHint")))}
             for n, t in sorted(tools_by_name.items())}
    return hashlib.sha256(json.dumps(canon, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
