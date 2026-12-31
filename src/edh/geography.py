"""Deterministic vintage compatibility checks for municipal identifiers and boundaries.

Precision semantics:
- Supported normalized tokens are ``YYYY``, ``YYYY-MM`` and ``YYYY-MM-DD`` (date
  objects normalize to ``YYYY-MM-DD``).
- Normalized tokens are compared exactly. The three precision levels are distinct:
  ``2023`` does not match ``2023-01-01`` or ``2023-01``, and a year-only or
  month-only token is never expanded to a guessed date.
- Municipal joins or previews require an exact identifier/boundary vintage match.
  Any cross-vintage join requires a reviewed crosswalk.
- In this repository baseline there is no municipal join or preview producer;
  future join/preview code must explicitly call these fail-closed validators.
"""

from datetime import date, datetime
import re


_VINTAGE_PATTERNS = (
    re.compile(r"^[0-9]{4}$"),
    re.compile(r"^[0-9]{4}-[0-9]{2}$"),
    re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"),
)


def normalize_vintage(vintage: str | date | None) -> str:
    """Normalize a supported vintage to YYYY, YYYY-MM or YYYY-MM-DD.

    Date values normalize to their ISO calendar date. Strings must already use one
    of the three supported precision forms and are rejected if malformed; missing,
    ``None`` and empty values are rejected. No precision expansion is performed.
    """
    if isinstance(vintage, datetime):
        return vintage.date().isoformat()
    if isinstance(vintage, date):
        return vintage.isoformat()
    if not isinstance(vintage, str) or not any(
            pattern.fullmatch(vintage) for pattern in _VINTAGE_PATTERNS):
        raise ValueError(
            f"invalid vintage {vintage!r}; expected YYYY, YYYY-MM or YYYY-MM-DD")
    if len(vintage) == 4:
        year = int(vintage)
        if not 1 <= year <= 9999:
            raise ValueError(
                f"invalid vintage {vintage!r}; expected YYYY, YYYY-MM or YYYY-MM-DD")
        return vintage
    if len(vintage) == 7:
        year_text, month_text = vintage.split("-")
        year = int(year_text)
        month = int(month_text)
        if not 1 <= year <= 9999 or not 1 <= month <= 12:
            raise ValueError(
                f"invalid vintage {vintage!r}; expected YYYY, YYYY-MM or YYYY-MM-DD")
        return vintage
    try:
        date.fromisoformat(vintage)
    except ValueError as error:
        raise ValueError(
            f"invalid vintage {vintage!r}; expected YYYY, YYYY-MM or YYYY-MM-DD") from error
    return vintage


def validate_vintage(vintage: str | date | None) -> str:
    """Validate and return the normalized vintage string."""
    return normalize_vintage(vintage)


def _require_vintage(vintage: str | date | None, role: str) -> str:
    if vintage is None or vintage == "":
        raise ValueError(
            f"invalid vintage {vintage!r}; {role} is required; expected YYYY, YYYY-MM "
            "or YYYY-MM-DD")
    return normalize_vintage(vintage)


def validate_vintage_compatibility(identifier_vintage: str | date | None,
                                   boundary_vintage: str | date | None) -> dict:
    """Require an exact normalized identifier/boundary vintage token match.

    Missing values, malformed tokens and mismatched normalized tokens are rejected.
    Cross-vintage joins are refused rather than silently attempted; any such join
    requires a reviewed crosswalk. Different precision levels are never expanded or
    treated as equivalent.
    """
    normalized_identifier = _require_vintage(identifier_vintage, "identifier_vintage")
    normalized_boundary = _require_vintage(boundary_vintage, "boundary_vintage")
    if normalized_identifier != normalized_boundary:
        raise ValueError(
            f"identifier vintage {normalized_identifier!r} is incompatible with boundary "
            f"vintage {normalized_boundary!r}; exact normalized token match is required "
            "(YYYY, YYYY-MM and YYYY-MM-DD are distinct and year-only values are not "
            "expanded); cross-vintage municipal joins require a reviewed crosswalk")
    return {
        "identifier_vintage": normalized_identifier,
        "boundary_vintage": normalized_boundary,
        "compatible": True,
        "exact_match_required": True,
        "precision_policy": (
            "normalized tokens compared exactly; YYYY, YYYY-MM and YYYY-MM-DD are "
            "distinct precision levels; no date expansion"),
        "policy": "exact vintage match only; cross-vintage joins require a reviewed crosswalk",
        "enforcement": (
            "explicit validator call required; no municipal join/preview producer "
            "exists on the main baseline"),
    }


