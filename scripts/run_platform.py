#!/usr/bin/env python3
"""Local start/stop/status helper for the internal Environmental Data Hub platform.

Read-only with respect to the repositories, sealed bundles and data archive.
Serves a runtime copy of ``web/`` with only the local service port numbers
rewritten, so the default ports (8765-8768) remain untouched and conflicting
desktop services do not need to be stopped.

Workspace layout
----------------
The script lives at ``<repo>/scripts/run_platform.py`` and derives ``REPO``
from its own location (``Path(__file__).resolve().parents[1]``). By default
``WORKSPACE`` is the directory containing the checkout (``REPO.parent``).
External runtime files and sealed bundles live outside Git under
``WORKSPACE/ws3-review/...``. The platform services are served locally on
ports 8865-8868 (municipality, stations, terms and methodology/platform hub).

Environment overrides
---------------------
``EDH_WORKSPACE``
    Workspace root containing ``ws3-review/`` (default: ``REPO.parent``).
``EDH_PLATFORM_RUNTIME``
    Runtime directory for the rewritten web copy, PID files, logs and copied
    atlas preview (default: ``WORKSPACE/ws3-review/platform``).
``EDH_ATLAS_PREVIEW_SRC``
    Source atlas preview JSON (default:
    ``WORKSPACE/ws3-review/implementation/acceptance/milestone2/atlas-preview-second.json``).
``EDH_MUNICIPALITY_BUNDLE``, ``EDH_STATIONS_BUNDLE``, ``EDH_TERMS_BUNDLE``
    Paths to the sealed versioned bundles (defaults under
    ``WORKSPACE/ws3-review/implementation/acceptance/``).
``EDH_PYTHON``
    Python interpreter used for child services (default: ``sys.executable``,
    the interpreter running this script; use the branch ``.venv/bin/python`` to
    ensure project dependencies are available).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


def _env_path(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    return Path(value).expanduser() if value else default


REPO = Path(__file__).resolve().parents[1]
WORKSPACE = _env_path("EDH_WORKSPACE", REPO.parent)
PYTHON = _env_path("EDH_PYTHON", Path(sys.executable))
RUNTIME = _env_path("EDH_PLATFORM_RUNTIME", WORKSPACE / "ws3-review/platform")
WEB_COPY = RUNTIME / "web"
RUN_DIR = RUNTIME / "run"
LOG_DIR = RUNTIME / "logs"
ATLAS_PREVIEW_SRC = _env_path(
    "EDH_ATLAS_PREVIEW_SRC",
    WORKSPACE
    / "ws3-review/implementation/acceptance/milestone2/atlas-preview-second.json",
)
ATLAS_PREVIEW = RUNTIME / "atlas-preview.json"

BUNDLES = {
    "municipality": _env_path(
        "EDH_MUNICIPALITY_BUNDLE",
        WORKSPACE
        / "ws3-review/implementation/acceptance/milestone2/municipality-batched.q8mn0i"
        / "bundle/versions/ced8a9e0a02a435306acc2d22e503f7d92fc69143693484f373b0965800986cd",
    ),
    "stations": _env_path(
        "EDH_STATIONS_BUNDLE",
        WORKSPACE
        / "ws3-review/implementation/acceptance/milestone4/grins-bundle/versions/"
        "82f1d211d2f63d99c5d44439a0713c348ac22de09c45072d656b24c5e1f6afad",
    ),
    "terms": _env_path(
        "EDH_TERMS_BUNDLE",
        WORKSPACE
        / "ws3-review/implementation/acceptance/milestone5/terms-bundle/versions/"
        "ea60ecbdb9bb17f81894ef66ddf19ce90d5b34e2d79edd63fd3660b3a45eeb62",
    ),
}
QUEUE = REPO / "decisions/methodology.yaml"
EXAMPLES = REPO / "docs/ws3/methodology-examples.json"

PORTS = {
    "municipality": 8865,
    "stations": 8866,
    "terms": 8867,
    "methodology": 8868,
}
HOST = "127.0.0.1"
SERVICES = ("municipality", "stations", "terms", "methodology")
OLD_PORTS = {8765: 8865, 8766: 8866, 8767: 8867, 8768: 8868}
READY_PATHS = {
    "municipality": "/municipality-config.js",
    "stations": "/stations-config.js",
    "terms": "/terms-config.js",
    "methodology": "/v1/methodology/summary",
}
URLS = {
    "municipality": f"http://{HOST}:{PORTS['municipality']}/",
    "stations": f"http://{HOST}:{PORTS['stations']}/",
    "terms": f"http://{HOST}:{PORTS['terms']}/",
    "methodology": f"http://{HOST}:{PORTS['methodology']}/",
    "platform": f"http://{HOST}:{PORTS['methodology']}/platform/index.html",
    "atlas": f"http://{HOST}:{PORTS['methodology']}/atlas/index.html",
}


def _prepare_runtime() -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if WEB_COPY.exists():
        shutil.rmtree(WEB_COPY)
    shutil.copytree(REPO / "web", WEB_COPY)
    for html in WEB_COPY.rglob("*.html"):
        text = html.read_text(encoding="utf-8")
        for old, new in OLD_PORTS.items():
            text = text.replace(f"127.0.0.1:{old}", f"127.0.0.1:{new}")
            text = text.replace(f"porta {old}", f"porta {new}")
            text = text.replace(f"porta predefinita {old}", f"porta predefinita {new}")
        html.write_text(text, encoding="utf-8")
    shutil.copyfile(ATLAS_PREVIEW_SRC, ATLAS_PREVIEW)


def _launcher_code(service: str) -> str:
    port = PORTS[service]
    if service == "methodology":
        return f"""
