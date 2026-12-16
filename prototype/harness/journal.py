"""Журнал tool-calls агента: append-only JSONL с hash-цепочкой (обнаружение подмены, MCP08)."""
import hashlib
import json
import os
import time


class Journal:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.seq, self.prev = 0, "0" * 64
        for e in read(path):
            self.seq, self.prev = e["seq"], e["hash"]

    def append(self, run_id, event, **fields):
        self.seq += 1
        e = {"seq": self.seq, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": run_id,
             "event": event, **fields, "prev_hash": self.prev}
        e["hash"] = hashlib.sha256(json.dumps(e, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.prev = e["hash"]
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
        return e


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def verify_chain(path):
    prev = "0" * 64
    for e in read(path):
        h = e.pop("hash")
        if e["prev_hash"] != prev or hashlib.sha256(
                json.dumps(e, sort_keys=True, ensure_ascii=False).encode()).hexdigest() != h:
            return False
        prev = h
    return True
