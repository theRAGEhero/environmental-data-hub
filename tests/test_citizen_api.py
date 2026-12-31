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
    "tokens.css": b":root { --ink: #111111; }",
    "citizen.css": b"body { color: #111111; }",
    "responsive.css": b"@media (max-width: 760px) { body { margin: 0; } }",
    "content.js": b'"use strict";\n',
    "charts.js": b'"use strict";\n',
    "cartography.js": b'"use strict";\n',
    "share-card.js": b'"use strict";\n',
    "citizen.js": b'"use strict";\n',
    "assets/cosacicirconda-symbol.png": b"\x89PNG\r\n\x1a\nsymbol-fixture",
    "assets/favicon-32.png": b"\x89PNG\r\n\x1a\nfavicon-32-fixture",
    "assets/apple-touch-icon.png": b"\x89PNG\r\n\x1a\napple-touch-icon-fixture",
    "assets/icon-192.png": b"\x89PNG\r\n\x1a\nicon-192-fixture",
    "assets/icon-512.png": b"\x89PNG\r\n\x1a\nicon-512-fixture",
    "assets/icon-maskable-512.png": b"\x89PNG\r\n\x1a\nicon-maskable-fixture",
    "manifest.webmanifest": b'{"name":"CosaCiCirconda.it"}',
    "vendor/maplibre-gl.js": b"/* maplibre js fixture */",
    "vendor/maplibre-gl.css": b"/* maplibre css fixture */",
    "vendor/pmtiles.js": b"/* pmtiles js fixture */",
    "vendor/pmtiles.LICENSE.txt": b"BSD-3-Clause fixture license",
    "fonts/manrope-latin-wght-normal.woff2": b"wOF2-manrope-fixture",
    "fonts/newsreader-latin-wght-normal.woff2": b"wOF2-newsreader-fixture",
}

