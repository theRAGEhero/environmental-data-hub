import http.client
import json
import os
import socket
import threading

import pytest

from edh import citizen_api
from edh.citizen_api import create_server

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
    "worker-src 'self' blob:; child-src 'self' blob:; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)

STATIC_FILES = {
    "index.html": b"<!doctype html><title>Citizen prototype</title>",
    "citizen.css": b"body { color: #111111; }",
    "citizen.js": b'"use strict";\n',
    "favicon.svg": b'<svg xmlns="http://www.w3.org/2000/svg"></svg>',
    "vendor/maplibre-gl.js": b"/* maplibre js fixture */",
    "vendor/maplibre-gl.css": b"/* maplibre css fixture */",
    "fonts/manrope-latin-wght-normal.woff2": b"wOF2-manrope-fixture",
    "fonts/newsreader-latin-wght-normal.woff2": b"wOF2-newsreader-fixture",
}

STATIC_ROUTES = (
    ("/", "index.html", "text/html; charset=utf-8"),
    ("/index.html", "index.html", "text/html; charset=utf-8"),
    ("/citizen.css", "citizen.css", "text/css; charset=utf-8"),
    ("/citizen.js", "citizen.js", "application/javascript; charset=utf-8"),
    ("/favicon.svg", "favicon.svg", "image/svg+xml"),
    (
        "/vendor/maplibre-gl.js",
        "vendor/maplibre-gl.js",
        "application/javascript; charset=utf-8",
    ),
    (
        "/vendor/maplibre-gl.css",
        "vendor/maplibre-gl.css",
        "text/css; charset=utf-8",
    ),
    (
        "/fonts/manrope-latin-wght-normal.woff2",
        "fonts/manrope-latin-wght-normal.woff2",
        "font/woff2",
    ),
    (
        "/fonts/newsreader-latin-wght-normal.woff2",
        "fonts/newsreader-latin-wght-normal.woff2",
        "font/woff2",
    ),
)

DATA_FILES = {
    "meta.json": b'{"schema_version":1,"visibility":"internal_only"}',
    "municipalities.geojson": (
        b'{"type":"FeatureCollection","features":[]}'
    ),
    "stations.geojson": b'{"type":"FeatureCollection","features":[]}',
    "terms.json": b"[]",
    "atlas.json": b'{"dataset_count":127}',
}

DATA_ROUTES = (
    ("/data/meta.json", "meta.json", "application/json; charset=utf-8"),
    (
        "/data/municipalities.geojson",
        "municipalities.geojson",
        "application/geo+json",
    ),
    (
        "/data/stations.geojson",
        "stations.geojson",
        "application/geo+json",
    ),
    ("/data/terms.json", "terms.json", "application/json; charset=utf-8"),
    ("/data/atlas.json", "atlas.json", "application/json; charset=utf-8"),
)


