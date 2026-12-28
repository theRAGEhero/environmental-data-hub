import hashlib
import io
import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

from edh.acquire import acquire, logical_content_digest, preflight, session, transfer
from edh.catalog import Dataset, Distribution, FilteredExport, load_catalogue
from edh.profile import (profile_csv_with_options, profile_dbf, profile_ods,
                         profile_shp, profile_snapshot, profile_table, profile_xlsx)
from edh.storage import digest, snapshots, write_json


@pytest.fixture
def release():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("../../table.csv", "id,result\n1,0\n2,\n2,\n")
    return buffer.getvalue()


@pytest.fixture
def http_file(release):
    parquet_buffer = io.BytesIO()
    with zipfile.ZipFile(parquet_buffer, "w") as archive:
        archive.writestr("E1a/station.parquet", b"PAR1fixture")
    parquet_release = parquet_buffer.getvalue()

    class Handler(BaseHTTPRequestHandler):
        requests_seen = []

        def do_HEAD(self):
            if self.path.startswith("/range-preflight"):
                self.send_response(403)
                self.end_headers()
                return
            self.send_response(200)
            if not self.path.startswith("/unknown"):
                self.send_header("Content-Length", str(len(release)))
            self.send_header("ETag", '"v1"')
            self.end_headers()

        def do_GET(self):
            self.requests_seen.append(self.headers.get("Range"))
            if self.path.startswith("/range-preflight"):
                self.send_response(206)
                self.send_header("Content-Range", f"bytes 0-0/{len(release)}")
                self.send_header("Content-Length", "0")
                self.send_header("Content-Type", "application/zip")
                self.end_headers()
                return
            range_header = self.headers.get("Range")
            offset = int(range_header.removeprefix("bytes=").rstrip("-")) if range_header else 0
            start = offset + 1 if self.path == "/wrong-range" else offset
            self.send_response(206 if range_header else 200)
            if range_header:
                self.send_header("Content-Range", f"bytes {start}-{len(release) - 1}/{len(release)}")
            self.send_header("Content-Length", str(len(release) - offset))
            self.send_header("ETag", '"v2"' if self.path == "/etag-change" else '"v1"')
            self.end_headers()
            self.wfile.write(release[offset:])

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            if self.path == "/summary":
                body = b'{"numberFiles":14,"size":20}'
                self.send_response(200)
            elif self.path == "/success":
                body = parquet_release
                self.send_response(200)
            elif self.path == "/export":
                body = release
                self.send_response(200)
            else:
                body = release
                self.send_response(206)
            if self.path == "/summary":
                self.send_header("Content-Type", "application/json")
            else:
                self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", Handler.requests_seen
        finally:
            server.shutdown()
            thread.join()


def dataset_for(url, data):
    return Dataset(
        id="fixture", name="Fixture", domain="water", license="CC0-1.0", access_status="verified_headers",
        distribution=Distribution(
            url=url, filename="release.zip", version="1", format="zip",
            size_bytes=len(data), publisher_md5=hashlib.md5(data, usedforsecurity=False).hexdigest(),
            authentication="none",
        ),
    )


