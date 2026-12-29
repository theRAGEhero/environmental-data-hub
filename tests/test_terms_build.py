import csv
import hashlib
import io
import json
import os
import zipfile

import pytest

from edh import terms_build
from edh.build_bundle import canonical_json_bytes

SYNTH_WS1 = "a" * 40
SYNTH_WS2 = "b" * 40
SNAPSHOTS = {
    role: hashlib.sha256(f"snap-{role}".encode()).hexdigest()
    for role in terms_build.EXPECTED_INPUTS
}
CAS_NOTE = (
    "Controllo sintattico della cifra di controllo CAS; non è validazione "
    "di registro né identità approvata."
)


def _csv_bytes(rows, *, bom=True):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerows(rows)
    data = buffer.getvalue().encode("utf-8")
    return b"\xef\xbb\xbf" + data if bom else data


def _efsa_bytes():
    return _csv_bytes([
        [
            "paramCode.base.param", "paramType", "resType", "resUnit",
            "sampMatType", "extra_ignored",
        ],
        ["123", "PESTICIDE_RES", "RES", "UG/KG", "FOOD", "ignored-1"],
        ["123", "PESTICIDE_RES", "RES", "UG/KG", "FOOD", "ignored-2"],
        [
            "Alcalinità totale", "PESTICIDE_RES", "RES", "MG/KG", "FOOD",
            "ignored-3",
        ],
        ["", "PESTICIDE_RES", "RES", "UG/KG", "FOOD", ""],
    ])


def _eea_zip_bytes(tmp_path):
    import duckdb

    tmp_path.mkdir(parents=True, exist_ok=True)
    parquet = tmp_path / "_eea_member.parquet"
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
            "('1','ug.m-3','hour',42.5),"
            "('5','ug.m-3','hour',1.2),"
            "('10','mg.m-3','hour',3.0),"
            "('999','ug.m-3','hour',0.1),"
            "('20', NULL, NULL, 7.0),"
            "('20','ug.m-3', NULL, 8.0),"
            "(NULL,'ug.m-3','hour',5.0),"
            "('   ','ug.m-3','hour',6.0)"
        )
        database.execute(
            f"COPY eea TO '{parquet}' (FORMAT PARQUET)"
        )
    data = parquet.read_bytes()
    parquet.unlink()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("E1a/data.parquet", data)
    return buffer.getvalue()


def _efsa_zip_bytes():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("MOPER_ALL_DATA_SSD2__2024_IT.CSV", _efsa_bytes())
    return buffer.getvalue()


def _fvg_bytes():
    header = [
        "id", "parametro", "cas", "um", "matrice",
        "extra1", "extra2", "extra3", "extra4", "extra5", "extra6",
        "extra7", "extra8", "extra9", "extra10", "extra11", "extra12",
    ]
    assert len(header) == 17
    rows = [
        header,
        [
            "1", "Alcalinità totale", "71-55-6", "mg/l",
            "acque sotterranee",
            "x", "x", "x", "x", "x", "x", "x", "x", "x", "x", "x", "x",
        ],
        [
            "2", "Alcalinità totale", "71-55-6", "mg/l",
            "acque sotterranee",
            "y", "y", "y", "y", "y", "y", "y", "y", "y", "y", "y", "y",
        ],
        [
            "3", "1,2-Dicloroetilene (cis + trans)", "71-55-7", "µg/l",
            "acque sotterranee",
            "z", "z", "z", "z", "z", "z", "z", "z", "z", "z", "z", "z",
        ],
        [
            "4", "Atrazina", "12345", "µg/l", "acque sotterranee",
            "w", "w", "w", "w", "w", "w", "w", "w", "w", "w", "w", "w",
        ],
        [
            "5", "Atrazina", "", "µg/l", "acque sotterranee",
            "v", "v", "v", "v", "v", "v", "v", "v", "v", "v", "v", "v",
        ],
        [
            "6", "Glifosato", "  ", "µg/l", "acque sotterranee",
            "u", "u", "u", "u", "u", "u", "u", "u", "u", "u", "u", "u",
        ],
        [
            "7", "Alcalinità totale", "71-55-6", "µg/l",
            "acque sotterranee",
            "t", "t", "t", "t", "t", "t", "t", "t", "t", "t", "t", "t",
        ],
        [
            "8", "", "71-55-6", "mg/l", "acque sotterranee",
            "s", "s", "s", "s", "s", "s", "s", "s", "s", "s", "s", "s",
        ],
        [
            "9", "   ", "71-55-7", "µg/l", "acque sotterranee",
            "r", "r", "r", "r", "r", "r", "r", "r", "r", "r", "r", "r",
        ],
    ]
    return _csv_bytes(rows)


