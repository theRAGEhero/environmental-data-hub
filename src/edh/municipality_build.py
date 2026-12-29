"""Internal structural build for the pinned municipal inputs.

``python -m edh.municipality_build --inputs PATH --pin PATH --output-root PATH``
loads only the three exact flat frozen inputs through
:func:`edh.evidence.load_frozen_inputs`, materializes their verified bytes in a
private temporary directory beneath the caller-provided output root, and reuses
the structural source adapters:

* ``territory_geometry.read_boundary_archive`` / ``write_geoparquet``
* ``worksheet.iter_xlsx_cells`` for the ``Comuni_2006_2025`` land sheet
* ``municipal_waste.parse_municipal_waste``

The result is one immutable, content-addressed :func:`edh.build_bundle.build_bundle`
version containing separate boundary, land and waste Parquet artifacts plus a
concise deterministic counts JSON. No dataset is joined to another, no crosswalk
or time-boundary equivalence is inferred, and referral waste values are withheld.
The output root is scratch only and is rejected inside the Git worktree, inside
the production archive or overlapping the input/pin locations.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from typing import Iterator

from . import municipal_waste, territory_geometry, worksheet
from .build_bundle import BuildInput, BuildResult, BuildSpec, build_bundle, canonical_json_bytes
from .evidence import load_frozen_inputs
from .municipal_waste import parse_municipal_waste
from .territory_geometry import read_boundary_archive, write_geoparquet
from .worksheet import SourceCell, iter_xlsx_cells


SCHEMA_VERSION = 1
RECIPE_VERSION = "municipality-build-v1"

BOUNDARY_FILE = "Limiti01012026_g.zip"
LAND_FILE = "consumo_suolo_2026_dati_principali-1.xlsx"
WASTE_FILE = "ISPRA_RUComunali_2024.csv"
INPUT_NAMES = frozenset({BOUNDARY_FILE, LAND_FILE, WASTE_FILE})

ISTAT_SNAPSHOT_ID = "7d16fff216140083825a78f109b853c9b4263c7f400b68e154b12d454db5dc2d"
ISPRA_LAND_SNAPSHOT_ID = "ac0a468cea31e2623fe0d3b02f0c2a32ef9529ef1a7130db7653a1fa104d6c6f"
ISPRA_WASTE_SNAPSHOT_ID = "63099d12cfbe13da01bdb1ae14af4990b161e6086499af00b0750c16c423409f"

# Exact content digests from docs/ws3/municipality-inputs.json. Pinned snapshot
# and vintage identifiers may only be attached when all three bytes match.
EXPECTED_EVIDENCE_COMMITS = {
    "ws1_commit": "98d84eddb6f2394a3be406fc0df9aa1a85c7ad1e",
    "ws2_commit": "f2c824fc23379c754d70a1116d46fa1ddbb1e283",
}
EXPECTED_INPUT_SHA256 = {
    BOUNDARY_FILE: "b011a590656c3a3ebc297fba80726a376aa843b6f164641cf6a4a990021a81d6",
    LAND_FILE: "716e884e4249c6585b0d5d869a2dc76fd1c7bb14205a2e54e8d56e867b8cf3bd",
    WASTE_FILE: "68a281f39dfbdc02bafb463e1c2ec07ea9d64807f60002fd478026752caa104b",
}

BOUNDARY_LAYER = "Com01012026_g/Com01012026_g_WGS84"
BOUNDARY_VINTAGE = "2026-01-01"
BOUNDARY_EXPECTED_CRS = 32632
LAND_SHEET = "Comuni_2006_2025"
LAND_REQUIRED_HEADERS = (
    "PRO_COM",
    "Suolo consumato 2025 [ettari]",
    "Suolo consumato 2025 [%]",
)
WASTE_SOURCE_VINTAGE = "2024"

ARTIFACT_BOUNDARIES = "boundaries.parquet"
ARTIFACT_LAND = "land.parquet"
ARTIFACT_WASTE = "waste.parquet"
ARTIFACT_COUNTS = "counts.json"


class MunicipalityBuildError(ValueError):
    """An explicit structural or path-safety failure in the municipal build."""


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _is_within(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def _guard_output_root(inputs_root: Path, pin_path: Path, output_root: Path) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    out = Path(output_root).resolve(strict=False)
    inputs = Path(inputs_root).resolve(strict=False)
    pin = Path(pin_path).resolve(strict=False)

    if _is_within(out, repo_root):
        raise MunicipalityBuildError(
            "output root must be outside the Git worktree; use private scratch space"
        )
    archives = {(repo_root.parent / "environmental-data-storage").resolve(strict=False)}
    env_storage = os.environ.get("EDH_STORAGE")
    if env_storage:
        archives.add(Path(env_storage).resolve(strict=False))
    if "environmental-data-storage" in out.parts:
        raise MunicipalityBuildError(
            "output root must not be inside the environmental-data-storage archive"
        )
    for archive in archives:
        if _is_within(out, archive) or _is_within(archive, out):
            raise MunicipalityBuildError(
                "output root must not overlap the environmental-data-storage archive"
            )
    if _is_within(out, inputs) or _is_within(inputs, out):
        raise MunicipalityBuildError(
            "output root must not overlap the frozen inputs directory"
        )
    if out == pin or _is_within(pin, out):
        raise MunicipalityBuildError("output root must not contain the pin manifest")
    return out


def _verify_documented_inputs(manifest: dict) -> dict[str, str]:
    if any(manifest[key] != commit for key, commit in EXPECTED_EVIDENCE_COMMITS.items()):
        raise MunicipalityBuildError(
            "input manifest does not reference the documented WS1 and WS2 commits"
        )
    digests = {entry["name"]: entry["sha256"] for entry in manifest["files"]}
    for name, digest in digests.items():
        if EXPECTED_INPUT_SHA256.get(name) != digest:
            raise MunicipalityBuildError(
                f"input {name!r} does not match the documented pinned SHA-256; "
                "refusing to attach pinned snapshot identifiers"
            )
    return digests


def _build_spec() -> BuildSpec:
    from pyproj import proj_version_str
    from shapely import geos_version_string

    sources = (
        Path(__file__),
        Path(municipal_waste.__file__),
        Path(territory_geometry.__file__),
        Path(worksheet.__file__),
    )
    recipe = {
        source.name: hashlib.sha256(source.read_bytes()).hexdigest()
        for source in sources
    }
    runtime = [f"python-{platform.python_version()}"]
    runtime.extend(f"{package}-{version(package)}" for package in (
        "duckdb", "pyshp", "shapely", "pyproj"
    ))
    runtime.extend((f"geos-{geos_version_string}", f"proj-{proj_version_str}"))
    return BuildSpec(
        schema_version=SCHEMA_VERSION,
        recipe_version=RECIPE_VERSION,
        recipe_sha256=hashlib.sha256(canonical_json_bytes(recipe)).hexdigest(),
        runtime_version="+".join(runtime),
    )


def _write_private(path: Path, data: bytes) -> None:
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | os.O_NOFOLLOW
        | getattr(os, "O_CLOEXEC", 0)
    )
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as file:
        file.write(data)
        file.flush()


def _cell_text(cell: SourceCell | None) -> str | None:
    if cell is None:
        return None
    if cell.source_text is not None:
        return cell.source_text
    if cell.raw_lexeme_present:
        return cell.raw_lexeme
    return None


def _iter_sheet_rows(cells: Iterator[SourceCell]) -> Iterator[tuple[int, dict[int, SourceCell]]]:
    current_row: int | None = None
    row_cells: dict[int, SourceCell] = {}
    for cell in cells:
        if current_row is None:
            current_row = cell.row
        elif cell.row != current_row:
            if cell.row < current_row:
                raise MunicipalityBuildError(
                    f"worksheet rows are not in ascending source order: "
                    f"{cell.row} follows {current_row}"
                )
            yield current_row, row_cells
            current_row = cell.row
            row_cells = {}
        if cell.column in row_cells:
            raise MunicipalityBuildError(
                f"worksheet row {cell.row} repeats column {cell.column}"
            )
        row_cells[cell.column] = cell
    if current_row is not None:
        yield current_row, row_cells


def _cell_columns(prefix: str, cell: SourceCell | None) -> dict[str, object]:
    if cell is None:
        return {
            f"{prefix}_cell_present": False,
            f"{prefix}_source_type": None,
            f"{prefix}_raw_lexeme": None,
            f"{prefix}_raw_lexeme_present": False,
            f"{prefix}_source_text": None,
            f"{prefix}_formula": None,
            f"{prefix}_formula_present": False,
            f"{prefix}_cached_lexeme": None,
            f"{prefix}_cached_lexeme_present": False,
            f"{prefix}_locator": None,
        }
    return {
        f"{prefix}_cell_present": True,
        f"{prefix}_source_type": cell.source_type,
        f"{prefix}_raw_lexeme": cell.raw_lexeme,
        f"{prefix}_raw_lexeme_present": cell.raw_lexeme_present,
        f"{prefix}_source_text": cell.source_text,
        f"{prefix}_formula": cell.formula,
        f"{prefix}_formula_present": cell.formula_present,
        f"{prefix}_cached_lexeme": cell.cached_lexeme,
        f"{prefix}_cached_lexeme_present": cell.cached_lexeme_present,
        f"{prefix}_locator": cell.a1,
    }


LAND_COLUMNS: tuple[tuple[str, str], ...] = (
    ("snapshot_id", "VARCHAR"),
    ("source_sheet", "VARCHAR"),
    ("sheet_ordinal", "INTEGER"),
    ("sheet_id", "VARCHAR"),
    ("source_part", "VARCHAR"),
    ("header_row", "INTEGER"),
    ("source_row", "INTEGER"),
    ("pro_com_header_locator", "VARCHAR"),
    ("area_header_locator", "VARCHAR"),
    ("pct_header_locator", "VARCHAR"),
    ("area_header_label", "VARCHAR"),
    ("pct_header_label", "VARCHAR"),
    ("pro_com", "VARCHAR"),
    ("pro_com_cell_present", "BOOLEAN"),
    ("pro_com_source_type", "VARCHAR"),
    ("pro_com_raw_lexeme", "VARCHAR"),
    ("pro_com_raw_lexeme_present", "BOOLEAN"),
    ("pro_com_source_text", "VARCHAR"),
    ("pro_com_formula", "VARCHAR"),
    ("pro_com_formula_present", "BOOLEAN"),
    ("pro_com_cached_lexeme", "VARCHAR"),
    ("pro_com_cached_lexeme_present", "BOOLEAN"),
    ("pro_com_locator", "VARCHAR"),
    ("area_cell_present", "BOOLEAN"),
    ("area_source_type", "VARCHAR"),
    ("area_raw_lexeme", "VARCHAR"),
    ("area_raw_lexeme_present", "BOOLEAN"),
    ("area_source_text", "VARCHAR"),
    ("area_formula", "VARCHAR"),
    ("area_formula_present", "BOOLEAN"),
    ("area_cached_lexeme", "VARCHAR"),
    ("area_cached_lexeme_present", "BOOLEAN"),
    ("area_locator", "VARCHAR"),
    ("pct_cell_present", "BOOLEAN"),
    ("pct_source_type", "VARCHAR"),
    ("pct_raw_lexeme", "VARCHAR"),
    ("pct_raw_lexeme_present", "BOOLEAN"),
    ("pct_source_text", "VARCHAR"),
    ("pct_formula", "VARCHAR"),
    ("pct_formula_present", "BOOLEAN"),
    ("pct_cached_lexeme", "VARCHAR"),
    ("pct_cached_lexeme_present", "BOOLEAN"),
    ("pct_locator", "VARCHAR"),
)


def _read_land(path: Path, *, snapshot_id: str) -> tuple[list[dict[str, object]], dict[str, object]]:
    cells = iter_xlsx_cells(path, sheet=LAND_SHEET)
    header_row: int | None = None
    header_cells_by_label: dict[str, SourceCell] = {}
    header_labels: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []

    for row_number, row_cells in _iter_sheet_rows(cells):
        if header_row is None:
            label_cells: dict[str, SourceCell] = {}
            for cell in row_cells.values():
                text = _cell_text(cell)
                if text in LAND_REQUIRED_HEADERS and text not in label_cells:
                    label_cells[text] = cell
            if len(label_cells) == len(LAND_REQUIRED_HEADERS):
                header_row = row_number
                header_cells_by_label = label_cells
                header_labels = [
                    {
                        "row": row_number,
                        "column": column,
                        "a1": cell.a1,
                        "source_type": cell.source_type,
                        "raw_lexeme": cell.raw_lexeme,
                        "source_text": cell.source_text,
                        "text": _cell_text(cell),
                    }
                    for column, cell in sorted(row_cells.items())
                ]
            continue

        pro_com_cell = row_cells.get(header_cells_by_label[LAND_REQUIRED_HEADERS[0]].column)
        area_cell = row_cells.get(header_cells_by_label[LAND_REQUIRED_HEADERS[1]].column)
        pct_cell = row_cells.get(header_cells_by_label[LAND_REQUIRED_HEADERS[2]].column)
        tokens = [_cell_text(pro_com_cell), _cell_text(area_cell), _cell_text(pct_cell)]
        if not any(token is not None and token.strip() != "" for token in tokens):
            continue

        template = header_cells_by_label[LAND_REQUIRED_HEADERS[0]]
        row: dict[str, object] = {
            "snapshot_id": snapshot_id,
            "source_sheet": template.sheet,
            "sheet_ordinal": template.sheet_ordinal,
            "sheet_id": template.sheet_id,
            "source_part": template.source_part,
            "header_row": header_row,
            "source_row": row_number,
            "pro_com_header_locator": header_cells_by_label[LAND_REQUIRED_HEADERS[0]].a1,
            "area_header_locator": header_cells_by_label[LAND_REQUIRED_HEADERS[1]].a1,
            "pct_header_locator": header_cells_by_label[LAND_REQUIRED_HEADERS[2]].a1,
            "area_header_label": LAND_REQUIRED_HEADERS[1],
            "pct_header_label": LAND_REQUIRED_HEADERS[2],
            "pro_com": _cell_text(pro_com_cell),
        }
        row.update(_cell_columns("pro_com", pro_com_cell))
        row.update(_cell_columns("area", area_cell))
        row.update(_cell_columns("pct", pct_cell))
        rows.append(row)

    if header_row is None:
        raise MunicipalityBuildError(
            "land sheet lacks required exact headers: "
            + ", ".join(LAND_REQUIRED_HEADERS)
        )
    template = header_cells_by_label[LAND_REQUIRED_HEADERS[0]]
    counts = {
        "snapshot_id": snapshot_id,
        "source_sheet": LAND_SHEET,
        "sheet_ordinal": template.sheet_ordinal,
        "source_part": template.source_part,
        "header_row": header_row,
        "required_headers": list(LAND_REQUIRED_HEADERS),
        "header_labels": header_labels,
        "row_count": len(rows),
        "blank_pro_com_rows": sum(
            1 for row in rows if not row["pro_com"]
        ),
    }
    return rows, counts


WASTE_COLUMNS: tuple[tuple[str, str], ...] = (
    ("snapshot_id", "VARCHAR"),
    ("source_vintage", "VARCHAR"),
    ("row_ordinal", "INTEGER"),
    ("data_ordinal", "INTEGER"),
    ("field_count", "INTEGER"),
    ("logical_field_count", "INTEGER"),
    ("ragged", "BOOLEAN"),
    ("trailing_empty_separator", "BOOLEAN"),
    ("scope", "VARCHAR"),
    ("scope_reason", "VARCHAR"),
    ("scope_label_raw", "VARCHAR"),
    ("scope_prefix", "VARCHAR"),
    ("scope_target_raw", "VARCHAR"),
    ("footer_note_raw", "VARCHAR"),
    ("istat_comune_raw", "VARCHAR"),
    ("istat_comune_trimmed", "VARCHAR"),
    ("candidate_region_prefix", "VARCHAR"),
    ("candidate_municipality_code", "VARCHAR"),
    ("candidate_code_status", "VARCHAR"),
    ("regione_raw", "VARCHAR"),
    ("provincia_raw", "VARCHAR"),
    ("comune_label_raw", "VARCHAR"),
    ("numeric_withheld", "BOOLEAN"),
    ("popolazione_raw", "VARCHAR"),
    ("popolazione_status", "VARCHAR"),
    ("popolazione_reason", "VARCHAR"),
    ("popolazione_value", "VARCHAR"),
    ("totale_ru_t_raw", "VARCHAR"),
    ("totale_ru_t_status", "VARCHAR"),
    ("totale_ru_t_reason", "VARCHAR"),
    ("totale_ru_t_value", "VARCHAR"),
    ("percentuale_rd_raw", "VARCHAR"),
    ("percentuale_rd_status", "VARCHAR"),
    ("percentuale_rd_reason", "VARCHAR"),
    ("percentuale_rd_value", "VARCHAR"),
)


def _numeric_columns(prefix: str, result, *, withhold: bool) -> dict[str, object]:
    if withhold:
        return {
            f"{prefix}_raw": None,
            f"{prefix}_status": None,
            f"{prefix}_reason": None,
            f"{prefix}_value": None,
        }
    value = str(result.value) if result.value is not None else None
    return {
        f"{prefix}_raw": result.raw,
        f"{prefix}_status": result.status,
        f"{prefix}_reason": result.reason,
        f"{prefix}_value": value,
    }


def _read_waste(
    source: bytes, *, snapshot_id: str, version: str
) -> tuple[list[dict[str, object]], dict[str, object]]:
    parsed = parse_municipal_waste(source)
    rows: list[dict[str, object]] = []
    for record in parsed.records:
        withhold = record.scope == "referral"
        row: dict[str, object] = {
            "snapshot_id": snapshot_id,
            "source_vintage": version,
            "row_ordinal": record.row_ordinal,
            "data_ordinal": record.data_ordinal,
            "field_count": record.field_count,
            "logical_field_count": record.logical_field_count,
            "ragged": record.ragged,
            "trailing_empty_separator": record.trailing_empty_separator,
            "scope": record.scope,
            "scope_reason": record.scope_reason,
            "scope_label_raw": record.scope_label_raw,
            "scope_prefix": record.scope_prefix,
            "scope_target_raw": record.scope_target_raw,
            "footer_note_raw": record.footer_note_raw,
            "istat_comune_raw": record.raw_fields["IstatComune"],
            "istat_comune_trimmed": record.istat_comune_trimmed,
            "candidate_region_prefix": record.candidate_region_prefix,
            "candidate_municipality_code": record.candidate_municipality_code,
            "candidate_code_status": record.candidate_code_status,
            "regione_raw": record.raw_fields["Regione"],
            "provincia_raw": record.raw_fields["Provincia"],
            "comune_label_raw": record.raw_fields["Comune"],
            "numeric_withheld": withhold,
        }
        row.update(_numeric_columns("popolazione", record.popolazione, withhold=withhold))
        row.update(_numeric_columns("totale_ru_t", record.totale_ru_t, withhold=withhold))
        row.update(_numeric_columns("percentuale_rd", record.percentuale_rd, withhold=withhold))
        rows.append(row)

    header = parsed.header
    counts = {
        "snapshot_id": snapshot_id,
        "source_vintage": version,
        "header": {
            "had_bom": header.had_bom,
            "preamble_raw": list(header.preamble_raw),
            "raw_header": list(header.raw_header),
            "header": list(header.header),
            "header_trailing_empty_separator": header.header_trailing_empty_separator,
        },
        "record_count": parsed.record_count,
        "nonempty_record_count": sum(
            1 for record in parsed.records if record.scope_reason != "empty_record"
        ),
        "blank_record_count": sum(
            1 for record in parsed.records if record.scope_reason == "empty_record"
        ),
        "ragged_record_count": parsed.ragged_record_count,
        "scope_counts": dict(parsed.scope_counts),
        "referral_numeric_withheld_count": sum(
            1 for record in parsed.records if record.scope == "referral"
        ),
    }
    return rows, counts


def _write_duckdb_parquet(
    destination: Path,
    table_name: str,
    columns: tuple[tuple[str, str], ...],
    rows: list[dict[str, object]],
) -> None:
    import duckdb

    parent = destination.parent
    descriptor, temporary_name = tempfile.mkstemp(
        dir=parent, prefix=f".{destination.name}.", suffix=".parquet.tmp"
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    temporary.unlink(missing_ok=True)
    try:
        with duckdb.connect(config={
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
            "threads": "1",
            "preserve_insertion_order": "true",
            "memory_limit": "512MB",
            "temp_directory": str(parent),
        }) as database:
            definition = ", ".join(
                f"{name} {sql_type}" for name, sql_type in columns
            )
            database.execute(f"CREATE TABLE {table_name} ({definition})")
            # DuckDB unnests these equal-length lists side by side in source
            # order, avoiding one SQL execution per source record.
            projection = ", ".join(f"unnest(?::{sql_type}[])" for _, sql_type in columns)
            for start in range(0, len(rows), 1024):
                batch = rows[start:start + 1024]
                values = [[row[name] for row in batch] for name, _ in columns]
                database.execute(f"INSERT INTO {table_name} SELECT {projection}", values)
            database.execute(
                f"COPY {table_name} TO {_sql_literal(str(temporary))} (FORMAT PARQUET)"
            )
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def build_municipality(
    inputs_root: str | Path,
    pin_path: str | Path,
    output_root: str | Path,
) -> BuildResult:
    """Validate the pinned inputs and seal one immutable municipal build."""
    inputs_path = Path(inputs_root)
    pin = Path(pin_path)
    root = _guard_output_root(inputs_path, pin, Path(output_root))

    manifest, files = load_frozen_inputs(inputs_path, pin, INPUT_NAMES)
    digests = _verify_documented_inputs(manifest)

    build_inputs = (
        BuildInput(role="boundary", input_id=BOUNDARY_FILE, sha256=digests[BOUNDARY_FILE]),
        BuildInput(role="land", input_id=LAND_FILE, sha256=digests[LAND_FILE]),
        BuildInput(role="waste", input_id=WASTE_FILE, sha256=digests[WASTE_FILE]),
    )

    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    private_inputs = Path(tempfile.mkdtemp(prefix=".municipality-inputs-", dir=root))
    try:
        for name in (BOUNDARY_FILE, LAND_FILE):
            _write_private(private_inputs / name, files[name])

        collection = read_boundary_archive(
            private_inputs / BOUNDARY_FILE,
            layer=BOUNDARY_LAYER,
            snapshot_id=ISTAT_SNAPSHOT_ID,
            boundary_vintage=BOUNDARY_VINTAGE,
            expected_crs=BOUNDARY_EXPECTED_CRS,
        )
        land_rows, land_counts = _read_land(
            private_inputs / LAND_FILE, snapshot_id=ISPRA_LAND_SNAPSHOT_ID
        )
        waste_rows, waste_counts = _read_waste(
            files[WASTE_FILE],
            snapshot_id=ISPRA_WASTE_SNAPSHOT_ID,
            version=WASTE_SOURCE_VINTAGE,
        )

        geometry_counts: dict[str, int] = {}
        for feature in collection.features:
            geometry_counts[feature.geometry_status] = (
                geometry_counts.get(feature.geometry_status, 0) + 1
            )
        counts = {
            "schema_version": SCHEMA_VERSION,
            "pin": {
                "ws1_commit": manifest["ws1_commit"],
                "ws2_commit": manifest["ws2_commit"],
            },
            "boundary": {
                "snapshot_id": collection.snapshot_id,
                "boundary_vintage": collection.boundary_vintage,
                "crs_epsg": collection.crs_epsg,
                "feature_count": len(collection.features),
                "exception_count": len(collection.exceptions),
                "geometry_status_counts": dict(sorted(geometry_counts.items())),
                "exceptions": [
                    {
                        "feature_ordinal": exception.feature_ordinal,
                        "pro_com_t": exception.pro_com_t,
                        "status": exception.status,
                        "reason": exception.reason,
                    }
                    for exception in sorted(
                        collection.exceptions,
                        key=lambda item: (item.feature_ordinal, item.status),
                    )
                ],
            },
            "land": land_counts,
            "waste": waste_counts,
        }

        def write_entries(staging: Path) -> None:
            write_geoparquet(collection, staging / ARTIFACT_BOUNDARIES)
            _write_duckdb_parquet(
                staging / ARTIFACT_LAND, "land_rows", LAND_COLUMNS, land_rows
            )
            _write_duckdb_parquet(
                staging / ARTIFACT_WASTE, "waste_rows", WASTE_COLUMNS, waste_rows
            )
            (staging / ARTIFACT_COUNTS).write_bytes(canonical_json_bytes(counts))

        return build_bundle(root, _build_spec(), build_inputs, write_entries)
    finally:
        shutil.rmtree(private_inputs, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the internal municipal structural slice from pinned frozen inputs."
        )
    )
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--pin", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        result = build_municipality(args.inputs, args.pin, args.output_root)
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        print(f"edh.municipality_build: {exc}", file=sys.stderr)
        return 2

    sys.stdout.write(json.dumps({
        "version_id": result.version_id,
        "version_dir": str(result.version_dir),
        "reused": result.reused,
    }, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