def _write_file(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def _make_roots(tmp_path):
    data_root = tmp_path / "data"
    static_root = tmp_path / "static"
    data_root.mkdir()
    static_root.mkdir()
    for relative, content in STATIC_FILES.items():
        _write_file(static_root, relative, content)
    for relative, content in DATA_FILES.items():
        _write_file(data_root, relative, content)
    return data_root, static_root


@pytest.fixture
def api_server(tmp_path):
    data_root, static_root = _make_roots(tmp_path)
    server = create_server(
        data_root, "127.0.0.1", 0, static_root=static_root
    )
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _request(server, method, path):
    connection = http.client.HTTPConnection(
        "127.0.0.1", server.server_port, timeout=5
    )
    try:
        connection.request(method, path)
        response = connection.getresponse()
        body = response.read()
        headers = {
            key.lower(): value for key, value in response.getheaders()
        }
        return response.status, headers, body
    finally:
        connection.close()


def _raw_request(server, payload):
    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.settimeout(5)
        connection.sendall(payload)
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = connection.recv(65536)
            if not chunk:
                break
            buffer += chunk
        if b"\r\n\r\n" not in buffer:
            return None, {}, buffer
        header, _separator, rest = buffer.partition(b"\r\n\r\n")
        lines = header.split(b"\r\n")
        parts = lines[0].split(b" ", 2)
        status = int(parts[1]) if len(parts) >= 2 else None
        headers = {}
        for line in lines[1:]:
            if b":" in line:
                name, value = line.split(b":", 1)
                headers[name.decode("latin-1").strip().lower()] = (
                    value.decode("latin-1").strip()
                )
        content_length = int(headers.get("content-length", "0"))
        body = rest
        while len(body) < content_length:
            chunk = connection.recv(65536)
            if not chunk:
                break
            body += chunk
        return status, headers, body[:content_length]


def _json(body):
    return json.loads(body.decode("utf-8"))


def _assert_security_headers(headers):
    assert headers["cache-control"] == "no-store"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["content-security-policy"] == CSP


NOT_FOUND = {
    "schema_version": 1,
    "error": {"code": "not_found", "message": "Risorsa non disponibile."},
}


def test_static_routes_mime_headers_and_head(api_server):
    server = api_server
    for url, relative, content_type in STATIC_ROUTES:
        status, headers, body = _request(server, "GET", url)
        assert status == 200, url
        assert headers["content-type"] == content_type
        assert headers["content-length"] == str(len(STATIC_FILES[relative]))
        _assert_security_headers(headers)
        assert body == STATIC_FILES[relative]

        head_status, head_headers, head_body = _request(
            server, "HEAD", url
        )
        assert head_status == 200
        assert head_body == b""
        assert head_headers["content-type"] == content_type
        assert head_headers["content-length"] == str(
            len(STATIC_FILES[relative])
        )
        _assert_security_headers(head_headers)


def test_data_routes_mime_headers_and_head(api_server):
    server = api_server
    for url, relative, content_type in DATA_ROUTES:
        status, headers, body = _request(server, "GET", url)
        assert status == 200, url
        assert headers["content-type"] == content_type
        assert headers["content-length"] == str(len(DATA_FILES[relative]))
        _assert_security_headers(headers)
        assert body == DATA_FILES[relative]

        head_status, head_headers, head_body = _request(
            server, "HEAD", url
        )
        assert head_status == 200
        assert head_body == b""
        assert head_headers["content-type"] == content_type
        assert head_headers["content-length"] == str(
            len(DATA_FILES[relative])
        )
        _assert_security_headers(head_headers)


def test_missing_vendor_and_data_files_return_404(tmp_path):
    data_root, static_root = _make_roots(tmp_path)
    (static_root / "vendor" / "maplibre-gl.js").unlink()
    (data_root / "stations.geojson").unlink()
    server = create_server(
        data_root, "127.0.0.1", 0, static_root=static_root
    )
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        for path in (
            "/vendor/maplibre-gl.js",
            "/data/stations.geojson",
            "/data/unknown.json",
        ):
            status, headers, body = _request(server, "GET", path)
            assert status == 404, path
            assert headers["content-type"] == (
                "application/json; charset=utf-8"
            )
            _assert_security_headers(headers)
            assert _json(body) == NOT_FOUND
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_methods_return_405_with_allow_and_json_error(api_server):
    server = api_server
    for method in (
        "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE",
    ):
        for path in ("/data/meta.json", "/"):
            status, headers, body = _request(server, method, path)
            assert status == 405, (method, path)
            assert headers["allow"] == "GET, HEAD"
            assert headers["content-type"] == (
                "application/json; charset=utf-8"
            )
            _assert_security_headers(headers)
            assert _json(body) == {
                "schema_version": 1,
                "error": {
                    "code": "method_not_allowed",
                    "message": "Metodo non consentito.",
                },
            }


def test_traversal_unknown_and_malformed_requests(api_server):
    server = api_server
    for path in (
        "/nope",
        "/data/",
        "/data",
        "/vendor/",
        "/../etc/passwd",
        "/%2e%2e/etc/passwd",
        "/data/../meta.json",
        "/data/%2e%2e/data/meta.json",
        "/data/meta.json/..",
        "/data/meta.json%00",
        "/citizen.css/../index.html",
        "/index.html/",
        "/nope?secret=should-not-leak",
    ):
        status, headers, body = _request(server, "GET", path)
        assert status == 404, path
        assert headers["content-type"] == (
            "application/json; charset=utf-8"
        )
        _assert_security_headers(headers)
        assert _json(body) == NOT_FOUND
        assert b"secret" not in body.lower()
        assert b"root:" not in body

    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.sendall(
            b"GET //data/meta.json HTTP/1.1\r\n"
            b"Host: 127.0.0.1\r\nConnection: close\r\n\r\n"
        )
        raw = b""
        while True:
            chunk = connection.recv(65536)
            if not chunk:
                break
            raw += chunk
    header, raw_body = raw.split(b"\r\n\r\n", 1)
    assert int(header.split(b" ", 2)[1]) == 404
    assert _json(raw_body) == NOT_FOUND
    assert b"cache-control: no-store" in header.lower()

    for method in ("PROPFIND", "get"):
        status, headers, body = _raw_request(
            server,
            (
                f"{method} /data/meta.json HTTP/1.1\r\n"
                "Host: x\r\nConnection: close\r\n\r\n"
            ).encode("ascii"),
        )
        assert status == 405, method
        assert headers["allow"] == "GET, HEAD"
        assert _json(body)["error"]["code"] == "method_not_allowed"
        assert method.encode("ascii") not in body

    status, headers, body = _raw_request(server, b"GARBAGE\r\n\r\n")
    assert status == 400
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {
            "code": "invalid_request",
            "message": "Richiesta non valida.",
        },
    }
    assert b"GARBAGE" not in body
    assert b"<html" not in body.lower()

    status, headers, body = _raw_request(
        server,
        b"GET / HTTP/9.9\r\nHost: x\r\nConnection: close\r\n\r\n",
    )
    assert status == 505
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    assert _json(body)["error"]["code"] == "invalid_request"
    assert b"HTTP/9.9" not in body


