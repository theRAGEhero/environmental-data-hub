import base64
import hashlib
import json
import os
import shutil

import pytest

from test_terms_build import (
    CAS_NOTE,
    SNAPSHOTS,
    SYNTH_WS1,
    SYNTH_WS2,
    _payloads,
    make_inputs,
)
from edh import terms_build
from edh.build_bundle import canonical_json_bytes
from edh.terms_query import (
    ALLOWED_ROLES,
    CAS_SYNTAX_STATUSES,
    MAX_COUNTS_BYTES,
    MAX_CURSOR_OFFSET,
    SOURCE_CONTRACTS,
    TERM_COLUMNS,
    TermsQuery,
    TermsQueryError,
)

EXPECTED_DATASET_IDS = {
    "efsa_pesticides": "efsa-pesticides-it",
    "eea_air_quality": "eea-air-quality-it-2024-01",
    "fvg_groundwater": "arpa-fvg-acque-sotterranee",
    "arpav_river_pesticides": "arpa-veneto-fiumi-pesticidi",
}
EXPECTED_PUBLISHERS = {
    "efsa_pesticides": "Italian Ministry of Health (via EFSA Knowledge Junction on Zenodo)",
    "eea_air_quality": "European Environment Agency",
    "fvg_groundwater": "ARPA FVG",
    "arpav_river_pesticides": "ARPA Veneto (ARPAV)",
}
EXPECTED_INPUT_NAMES = {
    "efsa_pesticides": "MOPER_ALL_DATA_SSD2_2024_IT.ZIP",
    "eea_air_quality": "EEA_E1a_IT_7pollutants_202401.zip",
    "fvg_groundwater": "ARPAFVG_acque_sotterranee.csv",
    "arpav_river_pesticides": "FIUMI_EQ_Pesticidi_2010_2025_OPEN_DATA.csv",
}
EXPECTED_RELEASES = {
    "efsa_pesticides": "2024",
    "eea_air_quality": "2024-01",
    "fvg_groundwater": "2026-12-27",
    "arpav_river_pesticides": "2010-2025",
}
EXPECTED_MEMBERS = {
    "efsa_pesticides": "MOPER_ALL_DATA_SSD2__2024_IT.CSV",
    "eea_air_quality": "E1a/data.parquet",
    "fvg_groundwater": None,
    "arpav_river_pesticides": None,
}


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    inputs, pin, _payload, _expected = make_inputs(tmp_path, monkeypatch)
    result = terms_build.build_terms(inputs, pin, tmp_path / "built")
    return result.version_dir


def make_no2_bundle(tmp_path, monkeypatch):
    import io
    import zipfile
    import duckdb

    payloads = _payloads(tmp_path)
    parquet = tmp_path / "_eea_no2.parquet"
    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        database.execute(
            "CREATE TABLE eea (Pollutant VARCHAR, Unit VARCHAR, "
            "AggType VARCHAR, ExtraMetric DOUBLE)"
        )
        database.execute(
            "INSERT INTO eea VALUES "
            "('8','ug.m-3','hour',1.0),"
            "('1','ug.m-3','hour',2.0),"
            "('10','mg.m-3','hour',3.0),"
            "('999','ug.m-3','hour',4.0)"
        )
        database.execute(
            f"COPY eea TO '{parquet}' (FORMAT PARQUET)"
        )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("E1a/data.parquet", parquet.read_bytes())
    parquet.unlink()
    payloads["eea_air_quality"] = buffer.getvalue()
    inputs, pin, _, _ = make_inputs(tmp_path, monkeypatch, payloads=payloads)
    result = terms_build.build_terms(inputs, pin, tmp_path / "built-no2")
    return result.version_dir


def _copy_bundle(bundle, tmp_path, name):
    destination = tmp_path / name
    shutil.copytree(bundle, destination)
    return destination


def _replace_artifact_bytes(bundle, artifact, data):
    path = bundle / artifact
    path.write_bytes(data)
    manifest_path = bundle / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for entry in manifest["artifacts"]:
        if entry["name"] == artifact:
            entry["bytes"] = len(data)
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            break
    manifest_path.write_bytes(canonical_json_bytes(manifest))


