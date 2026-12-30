#!/usr/bin/env python3
"""Start/stop/status/build helper for the separate citizen-facing prototype.

Builds a deterministic derived projection from the verified sealed bundles into
an external runtime directory (outside Git) and serves the static frontend and
derived data from a hardened read-only local server on 127.0.0.1:8870.
Does not modify repositories, sealed bundles, the archive or existing services.

Workspace layout
----------------
The script lives at ``<repo>/scripts/run_citizen.py`` and derives ``REPO`` from
its own location (``Path(__file__).resolve().parents[1]``). By default
``WORKSPACE`` is the directory containing the checkout (``REPO.parent``).
Sealed bundles, the raw archive, the vocabulary file, the basemap source and
the derived runtime data live outside Git under ``WORKSPACE/ws3-review/...``
and ``WORKSPACE/environmental-data-storage``.

Environment overrides
---------------------
``EDH_WORKSPACE``
    Workspace root containing ``ws3-review/`` and the archive (default:
    ``REPO.parent``).
``EDH_CITIZEN_RUNTIME``
    Runtime directory for derived data, PID file and logs (default:
    ``WORKSPACE/ws3-review/citizen``).
``EDH_BUILD_PYTHON``
    Geo-capable Python interpreter used to run ``edh.citizen_build`` (default:
    ``WORKSPACE/Inquinamento-ws2/.venv/bin/python``).
``EDH_STORAGE``
    Read-only raw data archive (default:
    ``WORKSPACE/environmental-data-storage``).
``EDH_MUNICIPALITY_BUNDLE``, ``EDH_GRINS_BUNDLE``, ``EDH_TERMS_BUNDLE``
    Paths to the sealed versioned bundles (defaults under
    ``WORKSPACE/ws3-review/implementation/acceptance/``).
``EDH_ATLAS_PREVIEW``
    Atlas preview JSON (default:
    ``WORKSPACE/ws3-review/platform/atlas-preview.json``).
``EDH_CITIZEN_VOCAB``
    Internal EFSA vocabulary JSON (default:
    ``WORKSPACE/ws3-review/citizen/vocab/efsa_vocab.json``).
``EDH_BASEMAP_SOURCE``
    Local Natural Earth basemap source directory (default:
    ``WORKSPACE/ws3-review/citizen/basemap-source``).
``EDH_PYTHON``
    Python interpreter used for the read-only server subprocess (default:
    ``sys.executable``, the interpreter running this script; use the branch
    ``.venv/bin/python`` to ensure project dependencies are available).
``EDH_CITIZEN_PUBLIC_BASE_URL``
    Optional future public base URL for share links (for example
    ``https://cosacicirconda.it/``), passed through unchanged to the
    ``edh.citizen_api`` subprocess. Default: unset, so sharing keeps using the
    local page origin and the domain is not made live. The value is validated
    by ``edh.citizen_api`` (https required outside localhost).
"""
from __future__ import annotations

import argparse
import json
import os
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
BUILD_PYTHON = _env_path(
    "EDH_BUILD_PYTHON", WORKSPACE / "Inquinamento-ws2/.venv/bin/python"
)
RUNTIME = _env_path("EDH_CITIZEN_RUNTIME", WORKSPACE / "ws3-review/citizen")
DATA = RUNTIME / "data"
RUN_DIR = RUNTIME / "run"
LOG_DIR = RUNTIME / "logs"
PID_PATH = RUN_DIR / "citizen.pid"
BUILD_LOG = LOG_DIR / "build.log"
SERVER_LOG = LOG_DIR / "citizen.log"
HOST = "127.0.0.1"
PORT = 8870
URL = f"http://{HOST}:{PORT}/"

