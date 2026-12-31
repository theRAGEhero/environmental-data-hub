from datetime import date
from pathlib import Path

import pytest
import yaml

from edh.catalog import Dataset, load_catalogue
from edh.geography import (
    normalize_vintage,
    require_compatible_vintages,
    validate_municipal_join_vintages,
    validate_municipal_preview_contract,
    validate_vintage,
    validate_vintage_compatibility,
)

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_FILE = ROOT / "docs" / "sprint-preview-contracts.yaml"
MUNICIPAL_CONTRACTS = (
    "istat-popolazione-residente-comuni-2025",
    "ispra-catasto-rifiuti-urbani-comunale-2023",
)


@pytest.mark.parametrize("value, expected", [
    ("2025", "2025"),
    ("2025-01", "2025-01"),
    ("2025-01-01", "2025-01-01"),
    (date(2025, 1, 1), "2025-01-01"),
])
def test_normalize_and_validate_supported_vintages(value, expected):
    assert normalize_vintage(value) == expected
    assert validate_vintage(value) == expected


@pytest.mark.parametrize("value", [
    "2025-13", "2025-00", "2025-02-30", "2025-1", "25-01-01",
    "2025/01/01", " 2025", "", None, 2025, True,
])
def test_malformed_vintages_are_rejected(value):
    with pytest.raises(ValueError, match="invalid vintage"):
        normalize_vintage(value)
    with pytest.raises(ValueError, match="invalid vintage"):
        validate_vintage_compatibility(value, "2025")


def test_matching_vintages_pass_and_return_machine_readable_result():
    result = validate_vintage_compatibility("2025-01-01", date(2025, 1, 1))
    assert result["compatible"] is True
    assert result["identifier_vintage"] == "2025-01-01"
    assert result["boundary_vintage"] == "2025-01-01"
    assert "reviewed crosswalk" in result["policy"]
    assert require_compatible_vintages("2023", "2023")["compatible"] is True


def test_mismatched_vintages_are_rejected_with_crosswalk_requirement():
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_vintage_compatibility("2025-01-01", "2026-01-01")
    with pytest.raises(ValueError, match="incompatible with boundary vintage"):
        validate_vintage_compatibility("2023", "2026-01-01")
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_vintage_compatibility("2025", "2025-01-01")


def test_catalogue_boundary_dataset_declares_boundary_vintage():
    catalogue = load_catalogue(ROOT / "catalog" / "datasets")
    boundary = catalogue["istat-limiti-amministrativi-2026-generalizzati"]
    assert boundary.boundary_vintage == "2026-01-01"
    assert boundary.distribution is not None
    assert "Limiti01012026_g.zip" in boundary.distribution.filename
    assert any(
        "no 2025 or 2023 municipal boundary vintage" in limitation.lower()
        for limitation in boundary.limitations)

    base = {
        "id": "fixture-boundary",
        "name": "Boundary fixture",
        "domain": "cross-domain",
    }
    assert Dataset.model_validate(
        {**base, "boundary_vintage": date(2026, 1, 1)}).boundary_vintage == "2026-01-01"
    with pytest.raises(ValueError, match="invalid vintage"):
        Dataset.model_validate({**base, "boundary_vintage": "2026-13-01"})