def _rewrite_terms(bundle, transform, work_dir):
    import duckdb

    original = bundle / "terms.parquet"
    temporary = work_dir / "rewritten-terms.parquet"
    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        database.execute(
            f"CREATE TABLE t AS SELECT * FROM read_parquet('{original}')"
        )
        transform(database)
        database.execute(f"COPY t TO '{temporary}' (FORMAT PARQUET)")
    os.replace(temporary, original)
    manifest_path = bundle / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    data = original.read_bytes()
    for entry in manifest["artifacts"]:
        if entry["name"] == "terms.parquet":
            entry["bytes"] = len(data)
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            break
    manifest_path.write_bytes(canonical_json_bytes(manifest))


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


def test_manifest_path_guard_and_counts_validation(tmp_path, bundle):
    query = TermsQuery(bundle)
    assert query.product_release == bundle.name

    tampered = _copy_bundle(bundle, tmp_path, "tampered")
    path = tampered / "terms.parquet"
    data = bytearray(path.read_bytes())
    data[-1] ^= 0xFF
    path.write_bytes(bytes(data))
    with pytest.raises(TermsQueryError, match="SHA-256|size mismatch"):
        TermsQuery(tampered)

    missing = _copy_bundle(bundle, tmp_path, "missing")
    (missing / "terms.parquet").unlink()
    with pytest.raises(TermsQueryError, match="bundle"):
        TermsQuery(missing)

    extra = _copy_bundle(bundle, tmp_path, "extra")
    (extra / "extra.parquet").write_bytes(b"x")
    with pytest.raises(TermsQueryError, match="bundle"):
        TermsQuery(extra)

    symlinked = _copy_bundle(bundle, tmp_path, "symlinked")
    target = symlinked / "terms.parquet"
    external = tmp_path / "external-terms.parquet"
    shutil.copy2(target, external)
    target.unlink()
    os.symlink(external, target)
    with pytest.raises(TermsQueryError, match="symlink"):
        TermsQuery(symlinked)

    archive_path = tmp_path / "environmental-data-storage" / "raw" / "release"
    with pytest.raises(TermsQueryError, match="environmental-data-storage") as info:
        TermsQuery(archive_path)
    assert info.value.code == "invalid_bundle"

    unsafe = _copy_bundle(bundle, tmp_path, 'release-"<&')
    with pytest.raises(TermsQueryError, match="safe URL identifier") as info:
        TermsQuery(unsafe)
    assert info.value.code == "invalid_bundle"

    invalid_json = _copy_bundle(bundle, tmp_path, "counts-json")
    _replace_artifact_bytes(invalid_json, "counts.json", b"{not json")
    with pytest.raises(TermsQueryError, match="counts") as info:
        TermsQuery(invalid_json)
    assert info.value.code == "invalid_bundle"

    oversized = _copy_bundle(bundle, tmp_path, "counts-oversized")
    _replace_artifact_bytes(
        oversized, "counts.json", b"{" + b" " * MAX_COUNTS_BYTES + b"}"
    )
    with pytest.raises(TermsQueryError, match="counts") as info:
        TermsQuery(oversized)
    assert info.value.code == "invalid_bundle"

    counts = json.loads((bundle / "counts.json").read_bytes())
    cases = []
    missing_source = json.loads(json.dumps(counts))
    del missing_source["sources"]["eea_air_quality"]
    cases.append(("missing-source", missing_source))
    wrong_snapshot = json.loads(json.dumps(counts))
    wrong_snapshot["sources"]["eea_air_quality"]["snapshot_id"] = "0" * 64
    cases.append(("wrong-snapshot", wrong_snapshot))
    bad_total = json.loads(json.dumps(counts))
    bad_total["terms"]["total_rows"] += 1
    cases.append(("bad-total", bad_total))
    bad_cas = json.loads(json.dumps(counts))
    bad_cas["cas_syntax_counts"]["valid_syntax"] += 1
    cases.append(("bad-cas", bad_cas))
    bad_mapping = json.loads(json.dumps(counts))
    bad_mapping["mapping_summary"]["approved_relationships"] = 1
    cases.append(("bad-mapping", bad_mapping))
    missing_pin = json.loads(json.dumps(counts))
    del missing_pin["pin"]["ws1_commit"]
    cases.append(("missing-pin", missing_pin))
    missing_vocab = json.loads(json.dumps(counts))
    del missing_vocab["documented_vocabularies"]
    cases.append(("missing-vocab", missing_vocab))
    bad_vocab = json.loads(json.dumps(counts))
    bad_vocab["documented_vocabularies"]["eea_e1a"]["label_count"] = 6
    cases.append(("bad-vocab-count", bad_vocab))
    bad_vocab_status = json.loads(json.dumps(counts))
    bad_vocab_status["documented_vocabularies"]["fvg_groundwater"][
        "status"
    ] = "labels_attached"
    cases.append(("bad-vocab-status", bad_vocab_status))
    extra_top = json.loads(json.dumps(counts))
    extra_top["extra_top"] = "x"
    cases.append(("extra-top-key", extra_top))
    extra_eea = json.loads(json.dumps(counts))
    extra_eea["documented_vocabularies"]["eea_e1a"]["extra"] = "x"
    cases.append(("extra-eea-key", extra_eea))
    extra_skipped = json.loads(json.dumps(counts))
    extra_skipped["skipped"]["extra_skipped"] = 0
    cases.append(("extra-skipped-key", extra_skipped))
    for name, document in cases:
        case = _copy_bundle(bundle, tmp_path, f"counts-{name}")
        _replace_artifact_bytes(
            case, "counts.json", canonical_json_bytes(document)
        )
        with pytest.raises(TermsQueryError, match="counts") as info:
            TermsQuery(case)
        assert info.value.code == "invalid_bundle"