def test_range_get_preflight_supports_head_blocked_source(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/range-preflight", release)
    dataset.distribution.preflight_mode = "range_get"
    with session(0) as client:
        expected = preflight(client, dataset.distribution)
    assert expected["size_bytes"] == len(release)


def test_csv_profile_options_skip_preamble_and_handle_ragged_rows(tmp_path):
    path = tmp_path / "preamble.csv"
    path.write_text("Title line\nid;result;extra\n1;< LOQ;\n2;1,25;x;\n", encoding="utf-8")
    profile = profile_csv_with_options(path, tmp_path, 10_000_000, "fixture", 1, ";")
    assert profile["record_count"] == 2
    assert [column["name"] for column in profile["columns"]] == ["id", "result", "extra"]
    assert profile["all_null_rows"] == 0


def test_shp_profile_reads_header_and_record_types(tmp_path):
    import struct as struct_module
    header = bytearray(100)
    struct_module.pack_into(">i", header, 0, 9994)
    struct_module.pack_into(">i", header, 24, 64)
    struct_module.pack_into("<i", header, 28, 1000)
    struct_module.pack_into("<i", header, 32, 1)
    struct_module.pack_into("<4d", header, 36, 10.0, 20.0, 10.0, 20.0)
    content = struct_module.pack("<i", 1) + struct_module.pack("<2d", 10.0, 20.0)
    record = struct_module.pack(">ii", 1, len(content) // 2) + content
    path = tmp_path / "sample.shp"
    path.write_bytes(bytes(header) + record)
    profile = profile_shp(path, 'PROJCS["WGS_1984_UTM_Zone_32N",GEOGCS["WGS 84"]]')
    assert profile["record_count"] == 1
    assert profile["geometry_types"] == {"1": 1}
    assert profile["geometry"]["bounds_native_coordinates"]["x"] == [10.0, 10.0]
    assert profile["geometry"]["crs"] == "WGS_1984_UTM_Zone_32N"


def test_dbf_profile_reads_attribute_table_as_text(tmp_path):
    fields = [(b"id", b"C", 4), (b"name", b"C", 10)]
    header_length = 32 + 32 * len(fields) + 1
    record_length = 1 + sum(length for _, _, length in fields)
    header = bytearray(header_length)
    header[0] = 3
    struct = __import__("struct")
    struct.pack_into("<I", header, 4, 2)
    struct.pack_into("<H", header, 8, header_length)
    struct.pack_into("<H", header, 10, record_length)
    for index, (name, kind, length) in enumerate(fields):
        offset = 32 + 32 * index
        header[offset:offset + len(name)] = name
        header[offset + 11:offset + 12] = kind
        header[offset + 16] = length
    header[-1] = 0x0D
    records = b" " + b"A   " + b"Alice     " + b" " + b"B   " + b"< LOQ     "
    path = tmp_path / "sample.dbf"
    path.write_bytes(bytes(header) + records)
    profile = profile_dbf(path, tmp_path, 10_000_000, "fixture")
    assert profile["record_count"] == 2
    assert [column["name"] for column in profile["columns"]] == ["id", "name"]
    assert profile["columns"][1]["distinct_non_null_count"] == 2
    assert profile["dbf_deleted_records"] == 0


def test_changed_etag_requires_explicit_policy(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/etag-change", release)
    with pytest.raises(ValueError, match="ETag changed"):
        acquire(dataset, tmp_path / "strict", 1_000_000, 10_000, 0, dry_run=False)
    dataset.distribution.etag_policy = "allow_change"
    manifest = acquire(dataset, tmp_path / "relaxed", 1_000_000, 10_000, 0, dry_run=False)
    assert manifest["sha256"] == hashlib.sha256(release).hexdigest()


def test_unknown_length_download_is_capped(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/unknown", release)
    dataset.distribution.size_bytes = None
    dataset.distribution.publisher_md5 = None
    manifest = acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)
    assert manifest["size_bytes"] == len(release)
    assert manifest["resumed_from_bytes"] == 0
    assert manifest["max_bytes"] == 10_000


def test_geojson_profile_reports_geometry_and_nulls(tmp_path):
    root = tmp_path / "store"
    directory = root / "raw" / "fixture" / "snapshot"
    directory.mkdir(parents=True)
    path = directory / "sample.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": "a", "geometry": {"type": "Point", "coordinates": [796850, 4718515]},
         "properties": {"status": "open", "code": "01"}},
        {"type": "Feature", "id": "b", "geometry": None,
         "properties": {"status": "closed", "code": None}},
        {"type": "Feature", "id": "a", "geometry": {"type": "Point", "coordinates": [796850, 4718515]},
         "properties": {"status": "open", "code": "01"}},
    ]}))
    manifest = {"filename": path.name, "sha256": digest(path), "snapshot_id": "snapshot",
                "version": "1", "license": "CC-BY-4.0", "dataset_id": "fixture", "subset": "test",
                "crs": "EPSG:32632"}
    dataset = Dataset(
        id="fixture", name="Spatial fixture", domain="soil", license="CC0-1.0",
        distribution=Distribution(url="https://example.test/export", filename=path.name,
                                  format="geojson", crs="EPSG:32632"),
    )
    profile = profile_snapshot(dataset, directory, manifest, root, 1_000_000, 10_000)
    [table] = profile["files"]
    assert table["record_count"] == 3
    assert table["duplicate_rows_after_first"] == 1
    assert table["geometry"]["types"] == {"Point": 2}
    assert table["geometry"]["null_count"] == 1
    assert table["geometry"]["bounds_native_coordinates"]["x"] == [796850, 796850]
    assert table["geometry"]["crs"] == "EPSG:32632"
    assert next(column for column in table["columns"] if column["name"] == "code")["null_count"] == 1


