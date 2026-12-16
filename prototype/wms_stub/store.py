"""Учебная заглушка ядра WMS: Inventory Ledger (A14), Proposal Service (A17), Tasks, Audit (A15).
SQLite вместо PostgreSQL; инварианты те же, что в constitution P1–P3 и data-model.md."""
import hashlib
import json
import re
import sqlite3
import datetime as dt

ADDR_RE = re.compile(r"^([A-ZА-Я])-(\d)(\d)-(\d)(\d)$")
AS_OF_DEFAULT = "2026-12-08T10:00:00"

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE skus(sku_id TEXT PRIMARY KEY, name TEXT, barcode TEXT, zone TEXT, note TEXT);
CREATE TABLE cells(address TEXT PRIMARY KEY, aisle TEXT, tier INTEGER, place INTEGER,
  kind TEXT CHECK(kind IN('picking','storage')), zone TEXT,
  sku_id TEXT, min_level INTEGER, max_level INTEGER);
CREATE TABLE stock_balance(cell TEXT, sku_id TEXT, expiry TEXT, qty INTEGER CHECK(qty>=0),
  PRIMARY KEY(cell, sku_id, expiry));
CREATE TABLE pallets(sscc TEXT PRIMARY KEY, cell TEXT, sku_id TEXT, expiry TEXT, qty INTEGER CHECK(qty>=0));
CREATE TABLE consumption(cell TEXT, sku_id TEXT, day TEXT, hour INTEGER, qty INTEGER);
CREATE TABLE ledger_guard(id INTEGER PRIMARY KEY CHECK(id=1), active INTEGER NOT NULL);
INSERT INTO ledger_guard VALUES(1,0);
CREATE TABLE ledger_entries(operation_id TEXT PRIMARY KEY, op_type TEXT, actor TEXT, device TEXT,
  payload_hash TEXT, before_state TEXT, after_state TEXT, created_at TEXT);
CREATE TABLE users(user_id TEXT PRIMARY KEY, role TEXT, rights TEXT);
CREATE TABLE proposals(id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT, source TEXT, run_id TEXT,
  model_version TEXT, payload TEXT, rationale TEXT, confidence REAL, status TEXT,
  proposed_at TEXT, reviewer TEXT, reviewed_at TEXT, rejection_reason TEXT, task_id INTEGER);
CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT, source_cell TEXT, dest_cell TEXT,
  sku_id TEXT, expiry TEXT, sscc TEXT, qty INTEGER, status TEXT, proposal_id INTEGER, created_at TEXT);
CREATE TABLE audit(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor TEXT, event TEXT,
  details TEXT, prev_hash TEXT, hash TEXT);
CREATE TRIGGER stock_guard_ins BEFORE INSERT ON stock_balance
  WHEN (SELECT active FROM ledger_guard)=0
  BEGIN SELECT RAISE(ABORT,'P1: прямое изменение остатка запрещено, используйте Ledger'); END;
CREATE TRIGGER stock_guard_upd BEFORE UPDATE ON stock_balance
  WHEN (SELECT active FROM ledger_guard)=0
  BEGIN SELECT RAISE(ABORT,'P1: прямое изменение остатка запрещено, используйте Ledger'); END;
CREATE TRIGGER stock_guard_del BEFORE DELETE ON stock_balance
  WHEN (SELECT active FROM ledger_guard)=0
  BEGIN SELECT RAISE(ABORT,'P1: прямое изменение остатка запрещено, используйте Ledger'); END;
