"""Закрепляет описания инструментов и sha256 MCP-серверов в manifest.lock.json.
Запуск из prototype/: python3 pin_manifest.py"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from common.pin import SERVER_SCRIPTS, digest, sha256_file  # noqa: E402

MANIFEST = os.path.join(ROOT, "..", "mcp", "manifest.json")
LOCK = os.path.join(ROOT, "..", "mcp", "manifest.lock.json")
SERVER_DIR = os.path.join(ROOT, "mcp_servers")

if __name__ == "__main__":
    with open(MANIFEST, encoding="utf-8") as f:
        m = json.load(f)
    if set(m["servers"]) != set(SERVER_SCRIPTS):
        raise ValueError("manifest server set differs from the pinned server set")
    lock = {}
    for server, script in SERVER_SCRIPTS.items():
        server_config = m["servers"][server]
        if server_config.get("module") != script:
            raise ValueError(f"unexpected module for {server}: {server_config.get('module')!r}")
        lock[server] = {
            "tools": digest(server_config["tools"]),
            "server_sha256": sha256_file(os.path.join(SERVER_DIR, script)),
        }
    with open(LOCK, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2)
    print(json.dumps(lock, indent=2))