def test_municipal_preview_contracts_have_coherent_vintage_metadata():
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    contracts = {contract["dataset_id"]: contract for contract in document["contracts"]}
    catalogue = load_catalogue(ROOT / "catalog" / "datasets")
    catalogued_boundary_vintages = {
        dataset.boundary_vintage for dataset in catalogue.values()
        if dataset.boundary_vintage is not None
    }
    assert catalogued_boundary_vintages == {"2026-01-01"}
    for dataset_id in MUNICIPAL_CONTRACTS:
        contract = contracts[dataset_id]
        assert contract["identifier_vintage"]
        assert contract["required_boundary_vintage"]
        validation = validate_vintage_compatibility(
            contract["identifier_vintage"], contract["required_boundary_vintage"])
        assert validation["compatible"] is True
        contract_validation = validate_municipal_preview_contract(contract, catalogue)
        assert contract_validation["contract_metadata_valid"] is True
        assert contract_validation["compatible"] is False
        assert contract_validation["join_ready"] is False
        assert contract_validation["dataset_id"] == dataset_id
        assert "reviewed crosswalk" in contract["vintage_notes"].lower()
        assert "no silent" in contract["vintage_policy"] or (
            "no_silent" in contract["vintage_policy"])
    pos = contracts["istat-popolazione-residente-comuni-2025"]
    waste = contracts["ispra-catasto-rifiuti-urbani-comunale-2023"]
    assert pos["identifier_vintage"] == "2025-01-01"
    assert pos["required_boundary_vintage"] == "2025-01-01"
    assert waste["identifier_vintage"] == "2023"
    assert waste["required_boundary_vintage"] == "2023"
    assert "2025" not in catalogued_boundary_vintages
    assert "2023" not in catalogued_boundary_vintages

    boundary_dataset = catalogue["istat-limiti-amministrativi-2026-generalizzati"]
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_vintage_compatibility(
            pos["identifier_vintage"], boundary_dataset.boundary_vintage)
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_vintage_compatibility(
            waste["identifier_vintage"], boundary_dataset.boundary_vintage)


def test_preview_contract_documents_concrete_geography_mismatches():
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    policy = document["geography_vintage_policy"]
    assert policy["exact_match_required"] is True
    assert policy["silent_cross_year_join"] == "rejected"
    assert "reviewed crosswalk" in policy["crosswalk_requirement"].lower()
    notes = " ".join(policy["notes"])
    assert "2026-01-01" in notes
    assert "7,894" in notes
    assert "7,896" in notes
    assert "2025" in notes and "2023" in notes
    assert "human review" in notes.lower()
    pos = next(
        contract for contract in document["contracts"]
        if contract["dataset_id"] == "istat-popolazione-residente-comuni-2025")
    assert "2026-01-01" in pos["vintage_notes"]
    assert "No 2025 boundary vintage" in pos["vintage_notes"]
    waste = next(
        contract for contract in document["contracts"]
        if contract["dataset_id"] == "ispra-catasto-rifiuti-urbani-comunale-2023")
    assert "2026-01-01" in waste["vintage_notes"]
    assert "No 2023 municipal boundary vintage" in waste["vintage_notes"]


def test_municipal_join_entry_point_requires_both_vintages():
    for identifier, boundary in (
        (None, "2025"),
        ("2025", None),
        ("", "2025"),
        ("2025", ""),
    ):
        with pytest.raises(ValueError, match="required"):
            validate_municipal_join_vintages(identifier, boundary)
    with pytest.raises(ValueError, match="required"):
        validate_vintage_compatibility(None, "2025")
    with pytest.raises(ValueError, match="required"):
        validate_vintage_compatibility("2025", None)
    result = validate_municipal_join_vintages("2025-01-01", "2025-01-01")
    assert result["compatible"] is True
    assert result["entry_point"] == "municipal_join_vintages"


def test_municipal_join_entry_point_rejects_pos_2025_with_2026_boundary():
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    pos = next(
        contract for contract in document["contracts"]
        if contract["dataset_id"] == "istat-popolazione-residente-comuni-2025")
    catalogue = load_catalogue(ROOT / "catalog" / "datasets")
    boundary = catalogue["istat-limiti-amministrativi-2026-generalizzati"]
    assert boundary.boundary_vintage == "2026-01-01"
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_join_vintages(pos["identifier_vintage"], boundary.boundary_vintage)


