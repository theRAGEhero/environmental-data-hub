import base64
import hashlib
import http.client
import json
import os
import shutil
import socket
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import pytest

from test_grins_build import make_inputs
from edh import grins_build
from edh.grins_api import create_server
from edh.grins_query import GrinsQuery, GrinsQueryError

CSP = (
    "default-src 'self'; style-src 'self'; img-src 'self' data:; "
    "script-src 'self'; connect-src 'self'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    inputs, pin, _payloads = make_inputs(tmp_path, monkeypatch)
    result = grins_build.build_grins(inputs, pin, tmp_path / "built")
    return result.version_dir


@pytest.fixture
def api_server(bundle):
    server = create_server(bundle, "127.0.0.1", 0)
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
        headers = {key.lower(): value for key, value in response.getheaders()}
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


def _forge_cursor(*, release, kind, filter_value, limit, offset):
    payload = {
        "v": 1,
        "release": release,
        "kind": kind,
        "filter": filter_value,
        "limit": limit,
        "offset": offset,
    }
    canonical = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    payload["integrity"] = hashlib.sha256(
        b"edh-grins-cursor-v1:" + canonical
    ).hexdigest()[:32]
    raw = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def test_endpoints_envelopes_and_pagination(api_server, bundle):
    server = api_server
    release = bundle.name
    assert isinstance(server, ThreadingHTTPServer)
    assert server.product_release == release
    assert server.query.product_release == release
    assert server.grins_release == "zenodo-17605148"

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations?q=roma"
    )
    assert status == 200
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    payload = _json(body)
    assert set(payload) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert payload["schema_version"] == 1
    assert payload["product_release"] == release
    assert payload["data"] == {
        "items": server.query.search_stations(q="roma")["items"],
        "total": 2,
        "limit": 50,
        "query": "roma",
    }
    assert [item["station_code"] for item in payload["data"]["items"]] == [
        "001ST", "ST003"
    ]
    for query_code in ("058091", "58091"):
        status, headers, body = _request(
            server,
            "GET",
            f"/v1/releases/{release}/stations?q={query_code}",
        )
        assert status == 200
        assert [item["station_code"] for item in _json(body)["data"]["items"]] == [
            "001ST", "ST003"
        ]
    assert len(payload["provenance"]) == 7
    assert payload["limitations"] == server.query.limitations()

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations?limit=2"
    )
    assert status == 200
    page1 = _json(body)
    assert "next_cursor" in page1
    assert [item["station_code"] for item in page1["data"]["items"]] == [
        "0001", "001ST"
    ]
    cursor = quote(page1["next_cursor"], safe="")
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/stations?limit=2&cursor={cursor}",
    )
    assert status == 200
    page2 = _json(body)
    assert [item["station_code"] for item in page2["data"]["items"]] == [
        "ST002", "ST003"
    ]

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations/summary"
    )
    assert status == 200
    summary = _json(body)
    assert set(summary) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert summary["data"] == server.query.station_summary()
    assert "next_cursor" not in summary

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations/001ST"
    )
    assert status == 200
    profile = _json(body)
    assert profile["data"] == server.query.station_profile("001ST")
    assert "next_cursor" not in profile
    assert "not observation coverage" in json.dumps(profile).lower()

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations/001ST/variables"
    )
    assert status == 200
    variables = _json(body)
    assert set(variables["data"]) == {"items", "total", "limit", "family"}
    assert variables["data"]["total"] == 57
    assert variables["data"]["limit"] == 50
    assert variables["data"]["family"] is None
    assert len(variables["data"]["items"]) == 50
    assert "next_cursor" in variables
    variables_cursor = quote(variables["next_cursor"], safe="")
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/stations/001ST/variables"
        f"?cursor={variables_cursor}",
    )
    assert status == 200
    variables2 = _json(body)
    assert [item["column_ordinal"] for item in variables2["data"]["items"]] == list(
        range(51, 58)
    )
    assert "next_cursor" not in variables2

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/stations/001ST/variables"
        "?family=climate_covariate",
    )
    assert status == 200
    climate = _json(body)
    assert climate["data"]["total"] == 9
    assert climate["data"]["family"] == "climate_covariate"
    assert "next_cursor" not in climate


