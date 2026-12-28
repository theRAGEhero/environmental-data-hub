import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from edh.acquire import acquire, validate_payload
from edh.catalog import CsvProfileOptions, Dataset, Distribution
from edh.storage import snapshots


def distribution(**options):
    return Distribution(
        url="https://example.invalid/data.csv",
        filename="data.csv",
        version="1",
        format="csv",
        authentication="none",
        **options,
    )


def dataset_for(url, payload):
    return Dataset(
        id="fixture",
        name="Fixture",
        domain="water",
        license="CC0-1.0",
        access_status="verified_headers",
        distribution=Distribution(
            url=url,
            filename="release.csv",
            version="1",
            format="csv",
            size_bytes=len(payload),
            authentication="none",
        ),
    )


@pytest.fixture
def csv_http():
    csv_body = b"site;result\nA;1\n"
    error_body = b'{"status": 200, "message": "no data available"}'
    bodies = {
        "/csv": (csv_body, "application/json"),
        "/json-error": (error_body, "application/json"),
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_HEAD(self):
            self.respond(head=True)

        def do_GET(self):
            self.respond(head=False)

        def respond(self, head):
            body, content_type = bodies[self.path]
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", '"fixture"')
            self.end_headers()
            if not head:
                self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", csv_body, error_body
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize(
    "body",
    [
        b'{"status": "error", "message": "service unavailable"}',
        b'  {"code": 200, "message": "empty result"}\n',
        b'\xef\xbb\xbf[{"error": "bad request"}]\n',
        b'{\n  "status": "ok",\n  "rows": 0\n}\n',
    ],
)
def test_validate_payload_rejects_json_body_as_csv(tmp_path, body):
    path = tmp_path / "error.csv"
    path.write_bytes(body)
    with pytest.raises(ValueError, match="JSON document, not CSV"):
        validate_payload(path, distribution())


def test_validate_payload_rejects_json_body_with_configured_skip_rows(tmp_path):
    path = tmp_path / "error.csv"
    path.write_text('{"status": "error", "message": "not a table"}', encoding="utf-8")
    policy = CsvProfileOptions(skip_rows=1, delimiter=";")
    with pytest.raises(ValueError, match="JSON document, not CSV"):
        validate_payload(path, distribution(csv_profile=policy))


def test_validate_payload_accepts_csv_with_quoted_brace_and_json_like_cells(tmp_path):
    path = tmp_path / "quoted.csv"
    path.write_text(
        '"{""status"":""error""}",note\n'
        'A,"{""message"":""literal cell""}"\n'
        'B,"[1, 2, 3]"\n',
        encoding="utf-8",
    )
    validate_payload(path, distribution())


def test_validate_payload_accepts_one_column_csv(tmp_path):
    path = tmp_path / "single.csv"
    path.write_text("value\n1\n2\n", encoding="utf-8")
    validate_payload(path, distribution())


def test_validate_payload_accepts_bom_preamble_and_custom_delimiter(tmp_path):
    path = tmp_path / "preamble.csv"
    path.write_bytes("\ufeffTitolo;anno\ncodice;valore\n1;2,5\n".encode("utf-8"))
    policy = CsvProfileOptions(skip_rows=1, delimiter=";")
    validate_payload(path, distribution(csv_profile=policy))


def test_validate_payload_accepts_csv_regardless_of_misleading_media_type(tmp_path, csv_http):
    base, csv_body, _ = csv_http
    dataset = dataset_for(f"{base}/csv", csv_body)
    manifest = acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)
    assert manifest["http"]["Content-Type"] == "application/json"
    assert manifest["http_get"]["Content-Type"] == "application/json"
    assert len(list(snapshots(tmp_path, dataset.id))) == 1


def test_http_json_error_body_is_quarantined_as_csv(tmp_path, csv_http):
    base, _, error_body = csv_http
    dataset = dataset_for(f"{base}/json-error", error_body)
    with pytest.raises(ValueError, match="JSON document, not CSV"):
        acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)
    assert not list(snapshots(tmp_path, dataset.id))
    assert len(list((tmp_path / "quarantine").rglob("release.csv"))) == 1
    assert len(list((tmp_path / "logs").rglob("*.json"))) == 1