def test_municipal_contract_helper_rejects_missing_and_declared_mismatches():
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    pos = next(
        contract for contract in document["contracts"]
        if contract["dataset_id"] == "istat-popolazione-residente-comuni-2025")
    catalogue = load_catalogue(ROOT / "catalog" / "datasets")
    with pytest.raises(ValueError, match="missing identifier_vintage"):
        validate_municipal_preview_contract(
            {k: v for k, v in pos.items() if k != "identifier_vintage"}, catalogue)
    with pytest.raises(ValueError, match="missing required_boundary_vintage"):
        validate_municipal_preview_contract(
            {k: v for k, v in pos.items() if k != "required_boundary_vintage"}, catalogue)
    with pytest.raises(ValueError, match="missing identifier_vintage"):
        validate_municipal_preview_contract({**pos, "identifier_vintage": None}, catalogue)
    with pytest.raises(ValueError, match="missing required_boundary_vintage"):
        validate_municipal_preview_contract(
            {**pos, "required_boundary_vintage": None}, catalogue)
    declared = {**pos, "boundary_dataset_id": "istat-limiti-amministrativi-2026-generalizzati"}
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_preview_contract(declared, catalogue)
    matching_boundary = {"boundary_vintage": "2025-01-01"}
    matching = {
        **pos,
        "boundary_dataset_id": "fixture-boundary",
        "boundary_precision_status": "verified_exact_token",
    }
    result = validate_municipal_preview_contract(
        matching, {"fixture-boundary": matching_boundary})
    assert result["contract_metadata_valid"] is True
    assert result["join_ready"] is True
    assert result["compatible"] is True
    assert result["boundary_dataset_id"] == "fixture-boundary"
    assert result["boundary_vintage"] == "2025-01-01"
    assert result["boundary_dataset_vintage"] == "2025-01-01"
    assert result["precision_unresolved"] is False
    unresolved_matching = {
        **matching,
        "boundary_precision_status": "unresolved_fixture_precision",
    }
    unresolved_result = validate_municipal_preview_contract(
        unresolved_matching, {"fixture-boundary": matching_boundary})
    assert unresolved_result["contract_metadata_valid"] is True
    assert unresolved_result["join_ready"] is False
    assert unresolved_result["compatible"] is False
    assert unresolved_result["precision_unresolved"] is True
    assert "unresolved" in unresolved_result["reason"].lower()
    mismatched_declared = {**pos, "boundary_dataset_vintage": "2026-01-01"}
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_preview_contract(mismatched_declared, catalogue)


def test_current_municipal_contracts_are_not_join_ready():
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    contracts = {contract["dataset_id"]: contract for contract in document["contracts"]}
    catalogue = load_catalogue(ROOT / "catalog" / "datasets")
    for dataset_id in MUNICIPAL_CONTRACTS:
        result = validate_municipal_preview_contract(contracts[dataset_id], catalogue)
        assert result["contract_metadata_valid"] is True
        assert result["compatible"] is False
        assert result["join_ready"] is False
        assert result["precision_unresolved"] is True
        assert "unresolved" in result["reason"].lower()


@pytest.mark.parametrize("id_field", ["boundary_dataset_id", "required_boundary_dataset_id"])
@pytest.mark.parametrize("boundary_datasets", [{}, None])
def test_declared_unavailable_boundary_dataset_returns_explicit_not_join_ready(
        id_field, boundary_datasets):
    contract = {
        "dataset_id": "fixture-unavailable-boundary",
        "identifier_vintage": "2025-01-01",
        "required_boundary_vintage": "2025-01-01",
        "boundary_precision_status": "verified_exact_token",
        id_field: "missing-boundary",
    }
    result = validate_municipal_preview_contract(contract, boundary_datasets)
    assert result["contract_metadata_valid"] is True
    assert result["join_ready"] is False
    assert result["compatible"] is False
    assert result["boundary_dataset_id"] == "missing-boundary"
    assert result["boundary_vintage"] is None
    assert "missing-boundary" in result["reason"]
    assert "not available" in result["reason"].lower()


def test_available_boundary_dataset_missing_boundary_vintage_still_raises():
    contract = {
        "dataset_id": "fixture-malformed-boundary",
        "identifier_vintage": "2025-01-01",
        "required_boundary_vintage": "2025-01-01",
        "boundary_dataset_id": "fixture-boundary",
    }
    with pytest.raises(ValueError, match="has no boundary_vintage"):
        validate_municipal_preview_contract(
            contract, {"fixture-boundary": {}})


def test_verified_matching_boundary_dataset_enables_join_ready_only_exact():
    contract = {
        "dataset_id": "fixture-verified",
        "identifier_vintage": "2023",
        "required_boundary_vintage": "2023",
        "boundary_dataset_id": "fixture-boundary",
        "boundary_precision_status": "verified_exact_token",
    }
    result = validate_municipal_preview_contract(
        contract, {"fixture-boundary": {"boundary_vintage": "2023"}})
    assert result["contract_metadata_valid"] is True
    assert result["join_ready"] is True
    assert result["compatible"] is True
    assert result["boundary_vintage"] == "2023"
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_preview_contract(
            contract, {"fixture-boundary": {"boundary_vintage": "2023-01-01"}})