def test_head_methods_errors_404_400_405_and_raw_socket(api_server, bundle):
    server = api_server
    release = bundle.name
    path = f"/v1/releases/{release}/stations?limit=2"
    get_status, get_headers, get_body = _request(server, "GET", path)
    head_status, head_headers, head_body = _request(server, "HEAD", path)
    assert head_status == get_status == 200
    assert head_body == b""
    assert head_headers["content-length"] == str(len(get_body))
    for key in (
        "content-type",
        "cache-control",
        "x-content-type-options",
        "referrer-policy",
        "content-security-policy",
    ):
        assert head_headers[key] == get_headers[key]

    for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"):
        status, headers, body = _request(server, method, path)
        assert status == 405
        assert headers["allow"] == "GET, HEAD"
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        assert _json(body) == {
            "schema_version": 1,
            "error": {
                "code": "method_not_allowed",
                "message": "Metodo non consentito.",
            },
        }

    not_found = {
        "schema_version": 1,
        "error": {"code": "not_found", "message": "Risorsa non disponibile."},
    }
    for path_404 in (
        "/nope",
        "/v1/releases/other/municipalities",
        f"/v1/releases/{release}/stations/NOPE",
        f"/v1/releases/{release}/stations/NOPE/variables",
        f"/v1/releases/{release}/stations/",
        f"/v1/releases/{release}/stations/summary/extra",
        "/nope?secret=hidden",
    ):
        status, headers, body = _request(server, "GET", path_404)
        assert status == 404
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        assert _json(body) == not_found
        assert "secret" not in body.decode("utf-8")

    bad_queries = (
        f"/v1/releases/{release}/stations?unknown=1",
        f"/v1/releases/{release}/stations?limit=0",
        f"/v1/releases/{release}/stations?limit=101",
        f"/v1/releases/{release}/stations?limit=abc",
        f"/v1/releases/{release}/stations?q=a&q=b",
        f"/v1/releases/{release}/stations?q={'x' * 201}",
        f"/v1/releases/{release}/stations/001ST?x=1",
        f"/v1/releases/{release}/stations/summary?x=1",
        f"/v1/releases/{release}/stations/001ST/variables?family=other",
        f"/v1/releases/{release}/stations/001ST/variables?family=",
        f"/v1/releases/{release}/stations/001ST/variables?x=1",
    )
    for path_400 in bad_queries:
        status, headers, body = _request(server, "GET", path_400)
        assert status == 400, path_400
        _assert_security_headers(headers)
        assert _json(body)["error"]["code"] == "invalid_query"

    for path_bad_code in (
        f"/v1/releases/{release}/stations/bad!code",
        f"/v1/releases/{release}/stations/bad!code/variables",
        f"/v1/releases/{release}/stations/summary/variables",
    ):
        status, headers, body = _request(server, "GET", path_bad_code)
        assert status == 400
        assert _json(body)["error"]["code"] == "invalid_code"
    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations/summary"
    )
    assert status == 200
    assert _json(body)["data"]["station_count"] == 6

    variable_page = server.query.station_variables("001ST", limit=10)
    variables_cursor = variable_page["next_cursor"]
    bad_cursors = (
        f"/v1/releases/{release}/stations?cursor=bad",
        f"/v1/releases/{release}/stations?limit=10&cursor="
        + quote(variables_cursor, safe=""),
        f"/v1/releases/{release}/stations/001ST/variables?limit=10"
        f"&family=climate_covariate&cursor={quote(variables_cursor, safe='')}",
        f"/v1/releases/{release}/stations/001ST/variables?limit=20"
        f"&cursor={quote(variables_cursor, safe='')}",
    )
    for path_bad_cursor in bad_cursors:
        status, headers, body = _request(server, "GET", path_bad_cursor)
        assert status == 400
        assert _json(body)["error"]["code"] == "invalid_cursor"

    forged = _forge_cursor(
        release=release,
        kind="station_search",
        filter_value="",
        limit=50,
        offset=10**30,
    )
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/stations?cursor=" + quote(forged, safe=""),
    )
    assert status == 400
    assert _json(body)["error"]["code"] == "invalid_cursor"

    for method in ("PROPFIND", "get"):
        status, headers, body = _raw_request(
            server,
            (
                f"{method} /v1/releases/{release}/stations HTTP/1.1\r\n"
                "Host: x\r\nConnection: close\r\n\r\n"
            ).encode("ascii"),
        )
        assert status == 405
        assert headers["allow"] == "GET, HEAD"
        _assert_security_headers(headers)
        assert _json(body)["error"]["code"] == "method_not_allowed"
        assert method.encode("ascii") not in body

    status, headers, body = _raw_request(server, b"GARBAGE\r\n\r\n")
    assert status == 400
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {"code": "invalid_request", "message": "Richiesta non valida."},
    }
    assert b"GARBAGE" not in body
    assert b"<html" not in body.lower()

    status, headers, body = _raw_request(
        server,
        b"GET / HTTP/9.9\r\nHost: x\r\nConnection: close\r\n\r\n",
    )
    assert status == 505
    _assert_security_headers(headers)
    assert _json(body)["error"]["code"] == "invalid_request"
    assert b"HTTP/9.9" not in body


