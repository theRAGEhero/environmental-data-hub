"""Internal read-only HTTP API for the methodology consultation interface.

The process reads only the validated queue YAML, optional prepared-examples
JSON and fixed whitelisted static files under ``web/``. It never writes,
accesses the acquisition archive, logs query strings or executes user SQL.
"""

from __future__ import annotations

import argparse
import errno
import json
import os
import re
import stat
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from .methodology import (
    INTERNAL_VISIBILITY,
    MAX_STATIC_BYTES,
    PUBLICATION_STATE,
    SCHEMA_VERSION,
    MethodologyQuery,
    MethodologyQueryError,
)

STATIC_ROUTES = {
    "/": "methodology/index.html",
    "/methodology.css": "methodology/methodology.css",
    "/methodology.js": "methodology/methodology.js",
    "/platform/": "platform/index.html",
    "/platform/index.html": "platform/index.html",
    "/platform/platform.css": "platform/platform.css",
    "/atlas/": "atlas/index.html",
    "/atlas/index.html": "atlas/index.html",
    "/atlas/atlas.css": "atlas/atlas.css",
    "/atlas/atlas.js": "atlas/atlas.js",
}
STATIC_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}
EXPLORER_PORTS = {
    "platform": 8768,
    "municipality": 8765,
    "stations": 8766,
    "terms": 8767,
    "methodology": 8768,
}

SECURITY_HEADERS = (
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    (
        "Content-Security-Policy",
        "default-src 'self'; style-src 'self'; img-src 'self' data:; "
        "script-src 'self'; connect-src 'self'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'",
    ),
)


class _ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        headers: tuple[tuple[str, str], ...] = (),
    ):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers


def _json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _read_static_asset(static_root: Path, relative: str) -> bytes | None:
    try:
        root = Path(static_root).resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not root.is_dir():
        return None
    if "environmental-data-storage" in root.parts:
        return None
    relative_path = Path(relative)
    parent = relative_path.parent
    try:
        parent_path = (root / parent).resolve(strict=False)
    except (OSError, RuntimeError):
        return None
    if parent_path != root and root not in parent_path.parents:
        return None
    candidate = root / relative_path
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        descriptor = os.open(candidate, flags)
    except FileNotFoundError:
        return None
    except OSError as error:
        if error.errno in {errno.ENOENT, errno.ENOTDIR, errno.ELOOP}:
            return None
        return None
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            return None
        if info.st_size > MAX_STATIC_BYTES:
            return None
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            data = file.read(MAX_STATIC_BYTES + 1)
        after = os.fstat(descriptor)
    except OSError:
        return None
    finally:
        os.close(descriptor)
    if (
        len(data) != info.st_size
        or after.st_size != info.st_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        return None
    if len(data) > MAX_STATIC_BYTES:
        return None
    return data


class _MethodologyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "edh-methodology-api"
    sys_version = ""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def version_string(self) -> str:
        return self.server_version

    def do_GET(self) -> None:  # noqa: N802
        self._handle_request()

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle_request()

    def do_POST(self) -> None:  # noqa: N802
        self._method_not_allowed()

    def do_PUT(self) -> None:  # noqa: N802
        self._method_not_allowed()

    def do_PATCH(self) -> None:  # noqa: N802
        self._method_not_allowed()

    def do_DELETE(self) -> None:  # noqa: N802
        self._method_not_allowed()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._method_not_allowed()

    def do_TRACE(self) -> None:  # noqa: N802
        self._method_not_allowed()

    def send_error(
        self,
        code: int,
        message: str | None = None,
        explain: str | None = None,
    ) -> None:
        self.close_connection = True
        try:
            status = int(code)
        except (TypeError, ValueError):
            status = 500
        if status in (405, 501):
            self._send_json_error(
                405,
                "method_not_allowed",
                "Metodo non consentito.",
                headers=(("Allow", "GET, HEAD"),),
            )
            return
        if status in (400, 414, 431, 505):
            self._send_json_error(
                status, "invalid_request", "Richiesta non valida."
            )
            return
        if status < 400 or status > 599:
            status = 500
        self._send_json_error(status, "http_error", "Richiesta non valida.")

    def _method_not_allowed(self) -> None:
        try:
            self._send_json_error(
                405,
                "method_not_allowed",
                "Metodo non consentito.",
                headers=(("Allow", "GET, HEAD"),),
            )
        except OSError:
            return

    def _handle_request(self) -> None:
        try:
            self._dispatch()
        except _ApiError as error:
            self._send_json_error(
                error.status, error.code, error.message, headers=error.headers
            )
        except MethodologyQueryError as error:
            if error.code == "invalid_cursor":
                self._send_json_error(
                    400, "invalid_cursor", "Cursore non valido."
                )
            elif error.code in {
                "invalid_query", "invalid_limit", "invalid_filter",
            }:
                self._send_json_error(
                    400, "invalid_query", "Parametri di ricerca non validi."
                )
            else:
                self._send_json_error(
                    500, "internal_error", "Errore interno."
                )
        except Exception:
            self._send_json_error(500, "internal_error", "Errore interno.")

    def _dispatch(self) -> None:
        raw_request = getattr(self, "raw_requestline", b"") or b""
        raw_parts = raw_request.split()
        if len(raw_parts) >= 2:
            raw_target = raw_parts[1]
            if not raw_target.startswith(b"/") or raw_target.startswith(b"//"):
                raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        if not self.path.startswith("/") or self.path.startswith("//"):
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        try:
            split = urlsplit(self.path)
        except ValueError as error:
            raise _ApiError(404, "not_found", "Risorsa non disponibile.") from error
        raw_path = split.path
        raw_query = split.query
        if (
            not raw_path.startswith("/")
            or split.fragment
            or "\\" in raw_path
            or "%" in raw_path
            or "#" in raw_path
            or any(ord(char) < 0x20 or ord(char) == 0x7F for char in raw_path)
        ):
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        if raw_path == "/methodology-config.js":
            self._serve_config()
            return
        static_relative = STATIC_ROUTES.get(raw_path)
        if static_relative is not None:
            self._serve_static(static_relative)
            return
        segments = raw_path.split("/")
        if (
            segments[0] != ""
            or any(segment in {"", ".", ".."} for segment in segments[1:])
        ):
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        segments = segments[1:]
        if (
            len(segments) < 3
            or segments[0] != "v1"
            or segments[1] != "methodology"
        ):
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        if segments[2:] == ["summary"]:
            self._parse_params(raw_query, set())
            self._send_envelope(self.server.query.summary(), None)
            return
        if segments[2:] == ["questions"]:
            params = self._parse_params(
                raw_query,
                {"q", "status", "category", "dataset", "limit", "cursor"},
            )
            q = params.get("q", "")
            status = params.get("status") if "status" in params else None
            category = params.get("category") if "category" in params else None
            dataset = params.get("dataset") if "dataset" in params else None
            limit = self._parse_limit(params)
            cursor = params["cursor"] if "cursor" in params else None
            result = self.server.query.list_questions(
                q,
                status=status,
                category=category,
                dataset=dataset,
                limit=limit,
                cursor=cursor,
            )
            data = {
                "items": result["items"],
                "total": result["total"],
                "limit": result["limit"],
                "query": result["query"],
                "filters": result["filters"],
            }
            self._send_envelope(data, result["next_cursor"])
            return
        if len(segments) == 4 and segments[2] == "questions":
            self._parse_params(raw_query, set())
            record = self.server.query.get_question(segments[3])
            if record is None:
                raise _ApiError(404, "not_found", "Risorsa non disponibile.")
            self._send_envelope(record, None)
            return
        raise _ApiError(404, "not_found", "Risorsa non disponibile.")

    def _parse_params(self, raw_query: str, allowed: set[str]) -> dict[str, str]:
        if raw_query == "":
            return {}
        try:
            pairs = parse_qsl(
                raw_query,
                keep_blank_values=True,
                strict_parsing=True,
                encoding="utf-8",
                errors="strict",
            )
        except (ValueError, UnicodeDecodeError) as error:
            raise _ApiError(
                400, "invalid_query", "Parametri di ricerca non validi."
            ) from error
        result: dict[str, str] = {}
        for key, value in pairs:
            if key not in allowed or key in result:
                raise _ApiError(
                    400, "invalid_query", "Parametri di ricerca non validi."
                )
            result[key] = value
        return result

    def _parse_limit(self, params: dict[str, str]) -> int:
        if "limit" not in params:
            return 50
        text = params["limit"]
        if re.fullmatch(r"[0-9]+", text) is None:
            raise _ApiError(
                400, "invalid_query", "Parametri di ricerca non validi."
            )
        try:
            value = int(text)
        except ValueError as error:
            raise _ApiError(
                400, "invalid_query", "Parametri di ricerca non validi."
            ) from error
        if value < 1 or value > 100:
            raise _ApiError(
                400, "invalid_query", "Parametri di ricerca non validi."
            )
        return value

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        *,
        headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        try:
            if getattr(self, "request_version", None) in (
                None, "", "HTTP/0.9",
            ):
                self.request_version = self.protocol_version
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for name, value in SECURITY_HEADERS:
                self.send_header(name, value)
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            if getattr(self, "command", None) != "HEAD":
                self.wfile.write(body)
        except OSError:
            return

    def _send_json_error(
        self,
        status: int,
        code: str,
        message: str,
        *,
        headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        body = _json_bytes({
            "schema_version": SCHEMA_VERSION,
            "error": {"code": code, "message": message},
        })
        self._send_bytes(
            status, body, "application/json; charset=utf-8", headers=headers
        )

    def _send_envelope(self, data: object, next_cursor: str | None) -> None:
        query = self.server.query
        envelope: dict[str, object] = {
            "schema_version": SCHEMA_VERSION,
            "product_release": self.server.product_release,
            "data": data,
            "provenance": query.provenance(),
            "limitations": query.limitations(),
        }
        if next_cursor is not None:
            envelope["next_cursor"] = next_cursor
        self._send_bytes(
            200, _json_bytes(envelope), "application/json; charset=utf-8"
        )

    def _serve_static(self, relative: str) -> None:
        content = _read_static_asset(self.server.static_root, relative)
        if content is None:
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        content_type = STATIC_CONTENT_TYPES[Path(relative).suffix]
        self._send_bytes(200, content, content_type)

    def _serve_config(self) -> None:
        query = self.server.query
        config = {
            "mode": "internal_read_only",
            "product_release": self.server.product_release,
            "queue_sha256": query.queue_sha256,
            "visibility": INTERNAL_VISIBILITY,
            "publication_state": PUBLICATION_STATE,
            "explorer_ports": dict(EXPLORER_PORTS),
        }
        raw = json.dumps(
            config,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )
        raw = (
            raw.replace("&", "\\u0026")
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029")
        )
        body = (
            "window.EDH_METHODOLOGY_CONFIG = " + raw + ";"
        ).encode("utf-8")
        self._send_bytes(
            200, body, "application/javascript; charset=utf-8"
        )


class _MethodologyHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(
    queue_path: str | Path,
    examples_path: str | Path | None = None,
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    static_root: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Create a deterministic read-only server bound to ``host:port``."""
    query = MethodologyQuery(queue_path, examples_path)
    if static_root is None:
        repo_root = Path(__file__).resolve().parents[2]
        resolved_static_root = repo_root / "web"
    else:
        resolved_static_root = Path(static_root)
    server = _MethodologyHTTPServer((host, port), _MethodologyHandler)
    server.query = query
    server.product_release = query.product_release
    server.static_root = resolved_static_root
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Serve the internal read-only methodology consultation API and static shell."
        )
    )
    parser.add_argument("--queue", required=True, type=Path)
    parser.add_argument("--examples", type=Path)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8768)
    args = parser.parse_args(argv)
    try:
        server = create_server(
            args.queue,
            args.examples,
            args.host,
            args.port,
        )
    except (MethodologyQueryError, OSError, ValueError) as exc:
        print(f"edh.methodology_api: {exc}", file=sys.stderr)
        return 2
    host, port = server.server_address[:2]
    try:
        sys.stdout.write(
            json.dumps(
                {
                    "host": host,
                    "port": port,
                    "product_release": server.product_release,
                },
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
            + "\n"
        )
        sys.stdout.flush()
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
