import json
from pathlib import Path

import pytest
import yaml

from edh.catalog import Dataset
from edh.profile import (
    POS_DETAIL_COLUMNS,
    POS_SOURCE_COLUMNS,
    POS_SUPPRESSION_COLUMNS,
    POS_TOTAL_COLUMNS,
    profile_materialized_rows,
)

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE_FILE = ROOT / "catalog" / "datasets" / "sprint-demographics.yaml"
CONTRACTS_FILE = ROOT / "docs" / "sprint-preview-contracts.yaml"
POS_DATASET_ID = "istat-popolazione-residente-comuni-2025"

EXPECTED_IDS = {
    *(f"istat-popolazione-residente-comuni-{year}" for year in range(2019, 2027)),
    *(f"istat-bilancio-demografico-comuni-{year}" for year in range(2019, 2026)),
    "istat-elenco-comuni-italiani",
    "istat-variazioni-amministrative-comuni-1991-2025",
    "istat-bilancio-annuale-demografia-comunale-1991-2025",
    "anpr-archivio-storico-comuni",
}


def load_entries():
    raw = yaml.safe_load(CATALOGUE_FILE.read_text(encoding="utf-8"))
    assert isinstance(raw, list)
    return [Dataset.model_validate(item) for item in raw]


def test_stream_a_catalogue_entries_are_valid_and_eligible():
    entries = load_entries()
    ids = {entry.id for entry in entries}
    assert ids == EXPECTED_IDS
    for entry in entries:
        assert entry.domain == "cross-domain"
        assert entry.access_status == "verified_headers"
        assert entry.license == "CC-BY-4.0"
        assert entry.human_review_required is True
        assert entry.last_verified is not None
        assert str(entry.last_verified) == "2026-12-31"
        assert entry.eligible
        assert entry.distribution is not None
        assert entry.distribution.authentication == "none"
        assert entry.distribution.size_bytes is not None
        assert entry.distribution.format in {"zip", "xlsx", "csv"}
        assert any("publication eligibility not cleared" in item.lower() for item in entry.limitations)


def test_stream_a_geography_targets_and_limitations():
    entries = {entry.id: entry for entry in load_entries()}
    for year in range(2019, 2027):
        entry = entries[f"istat-popolazione-residente-comuni-{year}"]
        assert entry.distribution.filename == f"POSAS_{year}_it_Comuni.zip"
        assert "999" in " ".join(entry.limitations)
    for year in range(2019, 2026):
        entry = entries[f"istat-bilancio-demografico-comuni-{year}"]
        assert entry.distribution.filename == f"P2_{year}_it_Comuni.zip"
    comuni = entries["istat-elenco-comuni-italiani"]
    assert comuni.distribution.url.endswith("Elenco-comuni-italiani.xlsx")
    assert comuni.distribution.format == "xlsx"
    anpr = entries["anpr-archivio-storico-comuni"]
    assert anpr.distribution.url == "https://anpr.interno.gov.it/wp-content/uploads/ANPR_archivio_comuni.csv"
    assert any("COD_DENOM" in item and "crosswalk" in item for item in anpr.limitations)
    variazioni = entries["istat-variazioni-amministrative-comuni-1991-2025"]
    assert any("not record-level" in item.lower() for item in variazioni.limitations)


def test_materialized_header_newlines_are_normalized(tmp_path):
    result = profile_materialized_rows(
        [["Code", "Name\n(line two)", "Value"], ["1", "A", "10"]],
        tmp_path, 10_000_000, "fixture", "header-newline",
    )
    assert [column["name"] for column in result["columns"]] == ["Code", "Name (line two)", "Value"]
    assert result["record_count"] == 1


def test_csv_profile_preserves_all_null_rows_and_header_newlines(tmp_path):
    import hashlib
    from edh.profile import profile_csv_with_options
    source = tmp_path / "source.csv"
    source.write_text('Code;"Name\n(line two)";Value\n1;A;10\n;;\n2;;\n', encoding="utf-8")
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    profile = profile_csv_with_options(source, tmp_path, 10_000_000, "fixture", 0, ";")
    assert source.read_bytes() and hashlib.sha256(source.read_bytes()).hexdigest() == before
    assert [c["name"] for c in profile["columns"]] == ["Code", "Name (line two)", "Value"]
    assert profile["record_count"] == 3
    assert profile["all_null_rows"] == 1


def pos_fixture_rows(header=None):
    columns = list(header or POS_SOURCE_COLUMNS)

    def make_row(code, age, null_suppression):
        values = {name: "0" for name in POS_SOURCE_COLUMNS}
        values["Codice comune"] = code
        values["Comune"] = "Comune test"
        values["Età"] = age
        for name in POS_SUPPRESSION_COLUMNS:
            values[name] = "" if null_suppression else "0"
        return [values.get(name, "") for name in columns]

    return [
        columns,
        make_row("028001", "0", True),
        make_row("028001", "999", False),
    ]