def test_geojson_identity_ignores_generation_timestamp(tmp_path):
    base = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": "a", "geometry": {"type": "Point", "coordinates": [1, 2]},
         "properties": {"status": "open"}},
    ], "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32632"}}}
    first = tmp_path / "first.geojson"
    second = tmp_path / "second.geojson"
    changed = tmp_path / "changed.geojson"
    first.write_text(json.dumps({**base, "timeStamp": "2026-12-26T10:00:00.000Z"}))
    second.write_text(json.dumps({**base, "timeStamp": "2026-12-26T10:01:00.000Z"},
                                 indent=2, sort_keys=True))
    changed.write_text(json.dumps({**base, "timeStamp": "2026-12-26T10:00:00.000Z",
                                   "features": [{"type": "Feature", "id": "a",
                                                 "geometry": {"type": "Point", "coordinates": [1, 2]},
                                                 "properties": {"status": "closed"}}]}))
    assert first.read_bytes() != second.read_bytes()
    assert logical_content_digest(first, "geojson") == logical_content_digest(second, "geojson")
    assert logical_content_digest(first, "geojson") != logical_content_digest(changed, "geojson")


def test_zip_identity_ignores_container_metadata(tmp_path):
    paths = []
    for index, (timestamp, text) in enumerate(((2020, "same"), (2021, "same"), (2021, "changed"))):
        path = tmp_path / f"{index}.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            info = zipfile.ZipInfo("data.csv", date_time=(timestamp, 1, 1, 0, 0, 0))
            archive.writestr(info, text)
        paths.append(path)
    assert paths[0].read_bytes() != paths[1].read_bytes()
    assert logical_content_digest(paths[0], "zip") == logical_content_digest(paths[1], "zip")
    assert logical_content_digest(paths[0], "zip") != logical_content_digest(paths[2], "zip")


def test_regenerated_zip_reuses_snapshot(tmp_path, http_file, release, monkeypatch):
    from edh import acquire as acquisition
    base, _ = http_file
    root = tmp_path / "store"
    dataset = dataset_for(f"{base}/archive", release)
    first = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    rebundled = io.BytesIO()
    with zipfile.ZipFile(rebundled, "w") as archive:
        info = zipfile.ZipInfo("../../table.csv", date_time=(2030, 1, 1, 0, 0, 0))
        archive.writestr(info, "id,result\n1,0\n2,\n2,\n")
    equivalent = rebundled.getvalue()
    assert equivalent != release

    def simulated_retransfer(client, pending, expected, checksum_pinned, *args):
        pending.write_bytes(equivalent)
        return {"resumed_from_bytes": 0, "http_get": {"status": 200}}

    monkeypatch.setattr(acquisition, "transfer", simulated_retransfer)
    dataset.distribution.publisher_md5 = None
    second = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    assert second == first
    assert len(list(snapshots(root, dataset.id))) == 1
    statuses = [json.loads(path.read_text())["status"]
                for path in (root / "logs" / dataset.id).glob("*.json")]
    assert "equivalent_duplicate_reused" in statuses


def test_catalogue_loads():
    catalogue = load_catalogue(Path("catalog/datasets"))
    assert catalogue["efsa-pesticides-it"].eligible
    assert not catalogue["eea-waterbase-quality-icm"].eligible
    assert catalogue["eea-air-quality-it-2024-01"].eligible
    assert catalogue["arpa-veneto-limeco"].eligible
    assert catalogue["arpa-lazio-fiumi-2021-2023"].eligible
    assert catalogue["arpa-lombardia-acque-superficiali"].eligible
    assert not catalogue["arpa-piemonte-classificazione-acqua"].eligible
    for dataset_id in (
        "arpa-veneto-fiumi-pesticidi", "arpa-veneto-laghi-pesticidi",
        "arpa-veneto-acque-sotterranee-qualita-chimica-2025",
        "arpa-veneto-pfas-acque-prelevate", "arpa-veneto-depuratori-acque-reflue-urbane",
        "arpa-lazio-rete-monitoraggio-aria-2024", "arpa-lazio-laghi-2021-2023",
        "arpa-lazio-marino-costieri-2021-2023", "arpa-lazio-acque-transizione-2021-2023",
        "arpa-lazio-radioattivita-acque-potabili-2024",
        "arpa-lazio-acque-sotterranee-2021-2023",
    ):
        assert catalogue[dataset_id].eligible