def _arpav_bytes():
    header = [
        "Anno",
        "Bacino idrografico",
        "Codice corpo idrico",
        "Corpo idrico",
        "Comune",
        "Prov",
        "CODICE DELLA STAZIONE",
        "X GAUSS BOAGA FUSO OVEST",
        "Y GAUSS BOAGA FUSO OVEST",
        "DATA",
        "2,4 - D µg/l",
        "Endosulfan (somma isomeri alfa e beta)  µg/l",
        "Glifosato (µg/l)",
        "",
    ]
    return _csv_bytes([header])


def _payloads(tmp_path):
    return {
        "efsa_pesticides": _efsa_zip_bytes(),
        "eea_air_quality": _eea_zip_bytes(tmp_path),
        "fvg_groundwater": _fvg_bytes(),
        "arpav_river_pesticides": _arpav_bytes(),
    }


def make_inputs(base_dir, monkeypatch, *, payloads=None, pin_mutator=None):
    inputs = base_dir / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    payloads = _payloads(base_dir) if payloads is None else payloads
    expected_inputs = {}
    pin_files = []
    for role in terms_build.SOURCE_CONTRACTS:
        original = terms_build.EXPECTED_INPUTS[role]
        payload = payloads[role]
        digest = hashlib.sha256(payload).hexdigest()
        entry = {
            **original,
            "bytes": len(payload),
            "sha256": digest,
            "snapshot_id": SNAPSHOTS[role],
        }
        expected_inputs[role] = entry
        (inputs / original["name"]).write_bytes(payload)
        pin_files.append(dict(entry))
    monkeypatch.setattr(
        terms_build,
        "EXPECTED_EVIDENCE_COMMITS",
        {"ws1_commit": SYNTH_WS1, "ws2_commit": SYNTH_WS2},
    )
    monkeypatch.setattr(terms_build, "EXPECTED_INPUTS", expected_inputs)
    pin = {
        "schema_version": 1,
        "ws1_commit": SYNTH_WS1,
        "ws2_commit": SYNTH_WS2,
        "files": pin_files,
    }
    if pin_mutator is not None:
        pin_mutator(pin)
    pin_path = base_dir / "pin.json"
    pin_path.write_bytes(canonical_json_bytes(pin))
    return inputs, pin_path, payloads, expected_inputs


@pytest.fixture
def built_fixture(tmp_path, monkeypatch):
    inputs, pin, payloads, expected_inputs = make_inputs(tmp_path, monkeypatch)
    result = terms_build.build_terms(inputs, pin, tmp_path / "out")
    return result, inputs, pin, payloads, expected_inputs, tmp_path


def _terms_rows(version_dir):
    import duckdb

    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "true",
    }) as database:
        cursor = database.execute(
            f"SELECT * FROM read_parquet("
            f"'{version_dir / 'terms.parquet'}')"
        )
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]


