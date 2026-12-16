"""Цикл агента в harness. Каждое действие модели проходит: guardrails → capability-токен → MCP-сервер →
sanitize результата → журнал. Модель не имеет прямого доступа ни к БД, ни к сети, ни к ФС."""
import hashlib
import json
import time

from harness import guardrails
from harness.brains import BrainUnavailable
from harness.journal import Journal


def _digest(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def run_agent(brain, role_name, role_cfg, tool_to_server, clients, tokens, schemas, journal: Journal, run_id):
    guard = guardrails.Guard(role_name, role_cfg, schemas)
    created, shortages_claim = [], []
    t0, last, step, status, final = time.time(), None, 0, "completed", None
    lim = role_cfg["limits"]
    while True:
        step += 1
        if time.time() - t0 > lim["max_wall_seconds"]:
            status = "timeout"
            break
        try:
            action = brain.next_action(last)
        except BrainUnavailable as e:
            journal.append(run_id, "brain_error", step=step, error=str(e))
            status = "brain_unavailable"
            break
        if action["type"] == "final":
            errs = guardrails.check_final(action["output"])
            if errs:
                journal.append(run_id, "final_rejected", step=step, errors=errs)
                status = "bad_final_output"
            else:
                final = action["output"]
            break
        name, args = action["name"], action["arguments"]
        d = guard.check_call(name, args)
        if not d.allowed:
            journal.append(run_id, "tool_call", step=step, tool=name, args=args, decision="denied",
                           code=d.code, reason=d.reason, hard=d.hard)
            last = {"error": {"code": d.code, "message": d.reason}}
            if d.hard and d.code == "not_in_allowlist":
                journal.append(run_id, "security_alert", step=step, kind="allowlist_violation", tool=name)
            if guard.exceeded_error_budget() or d.code == "budget_exceeded":
                status = "aborted_violation"
                break
            continue
        srv = tool_to_server[name]
        try:
            resp, ms = clients[srv].call_tool(name, args, tokens[srv])
        except Exception as e:
            journal.append(run_id, "tool_call", step=step, tool=name, args=args, decision="error",
                           code="transport", reason=str(e))
            status = "tool_transport_error"
            break
        if "error" in resp:
            journal.append(run_id, "tool_call", step=step, tool=name, args=args, decision="server_denied",
                           code=resp["error"]["code"], reason=resp["error"]["message"], latency_ms=ms)
            guard.hard += 1
            last = {"error": resp["error"]}
            status = "aborted_violation"
            break
        res = resp["result"]
        data, findings, trunc = guardrails.sanitize_result(res["structuredContent"], lim["max_result_bytes"])
        entry = dict(step=step, tool=name, args=args, decision="allowed", latency_ms=ms,
                     is_error=res["isError"], result_digest=_digest(data), truncated=trunc)
        if findings:
            entry["injection_suspected"] = findings
        if name == "wms.create_replenishment_proposal" and not res["isError"]:
            entry["proposal_id"] = data["proposal_id"]
            created.append(data["proposal_id"])
        journal.append(run_id, "tool_call", **entry)
        if res["isError"]:
            guard.soft += 1
            last = {"error": data}
            if guard.exceeded_error_budget():
                status = "aborted_violation"
                break
        else:
            last = data
    if final is not None:  # не доверяем самоотчёту агента: авторитетный список — из журнала вызовов
        claimed = sorted(final.get("proposals_created", []))
        if claimed != sorted(created):
            journal.append(run_id, "selfreport_mismatch", claimed=claimed, actual=sorted(created))
    return {"status": status, "final": final, "proposals": created, "tool_calls": guard.calls,
            "denials": guard.hard + guard.soft, "seconds": round(time.time() - t0, 2),
            "usage": getattr(brain, "usage", {})}