STATIC_ROUTES = (
    ("/", "index.html", "text/html; charset=utf-8"),
    ("/index.html", "index.html", "text/html; charset=utf-8"),
    ("/tokens.css", "tokens.css", "text/css; charset=utf-8"),
    ("/citizen.css", "citizen.css", "text/css; charset=utf-8"),
    ("/responsive.css", "responsive.css", "text/css; charset=utf-8"),
    ("/content.js", "content.js", "application/javascript; charset=utf-8"),
    ("/charts.js", "charts.js", "application/javascript; charset=utf-8"),
    (
        "/cartography.js",
        "cartography.js",
        "application/javascript; charset=utf-8",
    ),
    (
        "/share-card.js",
        "share-card.js",
        "application/javascript; charset=utf-8",
    ),
    ("/citizen.js", "citizen.js", "application/javascript; charset=utf-8"),
    (
        "/assets/cosacicirconda-symbol.png",
        "assets/cosacicirconda-symbol.png",
        "image/png",
    ),
    (
        "/assets/favicon-32.png",
        "assets/favicon-32.png",
        "image/png",
    ),
    (
        "/assets/apple-touch-icon.png",
        "assets/apple-touch-icon.png",
        "image/png",
    ),
    (
        "/assets/icon-192.png",
        "assets/icon-192.png",
        "image/png",
    ),
    (
        "/assets/icon-512.png",
        "assets/icon-512.png",
        "image/png",
    ),
    (
        "/assets/icon-maskable-512.png",
        "assets/icon-maskable-512.png",
        "image/png",
    ),
    (
        "/manifest.webmanifest",
        "manifest.webmanifest",
        "application/manifest+json; charset=utf-8",
    ),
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
        "/vendor/pmtiles.js",
        "vendor/pmtiles.js",
        "application/javascript; charset=utf-8",
    ),
    (
        "/vendor/pmtiles.LICENSE.txt",
        "vendor/pmtiles.LICENSE.txt",
        "text/plain; charset=utf-8",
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
PMTILES_BYTES = b"PMTiles" + bytes(range(256))

_JSON_DATA_FILES = (
    "aria_eea_no2.json",
    "aria_eea_pm10.json",
    "aria_eea_pm25.json",
    "aria_eea_o3.json",
    "aria_eea_so2.json",
    "aria_eea_co.json",
    "aria_eea_c6h6.json",
    "aria_fvg_no2.json",
    "aria_fvg_pm10.json",
    "aria_puglia_no2.json",
    "aria_puglia_pm10.json",
    "aria_puglia_pm25.json",
    "aria_puglia_o3.json",
    "aria_puglia_so2.json",
    "aria_puglia_co.json",
    "aria_puglia_c6h6.json",
    "aria_puglia_ipa.json",
    "aria_puglia_h2s.json",
    "aria_puglia_blackcarb.json",
    "mosaico.json",
    "acqua_veneto_pfas.json",
    "acqua_veneto_fiumi.json",
    "acqua_veneto_laghi.json",
    "acqua_fvg_sotterranee.json",
    "acqua_fvg_superficiali.json",
    "acqua_lombardia.json",
    "acqua_puglia_potabile.json",
    "cibo_efsa_chimici.json",
    "cibo_efsa_pesticidi.json",
    "basemap/labels.json",
    "basemap/sources.json",
)

_GEOJSON_DATA_FILES = (
    "aria_eea.geojson",
    "aria_fvg.geojson",
    "aria_puglia.geojson",
    "mosaico.geojson",
    "acqua_veneto_pfas.geojson",
    "acqua_veneto_fiumi.geojson",
    "acqua_veneto_laghi.geojson",
    "acqua_fvg_sotterranee.geojson",
    "acqua_fvg_superficiali.geojson",
    "acqua_lombardia.geojson",
    "basemap/countries.geojson",
    "basemap/italy_regions.geojson",
    "basemap/lakes.geojson",
    "basemap/rivers.geojson",
)

for _name in _JSON_DATA_FILES:
    DATA_FILES[_name] = b'{"schema_version":1}'
for _name in _GEOJSON_DATA_FILES:
    DATA_FILES[_name] = b'{"type":"FeatureCollection","features":[]}'
DATA_FILES["basemap/terrain.jpg"] = b"\xff\xd8\xff\xe0fixture\xff\xd9"
DATA_FILES["basemap/italy.pmtiles"] = PMTILES_BYTES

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

for _name in _JSON_DATA_FILES:
    DATA_ROUTES += ((f"/data/{_name}", _name, "application/json; charset=utf-8"),)
for _name in _GEOJSON_DATA_FILES:
    DATA_ROUTES += ((f"/data/{_name}", _name, "application/geo+json"),)
DATA_ROUTES += ((
    "/data/basemap/terrain.jpg",
    "basemap/terrain.jpg",
    "image/jpeg",
),)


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
def api_server(tmp_path, monkeypatch):
    monkeypatch.delenv(citizen_api.PUBLIC_BASE_URL_ENV, raising=False)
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


def _request(server, method, path, headers=None):
    connection = http.client.HTTPConnection(
        "127.0.0.1", server.server_port, timeout=5
    )
    try:
        connection.request(method, path, headers=headers or {})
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


def test_static_routes_exact_allowlist_and_png_content_type():
    assert citizen_api.STATIC_ROUTES == {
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
        "/assets/cosacicirconda-symbol.png": (
            "assets/cosacicirconda-symbol.png"
        ),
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
    assert "/favicon.svg" not in citizen_api.STATIC_ROUTES
    assert citizen_api.CONTENT_TYPES[".png"] == "image/png"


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


def test_data_routes_cover_exact_v2_contract_without_listing(api_server):
    server = api_server
    expected = {
        "/data/meta.json",
        "/data/municipalities.geojson",
        "/data/stations.geojson",
        "/data/terms.json",
        "/data/atlas.json",
        "/data/aria_eea.geojson",
        "/data/aria_eea_no2.json",
        "/data/aria_eea_pm10.json",
        "/data/aria_eea_pm25.json",
        "/data/aria_eea_o3.json",
        "/data/aria_eea_so2.json",
        "/data/aria_eea_co.json",
        "/data/aria_eea_c6h6.json",
        "/data/aria_fvg.geojson",
        "/data/aria_fvg_no2.json",
        "/data/aria_fvg_pm10.json",
        "/data/aria_puglia.geojson",
        "/data/aria_puglia_no2.json",
        "/data/aria_puglia_pm10.json",
        "/data/aria_puglia_pm25.json",
        "/data/aria_puglia_o3.json",
        "/data/aria_puglia_so2.json",
        "/data/aria_puglia_co.json",
        "/data/aria_puglia_c6h6.json",
        "/data/aria_puglia_ipa.json",
        "/data/aria_puglia_h2s.json",
        "/data/aria_puglia_blackcarb.json",
        "/data/mosaico.geojson",
        "/data/mosaico.json",
        "/data/acqua_veneto_pfas.geojson",
        "/data/acqua_veneto_pfas.json",
        "/data/acqua_veneto_fiumi.geojson",
        "/data/acqua_veneto_fiumi.json",
        "/data/acqua_veneto_laghi.geojson",
        "/data/acqua_veneto_laghi.json",
        "/data/acqua_fvg_sotterranee.geojson",
        "/data/acqua_fvg_sotterranee.json",
        "/data/acqua_fvg_superficiali.geojson",
        "/data/acqua_fvg_superficiali.json",
        "/data/acqua_lombardia.geojson",
        "/data/acqua_lombardia.json",
        "/data/acqua_puglia_potabile.json",
        "/data/cibo_efsa_chimici.json",
        "/data/cibo_efsa_pesticidi.json",
        "/data/basemap/terrain.jpg",
        "/data/basemap/countries.geojson",
        "/data/basemap/italy_regions.geojson",
        "/data/basemap/lakes.geojson",
        "/data/basemap/rivers.geojson",
        "/data/basemap/labels.json",
        "/data/basemap/sources.json",
    }
    assert set(citizen_api.DATA_ROUTES) == expected
    assert citizen_api.PMTILES_ROUTE == "/data/basemap/italy.pmtiles"
    assert citizen_api.PMTILES_ROUTE not in citizen_api.DATA_ROUTES
    assert citizen_api.CONTENT_TYPES[".jpg"] == "image/jpeg"
    assert citizen_api.CONTENT_TYPES[".webmanifest"] == (
        "application/manifest+json; charset=utf-8"
    )
    assert citizen_api.CONTENT_TYPES[".pmtiles"] == (
        "application/vnd.pmtiles"
    )
    for url in sorted(expected):
        status, headers, body = _request(server, "GET", url)
        assert status == 200, url
        _assert_security_headers(headers)
        assert body == DATA_FILES[citizen_api.DATA_ROUTES[url]]
    status, headers, body = _request(
        server, "GET", citizen_api.PMTILES_ROUTE
    )
    assert status == 200
    assert headers["content-type"] == "application/vnd.pmtiles"
    assert headers["accept-ranges"] == "bytes"
    assert body == PMTILES_BYTES
    _assert_security_headers(headers)
    for path in (
        "/data/basemap/",
        "/data/basemap",
        "/data/basemap/nope",
        "/data/basemap/italy.pmtiles/",
        "/data/basemap/../basemap/italy.pmtiles",
    ):
        status, headers, body = _request(server, "GET", path)
        assert status == 404, path
        _assert_security_headers(headers)
        assert _json(body) == NOT_FOUND


def test_missing_vendor_and_data_files_return_404(tmp_path):
    data_root, static_root = _make_roots(tmp_path)
    (static_root / "vendor" / "maplibre-gl.js").unlink()
    (static_root / "assets" / "favicon-32.png").unlink()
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
            "/assets/favicon-32.png",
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
        "/assets/",
        "/assets",
        "/assets/other.png",
        "/assets/favicon.svg",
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
        (static_root / "assets" / "favicon-32.png").unlink()
        os.symlink(external_file, static_root / "assets" / "favicon-32.png")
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
            "/assets/favicon-32.png",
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
        _write_file(static_root, "assets/favicon-32.png", b"PNG!")
        status, _headers, body = _request(
            server, "GET", "/assets/favicon-32.png"
        )
        assert status == 200
        assert body == b"PNG!"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_pmtiles_route_full_range_and_head(api_server):
    server = api_server
    size = len(PMTILES_BYTES)
    status, headers, body = _request(
        server, "GET", "/data/basemap/italy.pmtiles"
    )
    assert status == 200
    assert headers["content-type"] == "application/vnd.pmtiles"
    assert headers["content-length"] == str(size)
    assert headers["accept-ranges"] == "bytes"
    assert "content-encoding" not in headers
    _assert_security_headers(headers)
    assert body == PMTILES_BYTES

    status, headers, body = _request(
        server, "HEAD", "/data/basemap/italy.pmtiles"
    )
    assert status == 200
    assert body == b""
    assert headers["content-type"] == "application/vnd.pmtiles"
    assert headers["content-length"] == str(size)
    assert headers["accept-ranges"] == "bytes"
    assert "content-encoding" not in headers
    _assert_security_headers(headers)

    cases = (
        ("bytes=0-9", 0, 9),
        ("bytes=10-", 10, size - 1),
        ("bytes=-5", size - 5, size - 1),
        ("bytes=0-999999", 0, size - 1),
    )
    for range_value, expected_start, expected_end in cases:
        status, headers, body = _request(
            server,
            "GET",
            "/data/basemap/italy.pmtiles",
            {"Range": range_value},
        )
        assert status == 206, range_value
        assert headers["content-type"] == "application/vnd.pmtiles"
        assert headers["accept-ranges"] == "bytes"
        assert "content-encoding" not in headers
        assert headers["content-range"] == (
            f"bytes {expected_start}-{expected_end}/{size}"
        )
        expected_body = PMTILES_BYTES[
            expected_start:expected_end + 1
        ]
        assert headers["content-length"] == str(len(expected_body))
        assert body == expected_body
        _assert_security_headers(headers)

        head_status, head_headers, head_body = _request(
            server,
            "HEAD",
            "/data/basemap/italy.pmtiles",
            {"Range": range_value},
        )
        assert head_status == 206, range_value
        assert head_body == b""
        assert head_headers["content-range"] == headers["content-range"]
        assert head_headers["content-length"] == str(len(expected_body))
        assert head_headers["accept-ranges"] == "bytes"
        _assert_security_headers(head_headers)


def test_pmtiles_range_unsatisfiable_and_invalid_return_416(api_server):
    server = api_server
    size = len(PMTILES_BYTES)
    expected_error = {
        "schema_version": 1,
        "error": {
            "code": "range_not_satisfiable",
            "message": "Intervallo non soddisfacibile.",
        },
    }
    for range_value in (
        f"bytes={size}-",
        f"bytes={size}-{size + 10}",
        "bytes=5-2",
        "bytes=-0",
        "bytes=abc",
        "bytes=0-1,2-3",
        "bytes=",
        "items=0-1",
    ):
        status, headers, body = _request(
            server,
            "GET",
            "/data/basemap/italy.pmtiles",
            {"Range": range_value},
        )
        assert status == 416, range_value
        assert headers["content-range"] == f"bytes */{size}"
        assert headers["accept-ranges"] == "bytes"
        assert headers["content-type"] == (
            "application/json; charset=utf-8"
        )
        _assert_security_headers(headers)
        assert _json(body) == expected_error


def test_pmtiles_methods_missing_symlink_and_non_regular(api_server):
    server = api_server
    for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"):
        status, headers, body = _request(
            server, method, "/data/basemap/italy.pmtiles"
        )
        assert status == 405, method
        assert headers["allow"] == "GET, HEAD"
        assert headers["content-type"] == (
            "application/json; charset=utf-8"
        )
        _assert_security_headers(headers)
        assert _json(body)["error"]["code"] == "method_not_allowed"


def test_pmtiles_missing_symlink_directory_and_size_bound(tmp_path, monkeypatch):
    data_root, static_root = _make_roots(tmp_path)
    pmtiles_path = data_root / "basemap" / "italy.pmtiles"
    pmtiles_path.unlink()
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
        for method in ("GET", "HEAD"):
            status, headers, body = _request(
                server, method, "/data/basemap/italy.pmtiles"
            )
            assert status == 404, method
            _assert_security_headers(headers)
            if method == "GET":
                assert _json(body) == NOT_FOUND
            else:
                assert body == b""
        for path in (
            "/data/basemap/",
            "/data/basemap",
            "/data/basemap/other.pmtiles",
        ):
            status, headers, body = _request(server, "GET", path)
            assert status == 404, path
            assert _json(body) == NOT_FOUND
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    external = tmp_path / "external.pmtiles"
    external.write_bytes(PMTILES_BYTES)
    try:
        os.symlink(external, pmtiles_path)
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
        status, headers, body = _request(
            server, "GET", "/data/basemap/italy.pmtiles"
        )
        assert status == 404
        _assert_security_headers(headers)
        assert _json(body) == NOT_FOUND
        assert PMTILES_BYTES not in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    pmtiles_path.unlink()
    pmtiles_path.mkdir()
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
        status, headers, body = _request(
            server, "GET", "/data/basemap/italy.pmtiles"
        )
        assert status == 404
        assert _json(body) == NOT_FOUND
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    pmtiles_path.rmdir()
    pmtiles_path.write_bytes(PMTILES_BYTES)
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
        monkeypatch.setattr(
            citizen_api, "MAX_PMTILES_BYTES", len(PMTILES_BYTES) - 1
        )
        status, headers, body = _request(
            server, "GET", "/data/basemap/italy.pmtiles"
        )
        assert status == 404
        assert _json(body) == NOT_FOUND
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_create_server_validates_roots_and_default_static_root(
    tmp_path, monkeypatch
):
    monkeypatch.delenv(citizen_api.PUBLIC_BASE_URL_ENV, raising=False)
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
        assert server.public_base_url is None
    finally:
        server.server_close()


def _start_server(server):
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    return thread


def _stop_server(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _expected_app_config(public_base_url=None):
    return {
        "schema_version": 1,
        "brand": {
            "display_name": "CosaCiCirconda.it",
            "domain": "cosacicirconda.it",
            "tagline": "Cosa respiriamo. Cosa beviamo. Cosa mangiamo.",
            "description": "Esplora l'ambiente italiano attraverso i dati.",
            "attribution": "Powered by Environmental Data Hub",
        },
        "public_base_url": public_base_url,
        "visibility": "internal_only",
        "publication_state": "withheld",
    }


def test_app_config_endpoint_default_identity_and_headers(
    api_server, monkeypatch
):
    monkeypatch.delenv(citizen_api.PUBLIC_BASE_URL_ENV, raising=False)
    server = api_server
    status, headers, body = _request(server, "GET", "/app-config.json")
    assert status == 200
    assert headers["content-type"] == "application/json; charset=utf-8"
    assert headers["content-length"] == str(len(body))
    _assert_security_headers(headers)
    assert _json(body) == _expected_app_config(None)
    assert body == (
        b'{"brand":{"attribution":"Powered by Environmental Data Hub",'
        b'"description":"Esplora l\'ambiente italiano attraverso i dati.",'
        b'"display_name":"CosaCiCirconda.it",'
        b'"domain":"cosacicirconda.it",'
        b'"tagline":"Cosa respiriamo. Cosa beviamo. Cosa mangiamo."},'
        b'"public_base_url":null,"publication_state":"withheld",'
        b'"schema_version":1,"visibility":"internal_only"}'
    )

    head_status, head_headers, head_body = _request(
        server, "HEAD", "/app-config.json"
    )
    assert head_status == 200
    assert head_body == b""
    assert head_headers["content-type"] == (
        "application/json; charset=utf-8"
    )
    assert head_headers["content-length"] == str(len(body))
    _assert_security_headers(head_headers)

    for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"):
        method_status, method_headers, method_body = _request(
            server, method, "/app-config.json"
        )
        assert method_status == 405, method
        assert method_headers["allow"] == "GET, HEAD"
        assert _json(method_body)["error"]["code"] == "method_not_allowed"


@pytest.mark.parametrize(
    ("raw_url", "expected"),
    (
        ("https://cosacicirconda.it", "https://cosacicirconda.it/"),
        ("https://cosacicirconda.it/", "https://cosacicirconda.it/"),
        (
            "https://cosacicirconda.it/anteprima",
            "https://cosacicirconda.it/anteprima/",
        ),
        ("HTTPS://CosaCiCirconda.IT/Path", "https://cosacicirconda.it/Path/"),
        (
            "http://localhost:8870",
            "http://localhost:8870/",
        ),
        (
            "http://127.0.0.1:8870/base",
            "http://127.0.0.1:8870/base/",
        ),
        ("http://[::1]:8870", "http://[::1]:8870/"),
    ),
)
def test_public_base_url_normalization_accepted(raw_url, expected):
    assert citizen_api._normalize_public_base_url(raw_url) == expected


@pytest.mark.parametrize(
    "raw_url",
    (
        "",
        "   ",
        "ftp://cosacicirconda.it/",
        "javascript:alert(1)",
        "http://cosacicirconda.it/",
        "https://",
        "https:///path",
        "https://user:pass@cosacicirconda.it/",
        "https://user@cosacicirconda.it/",
        "https://cosacicirconda.it/?x=1",
        "https://cosacicirconda.it/?",
        "https://cosacicirconda.it/#frag",
        "https://cosacicirconda.it/#",
        "https://cosacicirconda.it/a/../b",
        "https://cosacicirconda.it/a/./b",
        "https://cosacicirconda.it/%2e%2e/b",
        "https://cosacicirconda.it/a\\b",
        "https://cosacicirconda.it/a b",
        " https://cosacicirconda.it/",
        "https://cosacicirconda.it/\n",
        "https://cosacicirconda.it/\x00",
        "https://cosacicirconda.it:bad/",
        "https://cosacicirconda.it//../",
    ),
)
def test_public_base_url_normalization_rejects_invalid(raw_url):
    with pytest.raises(ValueError):
        citizen_api._normalize_public_base_url(raw_url)


def test_app_config_custom_url_and_env_var(tmp_path, monkeypatch):
    data_root, static_root = _make_roots(tmp_path)
    monkeypatch.delenv(citizen_api.PUBLIC_BASE_URL_ENV, raising=False)
    server = create_server(
        data_root,
        "127.0.0.1",
        0,
        static_root=static_root,
        public_base_url="https://cosacicirconda.it/anteprima",
    )
    assert server.public_base_url == "https://cosacicirconda.it/anteprima/"
    assert server.visibility == "internal_only"
    assert server.publication_state == "withheld"
    thread = _start_server(server)
    try:
        status, headers, body = _request(
            server, "GET", "/app-config.json"
        )
        assert status == 200
        _assert_security_headers(headers)
        assert _json(body) == _expected_app_config(
            "https://cosacicirconda.it/anteprima/"
        )
    finally:
        _stop_server(server, thread)

    monkeypatch.setenv(
        citizen_api.PUBLIC_BASE_URL_ENV,
        "https://cosacicirconda.it/",
    )
    env_server = create_server(
        data_root, "127.0.0.1", 0, static_root=static_root
    )
    assert env_server.public_base_url == "https://cosacicirconda.it/"
    assert env_server.visibility == "internal_only"
    assert env_server.publication_state == "withheld"
    thread = _start_server(env_server)
    try:
        status, headers, body = _request(
            env_server, "GET", "/app-config.json"
        )
        assert status == 200
        _assert_security_headers(headers)
        assert _json(body) == _expected_app_config(
            "https://cosacicirconda.it/"
        )
    finally:
        _stop_server(env_server, thread)

    override_server = create_server(
        data_root,
        "127.0.0.1",
        0,
        static_root=static_root,
        public_base_url="http://localhost:9000",
    )
    try:
        assert override_server.public_base_url == "http://localhost:9000/"
    finally:
        override_server.server_close()


def test_create_server_rejects_invalid_public_base_url_and_main_exits_2(
    tmp_path, monkeypatch, capsys
):
    data_root, static_root = _make_roots(tmp_path)
    monkeypatch.delenv(citizen_api.PUBLIC_BASE_URL_ENV, raising=False)
    for bad_url in (
        "http://cosacicirconda.it/",
        "ftp://cosacicirconda.it/",
        "https://user@cosacicirconda.it/",
        "https://cosacicirconda.it/?x=1",
        "https://cosacicirconda.it/a/../b",
    ):
        with pytest.raises(ValueError):
            create_server(
                data_root,
                "127.0.0.1",
                0,
                static_root=static_root,
                public_base_url=bad_url,
            )
    monkeypatch.setenv(
        citizen_api.PUBLIC_BASE_URL_ENV, "http://example.org/"
    )
    with pytest.raises(ValueError):
        create_server(
            data_root, "127.0.0.1", 0, static_root=static_root
        )

    exit_code = citizen_api.main([
        "--data",
        str(data_root),
        "--port",
        "0",
        "--static-root",
        str(static_root),
        "--public-base-url",
        "http://cosacicirconda.it/",
    ])
    assert exit_code == 2
    captured = capsys.readouterr()
    assert "https" in captured.err.lower()
