"""Фиксирует digests описаний инструментов (защита от tool poisoning / «rug pull», MCP03).
Запуск после согласованного изменения mcp/manifest.json:  python3 prototype/pin_manifest.py"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from common.pin import digest  # noqa: E402

MANIFEST = os.path.join(ROOT, "..", "mcp", "manifest.json")
LOCK = os.path.join(ROOT, "..", "mcp", "manifest.lock.json")

if __name__ == "__main__":
    m = json.load(open(MANIFEST, encoding="utf-8"))
    lock = {s: digest(v["tools"]) for s, v in m["servers"].items()}
    json.dump(lock, open(LOCK, "w"), indent=2)
    print(json.dumps(lock, indent=2))