def test_build_deterministic_allowlisted_extraction_and_counts(
    tmp_path, monkeypatch
):
    inputs, pin, payloads, expected_inputs = make_inputs(tmp_path, monkeypatch)
    root_a = tmp_path / "out-a"
    root_b = tmp_path / "out-b"
    first = terms_build.build_terms(inputs, pin, root_a)
    second = terms_build.build_terms(inputs, pin, root_b)
    assert first.version_id == second.version_id
    assert first.manifest_bytes == second.manifest_bytes
    assert first.reused is False and second.reused is False
    assert sorted(path.name for path in first.version_dir.iterdir()) == [
        "counts.json", "manifest.json", "terms.parquet"
    ]
    for name in ("terms.parquet", "counts.json"):
        assert (first.version_dir / name).read_bytes() == (
            second.version_dir / name
        ).read_bytes()
    third = terms_build.build_terms(inputs, pin, root_a)
    assert third.reused is True
    assert third.version_id == first.version_id

    counts = json.loads((first.version_dir / "counts.json").read_bytes())
    assert set(counts) == {
        "schema_version",
        "pin",
        "sources",
        "terms",
        "cas_syntax_counts",
        "skipped",
        "mapping_summary",
        "documented_vocabularies",
    }
    assert counts["schema_version"] == 1
    assert counts["pin"] == {
        "ws1_commit": SYNTH_WS1,
        "ws2_commit": SYNTH_WS2,
    }
    assert set(counts["sources"]) == set(terms_build.SOURCE_CONTRACTS)
    for role, entry in counts["sources"].items():
        assert entry == {
            "dataset_id": expected_inputs[role]["dataset_id"],
            "publisher": expected_inputs[role]["publisher"],
            "snapshot_id": SNAPSHOTS[role],
            "source_input": expected_inputs[role]["name"],
            "source_member": expected_inputs[role]["member"],
            "domain": expected_inputs[role]["domain"],
            "matrix": expected_inputs[role]["matrix"],
            "release": expected_inputs[role]["release"],
            "programme": expected_inputs[role]["programme"],
            "namespace": expected_inputs[role]["namespace"],
            "license": expected_inputs[role]["license"],
        }
    assert counts["terms"]["total_rows"] == 20
    assert counts["terms"]["by_source_contract"] == {
        "arpav_river_pesticides": 3,
        "eea_air_quality": 6,
        "efsa_pesticides": 2,
        "fvg_groundwater": 9,
    }
    assert counts["terms"]["by_role"] == {
        "header_hint": 3,
        "reported_parameter": 5,
        "reported_parameter_code": 8,
        "source_cas_claim": 4,
    }
    assert counts["terms"]["by_domain"] == {
        "air": 6, "food": 2, "water": 12
    }
    assert counts["terms"]["by_matrix"] == {
        "ambient air": 6,
        "food": 2,
        "groundwater": 9,
        "rivers and lakes": 3,
    }
    assert counts["terms"]["by_source_field"] == {
        "Pollutant": 6,
        "cas": 4,
        "column_header": 3,
        "paramCode.base.param": 2,
        "parametro": 5,
    }
    assert counts["cas_syntax_counts"] == {
        "valid_syntax": 2,
        "invalid_check_digit": 1,
        "invalid_format": 1,
        "not_applicable": 16,
    }
    assert counts["documented_vocabularies"] == {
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
    assert counts["skipped"] == {
        "arpav_blank_headers": 1,
        "fvg_blank_cas_rows": 2,
        "efsa_blank_param_rows": 1,
        "eea_blank_pollutant_rows": 2,
        "fvg_blank_param_rows": 2,
    }
    assert counts["mapping_summary"] == {
        "mapping_status": "source_claim_only_unmapped",
        "approved_relationships": 0,
        "candidate_identities": 0,
        "measurement_comparability": "not_assessed",
    }

    rows = _terms_rows(first.version_dir)
    assert len(rows) == 20
    assert len({row["term_id"] for row in rows}) == 20
    assert set(rows[0]) == {
        name for name, _sql_type in terms_build.TERM_COLUMNS
    }
    assert not any(
        "freq" in name.casefold() or "count" in name.casefold()
        for name in rows[0]
    )
    for row in rows:
        assert row["mapping_status"] == "source_claim_only_unmapped"
        assert row["approved_relationship"] is False
        assert row["measurement_comparability"] == "not_assessed"
        assert row["candidate_identity"] is None
        assert row["exact_key"] == row["raw_token"]
    assert [row["source_contract"] for row in rows] == sorted(
        row["source_contract"] for row in rows
    )

    by_token_key = {
        (row["source_contract"], row["role"], row["raw_token"]): row
        for row in rows
    }
    efsa = by_token_key[
        ("efsa_pesticides", "reported_parameter_code", "123")
    ]
    assert efsa["source_field"] == "paramCode.base.param"
    assert efsa["source_field_index"] is None
    assert efsa["raw_qualifier_label"] == "RES"
    assert efsa["raw_unit_label"] == "UG/KG"
    assert efsa["raw_matrix_label"] == "FOOD"
    assert efsa["raw_context_label"] == "PESTICIDE_RES"
    assert efsa["raw_related_label"] is None
    assert efsa["domain"] == "food"
    assert efsa["matrix"] == "food"
    assert efsa["source_input"] == "MOPER_ALL_DATA_SSD2_2024_IT.ZIP"
    assert efsa["source_member"] == "MOPER_ALL_DATA_SSD2__2024_IT.CSV"
    assert efsa["cas_syntax_status"] == "not_applicable"
    assert efsa["cas_syntax_note"] is None

    eea = by_token_key[("eea_air_quality", "reported_parameter_code", "1")]
    assert eea["raw_unit_label"] == "ug.m-3"
    assert eea["raw_context_label"] == "hour"
    assert eea["raw_matrix_label"] is None
    assert eea["raw_qualifier_label"] is None
    assert eea["source_member"] == "E1a/data.parquet"
    assert eea["domain"] == "air"
    assert eea["matrix"] == "ambient air"
    assert eea["documented_vocabulary_notation"] == "SO2"
    assert eea["documented_vocabulary_label"] == "Sulphur dioxide (air)"
    assert eea["documented_vocabulary_uri"] == (
        "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/1"
    )
    assert eea["documented_vocabulary_status"] == (
        "documented_source_vocabulary_label"
    )
    eea_co = by_token_key[("eea_air_quality", "reported_parameter_code", "10")]
    assert eea_co["documented_vocabulary_notation"] == "CO"
    assert eea_co["documented_vocabulary_label"] == "Carbon monoxide (air)"
    assert eea_co["documented_vocabulary_uri"] == (
        "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/10"
    )
    assert eea_co["documented_vocabulary_status"] == (
        "documented_source_vocabulary_label"
    )
    eea_unknown = by_token_key[
        ("eea_air_quality", "reported_parameter_code", "999")
    ]
    assert eea_unknown["documented_vocabulary_notation"] is None
    assert eea_unknown["documented_vocabulary_label"] is None
    assert eea_unknown["documented_vocabulary_uri"] is None
    assert eea_unknown["documented_vocabulary_status"] == (
        "documented_vocabulary_label_unavailable"
    )
    eea_pm10 = by_token_key[
        ("eea_air_quality", "reported_parameter_code", "5")
    ]
    assert eea_pm10["documented_vocabulary_notation"] == "PM10"
    assert eea_pm10["documented_vocabulary_label"] == (
        "Particulate matter < 10 µm (aerosol)"
    )
    eea_code20_rows = [
        row for row in rows
        if row["source_contract"] == "eea_air_quality"
        and row["raw_token"] == "20"
    ]
    assert len(eea_code20_rows) == 2
    assert [row["raw_unit_label"] for row in eea_code20_rows] == [
        None, "ug.m-3"
    ]
    assert [row["raw_context_label"] for row in eea_code20_rows] == [None, None]
    assert all(
        row["documented_vocabulary_notation"] == "C6H6"
        and row["documented_vocabulary_label"] == "Benzene (air)"
        and row["documented_vocabulary_uri"]
        == "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/20"
        and row["documented_vocabulary_status"]
        == "documented_source_vocabulary_label"
        for row in eea_code20_rows
    )
    eea_rows = [
        row for row in rows if row["source_contract"] == "eea_air_quality"
    ]
    assert len(eea_rows) == 6
    assert all(row["raw_token"].strip() != "" for row in eea_rows)

    shared_rows = [
        row for row in rows
        if row["source_contract"] == "fvg_groundwater"
        and row["role"] == "reported_parameter"
        and row["raw_token"] == "Alcalinità totale"
    ]
    assert {row["raw_unit_label"] for row in shared_rows} == {"mg/l", "µg/l"}
    shared = next(row for row in shared_rows if row["raw_unit_label"] == "mg/l")
    assert shared["raw_matrix_label"] == "acque sotterranee"
    assert shared["raw_qualifier_label"] is None
    assert shared["raw_related_label"] is None
    assert shared["search_key"] == "alcalinita totale"
    assert shared["raw_token"] == "Alcalinità totale"
    assert shared["domain"] == "water"
    assert shared["matrix"] == "groundwater"
    assert shared["documented_vocabulary_notation"] is None
    assert shared["documented_vocabulary_label"] is None
    assert shared["documented_vocabulary_uri"] is None
    assert shared["documented_vocabulary_status"] == (
        "no_authoritative_dictionary_acquired"
    )
    assert efsa["documented_vocabulary_notation"] is None
    assert efsa["documented_vocabulary_label"] is None
    assert efsa["documented_vocabulary_uri"] is None
    assert efsa["documented_vocabulary_status"] == (
        "no_authoritative_dictionary_acquired"
    )

    multi = by_token_key[(
        "fvg_groundwater",
        "reported_parameter",
        "1,2-Dicloroetilene (cis + trans)",
    )]
    assert multi["raw_token"] == "1,2-Dicloroetilene (cis + trans)"

    cas_valid_rows = [
        row for row in rows
        if row["source_contract"] == "fvg_groundwater"
        and row["role"] == "source_cas_claim"
        and row["raw_token"] == "71-55-6"
    ]
    assert {row["raw_unit_label"] for row in cas_valid_rows} == {"mg/l", "µg/l"}
    cas_valid = next(row for row in cas_valid_rows if row["raw_unit_label"] == "mg/l")
    assert cas_valid["cas_syntax_status"] == "valid_syntax"
    assert cas_valid["cas_syntax_note"] == CAS_NOTE
    assert cas_valid["raw_related_label"] == "Alcalinità totale"
    assert cas_valid["source_field"] == "cas"
    assert cas_valid["raw_unit_label"] == "mg/l"
    cas_check = by_token_key[
        ("fvg_groundwater", "source_cas_claim", "71-55-7")
    ]
    assert cas_check["cas_syntax_status"] == "invalid_check_digit"
    assert cas_check["cas_syntax_note"] == CAS_NOTE
    assert cas_check["raw_related_label"] == (
        "1,2-Dicloroetilene (cis + trans)"
    )
    cas_format = by_token_key[
        ("fvg_groundwater", "source_cas_claim", "12345")
    ]
    assert cas_format["cas_syntax_status"] == "invalid_format"
    assert cas_format["cas_syntax_note"] == CAS_NOTE

    arpav_rows = [
        row for row in rows
        if row["source_contract"] == "arpav_river_pesticides"
    ]
    assert len(arpav_rows) == 3
    assert [row["source_field_index"] for row in arpav_rows] == [11, 12, 13]
    assert [row["raw_token"] for row in arpav_rows] == [
        "2,4 - D µg/l",
        "Endosulfan (somma isomeri alfa e beta)  µg/l",
        "Glifosato (µg/l)",
    ]
    assert all(row["role"] == "header_hint" for row in arpav_rows)
    assert all(row["source_field"] == "column_header" for row in arpav_rows)
    assert all(row["domain"] == "water" for row in arpav_rows)
    assert all(row["matrix"] == "rivers and lakes" for row in arpav_rows)
    assert all(row["source_member"] is None for row in arpav_rows)
    assert all(
        row["documented_vocabulary_notation"] is None
        and row["documented_vocabulary_label"] is None
        and row["documented_vocabulary_uri"] is None
        and row["documented_vocabulary_status"]
        == "no_authoritative_dictionary_acquired"
        for row in arpav_rows
    )
    fvg_rows = [
        row for row in rows if row["source_contract"] == "fvg_groundwater"
    ]
    assert len(fvg_rows) == 9
    assert all(row["raw_token"].strip() != "" for row in fvg_rows)


def test_bounded_zip_stream_rejects_decompressed_cap_overflow():
    stream = terms_build._BoundedZipStream(io.BytesIO(b"abcdef"), 5)
    assert stream.read(3) == b"abc"
    with pytest.raises(terms_build.TermsBuildError, match="decompressed"):
        stream.read(3)


def test_pin_input_and_output_guards(tmp_path, monkeypatch):
    base = tmp_path / "base"
    inputs, pin, payloads, _ = make_inputs(base, monkeypatch)
    assert terms_build.build_terms(inputs, pin, base / "ok").version_id

    def check_pin(name, mutator):
        case = tmp_path / f"pin-{name}"
        case_inputs, case_pin, _, _ = make_inputs(case, monkeypatch)
        document = json.loads(case_pin.read_text(encoding="utf-8"))
        mutator(document)
        case_pin.write_bytes(canonical_json_bytes(document))
        with pytest.raises(terms_build.TermsBuildError):
            terms_build.build_terms(case_inputs, case_pin, case / "out")
        assert not (case / "out").exists()

    check_pin("ws1", lambda doc: doc.__setitem__("ws1_commit", "c" * 40))
    check_pin("ws2", lambda doc: doc.__setitem__("ws2_commit", "c" * 40))
    check_pin("schema", lambda doc: doc.__setitem__("schema_version", 2))
    check_pin("extra-top", lambda doc: doc.__setitem__("extra", 1))
    check_pin(
        "extra-file-key",
        lambda doc: doc["files"][0].__setitem__("extra", "x"),
    )
    check_pin(
        "missing-file-key",
        lambda doc: doc["files"][0].pop("member"),
    )
    for field in (
        "name", "bytes", "sha256", "role", "dataset_id", "snapshot_id",
        "member", "publisher", "domain", "matrix", "release", "programme",
        "namespace", "license",
    ):
        def mutate(doc, field=field):
            value = doc["files"][0][field]
            if field in {"bytes"}:
                doc["files"][0][field] = value + 1
            elif field == "member":
                doc["files"][0][field] = "wrong.csv"
            elif field == "role":
                doc["files"][0][field] = "other_role"
            elif field == "name":
                doc["files"][0][field] = "other.zip"
            elif field == "sha256":
                doc["files"][0][field] = "0" * 64
            elif field == "snapshot_id":
                doc["files"][0][field] = "0" * 64
            else:
                doc["files"][0][field] = f"wrong-{field}"
        check_pin(f"field-{field}", mutate)
    check_pin(
        "extra-role",
        lambda doc: doc["files"].append(dict(doc["files"][0], role="extra_role")),
    )

    case = tmp_path / "malformed-pin"
    case_inputs, case_pin, _, _ = make_inputs(case, monkeypatch)
    case_pin.write_bytes(b"{not json")
    with pytest.raises(terms_build.TermsBuildError):
        terms_build.build_terms(case_inputs, case_pin, case / "out")

    case = tmp_path / "missing-input"
    case_inputs, case_pin, case_payloads, _ = make_inputs(case, monkeypatch)
    (case_inputs / "ARPAFVG_acque_sotterranee.csv").unlink()
    with pytest.raises(terms_build.TermsBuildError):
        terms_build.build_terms(case_inputs, case_pin, case / "out")

    case = tmp_path / "extra-input"
    case_inputs, case_pin, _, _ = make_inputs(case, monkeypatch)
    (case_inputs / "extra.csv").write_bytes(b"x")
    with pytest.raises(terms_build.TermsBuildError):
        terms_build.build_terms(case_inputs, case_pin, case / "out")

    case = tmp_path / "symlink-input"
    case_inputs, case_pin, case_payloads, _ = make_inputs(case, monkeypatch)
    target = case_inputs / "ARPAFVG_acque_sotterranee.csv"
    external = case / "external.csv"
    external.write_bytes(case_payloads["fvg_groundwater"])
    target.unlink()
    os.symlink(external, target)
    with pytest.raises(terms_build.TermsBuildError, match="symlink"):
        terms_build.build_terms(case_inputs, case_pin, case / "out")

    case = tmp_path / "changed-input"
    case_inputs, case_pin, _, _ = make_inputs(case, monkeypatch)
    target = case_inputs / "ARPAFVG_acque_sotterranee.csv"
    data = bytearray(target.read_bytes())
    data[-1] ^= 0x01
    target.write_bytes(bytes(data))
    with pytest.raises(terms_build.TermsBuildError, match="size|SHA-256|changed"):
        terms_build.build_terms(case_inputs, case_pin, case / "out")

    nested = inputs / "nested-out"
    with pytest.raises(terms_build.TermsBuildError, match="overlap"):
        terms_build.build_terms(inputs, pin, nested)
    assert not nested.exists()
    archive_out = tmp_path / "environmental-data-storage" / "out"
    with pytest.raises(terms_build.TermsBuildError, match="environmental-data-storage"):
        terms_build.build_terms(inputs, pin, archive_out)
    assert not archive_out.exists()


def test_allowlist_header_and_archive_member_failures(tmp_path, monkeypatch):
    # EFSA missing required column.
    case = tmp_path / "efsa-missing"
    payloads = _payloads(case)
    bad_csv = _efsa_bytes().replace(b"paramType,", b"paramTypeWrong,", 1)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("MOPER_ALL_DATA_SSD2__2024_IT.CSV", bad_csv)
    payloads["efsa_pesticides"] = buffer.getvalue()
    inputs, pin, _, _ = make_inputs(case, monkeypatch, payloads=payloads)
    with pytest.raises(terms_build.TermsBuildError, match="EFSA|column"):
        terms_build.build_terms(inputs, pin, case / "out")

    # EFSA missing archive member.
    case = tmp_path / "efsa-member"
    payloads = _payloads(case)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("other.csv", _efsa_bytes())
    payloads["efsa_pesticides"] = buffer.getvalue()
    inputs, pin, _, _ = make_inputs(case, monkeypatch, payloads=payloads)
    with pytest.raises(terms_build.TermsBuildError, match="member"):
        terms_build.build_terms(inputs, pin, case / "out")

    # EEA missing required parquet column.
    case = tmp_path / "eea-missing"
    payloads = _payloads(case)
    import duckdb

    parquet = case / "_bad_eea.parquet"
    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        database.execute(
            "CREATE TABLE eea (Pollutant VARCHAR, Unit VARCHAR)"
        )
        database.execute("INSERT INTO eea VALUES ('1','ug.m-3')")
        database.execute(f"COPY eea TO '{parquet}' (FORMAT PARQUET)")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("E1a/data.parquet", parquet.read_bytes())
    parquet.unlink()
    payloads["eea_air_quality"] = buffer.getvalue()
    inputs, pin, _, _ = make_inputs(case, monkeypatch, payloads=payloads)
    with pytest.raises(terms_build.TermsBuildError, match="EEA|column"):
        terms_build.build_terms(inputs, pin, case / "out")

    # FVG missing required column.
    case = tmp_path / "fvg-missing"
    payloads = _payloads(case)
    payloads["fvg_groundwater"] = _csv_bytes([
        ["parametro", "um", "matrice"],
        ["Atrazina", "µg/l", "acque sotterranee"],
    ])
    inputs, pin, _, _ = make_inputs(case, monkeypatch, payloads=payloads)
    with pytest.raises(terms_build.TermsBuildError, match="FVG|column"):
        terms_build.build_terms(inputs, pin, case / "out")

    # ARPAV metadata header mismatch.
    case = tmp_path / "arpav-header"
    payloads = _payloads(case)
    payloads["arpav_river_pesticides"] = _csv_bytes([
        ["Anno", "wrong", "Codice corpo idrico", "Corpo idrico", "Comune",
         "Prov", "CODICE DELLA STAZIONE", "X GAUSS BOAGA FUSO OVEST",
         "Y GAUSS BOAGA FUSO OVEST", "DATA", "Param"],
    ])
    inputs, pin, _, _ = make_inputs(case, monkeypatch, payloads=payloads)
    with pytest.raises(terms_build.TermsBuildError, match="ARPAV|header"):
        terms_build.build_terms(inputs, pin, case / "out")

    # Duplicate required FVG header column.
    case = tmp_path / "fvg-duplicate-header"
    payloads = _payloads(case)
    header = [
        "id", "parametro", "cas", "um", "matrice", "parametro",
        "extra1", "extra2", "extra3", "extra4", "extra5", "extra6",
        "extra7", "extra8", "extra9", "extra10", "extra11",
    ]
    payloads["fvg_groundwater"] = _csv_bytes([header])
    inputs, pin, _, _ = make_inputs(case, monkeypatch, payloads=payloads)
    with pytest.raises(terms_build.TermsBuildError, match="FVG|column"):
        terms_build.build_terms(inputs, pin, case / "out")