def test_config_static_assets_and_traversal(api_server, bundle):
    server = api_server
    release = bundle.name
    status, headers, body = _request(server, "GET", "/stations-config.js")
    assert status == 200
    assert headers["content-type"] == "application/javascript; charset=utf-8"
    _assert_security_headers(headers)
    assert body.decode("utf-8") == (
        'window.EDH_STATIONS_CONFIG = {"product_release":"'
        + release
        + '","grins_release":"zenodo-17605148",'
        '"visibility":"internal_only","publication_state":"withheld"};'
    )

    for path, content_type in (
        ("/", "text/html; charset=utf-8"),
        ("/stations.css", "text/css; charset=utf-8"),
        ("/stations.js", "application/javascript; charset=utf-8"),
    ):
        status, headers, body = _request(server, "GET", path)
        assert status == 200, path
        assert headers["content-type"] == content_type
        _assert_security_headers(headers)
        assert body
    status, headers, body = _request(server, "GET", "/")
    assert b"stations.css" in body
    assert b"stations.js" in body
    assert b"stations-config.js" in body

    not_found = {
        "schema_version": 1,
        "error": {"code": "not_found", "message": "Risorsa non disponibile."},
    }
    for path in (
        "/../etc/passwd",
        "/%2e%2e/etc/passwd",
        "/stations.js/../index.html",
        "/index.html",
        "/web/stations/index.html",
        "/stations.css/",
        "/stations-config.js/",
        "/stations.js%2f..%2findex.html",
        f"/v1/releases/{release}/stations/..",
        "/%2e%2e",
    ):
        status, headers, body = _request(server, "GET", path)
        assert status == 404, path
        assert _json(body) == not_found
        assert str(bundle) not in body.decode("utf-8")

    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.sendall(
            b"GET // HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n"
        )
        raw = b""
        while True:
            chunk = connection.recv(65536)
            if not chunk:
                break
            raw += chunk
    header, raw_body = raw.split(b"\r\n\r\n", 1)
    assert int(header.split(b" ", 2)[1]) == 404
    assert _json(raw_body) == not_found


def test_unexpected_error_500_and_unsafe_release(tmp_path, bundle, api_server):
    server = api_server
    release = bundle.name

    def boom(*args, **kwargs):
        raise RuntimeError("SECRET /home/private/path")

    server.query.search_stations = boom
    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/stations"
    )
    assert status == 500
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {"code": "internal_error", "message": "Errore interno."},
    }
    assert b"SECRET" not in body

    unsafe = tmp_path / 'release-"<&'
    shutil.copytree(bundle, unsafe)
    for factory in (
        lambda: GrinsQuery(unsafe),
        lambda: create_server(unsafe, "127.0.0.1", 0),
    ):
        with pytest.raises(GrinsQueryError) as info:
            factory()
        assert info.value.code == "invalid_bundle"


def _repo_file_snapshot(repo_root):
    snapshot = {}
    for relative in ("src/edh", "decisions"):
        root = repo_root / relative
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if "__pycache__" in path.parts or ".pytest_cache" in path.parts:
                continue
            if path.is_file():
                info = path.stat()
                snapshot[str(path)] = (info.st_size, info.st_mtime_ns)
    return snapshot


def test_bundle_unchanged_repo_untouched_and_api_deterministic(bundle):
    repo_root = Path(__file__).resolve().parents[1]
    bundle_dir = bundle.resolve()
    before_bundle = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle_dir.iterdir()
    }
    before_repo = _repo_file_snapshot(repo_root)
    servers = []
    threads = []
    for _ in range(2):
        server = create_server(bundle, "127.0.0.1", 0)
        thread = threading.Thread(
            target=server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        thread.start()
        servers.append(server)
        threads.append(thread)
    release = bundle.name
    paths = (
        f"/v1/releases/{release}/stations?q=roma&limit=1",
        f"/v1/releases/{release}/stations/summary",
        f"/v1/releases/{release}/stations/001ST",
        f"/v1/releases/{release}/stations/001ST/variables?family=climate_covariate",
        "/stations-config.js",
        "/",
        "/stations.css",
        "/stations.js",
        "/nope",
        f"/v1/releases/{release}/stations?limit=0",
    )
    results = []
    try:
        for server in servers:
            server_results = []
            for path in paths:
                status, headers, body = _request(server, "GET", path)
                server_results.append((status, body))
                text = body.decode("utf-8", errors="replace")
                assert str(bundle_dir) not in text
                assert str(repo_root) not in text
                assert "/home/" not in text
                assert "Traceback" not in text
            results.append(server_results)
    finally:
        for server, thread in zip(servers, threads):
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
    assert results[0] == results[1]
    after_bundle = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle_dir.iterdir()
    }
    assert after_bundle == before_bundle
    assert set(after_bundle) == {
        "manifest.json",
        "counts.json",
        "stations.parquet",
        "station_grid.parquet",
        "variable_support.parquet",
    }
    assert _repo_file_snapshot(repo_root) == before_repo