STORAGE = _env_path("EDH_STORAGE", WORKSPACE / "environmental-data-storage")
BUNDLES = {
    "municipality": _env_path(
        "EDH_MUNICIPALITY_BUNDLE",
        WORKSPACE
        / "ws3-review/implementation/acceptance/milestone2/municipality-batched.q8mn0i"
        / "bundle/versions/ced8a9e0a02a435306acc2d22e503f7d92fc69143693484f373b0965800986cd",
    ),
    "grins": _env_path(
        "EDH_GRINS_BUNDLE",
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
    "atlas": _env_path(
        "EDH_ATLAS_PREVIEW", WORKSPACE / "ws3-review/platform/atlas-preview.json"
    ),
    "archive": STORAGE,
    "vocab": _env_path(
        "EDH_CITIZEN_VOCAB", WORKSPACE / "ws3-review/citizen/vocab/efsa_vocab.json"
    ),
    "basemap_source": _env_path(
        "EDH_BASEMAP_SOURCE", WORKSPACE / "ws3-review/citizen/basemap-source"
    ),
}


def _build() -> bool:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [
        str(BUILD_PYTHON),
        "-m",
        "edh.citizen_build",
        "--municipality-bundle",
        str(BUNDLES["municipality"]),
        "--grins-bundle",
        str(BUNDLES["grins"]),
        "--terms-bundle",
        str(BUNDLES["terms"]),
        "--atlas-preview",
        str(BUNDLES["atlas"]),
        "--archive",
        str(BUNDLES["archive"]),
        "--vocab",
        str(BUNDLES["vocab"]),
        "--basemap-source",
        str(BUNDLES["basemap_source"]),
        "--output",
        str(DATA),
    ]
    with open(BUILD_LOG, "ab") as log:
        log.write(("\n$ " + " ".join(cmd) + "\n").encode())
        log.flush()
        res = subprocess.run(cmd, cwd=str(REPO), env=env, stdout=log, stderr=subprocess.STDOUT)
    if res.returncode != 0:
        print(f"build failed (exit {res.returncode}); see {BUILD_LOG}", file=sys.stderr)
        return False
    return True


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _read_pid() -> int | None:
    if not PID_PATH.exists():
        return None
    try:
        pid = int(PID_PATH.read_text().strip())
    except (ValueError, OSError):
        return None
    if not _is_alive(pid):
        PID_PATH.unlink(missing_ok=True)
        return None
    try:
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().decode("utf-8", "replace")
    except OSError:
        cmdline = ""
    if "edh.citizen_api" not in cmdline:
        return None
    return pid


def _port_open() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((HOST, PORT)) == 0


def _ready() -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(URL, timeout=3) as response:
            body = response.read(200).decode("utf-8", "replace")
            return response.status == 200, body[:80]
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def cmd_build(_args: argparse.Namespace) -> int:
    ok = _build()
    if ok:
        print(f"citizen data built: {DATA}")
        return 0
    return 1


def cmd_start(args: argparse.Namespace) -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if args.rebuild or not (DATA / "meta.json").is_file():
        if not _build():
            return 1
    existing = _read_pid()
    if existing is not None:
        ok, detail = _ready()
        if ok:
            print(f"citizen prototype: already running pid={existing} url={URL}")
            return 0
        print(f"citizen prototype: process {existing} alive but not ready: {detail}", file=sys.stderr)
        return 1
    if _port_open():
        print(f"citizen prototype: port {PORT} already in use", file=sys.stderr)
        return 1
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    log = open(SERVER_LOG, "ab")
    proc = subprocess.Popen(
        [
            str(PYTHON),
            "-m",
            "edh.citizen_api",
            "--data",
            str(DATA),
            "--host",
            HOST,
            "--port",
            str(PORT),
        ],
        cwd=str(REPO),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    log.close()
    PID_PATH.write_text(str(proc.pid))
    deadline = time.time() + 20
    ok, detail = False, ""
    while time.time() < deadline:
        ok, detail = _ready()
        if ok:
            break
        if not _is_alive(proc.pid):
            break
        time.sleep(0.3)
    if not ok or _read_pid() is None:
        print(f"citizen prototype failed to start: {detail}; see {SERVER_LOG}", file=sys.stderr)
        return 1
    print(f"citizen prototype: running pid={proc.pid} url={URL}")
    print(f"derived citizen data: {DATA}")
    return 0


def cmd_stop(_args: argparse.Namespace) -> int:
    pid = _read_pid()
    if pid is None:
        PID_PATH.unlink(missing_ok=True)
        print("citizen prototype: not running")
        return 0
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
    PID_PATH.unlink(missing_ok=True)
    print(f"citizen prototype: stopped pid={pid}")
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    pid = _read_pid()
    ok, detail = _ready() if pid else (False, "not running")
    if pid and ok:
        print(f"citizen prototype: running pid={pid} url={URL}")
        return 0
    print(f"citizen prototype: down ({detail})")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_start = sub.add_parser("start")
    p_start.add_argument("--rebuild", action="store_true")
    sub.add_parser("stop")
    sub.add_parser("status")
    sub.add_parser("build")
    args = parser.parse_args()
    return {
        "start": cmd_start,
        "stop": cmd_stop,
        "status": cmd_status,
        "build": cmd_build,
    }[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
