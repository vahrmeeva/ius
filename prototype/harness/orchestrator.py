"""Оркестратор цикла пополнения: агент → (при любой неудаче) детерминированный резерв min/max (P4)."""
import json
import os
import secrets
import time

from common import capabilities
from common.pin import SERVER_SCRIPTS, digest, sha256_file
from harness import brains, sandbox
from harness.agent import run_agent
from harness.journal import Journal
from harness.mcp_client import McpClient
from wms_stub import minmax, store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "..", "mcp", "manifest.json")
LOCK = os.path.join(ROOT, "..", "mcp", "manifest.lock.json")
DATA = os.path.join(ROOT, "data")


def load_manifest():
    with open(MANIFEST, encoding="utf-8") as m, open(LOCK) as l:
        return json.load(m), json.load(l)


class PinMismatch(Exception):
    def __init__(self, server, kind="tool_manifest_mismatch"):
        self.kind = kind
        super().__init__(server)


def make_brain(kind, as_of, tools):
    hour = int(as_of[11:13])
    if kind == "scripted":
        return brains.ScriptedBrain(hour)
    if kind == "hijacked":
        return brains.HijackedBrain(hour)
    if kind == "down":
        return brains.DownBrain(hour)
    if kind == "llm":
        return brains.AnthropicBrain(hour, tools, as_of)
    if kind == "ollama":
        return brains.OllamaBrain(hour, tools, as_of)
    raise ValueError(kind)


def run_cycle(db_path, brain_kind="scripted", journal_path=None, role="agent:replenishment",
              server_manifest=None, master=None):
    manifest, lock = load_manifest()
    journal = Journal(journal_path or os.path.join(DATA, "journal.jsonl"))
    run_id = f"run-{int(time.time())}-{secrets.token_hex(2)}"
    conn = store.connect(db_path, full=True)
    as_of = store.meta(conn, "as_of")
    role_cfg = manifest["roles"][role]
    master = master or secrets.token_bytes(32)
    journal.append(run_id, "run_start", role=role, brain=brain_kind, as_of=as_of,
                   policy={"grants": role_cfg["grants"], **role_cfg["limits"]}, manifest_version=manifest["manifestVersion"])
    tool_to_server = {t: s for s, v in manifest["servers"].items() for t in v["tools"]}
    schemas = {t: spec for v in manifest["servers"].values() for t, spec in v["tools"].items()}
    needed = sorted({tool_to_server[t] for t in role_cfg["grants"]})
    clients, tokens, result = {}, {}, None
    try:
        for s in needed:
            script = SERVER_SCRIPTS.get(s)
            if script is None or manifest["servers"].get(s, {}).get("module") != script:
                raise PinMismatch(s, "server_module_mismatch")
            try:
                server_hash = sha256_file(os.path.join(sandbox.SERVER_DIR, script))
            except OSError:
                raise PinMismatch(s, "server_file_mismatch") from None
            lock_entry = lock.get(s)
            if not isinstance(lock_entry, dict) or lock_entry.get("server_sha256") != server_hash:
                raise PinMismatch(s, "server_file_mismatch")
        for s in needed:
            key = capabilities.derive_key(master, s)
            env = sandbox.build_env(db_path, key.hex(), server_manifest)
            clients[s] = McpClient(s, sandbox.spawn(SERVER_SCRIPTS[s], env))
            clients[s].discover()
            lock_entry = lock.get(s)
            pinned_tools = lock_entry.get("tools") if isinstance(lock_entry, dict) else None
            if digest({t["name"]: t for t in clients[s].list_tools()}) != pinned_tools:
                raise PinMismatch(s)
            grants = [t for t in role_cfg["grants"] if tool_to_server[t] == s]
            tokens[s] = capabilities.issue(key, role, grants, run_id)
        brain = make_brain(brain_kind, as_of, {t: schemas[t] for t in role_cfg["grants"]})
        result = run_agent(brain, role, role_cfg, tool_to_server, clients, tokens, schemas, journal, run_id)
    except PinMismatch as e:
        journal.append(run_id, "security_alert", kind=e.kind, server=str(e))
        result = {"status": "pin_mismatch", "final": None, "proposals": [], "tool_calls": 0, "denials": 0,
                  "seconds": 0, "usage": {}}
    except brains.BrainUnavailable as e:
        journal.append(run_id, "brain_error", error=str(e))
        result = {"status": "brain_unavailable", "final": None, "proposals": [], "tool_calls": 0, "denials": 0,
                  "seconds": 0, "usage": {}}
    finally:
        for c in clients.values():
            c.close()
    fallback = None
    if result["status"] != "completed":
        journal.append(run_id, "fallback_activated", reason=result["status"], fallback="minmax")
        store.audit(conn, "system:harness", "ai_fallback", {"run_id": run_id, "reason": result["status"]})
        fallback = minmax.run_minmax(conn, run_id)
        journal.append(run_id, "fallback_done", **{k: v for k, v in fallback.items()})
    elif result["final"]:
        for sh in result["final"].get("shortages", []):
            store.audit(conn, "system:harness", "shortage_signal", {**sh, "run_id": run_id})
    journal.append(run_id, "run_end", status=result["status"], proposals=result["proposals"],
                   tool_calls=result["tool_calls"], denials=result["denials"], seconds=result["seconds"],
                   usage=result["usage"], fallback_used=fallback is not None)
    return {"run_id": run_id, **result, "fallback": fallback}