def test_symlinked_files_and_directories_are_rejected(tmp_path):
    data_root, static_root = _make_roots(tmp_path)
    external_file = tmp_path / "secret.txt"
    external_file.write_bytes(b"TOP-SECRET")
    try:
        (static_root / "citizen.js").unlink()
        os.symlink(external_file, static_root / "citizen.js")
        (data_root / "meta.json").unlink()
        os.symlink(external_file, data_root / "meta.json")
        external_dir = tmp_path / "external-vendor"
        external_dir.mkdir()
        (external_dir / "maplibre-gl.js").write_bytes(b"OUTSIDE")
        (static_root / "vendor" / "maplibre-gl.js").unlink()
        (static_root / "vendor" / "maplibre-gl.css").unlink()
        (static_root / "vendor").rmdir()
        os.symlink(external_dir, static_root / "vendor")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available in this environment")

    server = create_server(
        data_root, "127.0.0.1", 0, static_root=static_root
    )
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        for path in (
            "/citizen.js",
            "/data/meta.json",
            "/vendor/maplibre-gl.js",
        ):
            status, headers, body = _request(server, "GET", path)
            assert status == 404, path
            _assert_security_headers(headers)
            assert _json(body) == NOT_FOUND
            assert b"TOP-SECRET" not in body
            assert b"OUTSIDE" not in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_asset_size_bounds_are_enforced(tmp_path, monkeypatch):
    data_root, static_root = _make_roots(tmp_path)
    server = create_server(
        data_root, "127.0.0.1", 0, static_root=static_root
    )
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        monkeypatch.setattr(citizen_api, "MAX_DATA_BYTES", 8)
        monkeypatch.setattr(citizen_api, "MAX_STATIC_BYTES", 8)
        for path in ("/data/meta.json", "/citizen.js"):
            status, headers, body = _request(server, "GET", path)
            assert status == 404, path
            _assert_security_headers(headers)
            assert _json(body) == NOT_FOUND
        # A short asset under the same bounded limit remains served.
        _write_file(static_root, "favicon.svg", b"<svg/>")
        status, _headers, body = _request(server, "GET", "/favicon.svg")
        assert status == 200
        assert body == b"<svg/>"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_create_server_validates_roots_and_default_static_root(tmp_path):
    with pytest.raises(ValueError):
        create_server(tmp_path / "missing", "127.0.0.1", 0)

    archive_data = tmp_path / "environmental-data-storage" / "data"
    archive_data.mkdir(parents=True)
    with pytest.raises(ValueError):
        create_server(archive_data, "127.0.0.1", 0)

    data_root, static_root = _make_roots(tmp_path)
    archive_static = (
        tmp_path / "environmental-data-storage" / "static"
    )
    archive_static.mkdir(parents=True)
    with pytest.raises(ValueError):
        create_server(
            data_root, "127.0.0.1", 0, static_root=archive_static
        )

    server = create_server(data_root, "127.0.0.1", 0)
    try:
        assert server.data_root == data_root.resolve()
        assert server.static_root == citizen_api.DEFAULT_STATIC_ROOT.resolve()
        assert server.visibility == "internal_only"
        assert server.publication_state == "withheld"
    finally:
        server.server_close()
