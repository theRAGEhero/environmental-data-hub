import base64
import hashlib
import http.client
import json
import shutil
import socket
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import pytest

from test_terms_build import make_inputs
from test_terms_query import make_no2_bundle
from edh import terms_build
from edh.terms_api import create_server
from edh.terms_query import TermsQuery, TermsQueryError

CSP = (
    "default-src 'self'; style-src 'self'; img-src 'self' data:; "
    "script-src 'self'; connect-src 'self'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    inputs, pin, _payloads, _expected = make_inputs(tmp_path, monkeypatch)
    result = terms_build.build_terms(inputs, pin, tmp_path / "built")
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


def _forge_cursor(*, release, query, filters, limit, offset):
    payload = {
        "v": 1,
        "release": release,
        "kind": "term_search",
        "query": query,
        "filters": filters,
        "limit": limit,
        "offset": offset,
    }
    canonical = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    payload["integrity"] = hashlib.sha256(
        b"edh-terms-cursor-v1:" + canonical
    ).hexdigest()[:32]
    raw = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def test_endpoints_envelopes_search_filters_and_pagination(api_server, bundle):
    server = api_server
    release = bundle.name
    assert isinstance(server, ThreadingHTTPServer)
    assert server.product_release == release
    assert server.query.product_release == release

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/terms?q=Alcalinit%C3%A0%20totale",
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
    assert set(payload["data"]) == {
        "items", "total", "limit", "query", "filters"
    }
    assert payload["data"]["total"] == 3
    assert payload["data"]["query"] == "Alcalinità totale"
    assert payload["data"]["filters"] == {
        "source": None, "domain": None, "matrix": None, "role": None
    }
    assert [item["source_contract"] for item in payload["data"]["items"]] == [
        "efsa_pesticides", "fvg_groundwater", "fvg_groundwater"
    ]
    assert len(payload["provenance"]) == 4
    assert payload["limitations"] == server.query.limitations()
    assert "next_cursor" not in payload

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/terms?source=eea_air_quality"
        "&domain=air&matrix=ambient%20air&role=reported_parameter_code",
    )
    assert status == 200
    filtered = _json(body)
    assert filtered["data"]["total"] == 6
    assert filtered["data"]["filters"] == {
        "source": "eea_air_quality",
        "domain": "air",
        "matrix": "ambient air",
        "role": "reported_parameter_code",
    }
    filtered_items = {
        item["raw_token"]: item for item in filtered["data"]["items"]
    }
    assert filtered_items["1"]["documented_vocabulary_notation"] == "SO2"
    assert filtered_items["1"]["documented_vocabulary_label"] == (
        "Sulphur dioxide (air)"
    )
    assert filtered_items["1"]["documented_vocabulary_uri"] == (
        "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/1"
    )
    assert filtered_items["1"]["documented_vocabulary_status"] == (
        "documented_source_vocabulary_label"
    )
    assert filtered_items["10"]["documented_vocabulary_notation"] == "CO"
    assert filtered_items["999"]["documented_vocabulary_notation"] is None
    assert filtered_items["999"]["documented_vocabulary_status"] == (
        "documented_vocabulary_label_unavailable"
    )

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/terms?limit=4"
    )
    assert status == 200
    page1 = _json(body)
    assert len(page1["data"]["items"]) == 4
    assert "next_cursor" in page1
    assert "next_cursor" not in page1["data"]
    cursor = quote(page1["next_cursor"], safe="")
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/terms?limit=4&cursor={cursor}",
    )
    assert status == 200
    page2 = _json(body)
    assert len(page2["data"]["items"]) == 4
    assert {
        item["term_id"] for item in page2["data"]["items"]
    }.isdisjoint({item["term_id"] for item in page1["data"]["items"]})

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/terms/summary"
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
    assert summary["data"] == server.query.terms_summary()
    assert "next_cursor" not in summary
    vocabulary = summary["data"]["documented_vocabularies"]
    assert vocabulary["eea_e1a"]["status"] == "labels_attached"
    assert vocabulary["eea_e1a"]["label_count"] == 7
    assert "EEA Air Quality pollutant vocabulary" in vocabulary["eea_e1a"]["source"]
    assert "release/edition mapping unverified" in vocabulary["eea_e1a"]["caveat"]
    assert vocabulary["efsa_ssd2"]["status"] == "no_catalogue_acquired"
    assert "Zenodo 779880" in vocabulary["efsa_ssd2"]["note"]
    assert vocabulary["fvg_groundwater"] == {
        "status": "no_official_dictionary"
    }
    assert vocabulary["arpav_river_pesticides"] == {
        "status": "no_official_dictionary"
    }