def load_preview_contract(dataset_id):
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    return next(
        contract for contract in document["contracts"]
        if contract["dataset_id"] == dataset_id)


def test_pos_wide_schema_field_checks_and_suppression_counts(tmp_path):
    profile = profile_materialized_rows(
        pos_fixture_rows(), tmp_path, 10_000_000, POS_DATASET_ID, "pos")
    checks = profile["documented_field_checks"]
    assert checks["source_layout"] == "wide"
    assert checks["source_columns"] == list(POS_SOURCE_COLUMNS)
    assert checks["source_ids"] == ["Codice comune", "Età"]
    assert checks["normalised_dimensions"] == ["sex", "marital_status"]
    assert checks["detail_columns"] == list(POS_DETAIL_COLUMNS)
    assert checks["marital_status_columns"] == list(POS_DETAIL_COLUMNS)
    assert checks["totals_columns"] == list(POS_TOTAL_COLUMNS)
    assert checks["suppression_columns"] == list(POS_SUPPRESSION_COLUMNS)
    assert checks["eta_999_row_count"] == 1
    assert checks["aggregate_age_999_row_count"] == 1
    assert set(checks["suppression_null_counts"]) == set(POS_SUPPRESSION_COLUMNS)
    assert all(count == 1 for count in checks["suppression_null_counts"].values())
    assert checks["suppression_null_cells_total"] == len(POS_SUPPRESSION_COLUMNS)
    assert "double-counting" in checks["totals_note"]
    assert "never as zero" in checks["suppression_note"]
    null_counts = {column["name"]: column["null_count"] for column in profile["columns"]}
    assert all(null_counts[name] == 1 for name in POS_SUPPRESSION_COLUMNS)
    assert all(null_counts[name] == 0 for name in POS_TOTAL_COLUMNS)


def test_pos_schema_drift_is_rejected(tmp_path):
    renamed = ["Sesso" if name == "Totale" else name for name in POS_SOURCE_COLUMNS]
    with pytest.raises(ValueError, match="POS source schema drift"):
        profile_materialized_rows(
            pos_fixture_rows(renamed), tmp_path, 10_000_000, POS_DATASET_ID, "pos")
    reordered = list(POS_SOURCE_COLUMNS)
    reordered[0], reordered[1] = reordered[1], reordered[0]
    with pytest.raises(ValueError, match="column order differs"):
        profile_materialized_rows(
            pos_fixture_rows(reordered), tmp_path, 10_000_000, POS_DATASET_ID, "pos")


def test_pos_contract_matches_wide_schema_and_real_profile():
    contract = load_preview_contract(POS_DATASET_ID)
    assert contract["source_layout"] == "wide"
    assert contract["source_columns"] == list(POS_SOURCE_COLUMNS)
    assert len(contract["source_columns"]) == 20
    assert contract["source_ids"] == ["Codice comune", "Età"]
    assert "Sesso" not in contract["source_ids"]
    assert "Stato civile" not in contract["source_ids"]
    assert "Sesso" not in contract["source_columns"]
    assert "Stato civile" not in contract["source_columns"]
    assert contract["grain"].startswith("municipality x age")
    assert "wide" in contract["grain"].lower()
    assert contract["normalised_dimensions"] == ["sex", "marital_status"]
    assert contract["totals_columns"] == list(POS_TOTAL_COLUMNS)
    assert contract["detail_columns"] == list(POS_DETAIL_COLUMNS)
    assert contract["marital_status_columns"] == list(POS_DETAIL_COLUMNS)
    assert contract["suppression_columns"] == list(POS_SUPPRESSION_COLUMNS)
    assert "double-count" in contract["double_counting_warning"]
    assert "never" in contract["suppression_handling"].lower()
    assert "zero" in contract["suppression_handling"].lower()

    storage = ROOT.parent / "environmental-data-storage"
    profiles = sorted((storage / "profiles" / POS_DATASET_ID).glob("*/profile.json"))
    if not profiles:
        pytest.skip("external POS profile not available; contract schema checks still ran")
    profile = json.loads(profiles[0].read_text(encoding="utf-8"))
    [member] = profile["files"]
    actual_columns = [column["name"] for column in member["columns"]]
    assert len(actual_columns) == 20
    assert contract["source_columns"] == actual_columns
    null_counts = {column["name"]: column["null_count"] for column in member["columns"]}
    observed_null_columns = {name for name, count in null_counts.items() if count > 0}
    assert observed_null_columns == set(contract["suppression_columns"])
