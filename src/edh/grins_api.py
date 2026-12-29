"""Internal read-only HTTP API for one sealed GRINS station bundle.

``python -m edh.grins_api --bundle VERSION_DIR`` serves the internal station
projection and the static UI shell. The process reads only the verified sealed
bundle artifacts and fixed files under ``web/stations``; it never writes,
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

from .grins_query import (
    GRINS_RELEASE,
    INTERNAL_VISIBILITY,
    PUBLICATION_STATE,
    SCHEMA_VERSION,
    GrinsQuery,
    GrinsQueryError,
)


STATIC_UI_DIR = Path(__file__).resolve().parents[2] / "web" / "stations"
MAX_STATIC_BYTES = 5 * 1024 * 1024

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

STATIC_CONTENT_TYPES = {
    "index.html": "text/html; charset=utf-8",
    "stations.css": "text/css; charset=utf-8",
    "stations.js": "application/javascript; charset=utf-8",
}

FALLBACK_STATIC = {
    "index.html": (
        "<!DOCTYPE html>\n"
        '<html lang="it">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '  <meta name="referrer" content="no-referrer">\n'
        "  <title>Stazioni di monitoraggio — dati interni | Environmental Data Hub</title>\n"
        '  <link rel="stylesheet" href="stations.css">\n'
        "</head>\n"
        "<body>\n"
        '  <main id="contenuto">\n'
        "    <h1>Stazioni di monitoraggio</h1>\n"
        '    <p id="stato">Anteprima interna non pubblicata (withheld).</p>\n'
        '    <p id="config"></p>\n'
        "  </main>\n"
        '  <script src="stations-config.js" defer></script>\n'
        '  <script src="stations.js" defer></script>\n'
        "</body>\n"
        "</html>\n"
    ).encode("utf-8"),
    "stations.css": (
        ":root { color-scheme: light dark; }\n"
        "body { margin: 0; padding: 1rem; font-family: system-ui, sans-serif; "
        "line-height: 1.5; }\n"
        "main { max-width: 64rem; margin: 0 auto; }\n"
    ).encode("utf-8"),
    "stations.js": (
        '"use strict";\n'
        "(function () {\n"
        "  var config = window.EDH_STATIONS_CONFIG || {};\n"
        '  var target = document.getElementById("config");\n'
        "  if (target && config.product_release) {\n"
        '    target.textContent = "Rilascio: " + String(config.product_release) +\n'
        '      " · GRINS: " + String(config.grins_release || "") +\n'
        '      " · visibilità: " + String(config.visibility || "") +\n'
        '      " · pubblicazione: " + String(config.publication_state || "");\n'
        "  }\n"
        "})();\n"
    ).encode("utf-8"),
}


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


def _read_static_asset(filename: str) -> bytes | None:
    path = Path(STATIC_UI_DIR) / filename
    flags = (
        os.O_RDONLY
        | os.O_NOFOLLOW
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        descriptor = os.open(path, flags)
    except FileNotFoundError:
        return FALLBACK_STATIC.get(filename)
    except OSError as error:
        if error.errno == errno.ENOENT:
            return FALLBACK_STATIC.get(filename)
        return None
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            return None
        if info.st_size > MAX_STATIC_BYTES:
            return None
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            data = file.read(MAX_STATIC_BYTES + 1)
    except OSError:
        return None
    finally:
        os.close(descriptor)
    if len(data) > MAX_STATIC_BYTES:
        return None
    return data


class _GrinsHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "edh-grins-api"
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
        except GrinsQueryError as error:
            if error.code == "invalid_code":
                self._send_json_error(
                    400, "invalid_code", "Codice stazione non valido."
                )
            elif error.code == "invalid_cursor":
                self._send_json_error(
                    400, "invalid_cursor", "Cursore non valido."
                )
            elif error.code in {"invalid_query", "invalid_limit"}:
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
        if raw_path == "/":
            self._serve_static("index.html")
            return
        if raw_path == "/stations.css":
            self._serve_static("stations.css")
            return
        if raw_path == "/stations.js":
            self._serve_static("stations.js")
            return
        if raw_path == "/stations-config.js":
            self._serve_config()
            return
        segments = raw_path.split("/")
        if (
            segments[0] != ""
            or any(segment in {"", ".", ".."} for segment in segments[1:])
        ):
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        segments = segments[1:]
        if len(segments) < 4 or segments[0] != "v1" or segments[1] != "releases":
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        release = segments[2]
        route: str | None = None
        code: str | None = None
        if len(segments) == 4 and segments[3] == "stations":
            route = "search"
        elif len(segments) == 5 and segments[3] == "stations":
            if segments[4] == "summary":
                route = "summary"
            else:
                route = "profile"
                code = segments[4]
        elif (
            len(segments) == 6
            and segments[3] == "stations"
            and segments[5] == "variables"
        ):
            route = "variables"
            code = segments[4]
        if route is None or release != self.server.product_release:
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        if route == "search":
            params = self._parse_params(raw_query, {"q", "limit", "cursor"})
            q = params.get("q", "")
            limit = self._parse_limit(params)
            cursor = params["cursor"] if "cursor" in params else None
            result = self.server.query.search_stations(
                q=q, limit=limit, cursor=cursor
            )
            data = {
                "items": result["items"],
                "total": result["total"],
                "limit": result["limit"],
                "query": result["query"],
            }
            self._send_envelope(data, result["next_cursor"])
            return
        if route == "summary":
            self._parse_params(raw_query, set())
            self._send_envelope(self.server.query.station_summary(), None)
            return
        if route == "profile":
            self._parse_params(raw_query, set())
            profile = self.server.query.station_profile(code)
            if profile is None:
                raise _ApiError(404, "not_found", "Risorsa non disponibile.")
            self._send_envelope(profile, None)
            return
        if route == "variables":
            params = self._parse_params(
                raw_query, {"family", "limit", "cursor"}
            )
            family = params["family"] if "family" in params else None
            limit = self._parse_limit(params)
            cursor = params["cursor"] if "cursor" in params else None
            result = self.server.query.station_variables(
                code, family=family, limit=limit, cursor=cursor
            )
            if result is None:
                raise _ApiError(404, "not_found", "Risorsa non disponibile.")
            data = {
                "items": result["items"],
                "total": result["total"],
                "limit": result["limit"],
                "family": result["family"],
            }
            self._send_envelope(data, result["next_cursor"])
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

    def _serve_static(self, filename: str) -> None:
        content = _read_static_asset(filename)
        if content is None:
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        self._send_bytes(200, content, STATIC_CONTENT_TYPES[filename])

    def _serve_config(self) -> None:
        query = self.server.query
        config = {
            "product_release": self.server.product_release,
            "grins_release": query.grins_release or GRINS_RELEASE,
            "visibility": INTERNAL_VISIBILITY,
            "publication_state": PUBLICATION_STATE,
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
            "window.EDH_STATIONS_CONFIG = " + raw + ";"
        ).encode("utf-8")
        self._send_bytes(
            200, body, "application/javascript; charset=utf-8"
        )


class _GrinsHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(
    bundle_dir: str | Path,
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    methodology_path: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Create a deterministic read-only server bound to ``host:port``."""
    query = GrinsQuery(bundle_dir, methodology_path=methodology_path)
    server = _GrinsHTTPServer((host, port), _GrinsHandler)
    server.query = query
    server.product_release = query.product_release
    server.grins_release = query.grins_release
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Serve the internal read-only GRINS station API and static UI shell."
    )
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args(argv)
    try:
        server = create_server(args.bundle, args.host, args.port)
    except (GrinsQueryError, OSError, ValueError) as exc:
        print(f"edh.grins_api: {exc}", file=sys.stderr)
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
