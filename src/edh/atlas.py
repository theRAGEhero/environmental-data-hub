"""Deterministic allowlisted projection of the six sealed metadata artifacts.

The atlas is internal only: it never reads the acquisition archive, withholds
publication by default, and copies no unknown fields.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

from . import evidence

SCHEMA_VERSION = 1
INTERNAL_ONLY = "internal_only"
EXPECTED_INPUT_NAMES = (
    "catalogue.csv", "families.csv", "partitions.csv",
    "snapshot-lock.json", "temporal-observed.csv", "worksheets.csv",
)

CATALOGUE_COLUMNS = (
    "dataset_id", "family_id", "acquired", "title", "publisher",
    "source_documented_attribution", "domain", "matrix", "kind",
    "record_grain_interpretation", "catalogue_geography", "ws2_geographic_scope",
    "catalogue_period", "release_landing", "access_status", "catalogue_licence",
    "rights_evidence", "publication_state", "review_ids", "limitations",
)
FAMILY_COLUMNS = (
    "family_id", "kind", "record_grain_interpretation", "partitions",
    "snapshot_count", "scientific_review_status",
)
PARTITION_COLUMNS = (
    "dataset_id", "snapshot_id", "member", "record_count", "profile_status",
    "ws2_scope",
)
WORKSHEET_COLUMNS = (
    "dataset_id", "snapshot_id", "member", "sheet", "ws1_selected",
    "nonempty_physical_rows",
)
TEMPORAL_COLUMNS = (
    "dataset_id", "snapshot_id", "member", "field", "role", "precision",
    "min", "max", "parsed", "present", "implausible_year_count",
    "jan_1970_date_count",
)

_HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _text(name: str, data: bytes) -> str:
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError(f"{name}: expected bytes")
    try:
        return bytes(data).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{name}: invalid UTF-8") from exc


def _csv_rows(name: str, data: bytes, columns: tuple[str, ...]) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(_text(name, data), newline=""))
    headers = reader.fieldnames
    if not headers:
        raise ValueError(f"{name}: missing CSV header")
    if len(headers) != len(set(headers)):
        raise ValueError(f"{name}: duplicate CSV column")
    missing = [column for column in columns if column not in headers]
    if missing:
        raise ValueError(f"{name}: missing columns: {', '.join(missing)}")
    rows = []
    for line_number, raw in enumerate(reader, start=2):
        if None in raw:
            raise ValueError(f"{name}: extra fields at row {line_number}")
        row = {column: raw.get(column) or None for column in columns}
        if any(value is not None for value in row.values()):
            rows.append(row)
    return rows


def _req(value: Any, name: str, field: str) -> str:
    if value is None:
        raise ValueError(f"{name}: missing required {field}")
    text = str(value)
    if text == "":
        raise ValueError(f"{name}: empty required {field}")
    return text


def _opt(value: Any) -> str | None:
    return None if value is None else str(value)


def _bool(value: Any, name: str, field: str, *, required: bool = False) -> bool | None:
    if value is None:
        if required:
            raise ValueError(f"{name}: missing required boolean {field}")
        return None
    if isinstance(value, bool):
        return value
    if value == "True":
        return True
    if value == "False":
        return False
    raise ValueError(f"{name}: {field} must be True, False or blank")


def _bool_or_int(value: Any, name: str, field: str) -> bool | int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"{name}: {field} must be non-negative")
        return value
    if value == "True":
        return True
    if value == "False":
        return False
    if isinstance(value, str) and value.isdigit():
        return int(value)
    raise ValueError(f"{name}: {field} must be a boolean or integer token")


def _int(value: Any, name: str, field: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{name}: {field} must be an integer")
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and value.isdigit():
        parsed = int(value)
    else:
        raise ValueError(f"{name}: {field} must be a non-negative integer")
    if parsed < 0:
        raise ValueError(f"{name}: {field} must be a non-negative integer")
    return parsed


def _json_list(value: Any, name: str, field: str) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, list):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{name}: malformed JSON in {field}") from exc
    else:
        raise ValueError(f"{name}: {field} must be a JSON list")
    if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
        raise ValueError(f"{name}: {field} must be a JSON list of strings")
    return list(parsed)


def _request_parameters(value: Any) -> Any:
    if isinstance(value, str) and value.strip().startswith(("{", "[")):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def _parse_catalogue(data: bytes) -> list[dict[str, Any]]:
    parsed = []
    for row in _csv_rows("catalogue.csv", data, CATALOGUE_COLUMNS):
        dataset_id = _req(row["dataset_id"], "catalogue.csv", "dataset_id")
        acquired = _bool(
            row["acquired"], "catalogue.csv", f"{dataset_id} acquired", required=True
        )
        parsed.append({
            "dataset_id": dataset_id, "family_id": row["family_id"],
            "acquired": acquired, "title": row["title"],
            "publisher": row["publisher"],
            "source_documented_attribution": row["source_documented_attribution"],
            "domain": row["domain"], "matrix": row["matrix"], "kind": row["kind"],
            "record_grain_interpretation": row["record_grain_interpretation"],
            "declared_geography": row["catalogue_geography"],
            "ws2_geographic_scope": row["ws2_geographic_scope"],
            "observed_geography": None,
            "geographic_role": "contextual_not_measured",
            "geographic_extent_basis": "not_inferred_from_declared_labels",
            "declared_period": row["catalogue_period"],
            "release_landing": row["release_landing"],
            "access_status": row["access_status"],
            "catalogue_licence": row["catalogue_licence"],
            "rights_evidence": row["rights_evidence"],
            "rights_evidence_status": "claim_not_approval",
            "source_completeness": "unverified",
            "source_completeness_basis": "no_validated_denominator",
            "publication_state": "withheld",
            "publication_basis": "fail_closed_internal_only",
            "catalogue_publication_state": row["publication_state"],
            "review_ids": _json_list(
                row["review_ids"], "catalogue.csv", f"{dataset_id} review_ids"
            ),
            "limitations": _json_list(
                row["limitations"], "catalogue.csv", f"{dataset_id} limitations"
            ),
            "scientific_review_status": None,
            "scientific_review_basis": "historical_queue_link_only",
        })
    return parsed


def _parse_families(data: bytes) -> list[dict[str, Any]]:
    parsed = []
    for row in _csv_rows("families.csv", data, FAMILY_COLUMNS):
        family_id = _req(row["family_id"], "families.csv", "family_id")
        partitions = _json_list(
            row["partitions"], "families.csv", f"{family_id} partitions"
        )
        if partitions is None:
            raise ValueError(f"families.csv: missing partitions for {family_id}")
        if len(partitions) != len(set(partitions)):
            raise ValueError(f"families.csv: duplicate partition IDs for {family_id}")
        parsed.append({
            "family_id": family_id, "kind": row["kind"],
            "record_grain_interpretation": row["record_grain_interpretation"],
            "partitions": sorted(partitions),
            "snapshot_count": _int(
                row["snapshot_count"], "families.csv", f"{family_id} snapshot_count"
            ),
            "scientific_review_status": row["scientific_review_status"],
        })
    return parsed


def _parse_snapshots(data: bytes) -> list[tuple[str, dict[str, Any]]]:
    try:
        document = json.loads(_text("snapshot-lock.json", data))
    except json.JSONDecodeError as exc:
        raise ValueError("snapshot-lock.json: malformed JSON") from exc
    raw_entries = document.get("snapshots") if isinstance(document, dict) else document
    if not isinstance(raw_entries, list):
        raise ValueError("snapshot-lock.json: expected a snapshots list")
    parsed = []
    for raw in raw_entries:
        if not isinstance(raw, dict):
            raise ValueError("snapshot-lock.json: malformed snapshot entry")
        dataset_id = _req(raw.get("dataset_id"), "snapshot-lock.json", "dataset_id")
        snapshot_id = _req(raw.get("snapshot_id"), "snapshot-lock.json", "snapshot_id")
        where = f"{dataset_id}/{snapshot_id}"
        sha256 = _req(raw.get("sha256"), "snapshot-lock.json", f"{where} sha256")
        if not _HEX_SHA256.fullmatch(sha256):
            raise ValueError(f"snapshot-lock.json: invalid sha256 for {where}")
        size_bytes = _int(
            raw.get("size_bytes"), "snapshot-lock.json", f"{where} size_bytes"
        )
        if size_bytes is None:
            raise ValueError(f"snapshot-lock.json: missing size_bytes for {where}")
        parsed.append((dataset_id, {
            "snapshot_id": snapshot_id, "sha256": sha256, "size_bytes": size_bytes,
            "retrieved_at": _opt(raw.get("retrieved_at")),
            "version": _opt(raw.get("version")),
            "source_url": _opt(raw.get("source_url")),
            "request_method": _opt(raw.get("request_method")),
            "request_parameters": _request_parameters(raw.get("request_parameters")),
            "profile_claim_all_files": _bool(
                raw.get("profile_claim_all_files"),
                "snapshot-lock.json", f"{where} profile_claim_all_files",
            ),
            "license": _opt(raw.get("license")), "subset": _opt(raw.get("subset")),
            "manifest_sha256": _opt(raw.get("manifest_sha256")),
            "profile_sha256": _opt(raw.get("profile_sha256")),
            "publisher_md5": _opt(raw.get("publisher_md5")),
        }))
    return parsed


def _parse_partitions(data: bytes) -> list[tuple[str, dict[str, Any]]]:
    parsed = []
    for row in _csv_rows("partitions.csv", data, PARTITION_COLUMNS):
        dataset_id = _req(row["dataset_id"], "partitions.csv", "dataset_id")
        snapshot_id = _req(row["snapshot_id"], "partitions.csv", "snapshot_id")
        parsed.append((dataset_id, {
            "snapshot_id": snapshot_id, "member": row["member"],
            "record_count": _int(
                row["record_count"], "partitions.csv",
                f"{dataset_id}/{snapshot_id} record_count",
            ),
            "profile_status": row["profile_status"], "ws2_scope": row["ws2_scope"],
        }))
    return parsed


def _parse_worksheets(data: bytes) -> list[tuple[str, dict[str, Any]]]:
    parsed = []
    for row in _csv_rows("worksheets.csv", data, WORKSHEET_COLUMNS):
        dataset_id = _req(row["dataset_id"], "worksheets.csv", "dataset_id")
        snapshot_id = _req(row["snapshot_id"], "worksheets.csv", "snapshot_id")
        where = f"{dataset_id}/{snapshot_id}"
        parsed.append((dataset_id, {
            "snapshot_id": snapshot_id, "member": row["member"],
            "sheet": row["sheet"],
            "ws1_selected": _bool(
                row["ws1_selected"], "worksheets.csv", f"{where} ws1_selected"
            ),
            "nonempty_physical_rows": _int(
                row["nonempty_physical_rows"], "worksheets.csv",
                f"{where} nonempty_physical_rows",
            ),
        }))
    return parsed


def _parse_temporal(data: bytes) -> list[tuple[str, dict[str, Any]]]:
    parsed = []
    for row in _csv_rows("temporal-observed.csv", data, TEMPORAL_COLUMNS):
        dataset_id = _req(
            row["dataset_id"], "temporal-observed.csv", "dataset_id"
        )
        snapshot_id = _req(
            row["snapshot_id"], "temporal-observed.csv", "snapshot_id"
        )
        where = f"{dataset_id}/{snapshot_id}"
        parsed.append((dataset_id, {
            "snapshot_id": snapshot_id, "member": row["member"],
            "field": row["field"], "role": row["role"],
            "role_basis": "legacy_heuristic", "role_is_heuristic": True,
            "precision": row["precision"], "min": row["min"], "max": row["max"],
            "parsed": _bool_or_int(
                row["parsed"], "temporal-observed.csv", f"{where} parsed"
            ),
            "present": _bool_or_int(
                row["present"], "temporal-observed.csv", f"{where} present"
            ),
            "implausible_year_count": _int(
                row["implausible_year_count"], "temporal-observed.csv",
                f"{where} implausible_year_count",
            ),
            "jan_1970_date_count": _int(
                row["jan_1970_date_count"], "temporal-observed.csv",
                f"{where} jan_1970_date_count",
            ),
            "extent_type": "observed_parsed_extrema", "continuous_coverage": False,
        }))
    return parsed


def _token(value: Any) -> tuple[bool, str]:
    return (value is None, "" if value is None else str(value))


def _sort_key(*values: Any) -> tuple[tuple[bool, str], ...]:
    return tuple(_token(value) for value in values)


def _unique(pairs: Any, label: str) -> dict[Any, Any]:
    index: dict[Any, Any] = {}
    for key, value in pairs:
        if key in index:
            raise ValueError(f"duplicate {label}: {key!r}")
        index[key] = value
    return index


def _group(pairs: Any) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for key, value in pairs:
        grouped.setdefault(key, []).append(value)
    return grouped


def build_atlas(inputs: dict[str, bytes], manifest: dict) -> dict:
    """Project sealed metadata artifacts into the internal atlas dictionary.

    ``manifest`` is the already validated sealed-input manifest returned by
    :func:`edh.evidence.load_frozen_inputs`; it is projected, not revalidated.
    """
    if not isinstance(inputs, dict):
        raise ValueError("inputs must be a mapping")
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be a mapping")
    expected, actual = set(EXPECTED_INPUT_NAMES), set(inputs)
    missing, unexpected = sorted(expected - actual), sorted(actual - expected)
    if missing:
        raise ValueError(f"missing required inputs: {', '.join(missing)}")
    if unexpected:
        raise ValueError(f"unexpected inputs: {', '.join(unexpected)}")
    for name, data in inputs.items():
        if not isinstance(data, (bytes, bytearray)):
            raise ValueError(f"{name}: expected bytes")

    catalogue = _parse_catalogue(inputs["catalogue.csv"])
    family_rows = _parse_families(inputs["families.csv"])
    snapshots = _parse_snapshots(inputs["snapshot-lock.json"])
    partitions = _parse_partitions(inputs["partitions.csv"])
    worksheets = _parse_worksheets(inputs["worksheets.csv"])
    temporal = _parse_temporal(inputs["temporal-observed.csv"])

    datasets = _unique(((d["dataset_id"], d) for d in catalogue), "dataset_id")
    families = _unique(((f["family_id"], f) for f in family_rows), "family_id")
    snapshots_by_key = _unique(
        (((did, s["snapshot_id"]), (did, s)) for did, s in snapshots), "snapshot"
    )
    partitions_by_key = _unique(
        (((did, p["snapshot_id"], p["member"]), p) for did, p in partitions),
        "partition member",
    )
    _unique(
        (((did, w["snapshot_id"], w["member"], w["sheet"]), w)
         for did, w in worksheets),
        "worksheet",
    )
    _unique(
        (((did, t["snapshot_id"], t["member"], t["field"], t["role"], t["precision"]), t)
         for did, t in temporal),
        "temporal evidence",
    )
    snapshots_by_dataset = _group(snapshots)
    partitions_by_dataset = _group(partitions)
    worksheets_by_dataset = _group(worksheets)
    temporal_by_dataset = _group(temporal)

    for did, snapshot in snapshots:
        dataset = datasets.get(did)
        if dataset is None:
            raise ValueError(f"unknown dataset in snapshot: {did}")
        if dataset["acquired"] is not True:
            raise ValueError(f"snapshot references unacquired dataset: {did}")
    for did, partition in partitions:
        if did not in datasets:
            raise ValueError(f"unknown dataset in partition: {did}")
        if (did, partition["snapshot_id"]) not in snapshots_by_key:
            raise ValueError(
                f"unknown snapshot in partition: {did}/{partition['snapshot_id']}"
            )
    for did, worksheet in worksheets:
        if (did, worksheet["snapshot_id"], worksheet["member"]) not in partitions_by_key:
            raise ValueError(
                "unknown partition member in worksheet: "
                f"{did}/{worksheet['snapshot_id']}/{worksheet['member']!r}"
            )
    for did, item in temporal:
        if (did, item["snapshot_id"], item["member"]) not in partitions_by_key:
            raise ValueError(
                "unknown partition member in temporal evidence: "
                f"{did}/{item['snapshot_id']}/{item['member']!r}"
            )

    for family in family_rows:
        fid = family["family_id"]
        if not family["partitions"]:
            raise ValueError(f"family has no partitions: {fid}")
        for did in family["partitions"]:
            dataset = datasets.get(did)
            if dataset is None:
                raise ValueError(f"unknown dataset in family {fid}: {did}")
            if dataset["acquired"] is not True:
                raise ValueError(f"family {fid} contains unacquired dataset: {did}")
            if dataset["family_id"] != fid:
                raise ValueError(
                    f"family membership mismatch for {did}: "
                    f"{dataset['family_id']} != {fid}"
                )

    for did, dataset in datasets.items():
        fid = dataset["family_id"]
        if dataset["acquired"] is True:
            if fid is None:
                raise ValueError(f"acquired dataset has no family: {did}")
            family = families.get(fid)
            if family is None:
                raise ValueError(f"unknown family for {did}: {fid}")
            if did not in family["partitions"]:
                raise ValueError(f"dataset missing from family partitions: {did}/{fid}")
            if not snapshots_by_dataset.get(did):
                raise ValueError(f"acquired dataset has no snapshots: {did}")
            dataset["scientific_review_status"] = family["scientific_review_status"]
        elif fid is not None:
            raise ValueError(f"unacquired dataset must not have a family: {did}/{fid}")

    for family in family_rows:
        actual = sum(
            len(snapshots_by_dataset.get(did, [])) for did in family["partitions"]
        )
        if family["snapshot_count"] != actual:
            raise ValueError(
                f"family snapshot_count mismatch for {family['family_id']}: "
                f"declared {family['snapshot_count']}, actual {actual}"
            )

    families_out = [families[key] for key in sorted(families)]
    datasets_out = []
    for did in sorted(datasets):
        dataset = datasets[did]
        dataset["snapshots"] = sorted(
            snapshots_by_dataset.get(did, []),
            key=lambda row: _sort_key(row["snapshot_id"]),
        )
        dataset["partitions"] = sorted(
            partitions_by_dataset.get(did, []),
            key=lambda row: _sort_key(
                row["snapshot_id"], row["member"], row["record_count"],
                row["ws2_scope"],
            ),
        )
        dataset["worksheets"] = sorted(
            worksheets_by_dataset.get(did, []),
            key=lambda row: _sort_key(
                row["snapshot_id"], row["member"], row["sheet"]
            ),
        )
        dataset["temporal_observed"] = sorted(
            temporal_by_dataset.get(did, []),
            key=lambda row: _sort_key(
                row["snapshot_id"], row["member"], row["field"], row["role"],
                row["precision"],
            ),
        )
        dataset["inventory_scope"] = {
            "snapshot_count": len(dataset["snapshots"]),
            "member_count": len(dataset["partitions"]),
            "worksheet_count": len(dataset["worksheets"]),
            "selected_worksheet_count": sum(
                1 for w in dataset["worksheets"] if w["ws1_selected"] is True
            ),
            "profile_scope": "separate_snapshot_claim_and_partition_status",
            "record_count_aggregation": "not_summed_across_members_or_dbf_shp",
        }
        datasets_out.append(dataset)

    summary = {
        "dataset_count": len(datasets_out),
        "acquired_dataset_count": sum(d["acquired"] is True for d in datasets_out),
        "unacquired_dataset_count": sum(d["acquired"] is False for d in datasets_out),
        "family_count": len(families_out),
        "snapshot_count": len(snapshots),
        "member_count": len(partitions),
        "worksheet_count": len(worksheets),
        "selected_worksheet_count": sum(
            w["ws1_selected"] is True for _, w in worksheets
        ),
        "temporal_evidence_count": len(temporal),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "visibility": INTERNAL_ONLY,
        "notice": (
            "Internal frozen evidence atlas. Not for direct public serving; "
            "publication is withheld by default."
        ),
        "scope_notes": [
            "All catalogue, rights and profile claims are as of the frozen source_cut.",
            "Catalogue licence and rights_evidence are claims, not publication approvals.",
            "Source completeness is unverified; no validated denominator is asserted.",
            "Declared geography is contextual and not a measured geographic extent.",
            "No observed geographic extent is inferred from declared place labels.",
            "Temporal observations are observed parsed extrema with legacy heuristic "
            "roles; they do not assert continuous coverage.",
            "Scientific review status is a historical queue link only and does not "
            "assert approval.",
            "Partition record counts retain member grain and are not summed across "
            "DBF/SHP pairs or duplicate snapshots.",
            "No cross-dataset scientific join or approval is created by this projection.",
        ],
        "source_cut": {
            "ws1_commit": manifest["ws1_commit"],
            "ws2_commit": manifest["ws2_commit"],
            "manifest_schema_version": manifest["schema_version"],
            "input_pins": sorted(manifest["files"], key=lambda pin: pin["name"]),
        },
        "summary": summary,
        "families": families_out,
        "datasets": datasets_out,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the frozen internal evidence atlas from sealed inputs."
    )
    parser.add_argument("--evidence-dir", required=True, type=Path)
    parser.add_argument("--pin", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        manifest, inputs = evidence.load_frozen_inputs(
            args.evidence_dir, args.pin, EXPECTED_INPUT_NAMES
        )
        atlas = build_atlas(inputs, manifest)
    except (ValueError, OSError, csv.Error) as exc:
        print(f"edh.atlas: {exc}", file=sys.stderr)
        return 2

    sys.stdout.write(
        json.dumps(atlas, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