def test_head_methods_errors_404_400_405_and_raw_socket(api_server, bundle):
    server = api_server
    release = bundle.name
    path = f"/v1/releases/{release}/terms?limit=4"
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
        "/v1/releases/other/terms",
        f"/v1/releases/{release}/terms/other",
        f"/v1/releases/{release}/terms/summary/extra",
        "/nope?secret=hidden",
    ):
        status, headers, body = _request(server, "GET", path_404)
        assert status == 404
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        assert _json(body) == not_found
        assert "secret" not in body.decode("utf-8")

    bad_queries = (
        f"/v1/releases/{release}/terms?unknown=1",
        f"/v1/releases/{release}/terms?limit=0",
        f"/v1/releases/{release}/terms?limit=101",
        f"/v1/releases/{release}/terms?limit=abc",
        f"/v1/releases/{release}/terms?q=a&q=b",
        f"/v1/releases/{release}/terms?q={'x' * 201}",
        f"/v1/releases/{release}/terms?source=other",
        f"/v1/releases/{release}/terms?domain=soil",
        f"/v1/releases/{release}/terms?matrix=unknown",
        f"/v1/releases/{release}/terms?role=other",
        f"/v1/releases/{release}/terms/summary?x=1",
    )
    for path_400 in bad_queries:
        status, headers, body = _request(server, "GET", path_400)
        assert status == 400, path_400
        _assert_security_headers(headers)
        assert _json(body)["error"]["code"] == "invalid_query"

    page = server.query.search_terms(limit=4)
    cursor = page["next_cursor"]
    bad_cursors = (
        f"/v1/releases/{release}/terms?cursor=bad",
        f"/v1/releases/{release}/terms?limit=4&source=eea_air_quality"
        f"&cursor={quote(cursor, safe='')}",
        f"/v1/releases/{release}/terms?limit=5&cursor={quote(cursor, safe='')}",
        f"/v1/releases/{release}/terms?limit=4&cursor={quote(cursor + 'A', safe='')}",
    )
    for path_bad_cursor in bad_cursors:
        status, headers, body = _request(server, "GET", path_bad_cursor)
        assert status == 400
        assert _json(body)["error"]["code"] == "invalid_cursor"

    forged = _forge_cursor(
        release=release,
        query="",
        filters={"source": None, "domain": None, "matrix": None, "role": None},
        limit=50,
        offset=10**30,
    )
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{release}/terms?cursor=" + quote(forged, safe=""),
    )
    assert status == 400
    assert _json(body)["error"]["code"] == "invalid_cursor"

    for method in ("PROPFIND", "get"):
        status, headers, body = _raw_request(
            server,
            (
                f"{method} /v1/releases/{release}/terms HTTP/1.1\r\n"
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
    status, headers, body = _request(server, "GET", "/terms-config.js")
    assert status == 200
    assert headers["content-type"] == "application/javascript; charset=utf-8"
    _assert_security_headers(headers)
    assert body.decode("utf-8") == (
        'window.EDH_TERMS_CONFIG = {"product_release":"'
        + release
        + '","visibility":"internal_only","publication_state":"withheld"};'
    )

    for path, content_type in (
        ("/", "text/html; charset=utf-8"),
        ("/terms.css", "text/css; charset=utf-8"),
        ("/terms.js", "application/javascript; charset=utf-8"),
    ):
        status, headers, body = _request(server, "GET", path)
        assert status == 200, path
        assert headers["content-type"] == content_type
        _assert_security_headers(headers)
        assert body

    not_found = {
        "schema_version": 1,
        "error": {"code": "not_found", "message": "Risorsa non disponibile."},
    }
    for path in (
        "/../etc/passwd",
        "/%2e%2e/etc/passwd",
        "/terms.js/../index.html",
        "/index.html",
        "/web/terms/index.html",
        "/terms.css/",
        "/terms-config.js/",
        "/terms.js%2f..%2findex.html",
        f"/v1/releases/{release}/terms/..",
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

    server.query.search_terms = boom
    status, headers, body = _request(
        server, "GET", f"/v1/releases/{release}/terms"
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
        lambda: TermsQuery(unsafe),
        lambda: create_server(unsafe, "127.0.0.1", 0),
    ):
        with pytest.raises(TermsQueryError) as info:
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


def test_api_documented_vocabulary_search(tmp_path, monkeypatch):
    bundle = make_no2_bundle(tmp_path, monkeypatch)
    release = bundle.name
    server = create_server(bundle, "127.0.0.1", 0)
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        for q in ("NO2", "nitrogen dioxide"):
            status, headers, body = _request(
                server,
                "GET",
                f"/v1/releases/{release}/terms?q=" + quote(q, safe=""),
            )
            assert status == 200
            _assert_security_headers(headers)
            items = _json(body)["data"]["items"]
            matches = [
                item for item in items
                if item["source_contract"] == "eea_air_quality"
                and item["raw_token"] == "8"
            ]
            assert matches, q
            item = matches[0]
            assert item["documented_vocabulary_notation"] == "NO2"
            assert item["documented_vocabulary_label"] == (
                "Nitrogen dioxide (air)"
            )
            assert item["documented_vocabulary_uri"] == (
                "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/8"
            )
            assert item["documented_vocabulary_status"] == (
                "documented_source_vocabulary_label"
            )
            assert item["mapping_status"] == "source_claim_only_unmapped"
            assert item["approved_relationship"] is False
            assert item["measurement_comparability"] == "not_assessed"
            assert item["candidate_identity"] is None

        status, headers, body = _request(
            server, "GET", f"/v1/releases/{release}/terms?q=8"
        )
        assert status == 200
        first = _json(body)["data"]["items"][0]
        assert first["source_contract"] == "eea_air_quality"
        assert first["raw_token"] == "8"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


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
        f"/v1/releases/{release}/terms?q=alcalinita",
        f"/v1/releases/{release}/terms/summary",
        f"/v1/releases/{release}/terms?source=fvg_groundwater&role=source_cas_claim",
        "/terms-config.js",
        "/",
        "/terms.css",
        "/terms.js",
        "/nope",
        f"/v1/releases/{release}/terms?limit=0",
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
    assert set(after_bundle) == {"manifest.json", "terms.parquet", "counts.json"}
    assert _repo_file_snapshot(repo_root) == before_repo