def test_expansion_registries_are_consistent():
    inventory = yaml.safe_load(Path("catalog/registries/source-inventory.yaml").read_text())
    catalogue = load_catalogue(Path("catalog/datasets"))
    assert inventory["total_catalogue_entries"] == len(catalogue)
    assert len(catalogue) >= 95
    assert {entry["id"] for entry in inventory["entries"]} == set(catalogue)
    matrix = yaml.safe_load(
        Path("catalog/registries/italian-regional-coverage.yaml").read_text())
    assert len(matrix["entities"]) == 22
    assert len(matrix["domain_order"]) == 10
    assert all(set(row["domains"]) == set(matrix["domain_order"]) for row in matrix["entities"])
    reviews = yaml.safe_load(Path("decisions/methodology.yaml").read_text())
    assert len(reviews["requests"]) >= 13
    assert {request["category"] for request in reviews["requests"]} <= {
        "technical_issue", "documentary_clarification", "semantic_interoperability_issue",
        "scientific_methodology", "regulatory_interpretation", "specialist_review_requirement",
    }
    assert all(request["category"] for request in reviews["requests"])
    assert all(request["disciplines"] for request in reviews["requests"])
    assert all(request["visualisation_consequences"] for request in reviews["requests"])
    assert all(request["questions_for_experts"] for request in reviews["requests"])
    acque = yaml.safe_load(
        Path("catalog/registries/acquepulite-sources.yaml").read_text())
    assert acque["repository"]["inspected_commit"] == "8295e58b9aee05137cae8c88098d1eacfb4bf348"
    assert len(acque["arpa_agencies"]) == 22


def test_ods_profile_preserves_qualifiers_and_repeated_columns(tmp_path):
    content = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
 xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
 <office:body><office:spreadsheet>
  <table:table table:name="Sheet1">
   <table:table-row>
    <table:table-cell office:value-type="string"><text:p>site</text:p></table:table-cell>
    <table:table-cell office:value-type="string"><text:p>result</text:p></table:table-cell>
   </table:table-row>
   <table:table-row>
    <table:table-cell office:value-type="string"><text:p>A</text:p></table:table-cell>
    <table:table-cell office:value-type="string"><text:p>&lt; LOQ</text:p></table:table-cell>
   </table:table-row>
   <table:table-row>
    <table:table-cell office:value-type="string"><text:p>B</text:p></table:table-cell>
    <table:table-cell office:value-type="float" office:value="1.5"><text:p>1.5</text:p></table:table-cell>
    <table:table-cell table:number-columns-repeated="3"/>
   </table:table-row>
  </table:table>
 </office:spreadsheet></office:body>
