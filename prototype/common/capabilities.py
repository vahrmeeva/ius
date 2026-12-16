"""Capability-токены (HMAC-SHA256): короткоживущие, привязаны к run_id, перечисляют разрешённые tools.
Каждый MCP-сервер получает СВОЙ производный ключ: компрометация одного сервера не позволяет
выпустить токен для другого (zero trust, MCP01/MCP02/MCP07)."""
import base64
import hashlib
import hmac
import json
import time


class CapabilityError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


def derive_key(master: bytes, server_name: str) -> bytes:
    return hmac.new(master, b"wms-mcp-server:" + server_name.encode(), hashlib.sha256).digest()


def issue(key: bytes, sub: str, tools, run_id: str, ttl: int = 300) -> str:
    body = json.dumps({"sub": sub, "tools": sorted(tools), "run_id": run_id,
                       "exp": int(time.time()) + ttl}, sort_keys=True).encode()
    b = base64.urlsafe_b64encode(body).decode()
    sig = hmac.new(key, b.encode(), hashlib.sha256).hexdigest()
    return f"{b}.{sig}"


def verify(key: bytes, token: str, tool: str) -> dict:
    if not token or "." not in token:
        raise CapabilityError(-32001, "capability-токен отсутствует")
    b, sig = token.rsplit(".", 1)
    good = hmac.new(key, b.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, good):
        raise CapabilityError(-32001, "неверная подпись токена")
    claims = json.loads(base64.urlsafe_b64decode(b.encode()))
    if claims["exp"] < time.time():
        raise CapabilityError(-32001, "токен просрочен")
    if tool not in claims["tools"]:
        raise CapabilityError(-32003, f"инструмент {tool} не выдан этому субъекту")
    return claims
