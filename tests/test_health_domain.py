from pathlib import Path

import pytest

from edh import cli
from edh.catalog import Dataset, load_catalogue


def health_entry():
    return {
        "id": "fixture-health-stat",
        "name": "Fixture health aggregate statistics",
        "publisher": "Fixture publisher",
        "landing_page": "https://example.test/health",
        "domain": "health",
        "dataset_type": "official aggregate health statistics",
        "last_verified": "2026-12-31",
        "access_status": "verified_api",
        "human_review_required": True,
        "license": "CC-BY-4.0",
        "limitations": ["Aggregate only; publication eligibility not cleared."],
        "distribution": {
            "url": "https://example.test/health.json",
            "filename": "health.json",
            "format": "json",
            "authentication": "none",
        },
    }


def test_health_domain_dataset_validates_and_is_eligible():
    dataset = Dataset.model_validate(health_entry())
    assert dataset.domain == "health"
    assert dataset.eligible


@pytest.mark.parametrize("domain", ["air", "water", "soil", "food", "industrial", "cross-domain"])
def test_existing_domains_remain_valid(domain):
    entry = {**health_entry(), "domain": domain}
    assert Dataset.model_validate(entry).domain == domain


def test_invalid_domain_is_rejected():
    with pytest.raises(ValueError):
        Dataset.model_validate({**health_entry(), "domain": "unknown-domain"})


def test_load_catalogue_and_cli_operations_support_health(tmp_path, capsys, monkeypatch):
    catalogue_directory = tmp_path / "repo" / "catalog" / "datasets"
    catalogue_directory.mkdir(parents=True)
    (catalogue_directory / "health.yaml").write_text(
        __import__("yaml").safe_dump([health_entry()]), encoding="utf-8")
    loaded = load_catalogue(catalogue_directory)
    assert set(loaded) == {"fixture-health-stat"}
    assert loaded["fixture-health-stat"].domain == "health"

    storage = tmp_path / "storage"
    base_args = ["edh", "--catalogue", str(catalogue_directory), "--storage", str(storage)]
    monkeypatch.setattr("sys.argv", [*base_args, "list", "--domain", "health"])
    assert cli.main() == 0
    assert "fixture-health-stat" in capsys.readouterr().out

    monkeypatch.setattr("sys.argv", [*base_args, "export", "--domain", "health", "--format", "csv"])
    assert cli.main() == 0
    assert "fixture-health-stat" in capsys.readouterr().out

    monkeypatch.setattr("sys.argv", [*base_args, "status"])
    assert cli.main() == 0
    assert "fixture-health-stat" in capsys.readouterr().out
    assert (storage / "metadata" / "status.json").is_file()

    monkeypatch.setattr("sys.argv", [*base_args, "coverage"])
    assert cli.main() == 0
    assert "fixture-health-stat" in capsys.readouterr().out
    assert (storage / "metadata" / "coverage.json").is_file()
