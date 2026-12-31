from datetime import date
from pathlib import Path

import yaml

from edh.catalog import Dataset

SPRINT_PATH = Path(__file__).resolve().parents[1] / "catalog" / "datasets" / "sprint-environment.yaml"

EXPECTED = {
    "ispra-catasto-rifiuti-urbani-comunale-2023",
    "ispra-catasto-rifiuti-urbani-comunale-2022",
    "ispra-catasto-rifiuti-urbani-comunale-2021",
    "ispra-catasto-rifiuti-urbani-comunale-2020",
    "arpat-toscana-qualita-aria-oraria-ar-2008",
    "arpat-toscana-qualita-aria-oraria-fi-2008",
    "arpat-toscana-qualita-aria-oraria-ar-2015",
    "arpat-toscana-qualita-aria-oraria-fi-2024",
    "arpa-puglia-meteo-rrqa-andria-2024",
    "eea-air-quality-it-2023-01",
}


def load_sprint() -> dict[str, Dataset]:
    entries = yaml.safe_load(SPRINT_PATH.read_text(encoding="utf-8"))
    assert isinstance(entries, list)
    datasets = {}
    for entry in entries:
        dataset = Dataset.model_validate(entry)
        assert dataset.id not in datasets
        datasets[dataset.id] = dataset
    return datasets


def test_sprint_catalogue_ids_and_eligibility():
    datasets = load_sprint()
    assert set(datasets) == EXPECTED
    for dataset in datasets.values():
        assert dataset.eligible, dataset.id
        assert dataset.access_status in {"verified_headers", "verified_api"}
        assert dataset.last_verified == date(2026, 12, 31)
        assert dataset.human_review_required is True
        assert dataset.license
        assert dataset.distribution is not None
        assert dataset.distribution.authentication == "none"
        assert dataset.distribution.url.startswith("https://")
        assert dataset.distribution.filename
        assert dataset.distribution.format in {"csv", "zip"}
        assert (dataset.distribution.size_bytes or 0) > 0
        assert dataset.limitations
        assert dataset.access_notes


def test_ispra_entries_use_preamble_delimiter_options():
    datasets = load_sprint()
    for year in (2020, 2021, 2022, 2023):
        dataset = datasets[f"ispra-catasto-rifiuti-urbani-comunale-{year}"]
        assert dataset.distribution is not None
        options = dataset.distribution.csv_profile
        assert options is not None
        assert options.skip_rows == 1
        assert options.delimiter == ";"
        assert f"aa={year}" in dataset.distribution.url
        assert dataset.license == "CC-BY-4.0"


def test_eea_export_is_bounded_and_arpat_licence_is_explicit():
    datasets = load_sprint()
    eea = datasets["eea-air-quality-it-2023-01"]
    assert eea.distribution is not None
    assert eea.distribution.filtered_export is not None
    assert eea.distribution.filtered_export.max_bytes <= 100_000_000
    params = eea.distribution.filtered_export.parameters
    assert params["countries"] == ["IT"]
    assert params["dateTimeStart"] == "2023-01-01T00:00:00Z"
    assert params["dateTimeEnd"] == "2023-02-01T00:00:00Z"

    for dataset_id, dataset in datasets.items():
        if dataset_id.startswith("arpat-toscana-qualita-aria-oraria-"):
            assert dataset.license == "CC-BY-NC-SA-4.0"
            assert dataset.access_restrictions
            assert dataset.distribution is not None
            assert dataset.distribution.format == "zip"