</office:document-content>"""
    path = tmp_path / "sample.ods"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("content.xml", content)
    profile = profile_ods(path, tmp_path, 10_000_000, "fixture")
    assert profile["record_count"] == 2
    assert [column["name"] for column in profile["columns"]] == ["site", "result"]
    assert profile["duplicate_rows_after_first"] == 0
    assert profile["columns"][1]["distinct_non_null_count"] == 2


def test_xlsx_profile_reads_shared_strings_and_cell_gaps(tmp_path):
    workbook = """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
 <sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>"""
    rels = """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
 Target="worksheets/sheet1.xml"/></Relationships>"""
    shared = """<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
 <si><t>site</t></si><si><t>result</t></si><si><t>A</t></si><si><t>&lt; LOQ</t></si><si><t>B</t></si></sst>"""
    sheet = """<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
 <sheetData>
  <row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>
  <row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2" t="s"><v>3</v></c></row>
  <row r="3"><c r="A3" t="s"><v>4</v></c><c r="B3" t="n"><v>1.5</v></c>
   <c r="D3" t="s"><v>3</v></c></row>
 </sheetData></worksheet>"""
    path = tmp_path / "sample.xlsx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        archive.writestr("xl/sharedStrings.xml", shared)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    profile = profile_xlsx(path, tmp_path, 10_000_000, "fixture")
    assert profile["record_count"] == 2
    assert [column["name"] for column in profile["columns"]] == [
        "site", "result", "column_3", "column_4"]
    assert profile["columns"][1]["distinct_non_null_count"] == 2
    assert profile["columns"][3]["distinct_non_null_count"] == 1


def test_latin1_csv_profile_fallback_preserves_columns(tmp_path):
    path = tmp_path / "legacy.csv"
    path.write_bytes("site;result\nA;Attività specifica\n".encode("latin-1"))
    profile = profile_table(path, tmp_path, 10_000_000, "fixture")
    assert profile["record_count"] == 1
    assert profile["profile_source_encoding"] == "latin-1"
    assert [column["name"] for column in profile["columns"]] == ["site", "result"]


def test_dry_run_resume_deduplicate_and_profile(tmp_path, http_file, release):
    base, requests_seen = http_file
    root = tmp_path / "store"
    dataset = dataset_for(f"{base}/archive", release)
    dry_run = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=True)
    assert dry_run["size_bytes"] == len(release)
    assert not root.exists()
    token = hashlib.sha256(dataset.distribution.url.encode()).hexdigest()
    pending = root / "staging" / dataset.id / token
    with session(0) as client:
        write_json(pending / "transfer.json", preflight(client, dataset.distribution))
    (pending / dataset.distribution.filename).write_bytes(release[:17])
    first = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    second = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    assert first == second
    assert first["resumed_from_bytes"] == 17
    assert requests_seen == ["bytes=17-"]
    [(directory, manifest)] = list(snapshots(root, dataset.id))
    payload = directory / manifest["filename"]
    assert payload.read_bytes() == release

    assert digest(payload) == manifest["sha256"]
    profile = profile_snapshot(dataset, directory, manifest, root, 1_000_000, 10_000)
    [table] = profile["files"]
    assert table["record_count"] == 3
    assert table["duplicate_rows_after_first"] == 1
    assert table["columns"][1]["null_count"] == 2
    assert table["columns"][1]["distinct_non_null_count"] == 1
    assert not list(root.rglob("table.csv"))
    output = root / "profiles" / dataset.id / manifest["snapshot_id"]
    assert {path.name for path in output.iterdir()} == {"metadata.yaml", "manifest.json", "profile.json", "README.md"}


def test_rejects_misaligned_range(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/wrong-range", release)
    partial = tmp_path / "partial"
    partial.write_bytes(release[:17])
    with session(0) as client:
        expected = preflight(client, dataset.distribution)
        with pytest.raises(ValueError, match="unexpected range response"):
            transfer(client, partial, expected, checksum_pinned=True)
    assert partial.read_bytes() == release[:17]


def test_wrong_checksum_goes_to_quarantine(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/archive", release)
    dataset.distribution.publisher_md5 = "0" * 32
    with pytest.raises(ValueError, match="publisher MD5 mismatch"):
        acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)
    assert not list(snapshots(tmp_path))
    assert len(list((tmp_path / "quarantine").rglob("release.zip"))) == 1
    assert len(list((tmp_path / "logs").rglob("*.json"))) == 1


def test_disk_budget_prevents_transfer(tmp_path, http_file, release):
    base, requests_seen = http_file
    root = tmp_path / "store"
    dataset = dataset_for(f"{base}/archive", release)
    with pytest.raises(ValueError, match="budget available"):
        acquire(dataset, root, 0, 10_000, 0, dry_run=False)
    assert requests_seen == []
    assert not list(snapshots(root))
    assert len(list((root / "logs").rglob("*.json"))) == 1


def test_tampered_raw_file_blocks_profile(tmp_path, http_file, release):
    base, _ = http_file
    root = tmp_path / "store"
    dataset = dataset_for(f"{base}/archive", release)
    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    path = root / "raw" / dataset.id / manifest["snapshot_id"] / manifest["filename"]
    original = path.read_bytes()
    path.write_bytes(original + b"x")
    with pytest.raises(ValueError, match="checksum does not match"):
        profile_snapshot(dataset, path.parent, manifest, root, 1_000_000, 10_000)
    assert not (root / "profiles").exists()


def test_filtered_api_accepts_bounded_complete_export(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/success", release)
    dataset.access_status = "verified_api"
    dataset.distribution.publisher_md5 = None
    dataset.distribution.filtered_export = FilteredExport(
        summary_url=f"{base}/summary", parameters={"countries": ["IT"]}, max_bytes=10_000,
    )
    manifest = acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)
    assert manifest["request_method"] == "POST"
    assert manifest["filtered_total_verification"] == "unavailable"
    assert manifest["parquet_files_received"] == 1
    assert len(list(snapshots(tmp_path, dataset.id))) == 1


def test_filtered_api_rejects_non_parquet_export(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/export", release)
    dataset.access_status = "verified_api"
    dataset.distribution.filtered_export = FilteredExport(
        summary_url=f"{base}/summary", parameters={"countries": ["IT"]}, max_bytes=10_000,
    )
    with pytest.raises(ValueError, match="no Parquet files"):
        acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)


def test_filtered_api_rejects_capped_export(tmp_path, http_file, release):
    base, _ = http_file
    dataset = dataset_for(f"{base}/capped", release)
    dataset.access_status = "verified_api"
    dataset.distribution.filtered_export = FilteredExport(
        summary_url=f"{base}/summary", parameters={"countries": ["IT"]}, max_bytes=10_000,
    )
    with pytest.raises(ValueError, match="expected 200, got 206"):
        acquire(dataset, tmp_path, 1_000_000, 10_000, 0, dry_run=False)
    assert not list(snapshots(tmp_path))