def test_semantic_tamper_rejections(tmp_path, bundle):
    work = tmp_path / "rewrite-work"
    work.mkdir()

    def check(name, sql):
        case = _copy_bundle(bundle, tmp_path, name)
        _rewrite_terms(
            case,
            lambda database: database.execute(sql),
            work,
        )
        with pytest.raises(TermsQueryError) as info:
            TermsQuery(case)
        assert info.value.code == "invalid_bundle"
        assert str(tmp_path) not in str(info.value)

    # Duplicate another row's term_id explicitly.
    case = _copy_bundle(bundle, tmp_path, "duplicate-term-id")
    def duplicate_id(database):
        rows = database.execute(
            "SELECT term_id FROM t WHERE source_contract = 'efsa_pesticides' "
            "AND raw_token = 'Alcalinità totale'"
        ).fetchall()
        database.execute(
            "UPDATE t SET term_id = ? WHERE source_contract = 'efsa_pesticides' "
            "AND raw_token = '123'",
            [rows[0][0]],
        )
    _rewrite_terms(case, duplicate_id, work)
    with pytest.raises(TermsQueryError) as info:
        TermsQuery(case)
    assert info.value.code == "invalid_bundle"

    check(
        "empty-term-id",
        "UPDATE t SET term_id = '' WHERE source_contract = 'efsa_pesticides' "
        "AND raw_token = '123'",
    )
    check(
        "mapping-status",
        "UPDATE t SET mapping_status = 'approved' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "approved",
        "UPDATE t SET approved_relationship = TRUE "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "candidate",
        "UPDATE t SET candidate_identity = 'candidate' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "comparability",
        "UPDATE t SET measurement_comparability = 'comparable' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "role",
        "UPDATE t SET role = 'unknown_role' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "source-contract",
        "UPDATE t SET source_contract = 'unknown_source' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "metadata",
        "UPDATE t SET publisher = 'Other' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "cas-status",
        "UPDATE t SET cas_syntax_status = 'invalid_check_digit' "
        "WHERE source_contract = 'fvg_groundwater' AND role = 'source_cas_claim' "
        "AND raw_token = '71-55-6'",
    )
    check(
        "cas-note",
        "UPDATE t SET cas_syntax_note = 'other' "
        "WHERE source_contract = 'fvg_groundwater' AND role = 'source_cas_claim' "
        "AND raw_token = '71-55-6'",
    )
    check(
        "search-key",
        "UPDATE t SET search_key = 'wrong' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "vocab-status-enum",
        "UPDATE t SET documented_vocabulary_status = 'other' "
        "WHERE source_contract = 'eea_air_quality' AND raw_token = '1'",
    )
    check(
        "vocab-label",
        "UPDATE t SET documented_vocabulary_label = 'Wrong label' "
        "WHERE source_contract = 'eea_air_quality' AND raw_token = '1'",
    )
    check(
        "vocab-unknown-eea",
        "UPDATE t SET documented_vocabulary_label = 'Leaked' "
        "WHERE source_contract = 'eea_air_quality' AND raw_token = '999'",
    )
    check(
        "vocab-non-eea",
        "UPDATE t SET documented_vocabulary_status = "
        "'documented_source_vocabulary_label', "
        "documented_vocabulary_notation = 'X' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "blank-raw-token",
        "UPDATE t SET raw_token = '   ', exact_key = '   ', search_key = '' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "term-id-mismatch",
        "UPDATE t SET term_id = '" + ("0" * 64) + "' "
        "WHERE source_contract = 'efsa_pesticides' AND raw_token = '123'",
    )
    check(
        "row-delete",
        "DELETE FROM t WHERE source_contract = 'efsa_pesticides' "
        "AND raw_token = '123'",
    )


