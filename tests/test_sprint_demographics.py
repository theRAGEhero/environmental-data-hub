from pathlib import Path

import yaml

from edh.catalog import Dataset
from edh.profile import profile_materialized_rows

CATALOGUE_FILE = Path(__file__).resolve().parents[1] / "catalog" / "datasets" / "sprint-demographics.yaml"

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