@pytest.mark.parametrize("field", [
    "boundary_dataset_id",
    "required_boundary_dataset_id",
    "boundary_dataset_vintage",
    "boundary_vintage",
    "boundary_precision_status",
])
@pytest.mark.parametrize("bad_value", [None, "", "   ", 2025, False, ["fixture"]])
def test_contract_rejects_present_null_empty_or_nonstring_optional_fields(field, bad_value):
    contract = {
        "dataset_id": "fixture-contract",
        "identifier_vintage": "2025-01-01",
        "required_boundary_vintage": "2025-01-01",
        field: bad_value,
    }
    with pytest.raises(ValueError, match=field):
        validate_municipal_preview_contract(contract, {})


@pytest.mark.parametrize(("identifier_vintage", "boundary_vintage"), [
    ("2023", "2023-01-01"),
    ("2023-01-01", "2023"),
    ("2023", "2023-01"),
    ("2023-01", "2023"),
    ("2023-01", "2023-01-01"),
])
def test_vintage_precision_is_exact_and_never_expanded(
        identifier_vintage, boundary_vintage):
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_join_vintages(identifier_vintage, boundary_vintage)
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_vintage_compatibility(identifier_vintage, boundary_vintage)


def test_vintage_precision_policy_and_exact_matches():
    result = validate_municipal_join_vintages("2023", "2023")
    assert result["compatible"] is True
    assert result["precision_policy"]
    assert "distinct" in result["precision_policy"]
    assert "no date expansion" in result["precision_policy"]
    assert validate_municipal_join_vintages("2023-01-01", "2023-01-01")["compatible"] is True
    assert validate_municipal_join_vintages("2023-01", "2023-01")["compatible"] is True
    with pytest.raises(ValueError, match="incompatible with boundary vintage"):
        validate_municipal_join_vintages("2023", "2023-01-01")


def test_contract_documents_precision_semantics_and_ispra_unresolved():
    document = yaml.safe_load(CONTRACTS_FILE.read_text(encoding="utf-8"))
    policy = document["geography_vintage_policy"]
    precision = policy["precision_semantics"]
    assert precision["comparison"] == "exact_normalized_token_only"
    assert precision["precision_levels_distinct"] is True
    assert "prohibited" in precision["year_only_expansion"]
    assert "never expanded" in precision["note"]
    assert "validate_municipal_join_vintages" in policy["enforcement_boundary"]
    assert "join_ready=true" in policy["enforcement_boundary"]
    contract_policy = policy["contract_validation"]
    assert contract_policy["metadata_valid_is_not_clearance"] is True
    assert contract_policy["require_join_ready_true_for_join"] is True
    assert contract_policy["declared_unavailable_boundary_dataset"] == "explicit_not_join_ready"
    assert contract_policy["malformed_or_mismatched_declared_data"] == "rejected_with_error"
    assert "join_ready=false" in contract_policy["note"]
    assert "compatible=false" in contract_policy["note"]
    assert "does not raise" in contract_policy["note"]
    assert "reviewed-crosswalk" in contract_policy["note"]
    waste = next(
        contract for contract in document["contracts"]
        if contract["dataset_id"] == "ispra-catasto-rifiuti-urbani-comunale-2023")
    assert waste["identifier_vintage"] == "2023"
    assert waste["required_boundary_vintage"] == "2023"
    assert waste["boundary_precision_status"] == "unresolved_no_verified_2023_boundary_vintage"
    assert "never expanded" in waste["vintage_notes"]
    assert "2023-01-01" in waste["vintage_notes"]
    assert "unresolved" in waste["vintage_notes"].lower()
    catalogue = load_catalogue(ROOT / "catalog" / "datasets")
    boundary = catalogue["istat-limiti-amministrativi-2026-generalizzati"]
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_join_vintages("2023", boundary.boundary_vintage)
    with pytest.raises(ValueError, match="reviewed crosswalk"):
        validate_municipal_join_vintages("2023", "2023-01-01")