def validate_municipal_join_vintages(identifier_vintage: str | date | None,
                                     boundary_vintage: str | date | None) -> dict:
    """Fail-closed entry point for any municipal identifier/boundary join or preview.

    Both vintages are required; missing, malformed or mismatched vintages raise.
    Callers must invoke this explicitly rather than joining on municipal codes alone.
    """
    if identifier_vintage is None or identifier_vintage == "":
        raise ValueError(
            "identifier_vintage is required for municipal join vintage validation")
    if boundary_vintage is None or boundary_vintage == "":
        raise ValueError(
            "boundary_vintage is required for municipal join vintage validation")
    result = validate_vintage_compatibility(identifier_vintage, boundary_vintage)
    result["entry_point"] = "municipal_join_vintages"
    return result


def _optional_contract_string(contract: dict, field: str, dataset_id: str) -> str | None:
    if field not in contract:
        return None
    value = contract[field]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"municipal preview contract {dataset_id!r} has invalid {field!r}: "
            "present value must be a non-empty string")
    return value


def _precision_status_unresolved(status: str | None) -> bool:
    if status is None:
        return False
    normalized = status.strip().casefold()
    return not (
        normalized == "resolved"
        or normalized.startswith("verified")
        or normalized.startswith("resolved_"))


def validate_municipal_preview_contract(contract: dict,
                                        boundary_datasets: dict | None = None) -> dict:
    """Fail-closed validation separating contract coherence from join readiness.

    Contract metadata must have coherent ``identifier_vintage`` and
    ``required_boundary_vintage``. Presence of any optional boundary field with a
    null/empty/non-string value is rejected. ``join_ready``/``compatible`` are true
    only when the contract is not marked with unresolved precision, declares an
    identified boundary dataset that is available in ``boundary_datasets``, and that
    dataset's actual ``boundary_vintage`` matches the required boundary vintage (and
    any declared boundary vintage). Without a verified available boundary dataset,
    metadata-valid contracts return explicit ``join_ready: false`` and
    ``compatible: false`` rather than contract-only clearance.
    """
    if not isinstance(contract, dict):
        raise ValueError("municipal preview contract must be a mapping")
    dataset_id = contract.get("dataset_id", "<unknown>")
    if "identifier_vintage" not in contract or contract.get("identifier_vintage") in (None, ""):
        raise ValueError(
            f"municipal preview contract {dataset_id!r} is missing identifier_vintage")
    if ("required_boundary_vintage" not in contract
            or contract.get("required_boundary_vintage") in (None, "")):
        raise ValueError(
            f"municipal preview contract {dataset_id!r} is missing required_boundary_vintage")
    metadata_result = validate_vintage_compatibility(
        contract["identifier_vintage"], contract["required_boundary_vintage"])
    boundary_dataset_id = _optional_contract_string(contract, "boundary_dataset_id", dataset_id)
    required_boundary_dataset_id = _optional_contract_string(
        contract, "required_boundary_dataset_id", dataset_id)
    if (boundary_dataset_id is not None and required_boundary_dataset_id is not None
            and boundary_dataset_id != required_boundary_dataset_id):
        raise ValueError(
            f"municipal preview contract {dataset_id!r} has conflicting boundary dataset "
            f"identifiers {boundary_dataset_id!r} and {required_boundary_dataset_id!r}")
    if boundary_dataset_id is None:
        boundary_dataset_id = required_boundary_dataset_id

    raw_boundary_dataset_vintage = _optional_contract_string(
        contract, "boundary_dataset_vintage", dataset_id)
    raw_boundary_vintage = _optional_contract_string(contract, "boundary_vintage", dataset_id)
    if (raw_boundary_dataset_vintage is not None and raw_boundary_vintage is not None
            and normalize_vintage(raw_boundary_dataset_vintage) != normalize_vintage(raw_boundary_vintage)):
        raise ValueError(
            f"municipal preview contract {dataset_id!r} has conflicting declared boundary "
            f"vintages {raw_boundary_dataset_vintage!r} and {raw_boundary_vintage!r}")
    declared_boundary_vintage = (
        raw_boundary_dataset_vintage
        if raw_boundary_dataset_vintage is not None else raw_boundary_vintage)
    precision_status = _optional_contract_string(contract, "boundary_precision_status", dataset_id)
    precision_unresolved = _precision_status_unresolved(precision_status)
    if declared_boundary_vintage is not None:
        validate_vintage_compatibility(
            contract["required_boundary_vintage"], declared_boundary_vintage)

    result = {
        "dataset_id": dataset_id,
        "contract_metadata_valid": True,
        "identifier_vintage": metadata_result["identifier_vintage"],
        "required_boundary_vintage": metadata_result["boundary_vintage"],
        "boundary_dataset_id": boundary_dataset_id,
        "boundary_vintage": None,
        "boundary_dataset_vintage": None,
        "declared_boundary_vintage": (
            normalize_vintage(declared_boundary_vintage)
            if declared_boundary_vintage is not None else None),
        "boundary_precision_status": precision_status,
        "precision_unresolved": precision_unresolved,
        "join_ready": False,
        "compatible": False,
        "reason": "",
        "policy": metadata_result["policy"],
        "precision_policy": metadata_result["precision_policy"],
    }
    if boundary_dataset_id is None:
        reasons = [
            "no identified/available boundary dataset; contract metadata coherence "
            "is not join clearance"]
        if precision_unresolved:
            reasons.append(f"boundary precision is marked unresolved: {precision_status}")
        result["reason"] = "; ".join(reasons)
        return result
    if (not isinstance(boundary_datasets, dict)
            or boundary_dataset_id not in boundary_datasets):
        reasons = [
            f"declared boundary dataset {boundary_dataset_id!r} is not available for "
            "validation; contract metadata coherence is not join clearance"]
        if precision_unresolved:
            reasons.append(f"boundary precision is marked unresolved: {precision_status}")
        result["reason"] = "; ".join(reasons)
        return result
    boundary_dataset = boundary_datasets[boundary_dataset_id]
    if isinstance(boundary_dataset, dict):
        dataset_vintage = boundary_dataset.get("boundary_vintage")
    else:
        dataset_vintage = getattr(boundary_dataset, "boundary_vintage", None)
    if dataset_vintage is None or (
            isinstance(dataset_vintage, str) and not dataset_vintage.strip()):
        raise ValueError(
            f"boundary dataset {boundary_dataset_id!r} has no boundary_vintage")
    normalized_dataset_vintage = normalize_vintage(dataset_vintage)
    if declared_boundary_vintage is not None:
        normalized_declared = normalize_vintage(declared_boundary_vintage)
        if normalized_declared != normalized_dataset_vintage:
            raise ValueError(
                f"municipal preview contract {dataset_id!r} declares boundary vintage "
                f"{normalized_declared!r} but boundary dataset {boundary_dataset_id!r} has "
                f"{normalized_dataset_vintage!r}; reviewed crosswalk and contract correction "
                "required")
    boundary_compatibility = validate_vintage_compatibility(
        contract["required_boundary_vintage"], dataset_vintage)
    result["boundary_vintage"] = boundary_compatibility["boundary_vintage"]
    result["boundary_dataset_vintage"] = normalized_dataset_vintage
    result["boundary_dataset_id"] = boundary_dataset_id
    if precision_unresolved:
        result["reason"] = (
            f"boundary precision is marked unresolved: {precision_status}; join_ready remains false")
        return result
    result["join_ready"] = True
    result["compatible"] = True
    result["reason"] = (
        "contract metadata coherent, identified boundary dataset available, and actual "
        "boundary_vintage matches required boundary vintage")
    return result


# Explicit aliases for callers that prefer a raising assertion/requirement name.
require_compatible_vintages = validate_vintage_compatibility
require_vintage_compatibility = validate_vintage_compatibility
validate_join_vintages = validate_municipal_join_vintages
require_municipal_join_vintages = validate_municipal_join_vintages
validate_preview_contract_vintages = validate_municipal_preview_contract
require_municipal_contract_vintages = validate_municipal_preview_contract