def test_provenance_limitations_summary_and_determinism(tmp_path, bundle):
    query = TermsQuery(bundle)
    provenance = query.provenance()
    assert [entry["role"] for entry in provenance] == list(SOURCE_CONTRACTS)
    for entry in provenance:
        role = entry["role"]
        assert set(entry) == {
            "dataset_id",
            "publisher",
            "snapshot_id",
            "reference_period",
            "role",
            "source_input",
            "license",
            "domain",
            "matrix",
            "programme",
            "namespace",
            "source_member",
            "documentation_note",
        }
        assert entry["dataset_id"] == EXPECTED_DATASET_IDS[role]
        assert entry["publisher"] == EXPECTED_PUBLISHERS[role]
        assert entry["snapshot_id"] == SNAPSHOTS[role]
        assert entry["reference_period"] == EXPECTED_RELEASES[role]
        assert entry["source_input"] == EXPECTED_INPUT_NAMES[role]
        assert entry["source_member"] == EXPECTED_MEMBERS[role]
        assert isinstance(entry["documentation_note"], str)
        assert entry["documentation_note"].strip()
    notes = {entry["role"]: entry["documentation_note"] for entry in provenance}
    assert "not approved identity" in notes["eea_air_quality"]
    assert "live DD returned 503" in notes["eea_air_quality"]
    assert "archived Eionet DD captures" in notes["eea_air_quality"]
    assert "download API" in notes["eea_air_quality"]
    assert "release/edition mapping unverified" in notes["eea_air_quality"]
    assert "Zenodo 779880" in notes["efsa_pesticides"]
    assert "18429596" in notes["efsa_pesticides"]
    assert "wthn-aebz" in notes["fvg_groundwater"]
    assert "ARPAV" in notes["arpav_river_pesticides"]

    limitations = query.limitations()
    joined = "\n".join(limitations).casefold()
    assert limitations and all(isinstance(item, str) and item for item in limitations)
    for needle in (
        "internal_only",
        "withheld",
        "identità chimica",
        "same text",
        "cifra di controllo",
        "multi-composto",
        "cross-source",
        "frequenze",
        "completezza",
        "revisione",
        "eea",
        "download api",
        "archived",
        "503",
        "release/edition",
        "not approved identity",
        "efsa",
        "779880",
        "18429596",
        "wthn-aebz",
        "arpa",
        "validità",
        "-9999",
        "licenza",
        "legale",
    ):
        assert needle in joined

    reviews = query.methodology_reviews()
    ids = [review["id"] for review in reviews]
    assert ids == sorted(ids)
    assert "ws3-source-term-identity-evidence" in ids
    assert "cross-domain-identifiers-and-comparisons" in ids
    for review in reviews:
        assert set(review) == {
            "id", "status", "category", "problem", "questions_for_experts"
        }
        assert review["status"] == "awaiting_human_review"
    missing_methodology = TermsQuery(
        bundle, methodology_path=tmp_path / "missing.yaml"
    )
    assert missing_methodology.methodology_reviews() == []

    summary = query.terms_summary()
    assert set(summary) == {
        "total_terms",
        "source_contracts",
        "domains",
        "matrices",
        "roles",
        "cas_syntax_counts",
        "mapping_summary",
        "documented_vocabularies",
        "methodology",
        "skipped",
    }
    assert summary["documented_vocabularies"] == {
        "eea_e1a": {
            "status": "labels_attached",
            "source": "EEA Air Quality pollutant vocabulary "
                      "(EEA download API /Pollutant; "
                      "Eionet DD aq/pollutant)",
            "label_count": 7,
            "caveat": "Source vocabulary labels only; not approved identity; "
                      "labels/URIs come from official EEA download API and "
                      "archived Eionet DD captures; live DD returned 503 at "
                      "research time; release/edition mapping unverified.",
        },
        "efsa_ssd2": {
            "status": "no_catalogue_acquired",
            "note": "Official EFSA SSD2 catalogues available on Zenodo "
                    "779880/v10 but not acquired/release-matched",
        },
        "fvg_groundwater": {"status": "no_official_dictionary"},
        "arpav_river_pesticides": {"status": "no_official_dictionary"},
    }
    assert summary["total_terms"] == 20
    assert [entry["source_contract"] for entry in summary["source_contracts"]] == list(
        SOURCE_CONTRACTS
    )
    assert summary["domains"] == ["air", "food", "water"]
    assert summary["matrices"] == [
        "ambient air", "food", "groundwater", "rivers and lakes"
    ]
    assert summary["roles"] == sorted(ALLOWED_ROLES)
    assert summary["cas_syntax_counts"] == {
        "valid_syntax": 2,
        "invalid_check_digit": 1,
        "invalid_format": 1,
        "not_applicable": 16,
    }
    assert summary["mapping_summary"] == {
        "mapping_status": "source_claim_only_unmapped",
        "approved_relationships": 0,
        "candidate_identities": 0,
        "measurement_comparability": "not_assessed",
    }
    assert summary["skipped"] == {
        "arpav_blank_headers": 1,
        "fvg_blank_cas_rows": 2,
        "efsa_blank_param_rows": 1,
        "eea_blank_pollutant_rows": 2,
        "fvg_blank_param_rows": 2,
    }
    assert summary["methodology"]["status"] == "review_pending"
    assert summary["methodology"]["reviews"] == reviews

    before = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle.iterdir()
    }
    second = TermsQuery(bundle)
    first_result = {
        "search": query.search_terms(q="alcalinita", limit=2),
        "summary": query.terms_summary(),
        "provenance": query.provenance(),
        "limitations": query.limitations(),
        "reviews": query.methodology_reviews(),
    }
    second_result = {
        "search": second.search_terms(q="alcalinita", limit=2),
        "summary": second.terms_summary(),
        "provenance": second.provenance(),
        "limitations": second.limitations(),
        "reviews": second.methodology_reviews(),
    }
    serialized = json.dumps(first_result, ensure_ascii=False, sort_keys=True)
    assert serialized == json.dumps(
        second_result, ensure_ascii=False, sort_keys=True
    )
    assert str(tmp_path) not in serialized
    assert str(bundle.resolve()) not in serialized
    assert "/home/" not in serialized
    assert "environmental-data-storage" not in serialized
    after = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle.iterdir()
    }
    assert after == before
    assert set(after) == {"manifest.json", "terms.parquet", "counts.json"}


