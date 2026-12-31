"""Internal read-only HTTP server for the citizen prototype frontend.

``python -m edh.citizen_api --data DIR --host 127.0.0.1 --port 8870
[--static-root DIR] [--public-base-url URL]`` serves only the exact allowlisted
static files under ``web/citizen`` and the exact allowlisted data files under
``--data``, plus the deterministic same-origin ``/app-config.json`` identity
document. It never writes, never lists directories, never reads the acquisition
archive or external worktree paths at serving time, and never logs request
targets. ``EDH_CITIZEN_PUBLIC_BASE_URL`` (or ``--public-base-url``) optionally
configures a future public base URL for share links; when unset, sharing keeps
using the local page origin and the domain is not made live. Publication
remains withheld.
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
from urllib.parse import unquote, urlsplit

SCHEMA_VERSION = 1
INTERNAL_VISIBILITY = "internal_only"
PUBLICATION_STATE = "withheld"
PUBLIC_BASE_URL_ENV = "EDH_CITIZEN_PUBLIC_BASE_URL"
APP_CONFIG_ROUTE = "/app-config.json"
BRAND = {
    "display_name": "CosaCiCirconda.it",
    "domain": "cosacicirconda.it",
    "tagline": "Cosa respiriamo. Cosa beviamo. Cosa mangiamo.",
    "description": "Esplora l'ambiente italiano attraverso i dati.",
    "attribution": "Powered by Environmental Data Hub",
}
MAX_STATIC_BYTES = 32 * 1024 * 1024
MAX_DATA_BYTES = 128 * 1024 * 1024
MAX_PMTILES_BYTES = 8 * 1024 * 1024 * 1024
PMTILES_ROUTE = "/data/basemap/italy.pmtiles"
PMTILES_RELATIVE = "basemap/italy.pmtiles"
PMTILES_CHUNK_BYTES = 1024 * 1024

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STATIC_ROOT = REPO_ROOT / "web" / "citizen"

STATIC_ROUTES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/tokens.css": "tokens.css",
    "/citizen.css": "citizen.css",
    "/responsive.css": "responsive.css",
    "/content.js": "content.js",
    "/charts.js": "charts.js",
    "/cartography.js": "cartography.js",
    "/share-card.js": "share-card.js",
    "/citizen.js": "citizen.js",
    "/assets/cosacicirconda-symbol.png": "assets/cosacicirconda-symbol.png",
    "/assets/favicon-32.png": "assets/favicon-32.png",
    "/assets/apple-touch-icon.png": "assets/apple-touch-icon.png",
    "/assets/icon-192.png": "assets/icon-192.png",
    "/assets/icon-512.png": "assets/icon-512.png",
    "/assets/icon-maskable-512.png": "assets/icon-maskable-512.png",
    "/manifest.webmanifest": "manifest.webmanifest",
    "/vendor/maplibre-gl.js": "vendor/maplibre-gl.js",
    "/vendor/maplibre-gl.css": "vendor/maplibre-gl.css",
    "/vendor/pmtiles.js": "vendor/pmtiles.js",
    "/vendor/pmtiles.LICENSE.txt": "vendor/pmtiles.LICENSE.txt",
    "/fonts/manrope-latin-wght-normal.woff2": (
        "fonts/manrope-latin-wght-normal.woff2"
    ),
    "/fonts/newsreader-latin-wght-normal.woff2": (
        "fonts/newsreader-latin-wght-normal.woff2"
    ),
}

DATA_ROUTES = {
    "/data/meta.json": "meta.json",
    "/data/municipalities.geojson": "municipalities.geojson",
    "/data/stations.geojson": "stations.geojson",
    "/data/terms.json": "terms.json",
    "/data/atlas.json": "atlas.json",
    "/data/aria_eea.geojson": "aria_eea.geojson",
    "/data/aria_eea_no2.json": "aria_eea_no2.json",
    "/data/aria_eea_pm10.json": "aria_eea_pm10.json",
    "/data/aria_eea_pm25.json": "aria_eea_pm25.json",
    "/data/aria_eea_o3.json": "aria_eea_o3.json",
    "/data/aria_eea_so2.json": "aria_eea_so2.json",
    "/data/aria_eea_co.json": "aria_eea_co.json",
    "/data/aria_eea_c6h6.json": "aria_eea_c6h6.json",
    "/data/aria_fvg.geojson": "aria_fvg.geojson",
    "/data/aria_fvg_no2.json": "aria_fvg_no2.json",
    "/data/aria_fvg_pm10.json": "aria_fvg_pm10.json",
    "/data/aria_puglia.geojson": "aria_puglia.geojson",
    "/data/aria_puglia_no2.json": "aria_puglia_no2.json",
    "/data/aria_puglia_pm10.json": "aria_puglia_pm10.json",
    "/data/aria_puglia_pm25.json": "aria_puglia_pm25.json",
    "/data/aria_puglia_o3.json": "aria_puglia_o3.json",
    "/data/aria_puglia_so2.json": "aria_puglia_so2.json",
    "/data/aria_puglia_co.json": "aria_puglia_co.json",
    "/data/aria_puglia_c6h6.json": "aria_puglia_c6h6.json",
    "/data/aria_puglia_ipa.json": "aria_puglia_ipa.json",
    "/data/aria_puglia_h2s.json": "aria_puglia_h2s.json",
    "/data/aria_puglia_blackcarb.json": "aria_puglia_blackcarb.json",
    "/data/mosaico.geojson": "mosaico.geojson",
    "/data/mosaico.json": "mosaico.json",
    "/data/acqua_veneto_pfas.geojson": "acqua_veneto_pfas.geojson",
    "/data/acqua_veneto_pfas.json": "acqua_veneto_pfas.json",
    "/data/acqua_veneto_fiumi.geojson": "acqua_veneto_fiumi.geojson",
    "/data/acqua_veneto_fiumi.json": "acqua_veneto_fiumi.json",
    "/data/acqua_veneto_laghi.geojson": "acqua_veneto_laghi.geojson",
    "/data/acqua_veneto_laghi.json": "acqua_veneto_laghi.json",
    "/data/acqua_fvg_sotterranee.geojson": "acqua_fvg_sotterranee.geojson",
    "/data/acqua_fvg_sotterranee.json": "acqua_fvg_sotterranee.json",
    "/data/acqua_fvg_superficiali.geojson": "acqua_fvg_superficiali.geojson",
    "/data/acqua_fvg_superficiali.json": "acqua_fvg_superficiali.json",
    "/data/acqua_lombardia.geojson": "acqua_lombardia.geojson",
    "/data/acqua_lombardia.json": "acqua_lombardia.json",
    "/data/acqua_puglia_potabile.json": "acqua_puglia_potabile.json",
    "/data/cibo_efsa_chimici.json": "cibo_efsa_chimici.json",
    "/data/cibo_efsa_pesticidi.json": "cibo_efsa_pesticidi.json",
    "/data/basemap/terrain.jpg": "basemap/terrain.jpg",
    "/data/basemap/countries.geojson": "basemap/countries.geojson",
    "/data/basemap/italy_regions.geojson": "basemap/italy_regions.geojson",
    "/data/basemap/lakes.geojson": "basemap/lakes.geojson",
    "/data/basemap/rivers.geojson": "basemap/rivers.geojson",
    "/data/basemap/labels.json": "basemap/labels.json",
    "/data/basemap/sources.json": "basemap/sources.json",
}

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".woff2": "font/woff2",
    ".json": "application/json; charset=utf-8",
    ".geojson": "application/geo+json",
    ".txt": "text/plain; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".pmtiles": "application/vnd.pmtiles",
}

SECURITY_HEADERS = (
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    (
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
        "worker-src 'self' blob:; child-src 'self' blob:; base-uri 'none'; "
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


def _resolve_data_root(data_root: str | Path) -> Path:
    resolved = Path(data_root).resolve(strict=False)
    if "environmental-data-storage" in resolved.parts:
        raise ValueError(
            "data root must not be inside the environmental-data-storage "
            "archive"
        )
    if not resolved.is_dir():
        raise ValueError("data root is missing or is not a directory")
    return resolved


def _resolve_static_root(static_root: str | Path | None) -> Path:
    path = DEFAULT_STATIC_ROOT if static_root is None else Path(static_root)
    resolved = path.resolve(strict=False)
    if "environmental-data-storage" in resolved.parts:
        raise ValueError(
            "static root must not be inside the environmental-data-storage "
            "archive"
        )
    return resolved


def _normalize_public_base_url(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("public base URL must be a string")
    if not value or value != value.strip():
        raise ValueError(
            "public base URL must be non-empty without surrounding whitespace"
        )
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
        raise ValueError("public base URL must not contain control characters")
    if "\\" in value or any(char.isspace() for char in value):
        raise ValueError(
            "public base URL must not contain whitespace or backslashes"
        )
    try:
        parts = urlsplit(value)
    except ValueError as error:
        raise ValueError("public base URL is invalid") from error
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError("public base URL must use http or https")
    if (
        parts.username is not None
        or parts.password is not None
        or "@" in parts.netloc
    ):
        raise ValueError("public base URL must not contain credentials")
    if parts.query or parts.fragment or "?" in value or "#" in value:
        raise ValueError("public base URL must not contain a query or fragment")
    host = parts.hostname
    if not host:
        raise ValueError("public base URL must include a host")
    try:
        port = parts.port
    except ValueError as error:
        raise ValueError("public base URL has an invalid port") from error
    normalized_host = host.lower()
    local_hosts = ("localhost", "127.0.0.1", "::1")
    if scheme == "http" and normalized_host not in local_hosts:
        raise ValueError("public base URL must use https outside localhost")
    path = parts.path
    decoded_path = unquote(path)
    if "\\" in decoded_path or any(
        segment in (".", "..") for segment in decoded_path.split("/")
    ):
        raise ValueError(
            "public base URL path must not contain backslashes or dot segments"
        )
    if not path.startswith("/"):
        path = "/" + path
    if not path.endswith("/"):
        path += "/"
    host_part = (
        f"[{normalized_host}]" if ":" in normalized_host else normalized_host
    )
    netloc = host_part + (f":{port}" if port is not None else "")
    return f"{scheme}://{netloc}{path}"


def _read_asset(
    root: Path, relative: str, max_bytes: int
) -> bytes | None:
    try:
        resolved_root = Path(root).resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not resolved_root.is_dir():
        return None
    if "environmental-data-storage" in resolved_root.parts:
        return None
    relative_path = Path(relative)
    parent = relative_path.parent
    try:
        parent_path = (resolved_root / parent).resolve(strict=False)
    except (OSError, RuntimeError):
        return None
    if (
        parent_path != resolved_root
        and resolved_root not in parent_path.parents
    ):
        return None
    candidate = resolved_root / relative_path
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
        if info.st_size > max_bytes:
            return None
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            data = handle.read(max_bytes + 1)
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
    if len(data) > max_bytes:
        return None
    return data


def _open_asset_fd(
    root: Path, relative: str, max_bytes: int
) -> tuple[int, os.stat_result] | None:
    try:
        resolved_root = Path(root).resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not resolved_root.is_dir():
        return None
    if "environmental-data-storage" in resolved_root.parts:
        return None
    relative_path = Path(relative)
    parent = relative_path.parent
    try:
        parent_path = (resolved_root / parent).resolve(strict=False)
    except (OSError, RuntimeError):
        return None
    if (
        parent_path != resolved_root
        and resolved_root not in parent_path.parents
    ):
        return None
    candidate = resolved_root / relative_path
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        descriptor = os.open(candidate, flags)
    except OSError:
        return None
    try:
        info = os.fstat(descriptor)
    except OSError:
        os.close(descriptor)
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
        os.close(descriptor)
        return None
    return descriptor, info


def _parse_range_header(value: str, size: int) -> tuple[int, int] | None:
    if not isinstance(value, str):
        return None
    match = re.fullmatch(
        r"bytes=(\d*)-(\d*)", value.strip(), re.IGNORECASE
    )
    if match is None:
        return None
    start_text, end_text = match.groups()
    if not start_text and not end_text:
        return None
    try:
        if start_text and end_text:
            start = int(start_text)
            end = int(end_text)
            if start > end or start >= size:
                return None
            return start, min(end, size - 1)
        if start_text:
            start = int(start_text)
            if start >= size:
                return None
            return start, size - 1
        suffix = int(end_text)
        if suffix <= 0 or size <= 0:
            return None
        return max(0, size - suffix), size - 1
    except (ValueError, OverflowError):
        return None


class _CitizenHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "edh-citizen-api"
    sys_version = ""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        # Never log request targets or query strings.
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
        if (
            not raw_path.startswith("/")
            or split.fragment
            or "\\" in raw_path
            or "%" in raw_path
            or "#" in raw_path
            or any(ord(char) < 0x20 or ord(char) == 0x7F for char in raw_path)
        ):
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        if raw_path == APP_CONFIG_ROUTE:
            self._serve_app_config()
            return
        if raw_path == PMTILES_ROUTE:
            self._serve_pmtiles()
            return
        static_relative = STATIC_ROUTES.get(raw_path)
        if static_relative is not None:
            self._serve_asset(
                self.server.static_root,
                static_relative,
                MAX_STATIC_BYTES,
            )
            return
        data_relative = DATA_ROUTES.get(raw_path)
        if data_relative is not None:
            self._serve_asset(
                self.server.data_root,
                data_relative,
                MAX_DATA_BYTES,
            )
            return
        raise _ApiError(404, "not_found", "Risorsa non disponibile.")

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

    def _serve_app_config(self) -> None:
        body = _json_bytes({
            "schema_version": SCHEMA_VERSION,
            "brand": dict(BRAND),
            "public_base_url": self.server.public_base_url,
            "visibility": self.server.visibility,
            "publication_state": self.server.publication_state,
        })
        self._send_bytes(
            200, body, "application/json; charset=utf-8"
        )

    def _serve_asset(
        self, root: Path, relative: str, max_bytes: int
    ) -> None:
        content = _read_asset(root, relative, max_bytes)
        if content is None:
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        content_type = CONTENT_TYPES[Path(relative).suffix]
        self._send_bytes(200, content, content_type)

    def _send_stream(
        self,
        status: int,
        descriptor: int,
        offset: int,
        length: int,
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
            self.send_header("Content-Length", str(length))
            for name, value in SECURITY_HEADERS:
                self.send_header(name, value)
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            if getattr(self, "command", None) == "HEAD" or length == 0:
                return
            os.lseek(descriptor, offset, os.SEEK_SET)
            remaining = length
            while remaining > 0:
                chunk = os.read(
                    descriptor, min(PMTILES_CHUNK_BYTES, remaining)
                )
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)
        except OSError:
            return

    def _serve_pmtiles(self) -> None:
        opened = _open_asset_fd(
            self.server.data_root, PMTILES_RELATIVE, MAX_PMTILES_BYTES
        )
        if opened is None:
            raise _ApiError(404, "not_found", "Risorsa non disponibile.")
        descriptor, info = opened
        try:
            size = int(info.st_size)
            range_headers = self.headers.get_all("Range") or []
            start = 0
            end = size - 1
            status = 200
            extra_headers: list[tuple[str, str]] = [
                ("Accept-Ranges", "bytes")
            ]
            if len(range_headers) > 1:
                raise _ApiError(
                    416,
                    "range_not_satisfiable",
                    "Intervallo non soddisfacibile.",
                    headers=(
                        ("Content-Range", f"bytes */{size}"),
                        ("Accept-Ranges", "bytes"),
                    ),
                )
            if range_headers:
                parsed = _parse_range_header(range_headers[0], size)
                if parsed is None:
                    raise _ApiError(
                        416,
                        "range_not_satisfiable",
                        "Intervallo non soddisfacibile.",
                        headers=(
                            ("Content-Range", f"bytes */{size}"),
                            ("Accept-Ranges", "bytes"),
                        ),
                    )
                start, end = parsed
                status = 206
                extra_headers.append((
                    "Content-Range", f"bytes {start}-{end}/{size}"
                ))
            content_length = 0 if size == 0 else end - start + 1
            self._send_stream(
                status,
                descriptor,
                start,
                content_length,
                CONTENT_TYPES[".pmtiles"],
                headers=tuple(extra_headers),
            )
        finally:
            os.close(descriptor)


class _CitizenHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(
    data_root: str | Path,
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    static_root: str | Path | None = None,
    public_base_url: str | None = None,
) -> ThreadingHTTPServer:
    """Create a deterministic read-only server bound to ``host:port``."""
    resolved_data = _resolve_data_root(data_root)
    resolved_static = _resolve_static_root(static_root)
    raw_public_base_url = (
        public_base_url
        if public_base_url is not None
        else os.environ.get(PUBLIC_BASE_URL_ENV)
    )
    normalized_public_base_url = _normalize_public_base_url(
        raw_public_base_url
    )
    server = _CitizenHTTPServer((host, port), _CitizenHandler)
    server.data_root = resolved_data
    server.static_root = resolved_static
    server.visibility = INTERNAL_VISIBILITY
    server.publication_state = PUBLICATION_STATE
    server.public_base_url = normalized_public_base_url
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Serve the internal read-only citizen prototype API and static "
            "shell."
        )
    )
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8870)
    parser.add_argument("--static-root", type=Path)
    parser.add_argument(
        "--public-base-url",
        help=(
            "Optional future public base URL for share links; defaults to "
            f"{PUBLIC_BASE_URL_ENV} when set, otherwise local origin."
        ),
    )
    args = parser.parse_args(argv)

    try:
        server = create_server(
            args.data,
            args.host,
            args.port,
            static_root=args.static_root,
            public_base_url=args.public_base_url,
        )
    except (OSError, ValueError) as error:
        print(f"edh.citizen_api: {error}", file=sys.stderr)
        return 2

    host, port = server.server_address[:2]
    try:
        sys.stdout.write(
            json.dumps(
                {
                    "host": host,
                    "port": port,
                    "visibility": INTERNAL_VISIBILITY,
                    "publication_state": PUBLICATION_STATE,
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
