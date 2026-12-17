"""Изоляция исполнения MCP-серверов (учебный уровень). Что делает ЭТОТ код:
  • отдельный процесс на сервер, python -I (изолированный режим), чистое окружение (нет унаследованных секретов);
  • рабочий каталог — временный; лимиты ресурсов (CPU, память, файлы, размер файла);
  • у каждого сервера свой производный ключ токенов и своё ограниченное соединение с БД.
Чего код НЕ делает (требуется в проде): сетевую изоляцию, read-only rootfs, seccomp — это контейнер
(rootless Podman/gVisor, --network none), см. docs/architecture/07-agent-harness.md."""
import os
import resource
import subprocess
import sys
import tempfile

from common.pin import SERVER_SCRIPTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER_DIR = os.path.join(ROOT, "mcp_servers")


def build_env(db_path, key_hex, manifest=None):
    env = {"PATH": "/usr/bin:/bin", "WMS_DB": db_path, "WMS_CAP_KEY": key_hex, "LANG": "C.UTF-8"}
    if manifest:
        env["WMS_MANIFEST"] = manifest
    return env  # намеренно НЕ копируем os.environ (API-ключи, токены и т.п. в процесс не попадают)


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def spawn(script, env):
    if script not in SERVER_SCRIPTS.values():
        raise ValueError("unsupported MCP server script")
    cwd = tempfile.mkdtemp(prefix="mcp-sandbox-")
    err = open(os.path.join(cwd, "stderr.log"), "w+")
    p = subprocess.Popen([sys.executable, "-I", os.path.join(SERVER_DIR, script)], env=env, cwd=cwd,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, bufsize=1,
                         preexec_fn=_limits, start_new_session=True)
    p.errlog = err
    return p