def test_search_ranking_filters_same_text_and_cursor_binding(tmp_path, bundle):
    query = TermsQuery(bundle)
    all_result = query.search_terms()
    assert all_result["query"] == ""
    assert all_result["limit"] == 50
    assert all_result["total"] == 20
    assert all_result["next_cursor"] is None
    assert all_result["filters"] == {
        "source": None, "domain": None, "matrix": None, "role": None
    }
    expected_keys = set(TERM_COLUMNS) | {"same_text"}
    for item in all_result["items"]:
        assert set(item) == expected_keys
        assert item["mapping_status"] == "source_claim_only_unmapped"
        assert item["approved_relationship"] is False
        assert item["measurement_comparability"] == "not_assessed"
        assert item["candidate_identity"] is None
        assert "documented_vocabulary_notation" in item
        assert "documented_vocabulary_label" in item
        assert "documented_vocabulary_uri" in item
        assert "documented_vocabulary_status" in item
        if item["source_contract"] != "eea_air_quality":
            assert item["documented_vocabulary_notation"] is None
            assert item["documented_vocabulary_label"] is None
            assert item["documented_vocabulary_uri"] is None
            assert item["documented_vocabulary_status"] == (
                "no_authoritative_dictionary_acquired"
            )

    exact_cas = query.search_terms(q="71-55-6")
    assert exact_cas["total"] == 2
    assert all(
        item["role"] == "source_cas_claim"
        and item["raw_token"] == "71-55-6"
        and item["cas_syntax_status"] == "valid_syntax"
        for item in exact_cas["items"]
    )
    assert {item["raw_unit_label"] for item in exact_cas["items"]} == {
        "mg/l", "µg/l"
    }
    assert query.search_terms(q="71-55-7")["items"][0]["cas_syntax_status"] == (
        "invalid_check_digit"
    )
    assert query.search_terms(q="12345")["items"][0]["cas_syntax_status"] == (
        "invalid_format"
    )

    shared = query.search_terms(q="Alcalinità totale")
    assert shared["total"] == 3
    assert [item["source_contract"] for item in shared["items"]] == [
        "efsa_pesticides", "fvg_groundwater", "fvg_groundwater"
    ]
    efsa_item = shared["items"][0]
    fvg_items = shared["items"][1:]
    assert efsa_item["raw_token"] == "Alcalinità totale"
    assert all(item["raw_token"] == "Alcalinità totale" for item in fvg_items)
    assert efsa_item["source_field"] == "paramCode.base.param"
    assert all(item["source_field"] == "parametro" for item in fvg_items)
    assert efsa_item["domain"] == "food"
    assert all(item["domain"] == "water" for item in fvg_items)
    assert {item["raw_unit_label"] for item in fvg_items} == {"mg/l", "µg/l"}
    efsa_entry = {
        "source_contract": "efsa_pesticides",
        "source_field": "paramCode.base.param",
        "role": "reported_parameter_code",
        "raw_token": "Alcalinità totale",
    }
    fvg_entry = {
        "source_contract": "fvg_groundwater",
        "source_field": "parametro",
        "role": "reported_parameter",
        "raw_token": "Alcalinità totale",
    }
    assert efsa_item["same_text"] == [fvg_entry]
    for fvg_item in fvg_items:
        assert fvg_item["same_text"] == [efsa_entry, fvg_entry]
    assert len({item["term_id"] for item in shared["items"]}) == 3

    normalized = query.search_terms(q="alcalinita totale")
    assert normalized["total"] == 3
    assert normalized["query"] == "alcalinita totale"
    assert [item["source_contract"] for item in normalized["items"]] == [
        "efsa_pesticides", "fvg_groundwater", "fvg_groundwater"
    ]
    assert all(
        item["raw_token"] == "Alcalinità totale"
        for item in normalized["items"]
    )
    prefix = query.search_terms(q="alcalinita")
    assert {item["source_contract"] for item in prefix["items"]} == {
        "efsa_pesticides", "fvg_groundwater"
    }
    contains = query.search_terms(q="totale")
    assert {item["source_contract"] for item in contains["items"]} == {
        "efsa_pesticides", "fvg_groundwater"
    }
    empty_normalized = query.search_terms(q="\u0301")
    assert empty_normalized["total"] == 0
    assert empty_normalized["items"] == []

    arpav_exact = query.search_terms(q="2,4 - D µg/l")
    assert arpav_exact["total"] == 1
    assert arpav_exact["items"][0]["raw_token"] == "2,4 - D µg/l"
    assert arpav_exact["items"][0]["source_field_index"] == 11
    endosulfan = query.search_terms(
        q="Endosulfan (somma isomeri alfa e beta)  µg/l"
    )
    assert endosulfan["items"][0]["raw_token"] == (
        "Endosulfan (somma isomeri alfa e beta)  µg/l"
    )
    endosulfan_single_space = query.search_terms(
        q="Endosulfan (somma isomeri alfa e beta) µg/l"
    )
    assert endosulfan_single_space["items"][0]["raw_token"] == (
        "Endosulfan (somma isomeri alfa e beta)  µg/l"
    )

    eea_terms = query.search_terms(source="eea_air_quality")
    assert eea_terms["total"] == 6
    eea_by_code = {
        item["raw_token"]: item for item in eea_terms["items"]
    }
    assert eea_by_code["1"]["documented_vocabulary_notation"] == "SO2"
    assert eea_by_code["1"]["documented_vocabulary_label"] == (
        "Sulphur dioxide (air)"
    )
    assert eea_by_code["1"]["documented_vocabulary_uri"] == (
        "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/1"
    )
    assert eea_by_code["1"]["documented_vocabulary_status"] == (
        "documented_source_vocabulary_label"
    )
    assert eea_by_code["10"]["documented_vocabulary_notation"] == "CO"
    assert eea_by_code["10"]["documented_vocabulary_label"] == (
        "Carbon monoxide (air)"
    )
    assert eea_by_code["10"]["documented_vocabulary_uri"] == (
        "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/10"
    )
    assert eea_by_code["999"]["documented_vocabulary_notation"] is None
    assert eea_by_code["999"]["documented_vocabulary_label"] is None
    assert eea_by_code["999"]["documented_vocabulary_uri"] is None
    assert eea_by_code["999"]["documented_vocabulary_status"] == (
        "documented_vocabulary_label_unavailable"
    )
    eea_code20 = [
        item for item in eea_terms["items"] if item["raw_token"] == "20"
    ]
    assert len(eea_code20) == 2
    assert {item["raw_unit_label"] for item in eea_code20} == {None, "ug.m-3"}
    assert all(
        item["documented_vocabulary_notation"] == "C6H6"
        and item["documented_vocabulary_label"] == "Benzene (air)"
        for item in eea_code20
    )
    for item in eea_terms["items"]:
        assert item["mapping_status"] == "source_claim_only_unmapped"
        assert item["approved_relationship"] is False
        assert item["measurement_comparability"] == "not_assessed"
        assert item["candidate_identity"] is None

    assert query.search_terms(domain="food")["total"] == 2
    assert query.search_terms(domain="water")["total"] == 12
    assert query.search_terms(matrix="groundwater")["total"] == 9
    assert query.search_terms(role="header_hint")["total"] == 3
    combined = query.search_terms(
        source="fvg_groundwater", role="reported_parameter"
    )
    assert combined["total"] == 5
    assert combined["filters"] == {
        "source": "fvg_groundwater",
        "domain": None,
        "matrix": None,
        "role": "reported_parameter",
    }
    assert all(
        item["source_contract"] == "fvg_groundwater"
        and item["role"] == "reported_parameter"
        for item in combined["items"]
    )
    filtered_same_text = query.search_terms(
        q="Alcalinità totale", source="efsa_pesticides"
    )
    assert filtered_same_text["total"] == 1
    assert filtered_same_text["items"][0]["same_text"] == [fvg_entry]

    for bad_filter in (
        {"source": "other"},
        {"domain": "soil"},
        {"matrix": "unknown matrix"},
        {"role": "other_role"},
        {"source": ""},
        {"source": 1},
        {"domain": None},
    ):
        if bad_filter == {"domain": None}:
            continue
        with pytest.raises(TermsQueryError) as info:
            query.search_terms(**bad_filter)
        assert info.value.code == "invalid_query"

    page1 = query.search_terms(limit=4)
    assert len(page1["items"]) == 4
    assert page1["next_cursor"]
    page2 = query.search_terms(limit=4, cursor=page1["next_cursor"])
    assert len(page2["items"]) == 4
    cursor = page1["next_cursor"]
    with pytest.raises(TermsQueryError) as info:
        query.search_terms(q="alcalinita", limit=4, cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(TermsQueryError) as info:
        query.search_terms(limit=5, cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(TermsQueryError) as info:
        query.search_terms(limit=4, source="eea_air_quality", cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(TermsQueryError) as info:
        query.search_terms(limit=4, cursor=cursor + "A")
    assert info.value.code == "invalid_cursor"
    with pytest.raises(TermsQueryError) as info:
        query.search_terms(limit=4, cursor="bad!!")
    assert info.value.code == "invalid_cursor"

    other_release = _copy_bundle(bundle, tmp_path, "rel-other-terms")
    other_query = TermsQuery(other_release)
    with pytest.raises(TermsQueryError) as info:
        other_query.search_terms(limit=4, cursor=cursor)
    assert info.value.code == "invalid_cursor"

    for offset in (10**30, MAX_CURSOR_OFFSET + 1):
        forged = _forge_cursor(
            release=bundle.name,
            query="",
            filters={
                "source": None, "domain": None, "matrix": None, "role": None
            },
            limit=50,
            offset=offset,
        )
        with pytest.raises(TermsQueryError) as info:
            query.search_terms(cursor=forged)
        assert info.value.code == "invalid_cursor"

    for bad_limit in (0, 101, -1, True, False, "5", 1.0, None):
        with pytest.raises(TermsQueryError) as info:
            query.search_terms(limit=bad_limit)
        assert info.value.code == "invalid_limit"
    for bad_q in (5, None, ["x"], "x" * 201):
        with pytest.raises(TermsQueryError) as info:
            query.search_terms(q=bad_q)
        assert info.value.code == "invalid_query"


def test_documented_vocabulary_search_and_raw_code_priority(tmp_path, monkeypatch):
    bundle = make_no2_bundle(tmp_path, monkeypatch)
    query = TermsQuery(bundle)

    raw_code = query.search_terms(q="8")
    assert raw_code["items"][0]["source_contract"] == "eea_air_quality"
    assert raw_code["items"][0]["raw_token"] == "8"
    assert raw_code["items"][0]["documented_vocabulary_notation"] == "NO2"
    assert raw_code["items"][0]["documented_vocabulary_label"] == (
        "Nitrogen dioxide (air)"
    )
    assert raw_code["items"][0]["mapping_status"] == "source_claim_only_unmapped"
    assert raw_code["items"][0]["approved_relationship"] is False
    assert raw_code["items"][0]["measurement_comparability"] == "not_assessed"
    assert raw_code["items"][0]["candidate_identity"] is None

    for q in ("NO2", "no2", "No2"):
        result = query.search_terms(q=q)
        matches = [
            item for item in result["items"]
            if item["source_contract"] == "eea_air_quality"
            and item["raw_token"] == "8"
        ]
        assert matches, q
        item = matches[0]
        assert item["documented_vocabulary_notation"] == "NO2"
        assert item["documented_vocabulary_label"] == "Nitrogen dioxide (air)"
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

    for q in ("Nitrogen dioxide (air)", "nitrogen dioxide", "nitrogen"):
        result = query.search_terms(q=q)
        matches = [
            item for item in result["items"]
            if item["source_contract"] == "eea_air_quality"
            and item["raw_token"] == "8"
        ]
        assert matches, q
        assert matches[0]["documented_vocabulary_label"] == (
            "Nitrogen dioxide (air)"
        )

    filtered = query.search_terms(q="NO2", source="efsa_pesticides")
    assert all(
        item["source_contract"] != "eea_air_quality"
        for item in filtered["items"]
    )