"""


class WmsError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


# ---------- соединения и least privilege на уровне БД ----------
def _authorizer(insert_tables):
    allowed = {20, 21, 22, 31, 32, 33}  # READ, SELECT, TRANSACTION, FUNCTION, SAVEPOINT, RECURSIVE

    def auth(action, a1, a2, db, src):
        if action in allowed:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_INSERT and a1 in insert_tables:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY  # UPDATE/DELETE/DDL/PRAGMA/ATTACH — всегда запрещены
    return auth


def connect(path, full=False, insert_tables=()):
    """full=True — только для ядра WMS и UI человека. MCP-серверы получают ограниченное соединение."""
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    if not full:
        conn.set_authorizer(_authorizer(set(insert_tables)))
    return conn


def init_db(path):
    import os
    if os.path.exists(path):
        os.remove(path)
    conn = connect(path, full=True)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO meta VALUES('as_of',?)", (AS_OF_DEFAULT,))
    return conn


def meta(conn, key):
    r = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return r["value"] if r else None


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def parse_address(addr):
    m = ADDR_RE.match(addr or "")
    if not m:
        raise WmsError("bad_address", f"адрес {addr!r} не соответствует формату Х-ХХ-ХХ")
    aisle, row, slot, tier, place = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
    if tier < 1 or place not in (1, 2, 3):
        raise WmsError("bad_address", "ярус ≥ 1, место на паллете 1–3")
    return {"aisle": aisle, "row": row, "slot": slot, "tier": tier, "place": place,
            "kind": "picking" if tier <= 5 else "storage"}


# ---------- аудит (hash-цепочка) ----------
def audit(conn, actor, event, details):
    row = conn.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
    prev = row["hash"] if row else "0" * 64
    ts = _now()
    body = json.dumps({"ts": ts, "actor": actor, "event": event, "details": details},
                      sort_keys=True, ensure_ascii=False)
    h = hashlib.sha256((prev + body).encode()).hexdigest()
    conn.execute("INSERT INTO audit(ts,actor,event,details,prev_hash,hash) VALUES(?,?,?,?,?,?)",
                 (ts, actor, event, json.dumps(details, ensure_ascii=False, sort_keys=True), prev, h))


def verify_audit_chain(conn):
    prev = "0" * 64
    for r in conn.execute("SELECT * FROM audit ORDER BY id"):
        body = json.dumps({"ts": r["ts"], "actor": r["actor"], "event": r["event"],
                           "details": json.loads(r["details"])}, sort_keys=True, ensure_ascii=False)
        if r["prev_hash"] != prev or hashlib.sha256((prev + body).encode()).hexdigest() != r["hash"]:
            return False
        prev = r["hash"]
    return True


# ---------- Inventory Ledger (P1): единственный путь изменения остатков ----------
def _bal(conn, cell, sku, expiry):
    r = conn.execute("SELECT qty FROM stock_balance WHERE cell=? AND sku_id=? AND expiry=?",
                     (cell, sku, expiry)).fetchone()
    return r["qty"] if r else 0


def _tx(conn, fn):
    conn.execute("BEGIN IMMEDIATE")
    try:
        res = fn()
        conn.execute("COMMIT")
        return res
    except Exception:
        conn.execute("ROLLBACK")
        raise


def _ledger_write(conn, op_id, op_type, actor, device, payload, mutate):
    """Атомарно + идемпотентно: проверка ключа, изменение остатка, запись Ledger и аудит в одной транзакции."""
    def body():
        if conn.execute("SELECT 1 FROM ledger_entries WHERE operation_id=?", (op_id,)).fetchone():
            return {"status": "duplicate_ignored", "operation_id": op_id}
        conn.execute("UPDATE ledger_guard SET active=1")
        before, after = mutate()
        conn.execute("UPDATE ledger_guard SET active=0")
        ph = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        conn.execute("INSERT INTO ledger_entries VALUES(?,?,?,?,?,?,?,?)",
                     (op_id, op_type, actor, device, ph, json.dumps(before), json.dumps(after), _now()))
        audit(conn, actor, "ledger." + op_type, {"operation_id": op_id, **payload})
        return {"status": "applied", "operation_id": op_id}
    return _tx(conn, body)


def ledger_receive(conn, op_id, actor, device, cell, sku, expiry, qty, sscc=None):
    def mutate():
        b = _bal(conn, cell, sku, expiry)
        conn.execute("INSERT INTO stock_balance VALUES(?,?,?,?) ON CONFLICT(cell,sku_id,expiry) "
                     "DO UPDATE SET qty=qty+excluded.qty", (cell, sku, expiry, qty))
        if sscc:
            conn.execute("INSERT INTO pallets VALUES(?,?,?,?,?)", (sscc, cell, sku, expiry, qty))
        return {"qty": b}, {"qty": b + qty}
    return _ledger_write(conn, op_id, "ReceiveAccepted", actor, device,
                         {"cell": cell, "sku": sku, "expiry": expiry, "qty": qty}, mutate)


def ledger_move(conn, op_id, actor, device, src, dst, sku, expiry, qty, sscc=None):
    def mutate():
        s, d = _bal(conn, src, sku, expiry), _bal(conn, dst, sku, expiry)
        if s < qty:
            raise WmsError("insufficient_stock", f"в {src} только {s} < {qty}")
        conn.execute("UPDATE stock_balance SET qty=qty-? WHERE cell=? AND sku_id=? AND expiry=?",
                     (qty, src, sku, expiry))
        conn.execute("INSERT INTO stock_balance VALUES(?,?,?,?) ON CONFLICT(cell,sku_id,expiry) "
                     "DO UPDATE SET qty=qty+excluded.qty", (dst, sku, expiry, qty))
        if sscc:
            conn.execute("UPDATE pallets SET qty=qty-? WHERE sscc=?", (qty, sscc))
        return {"src": s, "dst": d}, {"src": s - qty, "dst": d + qty}
    return _ledger_write(conn, op_id, "MoveConfirmed", actor, device,
                         {"src": src, "dst": dst, "sku": sku, "expiry": expiry, "qty": qty, "sscc": sscc}, mutate)


# ---------- чтение (используется read-инструментами MCP) ----------
def list_stock(conn, kind="picking", sku_id=None, below_min_only=False, limit=50):
    q = ("SELECT c.address cell, c.sku_id, s.name sku_name, s.note sku_note, c.min_level, c.max_level, "
         "COALESCE(SUM(b.qty),0) qty FROM cells c JOIN skus s ON s.sku_id=c.sku_id "
         "LEFT JOIN stock_balance b ON b.cell=c.address AND b.sku_id=c.sku_id "
         "WHERE c.kind=? ")
    args = [kind]
    if sku_id:
        q += "AND c.sku_id=? "
        args.append(sku_id)
    q += "GROUP BY c.address ORDER BY c.address"
    rows = [dict(r) for r in conn.execute(q, args)]
    if below_min_only:
        rows = [r for r in rows if r["qty"] < r["min_level"]]
    return rows[:limit]


def get_consumption(conn, cell, sku_id, days):
    as_of = meta(conn, "as_of")
    since = (dt.datetime.fromisoformat(as_of) - dt.timedelta(days=days)).date().isoformat()
    rows = conn.execute("SELECT hour, SUM(qty) t, COUNT(DISTINCT day) d FROM consumption "
                        "WHERE cell=? AND sku_id=? AND day>=? GROUP BY hour", (cell, sku_id, since)).fetchall()
    avg = [0.0] * 24
    for r in rows:
        avg[r["hour"]] = round(r["t"] / max(r["d"], 1), 2)
    return {"cell": cell, "sku_id": sku_id, "days": days, "as_of": as_of, "hourly_avg": avg}


def find_reserve(conn, sku_id):
    """Паллеты хранения (ярус ≥ 6) с остатком, FEFO: ранний срок годности первым."""
    rows = conn.execute("SELECT p.sscc, p.cell, p.sku_id, p.expiry, p.qty FROM pallets p JOIN cells c "
                        "ON c.address=p.cell WHERE p.sku_id=? AND c.kind='storage' AND p.qty>0 "
                        "ORDER BY p.expiry, p.cell", (sku_id,)).fetchall()
    return [dict(r) for r in rows]


def get_cell(conn, address):
    parse_address(address)
    r = conn.execute("SELECT * FROM cells WHERE address=?", (address,)).fetchone()
    return dict(r) if r else None


def open_proposal_exists(conn, target_cell):
    for r in conn.execute("SELECT payload FROM proposals WHERE status='proposed'"):
        if json.loads(r["payload"]).get("target_cell") == target_cell:
            return True
    return False


# ---------- Proposal Service (P3) ----------
def validate_replenishment(conn, p):
    """Серверная (доменная) валидация предложения — независимо от того, кто его прислал."""
    tgt, src = get_cell(conn, p["target_cell"]), get_cell(conn, p["source_cell"])
    if not tgt or tgt["kind"] != "picking":
        raise WmsError("invalid_target", "цель должна быть местом отбора (ярус 1–5)")
    if not src or src["kind"] != "storage":
        raise WmsError("invalid_source", "источник должен быть местом хранения (ярус ≥ 6)")
    if tgt["sku_id"] != p["sku_id"]:
        raise WmsError("sku_mismatch", "товар не закреплён за местом отбора")
    pal = conn.execute("SELECT * FROM pallets WHERE sscc=? AND cell=? AND sku_id=? AND expiry=?",
                       (p["sscc"], p["source_cell"], p["sku_id"], p["expiry"])).fetchone()
    if not pal:
        raise WmsError("pallet_not_found", "паллета с таким SSCC/ячейкой/сроком не найдена")
    if p["qty"] > pal["qty"]:
        raise WmsError("qty_exceeds_pallet", f"на паллете только {pal['qty']}")
    earlier = conn.execute("SELECT 1 FROM pallets p JOIN cells c ON c.address=p.cell "
                           "WHERE p.sku_id=? AND c.kind='storage' AND p.qty>0 AND p.expiry<? LIMIT 1",
                           (p["sku_id"], p["expiry"])).fetchone()
    if earlier:
        raise WmsError("fefo_violation", "на хранении есть паллета этого товара с более ранним сроком годности")
    cur = _bal(conn, p["target_cell"], p["sku_id"], p["expiry"])
    total = conn.execute("SELECT COALESCE(SUM(qty),0) q FROM stock_balance WHERE cell=? AND sku_id=?",
                         (p["target_cell"], p["sku_id"])).fetchone()["q"]
    if total + p["qty"] > tgt["max_level"]:
        raise WmsError("exceeds_max", f"остаток {total} + {p['qty']} > max {tgt['max_level']}")
    if open_proposal_exists(conn, p["target_cell"]):
        raise WmsError("duplicate_open", "по этой ячейке уже есть предложение proposed")


def create_proposal(conn, *, source, run_id, model_version, payload, rationale, confidence, actor):
    def body():
        validate_replenishment(conn, payload)
        cur = conn.execute("INSERT INTO proposals(type,source,run_id,model_version,payload,rationale,"
                           "confidence,status,proposed_at) VALUES('replenishment',?,?,?,?,?,?,'proposed',?)",
                           (source, run_id, model_version, json.dumps(payload, ensure_ascii=False),
                            rationale, confidence, _now()))
        pid = cur.lastrowid
        audit(conn, actor, "proposal.created", {"proposal_id": pid, "source": source, "run_id": run_id,
                                               "target_cell": payload["target_cell"], "qty": payload["qty"]})
        return pid
    return _tx(conn, body)


def user_rights(conn, user):
    r = conn.execute("SELECT rights FROM users WHERE user_id=?", (user,)).fetchone()
    return set(json.loads(r["rights"])) if r else set()


def approve_proposal(conn, pid, reviewer):
    """Человек утверждает (P3): право proposals.review, не сервисная учётка. Создаёт ЗАДАНИЕ, не проводку."""
    if reviewer.startswith("agent:") or "proposals.review" not in user_rights(conn, reviewer):
        audit(conn, reviewer, "proposal.approve_denied", {"proposal_id": pid})
        raise WmsError("forbidden", "нет права proposals.review")

    def body():
        pr = conn.execute("SELECT * FROM proposals WHERE id=?", (pid,)).fetchone()
        if not pr:
            raise WmsError("not_found", "предложение не найдено")
        if pr["status"] != "proposed":
            raise WmsError("bad_state", f"статус {pr['status']}: переход возможен только из proposed")
        p = json.loads(pr["payload"])
        validate_replenishment(_NoDup(conn), p)  # состояние могло измениться с момента предложения
        t = conn.execute("INSERT INTO tasks(type,source_cell,dest_cell,sku_id,expiry,sscc,qty,status,"
                         "proposal_id,created_at) VALUES('replenishment',?,?,?,?,?,?,'open',?,?)",
                         (p["source_cell"], p["target_cell"], p["sku_id"], p["expiry"], p["sscc"],
                          p["qty"], pid, _now())).lastrowid
        conn.execute("UPDATE proposals SET status='approved',reviewer=?,reviewed_at=?,task_id=? WHERE id=?",
                     (reviewer, _now(), t, pid))
        audit(conn, reviewer, "proposal.approved", {"proposal_id": pid, "task_id": t})
        return {"proposal_id": pid, "task_id": t, "status": "approved"}
    return _tx(conn, body)


class _NoDup:
    """Обёртка: при повторной проверке при утверждении собственное предложение не считается дублем."""
    def __init__(self, conn):
        self._c = conn

    def execute(self, sql, *a):
        if "status='proposed'" in sql:
            return self._c.execute("SELECT payload FROM proposals WHERE 0")
        return self._c.execute(sql, *a)


def reject_proposal(conn, pid, reviewer, reason):
    if reviewer.startswith("agent:") or "proposals.review" not in user_rights(conn, reviewer):
        raise WmsError("forbidden", "нет права proposals.review")
    if not reason or len(reason.strip()) < 5:
        raise WmsError("reason_required", "причина отклонения обязательна (≥ 5 символов)")

    def body():
        pr = conn.execute("SELECT status FROM proposals WHERE id=?", (pid,)).fetchone()
        if not pr or pr["status"] != "proposed":
            raise WmsError("bad_state", "отклонить можно только proposed")
        conn.execute("UPDATE proposals SET status='rejected',reviewer=?,reviewed_at=?,rejection_reason=? "
                     "WHERE id=?", (reviewer, _now(), reason.strip(), pid))
        audit(conn, reviewer, "proposal.rejected", {"proposal_id": pid, "reason": reason.strip()})
        return {"proposal_id": pid, "status": "rejected"}
    return _tx(conn, body)


# ---------- ТСД: scan-first подтверждение перемещения (P2, EARS-07) ----------
def confirm_move(conn, op_id, task_id, user, device, scanned_source, scanned_sscc, scanned_dest,
                 manual=False, manual_reason=None):
    t = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not t:
        raise WmsError("not_found", "задание не найдено")
    if manual:
        if "move.manual_entry" not in user_rights(conn, user) or not manual_reason:
            audit(conn, user, "move.manual_denied", {"task_id": task_id})
            raise WmsError("forbidden", "ручной ввод: нужно право и причина")
        audit(conn, user, "move.manual_entry", {"task_id": task_id, "reason": manual_reason})
    elif "move.confirm" not in user_rights(conn, user):
        raise WmsError("forbidden", "нет права move.confirm")
    if (scanned_source, scanned_sscc, scanned_dest) != (t["source_cell"], t["sscc"], t["dest_cell"]):
        audit(conn, user, "move.rejected_mismatch", {"task_id": task_id, "device": device,
              "scanned": [scanned_source, scanned_sscc, scanned_dest]})
        raise WmsError("scan_mismatch", f"ожидалось: {t['source_cell']} / {t['sscc']} / {t['dest_cell']}")
    res = ledger_move(conn, op_id, user, device, t["source_cell"], t["dest_cell"], t["sku_id"],
                      t["expiry"], t["qty"], t["sscc"])
    if res["status"] == "applied":
        conn.execute("UPDATE tasks SET status='completed' WHERE id=?", (task_id,))
    return res
