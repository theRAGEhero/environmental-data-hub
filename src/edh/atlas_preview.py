"""Allowlisted browser metadata preview projected from the frozen internal atlas.

This module bridges the sealed internal metadata atlas and the browser preview
contract. It accepts only the sealed metadata inputs and manifest, never an
external atlas JSON document, and never reads the acquisition archive or
internal build tables. Every record is withheld from publication by default.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from . import atlas, evidence

SCHEMA_VERSION = 1
VISIBILITY = "internal_metadata_preview"
PUBLICATION_STATE = "withheld"
ARCHIVED_IN_CUT = "archived_in_cut"
NOT_ARCHIVED_IN_CUT = "not_archived_in_cut"

# Fixed scope notices; historical free-text limitations are never copied.
BASE_LIMITATIONS = (
    "Internal metadata preview only; publication is withheld and no dataset content is served.",
    "Declared geography and declared period are source claims, not measured extents or coverage.",
    "Source completeness is unverified; no validated denominator is asserted.",
    "Licence claim and rights evidence are claims, not publication approvals.",
    "Profiling counts report historical member statuses and worksheet selections separately; "
    "they do not establish that all workbook sheets were profiled.",
)
NOT_ARCHIVED_LIMITATION = "No snapshot is archived for this dataset in the frozen cut."
OBSERVED_LIMITATION = (
    "Observed extrema are heuristic parsed structural evidence, not continuous coverage or measurements."
)
WORKSHEET_LIMITATION = (
    "Worksheet inventory reflects historical selection; listed or selected sheets are not proof of "
    "cell-level profiling."
)

ITEM_KEYS = (
    "id", "title", "publisher", "source_documented_attribution", "family_id",
    "domain", "product_kind", "grain", "availability", "declared_geography",
    "declared_period", "observed_period", "observed_extrema",
    "profiling_status", "publication_state", "source_url", "licence_claim",
    "rights_evidence", "source_completeness", "review_ids", "snapshots",
    "inventory_scope", "limitations",
)
EXTREMA_KEYS = ("field", "role", "precision", "min", "max")
SNAPSHOT_KEYS = ("snapshot_id", "retrieved_at", "version")
INVENTORY_KEYS = (
    "snapshot_count", "member_count", "worksheet_count", "selected_worksheet_count",
)


def _nullable_string(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    text = value.strip()
    if not text or text.casefold() == "unknown":
        return None
    return text


def _sort_token(value: Any) -> tuple[bool, str]:
    return (value is None, "" if value is None else str(value))


def _sort_key(*values: Any) -> tuple[tuple[bool, str], ...]:
    return tuple(_sort_token(value) for value in values)


def _safe_landing_url(value: Any) -> str | None:
    """Return an absolute HTTP(S) URL without credentials, else ``None``."""
    if not isinstance(value, str):
        return None
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
        return None
    candidate = value.strip()
    if not candidate or any(char.isspace() for char in candidate):
        return None
    if "\\" in candidate:
        return None
    try:
        parsed = urlsplit(candidate)
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme.lower() not in {"http", "https"}:
        return None
    if not parsed.netloc or not parsed.hostname:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    if "@" in parsed.netloc:
        return None
    # Accessing ``port`` above validates numeric port syntax; keep the check
    # explicit so unusual URL implementations cannot silently bypass it.
    if port is not None and not (0 < port <= 65535):
        return None
    # Reflect only a conservative landing URL: never carry query strings or
    # fragments that could contain untrusted tokens or credentials.
    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc,
        parsed.path,
        "",
        "",
    ))


def _observed_extrema(temporal_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    extrema: list[dict[str, Any]] = []
    for row in temporal_rows:
        minimum = _nullable_string(row.get("min"))
        maximum = _nullable_string(row.get("max"))
        if minimum is None or maximum is None:
            continue
        extrema.append({
            "field": _nullable_string(row.get("field")),
            "role": _nullable_string(row.get("role")),
            "precision": _nullable_string(row.get("precision")),
            "min": minimum,
            "max": maximum,
        })
    extrema.sort(key=lambda item: _sort_key(*(item[key] for key in EXTREMA_KEYS)))
    return extrema


def _observed_period(temporal_rows: list[dict[str, Any]]) -> str | None:
    """Return a short scalar/range only for one coherent field/role/precision.

    Different fields, roles or precisions are never pooled. A partial extrema
    pair is also rejected rather than inventing an endpoint.
    """
    if not temporal_rows:
        return None
    groups: set[tuple[str | None, str | None, str | None]] = set()
    for row in temporal_rows:
        groups.add((
            _nullable_string(row.get("field")),
            _nullable_string(row.get("role")),
            _nullable_string(row.get("precision")),
        ))
    if len(groups) != 1:
        return None
    minima: list[str] = []
    maxima: list[str] = []
    for row in temporal_rows:
        minimum = _nullable_string(row.get("min"))
        maximum = _nullable_string(row.get("max"))
        if minimum is None or maximum is None:
            return None
        minima.append(minimum)
        maxima.append(maximum)
    low = min(minima)
    high = max(maxima)
    return low if low == high else f"{low}/{high}"


_WORKBOOK_SUFFIXES = (".xlsx", ".ods")
_PARTIAL_SCOPE_HINTS = (
    "partial", "physical", "recheck", "support", "unsupported",
    "unreadable", "failed", "error",
)


def _profiling_status(dataset: dict[str, Any]) -> str | None:
    """Return a conservative historical profile label, or ``None`` when unknown.

    Real historical partitions often leave ``profile_status`` blank while
    carrying a non-null record count and a named ``ws2_scope``. Those are
    member-level historical profile facts, not proof of analysis completeness.
    """
    partitions = dataset.get("partitions") or []
    worksheets = dataset.get("worksheets") or []
    if not partitions:
        return "not_assessed"

    materialized = False
    partial = bool(worksheets)
    for partition in partitions:
        profile_status = _nullable_string(partition.get("profile_status"))
        scope = _nullable_string(partition.get("ws2_scope"))
        if (partition.get("record_count") is not None
                or profile_status is not None):
            materialized = True
        member = (_nullable_string(partition.get("member")) or "").casefold()
        if member.endswith(_WORKBOOK_SUFFIXES):
            partial = True
        if profile_status is not None and profile_status.casefold() != "complete":
            partial = True
        if scope is not None:
            scope_folded = scope.casefold()
            if any(hint in scope_folded for hint in _PARTIAL_SCOPE_HINTS):
                partial = True

    if not materialized:
        return "not_assessed"
    if partial:
        return "partial"
    return "historical_member_profile"


def _inventory_scope(dataset: dict[str, Any]) -> dict[str, int]:
    snapshots = dataset.get("snapshots") or []
    partitions = dataset.get("partitions") or []
    worksheets = dataset.get("worksheets") or []
    return {
        "snapshot_count": len(snapshots),
        "member_count": len(partitions),
        "worksheet_count": len(worksheets),
        "selected_worksheet_count": sum(
            1 for worksheet in worksheets
            if worksheet.get("ws1_selected") is True
        ),
    }


def _limitations(dataset: dict[str, Any], extrema: list[dict[str, Any]],
                 acquired: bool) -> list[str]:
    notices = list(BASE_LIMITATIONS)
    if not acquired:
        notices.append(NOT_ARCHIVED_LIMITATION)
    if extrema:
        notices.append(OBSERVED_LIMITATION)
    if dataset.get("worksheets"):
        notices.append(WORKSHEET_LIMITATION)
    return notices


def _project_dataset(dataset: dict[str, Any]) -> dict[str, Any]:
    acquired = dataset.get("acquired") is True
    temporal_rows = dataset.get("temporal_observed") or []
    extrema = _observed_extrema(temporal_rows)
    snapshots = []
    for snapshot in sorted(
        dataset.get("snapshots") or [],
        key=lambda row: _sort_key(
            row.get("snapshot_id"), row.get("retrieved_at"), row.get("version")
        ),
    ):
        snapshots.append({
            "snapshot_id": _nullable_string(snapshot.get("snapshot_id")),
            "retrieved_at": _nullable_string(snapshot.get("retrieved_at")),
            "version": _nullable_string(snapshot.get("version")),
        })
    review_ids = dataset.get("review_ids")
    if review_ids is None:
        review_ids_out: list[str] = []
    else:
        review_ids_out = [str(item) for item in review_ids]
    completeness = _nullable_string(dataset.get("source_completeness")) or "unverified"
    item = {
        "id": _nullable_string(dataset.get("dataset_id")),
        "title": _nullable_string(dataset.get("title")),
        "publisher": _nullable_string(dataset.get("publisher")),
        "source_documented_attribution": _nullable_string(
            dataset.get("source_documented_attribution")
        ),
        "family_id": _nullable_string(dataset.get("family_id")),
        "domain": _nullable_string(dataset.get("domain")),
        "product_kind": _nullable_string(dataset.get("kind")),
        "grain": _nullable_string(dataset.get("record_grain_interpretation")),
        "availability": ARCHIVED_IN_CUT if acquired else NOT_ARCHIVED_IN_CUT,
        "declared_geography": _nullable_string(dataset.get("declared_geography")),
        "declared_period": _nullable_string(dataset.get("declared_period")),
        "observed_period": _observed_period(temporal_rows),
        "observed_extrema": extrema,
        "profiling_status": _profiling_status(dataset),
        "publication_state": PUBLICATION_STATE,
        "source_url": _safe_landing_url(dataset.get("release_landing")),
        "licence_claim": _nullable_string(dataset.get("catalogue_licence")),
        "rights_evidence": _nullable_string(dataset.get("rights_evidence")),
        "source_completeness": completeness,
        "review_ids": review_ids_out,
        "snapshots": snapshots,
        "inventory_scope": _inventory_scope(dataset),
        "limitations": _limitations(dataset, extrema, acquired),
    }
    # This internal assertion keeps the allowlisted item shape exact.
    if tuple(item) != ITEM_KEYS:
        raise ValueError("atlas preview item fields do not match allowlist")
    return item


def _project_atlas(built: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
    source_cut = manifest.get("ws2_commit")
    if not isinstance(source_cut, str) or not source_cut:
        raise ValueError("frozen input manifest ws2_commit is missing")
    datasets = built.get("datasets")
    if not isinstance(datasets, list):
        raise ValueError("built atlas datasets must be a list")
    items = [
        _project_dataset(dataset)
        for dataset in sorted(
            datasets, key=lambda row: _sort_key(row.get("dataset_id"))
        )
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "visibility": VISIBILITY,
        "source_cut": source_cut,
        "data": items,
    }


def build_preview(inputs: dict[str, bytes], manifest: dict[str, Any]) -> dict[str, Any]:
    """Build the allowlisted browser preview from sealed metadata inputs."""
    built = atlas.build_atlas(inputs, manifest)
    return _project_atlas(built, manifest)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the allowlisted browser metadata preview from sealed frozen inputs."
        )
    )
    parser.add_argument("--evidence-dir", required=True, type=Path)
    parser.add_argument("--pin", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        manifest, inputs = evidence.load_frozen_inputs(
            args.evidence_dir, args.pin, atlas.EXPECTED_INPUT_NAMES
        )
        preview = build_preview(inputs, manifest)
    except (ValueError, OSError, csv.Error, TypeError, KeyError) as exc:
        print(f"edh.atlas_preview: {exc}", file=sys.stderr)
        return 2

    sys.stdout.write(
        json.dumps(preview, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