import sys
from pathlib import Path
import edh.methodology_api as m
m.EXPLORER_PORTS.update({{
    "platform": {PORTS['methodology']},
    "municipality": {PORTS['municipality']},
    "stations": {PORTS['stations']},
    "terms": {PORTS['terms']},
    "methodology": {PORTS['methodology']},
}})
server = m.create_server(
    {str(QUEUE)!r},
    {str(EXAMPLES)!r},
    {HOST!r},
    {port},
    static_root={str(WEB_COPY)!r},
)
print({{"host": server.server_address[0], "port": server.server_address[1], "product_release": server.product_release}}, flush=True)
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    server.server_close()
"""
    module, static_name, bundle = {
        "municipality": ("edh.municipality_api", "municipality", BUNDLES["municipality"]),
        "stations": ("edh.grins_api", "stations", BUNDLES["stations"]),
        "terms": ("edh.terms_api", "terms", BUNDLES["terms"]),
    }[service]
    return f"""
from pathlib import Path
import {module} as m
m.STATIC_UI_DIR = Path({str(WEB_COPY / static_name)!r})
raise SystemExit(m.main(["--bundle", {str(bundle)!r}, "--host", {HOST!r}, "--port", "{port}"]))
"""


def _pid_path(service: str) -> Path:
    return RUN_DIR / f"{service}.pid"


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _read_pid(service: str) -> int | None:
    path = _pid_path(service)
    if not path.exists():
        return None
    try:
        pid = int(path.read_text().strip())
    except (ValueError, OSError):
        return None
    if not _is_alive(pid):
        path.unlink(missing_ok=True)
        return None
    try:
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().decode("utf-8", "replace")
    except OSError:
        cmdline = ""
    if "edh." not in cmdline and "methodology_api" not in cmdline:
        return None
    return pid


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((HOST, port)) == 0


def _ready(service: str) -> tuple[bool, str]:
    url = f"http://{HOST}:{PORTS[service]}{READY_PATHS[service]}"
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            body = response.read(256).decode("utf-8", "replace")
            return response.status == 200, body[:120]
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def cmd_start(_args: argparse.Namespace) -> int:
    _prepare_runtime()
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    started: list[str] = []
    failures: list[str] = []
    for service in SERVICES:
        existing = _read_pid(service)
        if existing is not None:
            print(f"{service}: already running (pid {existing})")
            continue
        if _port_open(PORTS[service]):
            failures.append(f"{service}: port {PORTS[service]} already in use")
            continue
        log_path = LOG_DIR / f"{service}.log"
        log = open(log_path, "ab")
        proc = subprocess.Popen(
            [str(PYTHON), "-c", _launcher_code(service)],
            cwd=str(REPO),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        log.close()
        _pid_path(service).write_text(str(proc.pid))
        started.append(service)
    deadline = time.time() + 25
    pending = [s for s in SERVICES if _read_pid(s) is not None]
    while pending and time.time() < deadline:
        pending = [s for s in pending if not _ready(s)[0]]
        if pending:
            time.sleep(0.3)
    for service in SERVICES:
        pid = _read_pid(service)
        ok, detail = _ready(service)
        if pid is None:
            failures.append(f"{service}: not running (see {LOG_DIR / (service + '.log')})")
        elif not ok:
            failures.append(f"{service}: not ready on port {PORTS[service]} ({detail})")
        else:
            print(f"{service}: running pids={pid} url={URLS[service]}")
    if failures:
        for failure in failures:
            print(f"ERROR {failure}", file=sys.stderr)
        return 1
    print(f"platform hub: {URLS['platform']}")
    print(f"atlas preview file: {ATLAS_PREVIEW}")
    return 0


def cmd_stop(_args: argparse.Namespace) -> int:
    for service in SERVICES:
        pid = _read_pid(service)
        path = _pid_path(service)
        if pid is None:
            path.unlink(missing_ok=True)
            print(f"{service}: not running")
            continue
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        deadline = time.time() + 5
        while time.time() < deadline and _is_alive(pid):
            time.sleep(0.1)
        if _is_alive(pid):
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        path.unlink(missing_ok=True)
        print(f"{service}: stopped (pid {pid})")
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    failures = 0
    for service in SERVICES:
        pid = _read_pid(service)
        ok, detail = _ready(service) if pid else (False, "not running")
        if pid and ok:
            print(f"{service}: running pid={pid} url={URLS[service]}")
        else:
            failures += 1
            print(f"{service}: down ({detail})")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "stop", "status"))
    args = parser.parse_args()
    return {"start": cmd_start, "stop": cmd_stop, "status": cmd_status}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
