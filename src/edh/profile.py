import csv
import hashlib
import io
import json
import posixpath
import re
import shutil
import struct
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

import duckdb
import yaml
from filelock import FileLock

from .catalog import Dataset
from .storage import check_space, digest, storage_bytes, write_json, write_text


TABULAR = {".csv", ".parquet"}
ODS_NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
}
XLSX_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XLSX_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XLSX_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"

POS_SOURCE_COLUMNS = (
    "Codice comune",
    "Comune",
    "Età",
    "Celibi",
    "Coniugati",
    "Divorziati",
    "Vedovi",
    "Uniti civilmente",
    "Maschi già in unione civile (per scioglimento unione)",
    "Maschi già in unione civile (per decesso del partner)",
    "Totale maschi",
    "Nubili",
    "Coniugate",
    "Divorziate",
    "Vedove",
    "Unite civilmente",
    "Femmine già in unione civile (per scioglimento unione)",
    "Femmine già in unione civile (per decesso del partner)",
    "Totale femmine",
    "Totale",
)
POS_SOURCE_ID_COLUMNS = ("Codice comune", "Età")
POS_DETAIL_COLUMNS = (
    "Celibi",
    "Coniugati",
    "Divorziati",
    "Vedovi",
    "Uniti civilmente",
    "Maschi già in unione civile (per scioglimento unione)",
    "Maschi già in unione civile (per decesso del partner)",
    "Nubili",
    "Coniugate",
    "Divorziate",
    "Vedove",
    "Unite civilmente",
    "Femmine già in unione civile (per scioglimento unione)",
    "Femmine già in unione civile (per decesso del partner)",
)
POS_TOTAL_COLUMNS = ("Totale maschi", "Totale femmine", "Totale")
POS_SUPPRESSION_COLUMNS = (
    "Uniti civilmente",
    "Maschi già in unione civile (per scioglimento unione)",
    "Maschi già in unione civile (per decesso del partner)",
    "Unite civilmente",
    "Femmine già in unione civile (per scioglimento unione)",
    "Femmine già in unione civile (per decesso del partner)",
)
POS_AGGREGATE_AGE_CODE = "999"


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def profile_table(path: Path, work: Path, disk_budget: int, dataset_id: str) -> dict:
    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "false",
        "memory_limit": "512MB",
        "temp_directory": str(work),
        "max_temp_directory_size": f"{max(disk_budget, 0)}B",
    }) as db:
        encoding_note = None
        cleanup_path = None
        if path.suffix.lower() == ".parquet":
            relation = db.read_parquet(str(path))
        else:
            csv_path = path
            try:
                relation = db.read_csv(str(csv_path), all_varchar=True, header=True,
                                       normalize_names=False)
            except Exception as error:
                if "Invalid unicode" not in str(error):
                    raise
                # Preserve the raw file; decode a temporary UTF-8 copy only for profiling.
                decoded = path.read_bytes().decode("latin-1")
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                                 dir=work, prefix="legacy-", suffix=".csv",
                                                 delete=False) as temporary:
                    temporary.write(decoded)
                    cleanup_path = Path(temporary.name)
                relation = db.read_csv(str(cleanup_path), all_varchar=True, header=True,
                                       normalize_names=False)
                encoding_note = "latin-1"
        # Materialize once so per-column batches do not repeatedly parse the CSV.
        relation.create_view("input_table")
        db.execute("CREATE TEMP TABLE source AS SELECT * FROM input_table")
        count = db.execute("SELECT count(*) FROM source").fetchone()[0]
        if not count:
            raise ValueError(f"{path.name}: no data records")

        columns = []
        for name, kind in zip(relation.columns, relation.types, strict=True):
            columns.append({"name": name, "read_type": str(kind)})
        for start in range(0, len(columns), 6):
            batch = columns[start:start + 6]
            expressions = []
            for column in batch:
                identifier = quote_identifier(column["name"])
                expressions.extend([f"count({identifier})", f"count(DISTINCT {identifier})"])
            stats = db.execute(f"SELECT {', '.join(expressions)} FROM source").fetchone()
            for index, column in enumerate(batch):
                non_null, distinct = stats[2 * index: 2 * index + 2]
                column.update({"null_count": count - non_null, "distinct_non_null_count": distinct})

        unique_rows = db.execute("SELECT count(*) FROM (SELECT DISTINCT * FROM source)").fetchone()[0]
        all_null_rows = 0
        if columns:
            null_condition = " AND ".join(
                f"{quote_identifier(column['name'])} IS NULL" for column in columns)
            all_null_rows = db.execute(f"SELECT count(*) FROM source WHERE {null_condition}").fetchone()[0]
        result = {
            "record_count": count, "all_null_rows": all_null_rows,
            "columns": columns, "duplicate_rows_after_first": count - unique_rows,
            "candidate_single_column_keys": [column["name"] for column in columns
                                             if column["distinct_non_null_count"] == count],
            "documented_field_checks": field_checks(db, dataset_id, columns),
        }
        if encoding_note:
            result["profile_source_encoding"] = encoding_note
        if cleanup_path is not None:
            cleanup_path.unlink(missing_ok=True)
        return result


def pos_field_checks(db, dataset_id: str, columns: list[dict]) -> dict:
    """Validate the exact 20-column wide POS schema and report layout/totals/suppression."""
    actual_columns = [column["name"] for column in columns]
    expected_columns = list(POS_SOURCE_COLUMNS)
    if actual_columns != expected_columns:
        missing = [name for name in expected_columns if name not in actual_columns]
        unexpected = [name for name in actual_columns if name not in expected_columns]
        if not missing and not unexpected:
            detail = "column order differs from the published wide schema"
        else:
            detail = f"missing={missing!r}, unexpected={unexpected!r}"
        raise ValueError(
            f"POS source schema drift for {dataset_id}: {detail}; expected exactly the "
            f"{len(expected_columns)}-column wide ISTAT schema")
    by_name = {column["name"]: column for column in columns}
    aggregate_age_count = db.execute(
        f"SELECT count(*) FROM source WHERE cast({quote_identifier('Età')} AS VARCHAR) = "
        f"'{POS_AGGREGATE_AGE_CODE}'").fetchone()[0]
    suppression_null_counts = {
        name: by_name[name].get("null_count", 0) for name in POS_SUPPRESSION_COLUMNS
    }
    return {
        "source_layout": "wide",
        "source_columns": actual_columns,
        "source_ids": list(POS_SOURCE_ID_COLUMNS),
        "normalised_dimensions": ["sex", "marital_status"],
        "wide_format_note": (
            "The source is wide: there are no Sesso or Stato civile columns; sex and "
            "marital status are encoded in the separate male/female and marital-status "
            "columns."),
        "detail_columns": list(POS_DETAIL_COLUMNS),
        "marital_status_columns": list(POS_DETAIL_COLUMNS),
        "totals_columns": list(POS_TOTAL_COLUMNS),
        "suppression_columns": list(POS_SUPPRESSION_COLUMNS),
        "aggregate_age_code": POS_AGGREGATE_AGE_CODE,
        "aggregate_age_999_row_count": aggregate_age_count,
        "eta_999_row_count": aggregate_age_count,
        "suppression_null_counts": suppression_null_counts,
        "suppression_null_cells_total": sum(suppression_null_counts.values()),
        "totals_note": (
            "Totale maschi, Totale femmine and Totale are subtotals/grand total of the "
            "detail columns; do not add totals columns to detail columns (double-counting). "
            "Età=999 is an aggregate total row and is not an age."),
        "suppression_note": (
            "Null cells in the six suppression columns represent statistical-secrecy "
            "missing/combined categories; preserve as missing, never as zero."),
    }


def field_checks(db, dataset_id: str, columns: list[dict]) -> dict:
    names = {column["name"].casefold(): column["name"] for column in columns}
    if dataset_id == "eea-air-quality" or dataset_id.startswith("eea-air-quality-"):
        required = {"samplingpoint", "pollutant", "start", "end", "value", "unit", "aggtype",
                    "validity", "verification"}
        if missing := required - names.keys():
            raise ValueError(f"EEA export is missing expected fields: {', '.join(sorted(missing))}")
        values = db.execute("""
            SELECT cast(min("Start") AS VARCHAR), cast(max("End") AS VARCHAR),
                   min("Value"), max("Value"), count(*) FILTER (WHERE "End" <= "Start"),
                   count(*) FILTER (WHERE "Start" IS NULL OR "End" IS NULL),
                   count(*) FILTER (WHERE "Value" < 0),
                   count(*) FILTER (WHERE "Value" = -9999)
            FROM source
        """).fetchone()
        checks = dict(zip(("observation_start", "observation_end", "minimum_raw_value", "maximum_raw_value",
                           "invalid_intervals", "missing_intervals", "negative_values", "minus_9999_values"),
                          values, strict=True))
        checks["flag_note"] = "Counts describe raw values; no interpretation of flags or negative values is assumed."
        for field in ("minimum_raw_value", "maximum_raw_value"):
            checks[field] = str(checks[field]) if checks[field] is not None else None
        for field in ("samplingpoint", "pollutant", "unit", "aggtype", "validity", "verification"):
            identifier = quote_identifier(names[field])
            checks[field] = db.execute(f"""
                SELECT {identifier}, count(*) FROM source
                GROUP BY {identifier} ORDER BY count(*) DESC, {identifier} LIMIT 30
            """).fetchall()
        return checks
    if dataset_id.startswith("istat-popolazione-residente-comuni-"):
        return pos_field_checks(db, dataset_id, columns)
    if dataset_id != "efsa-pesticides-it":
        return {}
    required = {"resid_a", "sampy", "repyear", "resunit", "restype", "resval"}
    if missing := required - names.keys():
        raise ValueError(f"EFSA export is missing expected fields: {', '.join(sorted(missing))}")
    checks = {}
    for role, name in {"sampling_year": "sampy", "reporting_year": "repyear",
                       "reporting_country": "repcountry", "unit": "resunit", "result_qualifier": "restype",
                       "analytical_result": "resval"}.items():
        if name not in names:
            continue
        identifier = quote_identifier(names[name])
        if role in {"sampling_year", "reporting_year", "analytical_result"}:
            value = f"try_cast({identifier} AS DOUBLE)"
            low, high, invalid = db.execute(f"""
                SELECT min({value}) FILTER (WHERE isfinite({value})),
                       max({value}) FILTER (WHERE isfinite({value})),
                       count(*) FILTER (WHERE {identifier} IS NOT NULL
                                        AND coalesce(isfinite({value}), false) = false)
                FROM source
            """).fetchone()
            checks[role] = {"field": names[name], "minimum": low, "maximum": high,
                            "non_null_not_finite_numeric": invalid}
            continue
        rows = db.execute(f"""
            SELECT {identifier}, count(*) AS frequency
            FROM source WHERE {identifier} IS NOT NULL
            GROUP BY {identifier}
            ORDER BY frequency DESC, {identifier} LIMIT 30
        """).fetchall()
        checks[role] = {"field": names[name], "top_values": rows, "limit": 30}
    if "analytical_result" in checks:
        checks["interpretation"] = "Raw result cells; extrema pool source units and qualifiers and are not comparable concentrations."
    return checks


def profile_snapshot(dataset: Dataset, directory: Path, manifest: dict, root: Path,
                     cap: int, extraction_limit: int) -> dict:
    payload = directory / manifest["filename"]
    with FileLock(root / ".storage.lock", timeout=60):
        if digest(payload) != manifest["sha256"]:
            raise ValueError("raw file checksum does not match manifest")
        staging = root / "staging"
        staging.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=staging, prefix="profile-") as temporary:
            work = Path(temporary)
            if zipfile.is_zipfile(payload) and payload.suffix.lower() == ".zip":
                members = profile_archive(payload, work, root, cap, extraction_limit, dataset.id)
            elif payload.suffix.lower() in TABULAR:
                budget = workspace_budget(root, cap)
                if (payload.suffix.lower() == ".csv" and dataset.distribution is not None
                        and dataset.distribution.csv_profile is not None):
                    options = dataset.distribution.csv_profile
                    table_profile = profile_csv_with_options(
                        payload, work, budget, dataset.id, options.skip_rows, options.delimiter)
                else:
                    table_profile = profile_table(payload, work, budget, dataset.id)
                members = [{"name": payload.name, "size_bytes": payload.stat().st_size,
                            "format": payload.suffix.lower()[1:], **table_profile}]
            elif payload.suffix.lower() == ".ods":
                budget = workspace_budget(root, cap)
                members = [{"name": payload.name, "size_bytes": payload.stat().st_size,
                            "format": "ods",
                            **profile_ods(payload, work, budget, dataset.id)}]
            elif payload.suffix.lower() == ".xlsx":
                budget = workspace_budget(root, cap)
                members = [{"name": payload.name, "size_bytes": payload.stat().st_size,
                            "format": "xlsx",
                            **profile_xlsx(payload, work, budget, dataset.id)}]
            elif payload.suffix.lower() == ".dbf":
                budget = workspace_budget(root, cap)
                members = [{"name": payload.name, "size_bytes": payload.stat().st_size,
                            "format": "dbf",
                            **profile_dbf(payload, work, budget, dataset.id)}]
            elif payload.suffix.lower() == ".geojson":
                members = [profile_geojson(payload, dataset.id, manifest.get("crs"))]
            elif payload.suffix.lower() == ".json":
                members = [profile_json(payload, dataset.id, manifest.get("crs"))]
            else:
                raise ValueError(f"no profiler for {payload.suffix}; raw snapshot is preserved")
        profiled_file_count = sum("record_count" in member for member in members)
        all_files_profiled = all(
            "record_count" in member
            or member.get("profile_status") in {
                "shapefile_companion_metadata", "supporting_metadata_file"}
            for member in members)
        workbook_members = [
            member["coverage"] for member in members
            if isinstance(member.get("coverage"), dict)
            and member["coverage"].get("applicable")
            and member["coverage"].get("level") in {"worksheet", "table"}
        ]
        if workbook_members:
            worksheet_total = sum(coverage["total"] for coverage in workbook_members)
            worksheet_profiled = sum(coverage["profiled"] for coverage in workbook_members)
            worksheet_unprofiled = [
                name for coverage in workbook_members
                for name in coverage.get("unprofiled", [])
            ]
            worksheet_complete = (
                all(coverage.get("complete") is True for coverage in workbook_members)
                and worksheet_profiled == worksheet_total)
            worksheet_note = (
                f"{len(workbook_members)} XLSX/ODS workbook member(s): "
                f"{worksheet_profiled} of {worksheet_total} worksheets/tables profiled; "
                "all_files_profiled describes file/member-level profiling only.")
        else:
            worksheet_total = 0
            worksheet_profiled = 0
            worksheet_unprofiled = []
            worksheet_complete = None
            worksheet_note = (
                "Not applicable: this snapshot has no XLSX/ODS workbook member; "
                "all_files_profiled describes file/member-level profiling only.")
        profile = {
            "dataset_id": dataset.id,
            "snapshot_id": manifest["snapshot_id"],
            "sha256": manifest["sha256"],
            "method": "full-table counts and distinct rows; no sampling of reported statistics",
            "duckdb_version": duckdb.__version__,
            "file_count": len(members),
            "profiled_file_count": profiled_file_count,
            "files": members,
            "technical_validation": {
                "checksum_verified": True,
                "nonempty_supported_tables": any("record_count" in member for member in members),
                "all_files_profiled": all_files_profiled,
                "file_coverage": {
                    "applicable": True,
                    "complete": all_files_profiled,
                    "total": len(members),
                    "profiled": profiled_file_count,
                    "recognized_metadata_files": sum(
                        "record_count" not in member
                        and member.get("profile_status") in {
                            "shapefile_companion_metadata", "supporting_metadata_file"}
                        for member in members),
                    "note": (
                        "File/member-level coverage only: complete is true when every "
                        "member is profiled or is recognised companion/supporting metadata; "
                        "see worksheet_coverage for XLSX/ODS worksheet/table completeness."),
                },
                "worksheet_coverage": {
                    "applicable": bool(workbook_members),
                    "complete": worksheet_complete,
                    "total": worksheet_total,
                    "profiled": worksheet_profiled,
                    "unprofiled": worksheet_unprofiled,
                    "note": worksheet_note,
                },
            },
            "scientific_validation": "not_performed",
        }
        write_documentation(dataset, manifest, profile, root)
        return profile


def _is_workbook_member(member: dict) -> bool:
    if str(member.get("format", "")).lower() in {"xlsx", "ods"}:
        return True
    return any(
        key in member for key in (
            "worksheet_count", "table_count", "selected_worksheet", "selected_table",
            "worksheet_names", "table_names"))


def profile_completeness(profile: dict) -> dict:
    """Summarize file-level and worksheet/table-level completeness for a profile.

    Legacy or partially documented workbook members without trustworthy
    worksheet/table coverage fail closed: applicable=true and incomplete=true.
    Non-workbook profiles remain not applicable.
    """
    technical = profile.get("technical_validation")
    if not isinstance(technical, dict):
        technical = {}
    raw_file_coverage = technical.get("file_coverage")
    file_coverage = raw_file_coverage if isinstance(raw_file_coverage, dict) else {}
    raw_worksheet_coverage = technical.get("worksheet_coverage")
    worksheet_coverage = (
        raw_worksheet_coverage if isinstance(raw_worksheet_coverage, dict) else {})
    files = profile.get("files")
    workbook_members = [
        member for member in files
        if isinstance(member, dict) and _is_workbook_member(member)
    ] if isinstance(files, list) else []
    files_complete = bool(technical.get("all_files_profiled"))
    if workbook_members:
        worksheet_applicable = True
        declared_complete = worksheet_coverage.get("complete")
        worksheet_coverage_known = (
            isinstance(raw_worksheet_coverage, dict)
            and "complete" in worksheet_coverage
            and isinstance(declared_complete, bool)
            and worksheet_coverage.get("applicable") is True)
        member_coverage_complete = all(
            isinstance(member.get("coverage"), dict)
            and member["coverage"].get("applicable") is True
            and member["coverage"].get("complete") is True
            and isinstance(member["coverage"].get("total"), int)
            and isinstance(member["coverage"].get("profiled"), int)
            and member["coverage"]["profiled"] + len(
                member["coverage"].get("unprofiled") or [])
            == member["coverage"]["total"]
            for member in workbook_members)
        worksheet_complete = bool(
            worksheet_coverage_known
            and declared_complete is True
            and member_coverage_complete)
        worksheet_incomplete = not worksheet_complete
    elif (isinstance(raw_worksheet_coverage, dict)
          and worksheet_coverage.get("applicable") is True):
        worksheet_applicable = True
        worksheet_coverage_known = isinstance(worksheet_coverage.get("complete"), bool)
        worksheet_complete = worksheet_coverage.get("complete") is True
        worksheet_incomplete = not worksheet_complete
    else:
        worksheet_applicable = False
        worksheet_coverage_known = True
        worksheet_complete = (
            worksheet_coverage.get("complete")
            if isinstance(raw_worksheet_coverage, dict)
            and worksheet_coverage.get("applicable") is False
            else None)
        worksheet_incomplete = False
    return {
        "profiling_status": (
            "profiled" if files_complete and not worksheet_incomplete else "partial"),
        "file_profiling_complete": files_complete,
        "file_coverage_complete": (
            bool(file_coverage.get("complete")) if file_coverage else files_complete),
        "worksheet_coverage_applicable": worksheet_applicable,
        "worksheet_coverage_known": worksheet_coverage_known,
        "worksheet_coverage_complete": worksheet_complete,
        "worksheet_coverage_incomplete": worksheet_incomplete,
    }


def profile_ods(path: Path, work: Path, disk_budget: int, dataset_id: str,
                max_rows: int = 250_000) -> dict:
    """Profile the first ODS table and report table-level coverage metadata.

    Only the first table is materialized and profiled; coverage.complete is true only
    when the document contains a single table.
    """
    office = f"{{{ODS_NS['office']}}}"
    table_ns = f"{{{ODS_NS['table']}}}"
    with zipfile.ZipFile(path) as archive:
        try:
            content = archive.read("content.xml")
        except KeyError as error:
            raise ValueError("ODS archive has no content.xml") from error

    root = ET.fromstring(content)
    tables = root.findall(f".//{table_ns}table")
    if not tables:
        raise ValueError("ODS document contains no table")
    table_names = [
        table.get(f"{table_ns}name") or f"table_{index + 1}"
        for index, table in enumerate(tables)
    ]
    selected_table = table_names[0]
    unprofiled_tables = table_names[1:]
    table = tables[0]
    rows: list[list[str]] = []

    def cell_text(cell: ET.Element) -> str:
        if value := cell.get(f"{office}value"):
            return value
        if value := cell.get(f"{office}date-value"):
            return value
        if value := cell.get(f"{office}boolean-value"):
            return value
        if value := cell.get(f"{office}string-value"):
            return value
        return "\n".join("".join(paragraph.itertext())
                         for paragraph in cell.findall(f"{{{ODS_NS['text']}}}p"))

    for row in table.findall(f"{table_ns}table-row"):
        repeated_rows = int(row.get(f"{table_ns}number-rows-repeated", "1") or "1")
        cells: list[str] = []
        for cell in row:
            if cell.tag not in {f"{table_ns}table-cell", f"{table_ns}covered-table-cell"}:
                continue
            repeated_columns = int(cell.get(f"{table_ns}number-columns-repeated", "1") or "1")
            if repeated_columns > 1024:
                raise ValueError("ODS row repeats more than 1024 columns")
            cells.extend([cell_text(cell)] * repeated_columns)
        while cells and cells[-1] == "":
            cells.pop()
        if not cells:
            # ODS files often pad to the spreadsheet row limit with empty rows.
            continue
        if repeated_rows > 10_000 or len(rows) + repeated_rows > max_rows:
            raise ValueError("ODS table exceeds row limit")
        rows.extend([list(cells) for _ in range(repeated_rows)])
    if not rows:
        raise ValueError("ODS table has no records")
    result = profile_materialized_rows(rows, work, disk_budget, dataset_id, "ods")
    result.update({
        "table_count": len(tables),
        "profiled_table_count": 1,
        "selected_table": selected_table,
        "table_names": table_names,
        "unprofiled_table_names": unprofiled_tables,
        "coverage": {
            "level": "table",
            "applicable": True,
            "complete": len(tables) == 1,
            "total": len(tables),
            "profiled": 1,
            "selected": selected_table,
            "unprofiled": unprofiled_tables,
            "note": (
                "Only the first ODS table is profiled; table-level coverage is incomplete "
                "when other tables exist." if len(tables) > 1 else
                "The single ODS table is profiled."),
        },
    })
    return result


def profile_materialized_rows(rows: list[list[str]], work: Path, disk_budget: int,
                              dataset_id: str, prefix: str) -> dict:
    """Materialize raw cell text as CSV in the work area and run the tabular profile."""
    width = max(len(row) for row in rows)
    header = rows[0] + [""] * (width - len(rows[0]))
    seen: Counter[str] = Counter()
    names: list[str] = []
    for index, value in enumerate(header):
        # Normalize embedded line breaks/whitespace for temporary header materialization;
        # raw source bytes are never modified.
        name = re.sub(r"\s+", " ", value).strip() or f"column_{index + 1}"
        seen[name] += 1
        names.append(name if seen[name] == 1 else f"{name}_{seen[name]}")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=work, prefix=f"{prefix}-", suffix=".csv",
                                     delete=False) as temporary:
        materialized = Path(temporary.name)
    try:
        with materialized.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(names)
            for row in rows[1:]:
                writer.writerow(row + [""] * (width - len(row)))
        return profile_table(materialized, work, disk_budget, dataset_id)
    finally:
        materialized.unlink(missing_ok=True)


def profile_csv_with_options(path: Path, work: Path, disk_budget: int, dataset_id: str,
                             skip_rows: int, delimiter: str | None) -> dict:
    """Profile a CSV with a documented preamble/delimiter policy while preserving raw bytes."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_bytes().decode("latin-1")
    parsed = list(csv.reader(io.StringIO(text), delimiter=delimiter or ","))
    rows = []
    for row in parsed[skip_rows:]:
        # Blank lines (zero CSV fields) are structural. Retain rows containing empty
        # strings (genuine all-null rows); trim only trailing empty padding beyond the
        # header width so ragged short rows are padded normally.
        if not row:
            continue
        if rows and len(row) > len(rows[0]):
            while len(row) > len(rows[0]) and row[-1] == "":
                row.pop()
        if row:
            rows.append(row)
    if not rows:
        raise ValueError("CSV has no records after preamble skip")
    width = max(len(row) for row in rows)
    while len(rows[0]) < width:
        rows[0].append("")
    return profile_materialized_rows(rows, work, disk_budget, dataset_id, "csv")


def profile_shp(path: Path, prj_text: str | None = None) -> dict:
    """Profile shapefile geometry header, record counts and geometry types without simplifying geometry."""
    with path.open("rb") as file:
        header = file.read(100)
        if len(header) < 100:
            raise ValueError("SHP file is shorter than its 100-byte header")
        file_code = int.from_bytes(header[0:4], "big")
        if file_code != 9994:
            raise ValueError("invalid SHP file code")
        file_length_bytes = int.from_bytes(header[24:28], "big") * 2
        shape_type = struct.unpack_from("<i", header, 32)[0]
        xmin, ymin, xmax, ymax = struct.unpack_from("<4d", header, 36)
        zmin, zmax, mmin, mmax = struct.unpack_from("<4d", header, 68)
        types: Counter[str] = Counter()
        records = 0
        null_shapes = 0
        while file.tell() + 8 <= file_length_bytes:
            record_header = file.read(8)
            if len(record_header) < 8:
                break
            _, content_words = struct.unpack(">ii", record_header)
            content_length = content_words * 2
            content = file.read(content_length)
            if len(content) < content_length or content_length < 4:
                raise ValueError("truncated SHP record")
            record_type = struct.unpack_from("<i", content, 0)[0]
            types[str(record_type)] += 1
            records += 1
            if record_type == 0:
                null_shapes += 1
        crs_name = None
        if prj_text:
            match = re.search(r'^(?:PROJCS|GEOGCS)\["([^"]+)"', prj_text.strip())
            crs_name = match.group(1) if match else prj_text.strip().splitlines()[0][:120]
    return {
        "name": path.name, "size_bytes": path.stat().st_size, "format": "shp",
        "record_count": records, "shape_type_code": shape_type,
        "geometry_types": dict(types),
        "geometry": {
            "null_count": null_shapes, "types": dict(types),
            "bounds_native_coordinates": {
                "x": [xmin, xmax], "y": [ymin, ymax],
                "z": [zmin, zmax] if zmin != 0 or zmax != 0 else [None, None],
            },
            "crs": crs_name or "unspecified",
            "crs_source": "shapefile .prj" if prj_text else "unspecified",
        },
    }


def profile_dbf(path: Path, work: Path, disk_budget: int, dataset_id: str,
                max_rows: int = 250_000) -> dict:
    """Profile a DBF attribute table as raw text; geometry and deleted records are noted separately."""
    data = path.read_bytes()
    if len(data) < 32:
        raise ValueError("DBF file is too short")
    num_records = struct.unpack_from("<I", data, 4)[0]
    header_length = struct.unpack_from("<H", data, 8)[0]
    record_length = struct.unpack_from("<H", data, 10)[0]
    fields: list[tuple[str, str, int]] = []
    position = 32
    while position + 32 <= header_length and data[position] != 0x0D:
        name = data[position:position + 11].split(b"\0", 1)[0].decode("ascii", "replace")
        kind = chr(data[position + 11])
        length = data[position + 16]
        fields.append((name, kind, length))
        position += 32
    if not fields:
        raise ValueError("DBF file has no field descriptors")
    if num_records > max_rows:
        raise ValueError("DBF table exceeds row limit")
    if 1 + sum(field[2] for field in fields) != record_length:
        raise ValueError("DBF record length does not match field descriptors")
    rows: list[list[str]] = []
    deleted = 0
    offset = header_length
    for _ in range(num_records):
        record = data[offset:offset + record_length]
        if len(record) < record_length:
            raise ValueError("truncated DBF record")
        offset += record_length
        if record[:1] == b"*":
            deleted += 1
            continue
        field_offset = 1
        values: list[str] = []
        for _, kind, length in fields:
            raw = record[field_offset:field_offset + length]
            field_offset += length
            if kind in {"C", "M"}:
                raw = raw.rstrip(b" \0")
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw.decode("latin-1")
            elif kind in {"N", "F"}:
                text = raw.decode("ascii", "replace").strip()
            else:
                text = raw.decode("latin-1").strip(" \0")
            values.append(text)
        if any(value.strip() for value in values):
            rows.append(values)
    if not rows:
        raise ValueError("DBF table has no active records")
    result = profile_materialized_rows([[field[0] for field in fields], *rows],
                                       work, disk_budget, dataset_id, "dbf")
    result["dbf_deleted_records"] = deleted
    return result


def profile_xlsx(path: Path, work: Path, disk_budget: int, dataset_id: str,
                 max_rows: int = 250_000) -> dict:
    """Profile the first non-index worksheet and report worksheet-level coverage metadata.

    Only one worksheet is materialized and profiled; coverage.complete is true only when
    the workbook contains a single worksheet.
    """
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        try:
            workbook = ET.fromstring(archive.read("xl/workbook.xml"))
            relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        except KeyError as error:
            raise ValueError("XLSX archive lacks workbook metadata") from error
        sheet_elements = workbook.findall(f".//{{{XLSX_MAIN}}}sheet")
        if not sheet_elements:
            raise ValueError("XLSX workbook contains no worksheets")
        relationship_targets = {
            relationship.get("Id"): relationship.get("Target", "")
            for relationship in relationships.findall(f"{{{XLSX_PKG}}}Relationship")
        }
        sheets: list[dict] = []
        for index, element in enumerate(sheet_elements):
            name = element.get("name", "")
            relationship_id = element.get(f"{{{XLSX_REL}}}id")
            target = relationship_targets.get(relationship_id, "") if relationship_id else ""
            target_path = None
            if target:
                target_path = (target.lstrip("/") if target.startswith("/")
                               else posixpath.normpath("xl/" + target))
                if target_path not in names:
                    target_path = None
            sheets.append({
                "index": index,
                "name": name,
                "relationship_id": relationship_id,
                "target_path": target_path,
            })
        cover_name = re.compile(
            r"^(?:index|indice|titolo|descrizione.*|copertina|cover|serie storiche.*)$", re.I)
        chosen = next(
            (sheet for sheet in sheets
             if sheet["target_path"] and not cover_name.match(sheet["name"])), None)
        if chosen is None:
            chosen = next((sheet for sheet in sheets if sheet["target_path"]), None)
        fallback_worksheet = False
        if chosen is None:
            candidates = sorted(name for name in names
                                if name.startswith("xl/worksheets/sheet") and name.endswith(".xml"))
            if not candidates:
                raise ValueError("XLSX workbook contains no worksheet XML")
            selected_worksheet = "first_worksheet"
            sheet_path = candidates[0]
            selected_worksheet_index = None
            fallback_worksheet = True
        else:
            selected_worksheet = chosen["name"]
            sheet_path = chosen["target_path"]
            selected_worksheet_index = chosen["index"]
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in shared_root.findall(f"{{{XLSX_MAIN}}}si"):
                shared_strings.append("".join(
                    node.text or "" for node in item.iter(f"{{{XLSX_MAIN}}}t")))
        sheet_root = ET.fromstring(archive.read(sheet_path))

    def column_index(reference: str) -> int:
        match = re.match(r"([A-Z]+)", reference.upper())
        if not match:
            raise ValueError(f"invalid XLSX cell reference: {reference!r}")
        index = 0
        for letter in match.group(1):
            index = index * 26 + ord(letter) - ord("A") + 1
        return index - 1

    def cell_text(cell: ET.Element) -> str:
        kind = cell.get("t", "n")
        if kind == "inlineStr":
            inline = cell.find(f"{{{XLSX_MAIN}}}is")
            return "".join(node.text or "" for node in inline.iter(f"{{{XLSX_MAIN}}}t")) if inline is not None else ""
        value = cell.find(f"{{{XLSX_MAIN}}}v")
        raw = value.text if value is not None and value.text is not None else ""
        if kind == "s" and raw:
            try:
                return shared_strings[int(raw)]
            except (ValueError, IndexError) as error:
                raise ValueError(f"invalid XLSX shared string index: {raw!r}") from error
        return raw

    rows: list[list[str]] = []
    for row in sheet_root.findall(f".//{{{XLSX_MAIN}}}sheetData/{{{XLSX_MAIN}}}row"):
        cells: dict[int, str] = {}
        next_column = 0
        for cell in row.findall(f"{{{XLSX_MAIN}}}c"):
            reference = cell.get("r")
            column = column_index(reference) if reference else next_column
            next_column = column + 1
            if column > 1024:
                raise ValueError("XLSX row exceeds 1024 columns")
            cells[column] = cell_text(cell)
        if not cells:
            continue
        values = [cells.get(index, "") for index in range(max(cells) + 1)]
        while values and values[-1] == "":
            values.pop()
        if values:
            rows.append(values)
        if len(rows) > max_rows:
            raise ValueError("XLSX sheet exceeds row limit")
    if not rows:
        raise ValueError("XLSX sheet has no records")
    result = profile_materialized_rows(rows, work, disk_budget, dataset_id, "xlsx")
    worksheet_names = [sheet["name"] for sheet in sheets]
    unresolved_worksheets = [
        sheet["name"] for sheet in sheets if sheet["target_path"] is None
    ]
    if selected_worksheet_index is None:
        profiled_worksheet_count = 0
        unprofiled_worksheets = worksheet_names
        worksheet_mapping_status = "unresolved_fallback"
        coverage_complete = False
        coverage_note = (
            "No declared worksheet relationship resolved; profiled fallback archive "
            f"worksheet `{sheet_path}` instead. Mapping is unresolved and worksheet-level "
            "coverage is not complete.")
    else:
        profiled_worksheet_count = 1
        unprofiled_worksheets = [
            sheet["name"] for sheet in sheets
            if sheet["index"] != selected_worksheet_index
        ]
        worksheet_mapping_status = (
            "resolved" if not unresolved_worksheets else "partially_resolved")
        coverage_complete = (
            len(sheets) == 1
            and profiled_worksheet_count == 1
            and not unprofiled_worksheets)
        coverage_note = (
            "The single worksheet is profiled." if coverage_complete else
            "Only the selected worksheet is profiled; worksheet-level coverage is incomplete "
            "when other worksheets exist or declared relationships are unresolved.")
    result["worksheet_count"] = len(sheets)
    result["profiled_worksheet_count"] = profiled_worksheet_count
    result["selected_worksheet"] = selected_worksheet
    result["selected_worksheet_index"] = selected_worksheet_index
    result["selected_worksheet_path"] = sheet_path
    result["fallback_worksheet_selection"] = fallback_worksheet
    result["worksheet_mapping_status"] = worksheet_mapping_status
    result["worksheet_names"] = worksheet_names
    result["unprofiled_worksheet_names"] = unprofiled_worksheets
    result["unresolved_worksheet_names"] = unresolved_worksheets
    result["coverage"] = {
        "level": "worksheet",
        "applicable": True,
        "complete": coverage_complete,
        "total": len(sheets),
        "profiled": profiled_worksheet_count,
        "selected": selected_worksheet,
        "unprofiled": unprofiled_worksheets,
        "mapping_status": worksheet_mapping_status,
        "fallback_worksheet_path": sheet_path if fallback_worksheet else None,
        "unresolved": unresolved_worksheets,
        "note": coverage_note,
    }
    return result


def load_json_document(path: Path):
    try:
        with path.open(encoding="utf-8-sig") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name}: invalid JSON: {error}") from error


def profile_json(path: Path, dataset_id: str, manifest_crs: str | None = None) -> dict:
    """Dispatch a .json snapshot to JSON-stat, records-wrapper or GeoJSON profiling."""
    document = load_json_document(path)
    if isinstance(document, dict):
        if document.get("class") == "dataset" and "value" in document and "dimension" in document:
            return profile_jsonstat(path, dataset_id, document)
        if isinstance(document.get("records"), list):
            return profile_json_records(path, dataset_id, document)
        if document.get("type") == "FeatureCollection" and isinstance(document.get("features"), list):
            return profile_geojson(path, dataset_id, manifest_crs)
    raise ValueError(
        f"{path.name}: unsupported JSON payload; expected a GeoJSON FeatureCollection, "
        "a JSON-stat dataset or an object with a 'records' list")


def observed_json_type(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def profile_jsonstat(path: Path, dataset_id: str, document: dict | None = None) -> dict:
    """Flatten a JSON-stat 2.0 dataset grid into observed/status cells and report missing cells."""
    if document is None:
        document = load_json_document(path)
    if not isinstance(document, dict) or document.get("class") != "dataset":
        raise ValueError(f"{path.name}: JSON payload is not a JSON-stat dataset")
    dimension_ids = document.get("id")
    sizes = document.get("size")
    dimensions = document.get("dimension")
    values = document.get("value")
    if (not isinstance(dimension_ids, list) or not isinstance(sizes, list)
            or not isinstance(dimensions, dict)):
        raise ValueError(f"{path.name}: JSON-stat dataset lacks id, size or dimension maps")
    if len(dimension_ids) != len(sizes):
        raise ValueError(f"{path.name}: JSON-stat id and size lengths differ")
    if any(not isinstance(size, int) or isinstance(size, bool) or size < 0 for size in sizes):
        raise ValueError(f"{path.name}: JSON-stat size entries must be non-negative integers")

    codes_by_dimension: dict[str, list[str]] = {}
    labels_by_dimension: dict[str, dict] = {}
    dimension_labels: dict[str, str | None] = {}
    for dimension_id, size in zip(dimension_ids, sizes, strict=True):
        if not isinstance(dimension_id, str):
            raise ValueError(f"{path.name}: JSON-stat dimension IDs must be strings")
        dimension = dimensions.get(dimension_id)
        if not isinstance(dimension, dict):
            raise ValueError(f"{path.name}: JSON-stat dimension {dimension_id!r} is missing")
        category = dimension.get("category") or {}
        if not isinstance(category, dict):
            raise ValueError(f"{path.name}: JSON-stat category for {dimension_id!r} is not an object")
        index = category.get("index")
        labels = category.get("label") or {}
        if not isinstance(labels, dict):
            raise ValueError(f"{path.name}: JSON-stat category labels for {dimension_id!r} must be an object")
        if isinstance(index, dict):
            if len(index) != size:
                raise ValueError(
                    f"{path.name}: explicit category index for {dimension_id!r} is incomplete/oversized")
            ordered: list[str | None] = [None] * size
            for code, position in index.items():
                if (not isinstance(position, int) or isinstance(position, bool)
                        or not 0 <= position < size):
                    raise ValueError(
                        f"{path.name}: invalid category index for {dimension_id!r}: {position!r}")
                if ordered[position] is not None:
                    raise ValueError(
                        f"{path.name}: duplicate category index position for {dimension_id!r}: {position!r}")
                ordered[position] = str(code)
            if any(code is None for code in ordered):
                raise ValueError(
                    f"{path.name}: incomplete explicit category index for {dimension_id!r}")
            codes = [str(code) for code in ordered]
        elif isinstance(index, list):
            if len(index) != size:
                raise ValueError(
                    f"{path.name}: category index length differs from size for {dimension_id!r}")
            if len({str(code) for code in index}) != size:
                raise ValueError(f"{path.name}: duplicate category codes for {dimension_id!r}")
            codes = [str(code) for code in index]
        elif len(labels) == size and size:
            if len(set(labels)) != size:
                raise ValueError(f"{path.name}: duplicate category labels for {dimension_id!r}")
            codes = [str(code) for code in labels]
        else:
            raise ValueError(
                f"{path.name}: category mapping for {dimension_id!r} is absent or incomplete")
        codes_by_dimension[dimension_id] = codes
        labels_by_dimension[dimension_id] = labels
        dimension_labels[dimension_id] = dimension.get("label")

    grid_cells = 1
    for size in sizes:
        grid_cells *= size

    def canonical_index(raw_index) -> int:
        if isinstance(raw_index, bool):
            raise ValueError(f"{path.name}: invalid JSON-stat linear index {raw_index!r}")
        if isinstance(raw_index, int):
            index = raw_index
        elif isinstance(raw_index, str) and raw_index.isdigit() and str(int(raw_index)) == raw_index:
            index = int(raw_index)
        else:
            raise ValueError(f"{path.name}: invalid JSON-stat linear index {raw_index!r}")
        if not 0 <= index < grid_cells:
            raise ValueError(f"{path.name}: JSON-stat linear index out of grid: {index}")
        return index

    if isinstance(values, list):
        if len(values) > grid_cells:
            raise ValueError(f"{path.name}: JSON-stat dense value array exceeds grid size")
        value_items: dict[int, object] = {index: value for index, value in enumerate(values)}
    elif isinstance(values, dict):
        value_items = {}
        seen_indices: set[int] = set()
        for raw_index, value in values.items():
            index = canonical_index(raw_index)
            if index in seen_indices:
                raise ValueError(f"{path.name}: duplicate JSON-stat linear index {index}")
            seen_indices.add(index)
            value_items[index] = value
    else:
        raise ValueError(f"{path.name}: JSON-stat value must be an array or linear-index mapping")
    explicit_null_cells = sum(value is None for value in value_items.values())
    omitted_cells = grid_cells - len(value_items)
    missing_cells = explicit_null_cells + omitted_cells

    status_raw = document.get("status")
    status_map: dict[int, object] = {}
    if isinstance(status_raw, dict):
        seen_status: set[int] = set()
        for raw_index, status_value in status_raw.items():
            index = canonical_index(raw_index)
            if index in seen_status:
                raise ValueError(f"{path.name}: duplicate JSON-stat status index {index}")
            seen_status.add(index)
            if status_value is not None:
                status_map[index] = status_value
    elif isinstance(status_raw, list):
        if len(status_raw) > grid_cells:
            raise ValueError(f"{path.name}: JSON-stat dense status array exceeds grid size")
        for index, status_value in enumerate(status_raw):
            if status_value is not None:
                status_map[index] = status_value
    elif status_raw is not None:
        raise ValueError(f"{path.name}: JSON-stat status must be an array or linear-index mapping")
    has_status = bool(status_map)
    columns_order = [*dimension_ids, "value"] + (["status"] if has_status else [])

    all_indices = sorted(set(value_items) | set(status_map))
    rows: list[dict] = []
    for index in all_indices:
        remainder = index
        coordinates: dict[str, str] = {}
        for dimension_id, size in reversed(list(zip(dimension_ids, sizes, strict=True))):
            position = remainder % size if size else 0
            remainder //= size if size else 1
            coordinates[dimension_id] = codes_by_dimension[dimension_id][position]
        row = {dimension_id: coordinates[dimension_id] for dimension_id in dimension_ids}
        row["value"] = value_items.get(index)
        if has_status:
            row["status"] = status_map.get(index)
        rows.append(row)

    count = len(rows)
    nulls: Counter[str] = Counter()
    distinct: dict[str, set[str]] = {name: set() for name in columns_order}
    types: dict[str, set[str]] = {name: set() for name in columns_order}
    frequencies: dict[str, Counter[str]] = {name: Counter() for name in columns_order}
    unique_rows: set[str] = set()
    all_null_rows = 0
    for row in rows:
        if all(row.get(name) is None for name in columns_order):
            all_null_rows += 1
        for name in columns_order:
            value = row.get(name)
            if value is None:
                nulls[name] += 1
            else:
                encoded = canonical_json(value)
                distinct[name].add(encoded)
                types[name].add(observed_json_type(value))
                frequencies[name][encoded] += 1
        unique_rows.add(canonical_json({name: row.get(name) for name in columns_order}))

    columns = []
    for name in columns_order:
        observed_types = types[name] | ({"null"} if nulls[name] else set())
        columns.append({
            "name": name,
            "read_type": "|".join(sorted(observed_types)) or "null",
            "null_count": nulls[name],
            "distinct_non_null_count": len(distinct[name]),
        })

    checks: dict = {}
    for key in ("label", "source", "updated", "version"):
        if document.get(key) is not None:
            checks[f"dataset_{key}"] = document[key]
    time_dimension = next(
        (dimension_id for dimension_id in dimension_ids
         if dimension_id.casefold() in {"time", "time_period", "year"}),
        None)
    if time_dimension is not None:
        def time_sort_key(value: str):
            try:
                return (0, float(value), value)
            except ValueError:
                return (1, 0.0, value)

        declared_time = sorted(codes_by_dimension[time_dimension], key=time_sort_key)
        observed_time = sorted({
            row[time_dimension] for row in rows
            if row.get("value") is not None and row.get(time_dimension) is not None
        }, key=time_sort_key)
        checks["time_dimension"] = time_dimension
        checks["declared_time_start"] = declared_time[0] if declared_time else None
        checks["declared_time_end"] = declared_time[-1] if declared_time else None
        checks["observation_start"] = observed_time[0] if observed_time else None
        checks["observation_end"] = observed_time[-1] if observed_time else None
        checks["observed_time_category_count"] = len(observed_time)
    checks["dimensions"] = {
        dimension_id: {
            "label": dimension_labels.get(dimension_id),
            "size": size,
            "category_count": len(codes_by_dimension[dimension_id]),
            "categories": {
                code: labels_by_dimension[dimension_id].get(code)
                for code in codes_by_dimension[dimension_id]
            },
        }
        for dimension_id, size in zip(dimension_ids, sizes, strict=True)
    }
    if has_status:
        checks["status_value_counts"] = dict(Counter(str(item) for item in status_map.values()))
    checks["observed_value_cells"] = sum(value is not None for value in value_items.values())
    checks["status_only_cells"] = len(set(status_map) - set(value_items))
    if dataset_id.startswith("eurostat-hlth-cd-asdr2-"):
        expected_roles = {"unit", "sex", "age", "icd10", "geo", "time"}
        unit_codes = codes_by_dimension.get("unit", [])
        checks["dimension_codes"] = {
            role: sorted(codes_by_dimension[role])
            for role in ("unit", "sex", "age", "icd10", "geo")
            if role in codes_by_dimension
        }
        if expected_roles <= set(codes_by_dimension) and unit_codes == ["RT"]:
            checks["indicator_definition"] = (
                "Causes of death — standardised death rate by NUTS 2 region of residence "
                "(Eurostat hlth_cd_asdr2). Observed unit RT is an age-standardised death rate per 100 000.")
            checks["interpretation_status"] = "verified_observed_schema_and_unit_RT"
            checks["interpretation"] = (
                "Standardised mortality rate only, broken down by ICD-10 cause, sex and age. "
                "It is not an incidence or prevalence measure, not a hospitalisation or exposure "
                "measure, and does not establish causation or pollution attribution. Missing cells "
                "may be omitted from the JSON-stat value map/array or present as explicit null; "
                "both are missing, not zero. Preserve ICD-10 codes, source flags and the RT unit.")
        else:
            checks["interpretation_status"] = (
                "unresolved: expected Eurostat dimensions and observed unit RT were not verified; "
                "do not attach standardised-mortality interpretation without review")
    return {
        "name": path.name, "size_bytes": path.stat().st_size, "format": "json",
        "record_count": count, "grid_cells": grid_cells,
        "explicit_null_cells": explicit_null_cells,
        "omitted_cells": omitted_cells,
        "missing_cells": missing_cells, "all_null_rows": all_null_rows,
        "columns": columns, "duplicate_rows_after_first": count - len(unique_rows),
        "candidate_single_column_keys": [
            name for name in columns_order
            if nulls[name] == 0 and len(distinct[name]) == count
        ],
        "documented_field_checks": checks,
    }


def profile_json_records(path: Path, dataset_id: str, document: dict | None = None) -> dict:
    """Profile a JSON wrapper object containing a flat 'records' list of objects."""
    if document is None:
        document = load_json_document(path)
    if not isinstance(document, dict) or not isinstance(document.get("records"), list):
        raise ValueError(f"{path.name}: JSON payload lacks a 'records' list")
    records = document["records"]
    if not records:
        raise ValueError(f"{path.name}: JSON records wrapper has no records")
    for position, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"{path.name}: record {position} is not an object")
        if any(isinstance(value, (dict, list)) for value in record.values()):
            raise ValueError(f"{path.name}: record {position} has nested values; expected flat objects")

    names: list[str] = []
    seen: set[str] = set()
    for record in records:
        for name in record:
            if name not in seen:
                seen.add(name)
                names.append(name)
    nulls: Counter[str] = Counter()
    distinct: dict[str, set[str]] = {name: set() for name in names}
    types: dict[str, set[str]] = {name: set() for name in names}
    frequencies: dict[str, Counter[str]] = {name: Counter() for name in names}
    unique_rows: set[str] = set()
    all_null_rows = 0
    for record in records:
        if all(record.get(name) is None for name in names):
            all_null_rows += 1
        for name in names:
            value = record.get(name)
            if value is None:
                nulls[name] += 1
            else:
                encoded = canonical_json(value)
                distinct[name].add(encoded)
                types[name].add(observed_json_type(value))
                frequencies[name][encoded] += 1
        unique_rows.add(canonical_json({name: record.get(name) for name in names}))

    columns = [{
        "name": name,
        "read_type": "|".join(sorted(types[name] | ({"null"} if nulls[name] else set()))) or "null",
        "null_count": nulls[name], "distinct_non_null_count": len(distinct[name]),
    } for name in names]
    count = len(records)
    metadata = {}
    other_metadata = []
    for key, value in document.items():
        if key == "records":
            continue
        if value is None or isinstance(value, (str, int, float, bool)):
            metadata[key] = value
        else:
            other_metadata.append({"key": key, "type": observed_json_type(value)})
    checks: dict = {"wrapper_metadata": metadata}
    if other_metadata:
        checks["wrapper_non_scalar_metadata"] = other_metadata
    if dataset_id == "eea-wise-wfd-2022-it-status-recovered":
        year_field = next(
            (name for name in names if name.casefold() in {"cyear", "c_year", "year"}),
            next((name for name in names if "year" in name.casefold()), None))
        if year_field is not None:
            raw_years = [record.get(year_field) for record in records
                         if record.get(year_field) is not None]
            numeric_years = []
            non_numeric_years = []
            for raw_year in raw_years:
                try:
                    if isinstance(raw_year, bool):
                        raise ValueError
                    numeric_years.append(float(raw_year))
                except (TypeError, ValueError):
                    non_numeric_years.append(raw_year)
            checks["cYear_range"] = {
                "field": year_field,
                "minimum": min(numeric_years) if numeric_years else None,
                "maximum": max(numeric_years) if numeric_years else None,
                "non_null_count": len(raw_years),
            }
            if non_numeric_years:
                checks["cYear_range"]["numeric_count"] = len(numeric_years)
                checks["cYear_range"]["non_numeric_count"] = len(non_numeric_years)
        status_fields = {
            name: {
                "top_values": [
                    [json.loads(value), frequency]
                    for value, frequency in frequencies[name].most_common(30)
                ],
                "limit": 30,
            }
            for name in names if "status" in name.casefold()
        }
        checks["status_fields"] = status_fields
        checks["interpretation"] = (
            "Counts describe records in the recovered wrapper; field names are used only to "
            "locate candidate year/status fields and no compliance, health or causal meaning "
            "is assigned to labels.")
    return {
        "name": path.name, "size_bytes": path.stat().st_size, "format": "json",
        "record_count": count, "all_null_rows": all_null_rows, "columns": columns,
        "duplicate_rows_after_first": count - len(unique_rows),
        "candidate_single_column_keys": [
            name for name in names if nulls[name] == 0 and len(distinct[name]) == count
        ],
        "documented_field_checks": checks,
    }


def profile_geojson(path: Path, dataset_id: str, manifest_crs: str | None) -> dict:
    with path.open(encoding="utf-8-sig") as file:
        document = json.load(file)
    if document.get("type") != "FeatureCollection" or not isinstance(document.get("features"), list):
        raise ValueError("GeoJSON payload is not a FeatureCollection")
    features = document["features"]
    if not features:
        raise ValueError("GeoJSON FeatureCollection has no features")

    names: list[str] = []
    nulls: Counter[str] = Counter()
    distinct: dict[str, set[str]] = {}
    types: dict[str, set[str]] = {}
    frequencies: dict[str, Counter[str]] = {}
    geometry_types: Counter[str] = Counter()
    geometry_nulls = 0
    bounds = {"x": [None, None], "y": [None, None], "z": [None, None]}
    feature_ids: set[str] = set()
    rows: set[str] = set()

    def canonical(value) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def observed(value) -> str:
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "boolean"
        if isinstance(value, (int, float)):
            return "number"
        if isinstance(value, str):
            return "string"
        if isinstance(value, list):
            return "array"
        return "object"

    def update_bounds(value):
        if not isinstance(value, list):
            return
        if value and all(isinstance(item, (int, float)) for item in value):
            if 1 <= len(value) <= 3:
                for axis, coordinate in zip(("x", "y", "z"), value):
                    low, high = bounds[axis]
                    bounds[axis] = [coordinate if low is None else min(low, coordinate),
                                    coordinate if high is None else max(high, coordinate)]
            return
        for item in value:
            update_bounds(item)

    for feature in features:
        if not isinstance(feature, dict):
            raise ValueError("GeoJSON feature is not an object")
        if feature.get("id") is not None:
            feature_ids.add(canonical(feature["id"]))
        geometry = feature.get("geometry")
        if isinstance(geometry, dict):
            geometry_types[str(geometry.get("type", "Unknown"))] += 1
            update_bounds(geometry.get("coordinates"))
        else:
            geometry_nulls += 1
        properties = feature.get("properties") or {}
        if not isinstance(properties, dict):
            raise ValueError("GeoJSON feature properties are not an object")
        for name in properties:
            if name not in distinct:
                names.append(name)
                distinct[name] = set()
                types[name] = set()
                frequencies[name] = Counter()
        for name in names:
            value = properties.get(name)
            if value is None:
                nulls[name] += 1
            else:
                encoded = canonical(value)
                distinct[name].add(encoded)
                types[name].add(observed(value))
                frequencies[name][encoded] += 1
        rows.add(hashlib.sha256(canonical(
            {"id": feature.get("id"), "geometry": geometry, "properties": properties}).encode()).hexdigest())

    columns = [{
        "name": name, "read_type": "|".join(sorted(types[name] | ({"null"} if nulls[name] else set()))),
        "null_count": nulls[name], "distinct_non_null_count": len(distinct[name]),
    } for name in names]
    count = len(features)
    checks = {}
    if dataset_id == "ispra-mosaico":
        for role, name in {
            "current_procedure_status": "Stato_corrente_procedimento",
            "current_contamination_status": "Stato_corrente_contaminazione",
            "current_procedure_type": "Tipo_corrente_procedimento",
            "region_of_principal_municipality": "Regione_del_Comune_Principale",
            "authority": "Autorità_competente",
        }.items():
            if name in frequencies:
                checks[role] = {"field": name, "top_values": [
                    [json.loads(value), frequency] for value, frequency in frequencies[name].most_common(30)
                ]}
        checks["interpretation"] = (
            "Counts describe procedure records. They do not establish confirmed contamination, "
            "case prevalence or equal coverage across regions."
        )
    return {
        "name": path.name, "size_bytes": path.stat().st_size, "format": "geojson",
        "record_count": count, "columns": columns,
        "duplicate_rows_after_first": count - len(rows),
        "candidate_single_column_keys": [
            name for name in names if nulls[name] == 0 and len(distinct[name]) == count
        ],
        "distinct_feature_ids": len(feature_ids),
        "geometry": {"null_count": geometry_nulls, "types": dict(geometry_types),
                     "bounds_native_coordinates": bounds, "crs": manifest_crs or "unspecified",
                     "crs_source": "request/schema metadata; verify source service definition"},
        "documented_field_checks": checks,
    }


def workspace_budget(root: Path, cap: int) -> int:
    return max(0, min(cap - storage_bytes(root), shutil.disk_usage(root).free))


def profile_archive(path: Path, work: Path, root: Path, cap: int, extraction_limit: int,
                    dataset_id: str) -> list[dict]:
    members = []
    with zipfile.ZipFile(path) as archive:
        files = [member for member in archive.infolist() if not member.is_dir()]
        if len(files) > 10_000:
            raise ValueError("archive exceeds file-count limit")
        expanded_size = sum(member.file_size for member in files)
        if expanded_size > extraction_limit:
            raise ValueError(f"archive declares {expanded_size:,} expanded bytes; limit is {extraction_limit:,}")
        check_space(root, expanded_size, cap)
        archive_names = {member.filename.lower(): member.filename for member in files}
        for index, member in enumerate(files):
            suffix = Path(member.filename).suffix.lower()
            metadata = {"name": member.filename, "size_bytes": member.file_size,
                        "compressed_bytes": member.compress_size, "format": suffix[1:] or None}
            if suffix == ".shp":
                prj_name = archive_names.get(member.filename[:-4].lower() + ".prj")
                prj_text = (archive.read(prj_name).decode("latin-1", "replace")
                            if prj_name else None)
                directory = work / str(index)
                directory.mkdir()
                extracted = directory / "data.shp"
                with archive.open(member) as source, extracted.open("xb") as destination:
                    shutil.copyfileobj(source, destination, length=1024 * 1024)
                metadata.update(profile_shp(extracted, prj_text))
                metadata["name"] = member.filename
                extracted.unlink()
            elif suffix in {".prj", ".shx", ".cpg"}:
                metadata["profile_status"] = "shapefile_companion_metadata"
            elif suffix in {".txt", ".pdf", ".xml", ".css"}:
                metadata["profile_status"] = "supporting_metadata_file"
            elif suffix in TABULAR or suffix in {".dbf", ".xlsx", ".ods"}:
                # Never use an archive member path as a filesystem destination.
                directory = work / str(index)
                directory.mkdir()
                extracted = directory / f"data{suffix}"
                with archive.open(member) as source, extracted.open("xb") as destination:
                    shutil.copyfileobj(source, destination, length=1024 * 1024)
                budget = workspace_budget(root, cap)
                if suffix == ".dbf":
                    metadata.update(profile_dbf(extracted, work, budget, dataset_id))
                elif suffix == ".xlsx":
                    metadata.update(profile_xlsx(extracted, work, budget, dataset_id))
                elif suffix == ".ods":
                    metadata.update(profile_ods(extracted, work, budget, dataset_id))
                else:
                    metadata.update(profile_table(extracted, work, budget, dataset_id))
                extracted.unlink()
            else:
                metadata["profile_status"] = "unsupported_member_format"
            members.append(metadata)
    if not any("record_count" in member for member in members):
        raise ValueError("archive contains no supported tabular files")
    return members


def write_documentation(dataset: Dataset, manifest: dict, profile: dict, root: Path) -> None:
    output = root / "profiles" / dataset.id / manifest["snapshot_id"]
    technical = profile.get("technical_validation", {})
    completeness = profile_completeness(profile)
    metadata = dataset.model_dump(mode="json")
    metadata["snapshot_id"] = manifest["snapshot_id"]
    metadata["download_status"] = "downloaded"
    metadata["profiling_status"] = completeness["profiling_status"]
    metadata["file_coverage"] = technical.get("file_coverage", {})
    metadata["worksheet_coverage"] = technical.get("worksheet_coverage", {})
    metadata["file_profiling_complete"] = completeness["file_profiling_complete"]
    metadata["worksheet_coverage_applicable"] = completeness["worksheet_coverage_applicable"]
    metadata["worksheet_coverage_complete"] = completeness["worksheet_coverage_complete"]
    write_text(output / "metadata.yaml", yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True))
    write_json(output / "manifest.json", manifest)
    lines = [
        f"# {dataset.name}", "", f"Publisher: {dataset.publisher or 'Unknown'}",
        f"Release: {manifest['version'] or 'Unknown'}", f"Licence: {manifest['license'] or 'Unknown'}",
        f"Attribution: {dataset.attribution or 'Unknown'}", "",
        "## Source and coverage", "",
        f"- [Publisher's record]({dataset.landing_page})",
        f"- [Reporting documentation]({dataset.documentation_url})",
        f"- Subset: {manifest['subset'] or 'Unknown'}",
        f"- Publisher-stated temporal coverage: {dataset.temporal_coverage or 'Unknown'}",
        f"- Publisher-stated geographical coverage: {dataset.geographic_coverage or 'Unknown'}",
        "", "## Measured profile", "",
    ]
    for member in profile["files"]:
        status = f"{member['record_count']:,} records" if "record_count" in member else "format not profiled"
        lines.append(f"- `{member['name']}`: {status}.")
        for label in ("sampling_year", "reporting_year"):
            years = member.get("documented_field_checks", {}).get(label)
            if years and years["minimum"] is not None:
                lines.append(f"  - {label.replace('_', ' ').capitalize()} range in the file: "
                             f"{years['minimum']:g}–{years['maximum']:g}.")
        if geometry := member.get("geometry"):
            bounds = geometry["bounds_native_coordinates"]
            kinds = ", ".join(f"{kind}: {count:,}" for kind, count in sorted(geometry["types"].items()))
            lines.append(f"  - Geometry types: {kinds}; null geometries: {geometry['null_count']}.")
            lines.append(f"  - CRS: {geometry['crs']} ({geometry['crs_source']}). Native X bounds: "
                         f"{bounds['x']}; Y bounds: {bounds['y']}.")
        if coverage := member.get("coverage"):
            if coverage.get("applicable"):
                unprofiled = coverage.get("unprofiled") or []
                lines.append(
                    f"  - {str(coverage.get('level', 'worksheet')).capitalize()} coverage: "
                    f"{coverage.get('profiled', 0)} of {coverage.get('total', 0)} profiled; "
                    f"selected `{coverage.get('selected')}`"
                    + (f"; unprofiled: {', '.join(unprofiled)}." if unprofiled else "; complete."))
                if coverage.get("mapping_status") == "unresolved_fallback":
                    lines.append(
                        "  - Worksheet mapping unresolved; profiled fallback archive worksheet "
                        f"`{coverage.get('fallback_worksheet_path')}` instead of a declared "
                        "worksheet relationship.")
    coverage = profile["technical_validation"].get("worksheet_coverage", {})
    if coverage.get("applicable") and not coverage.get("complete"):
        lines.append(
            f"- Worksheet/table coverage: {coverage.get('profiled')} of {coverage.get('total')} "
            f"profiled; file-level `all_files_profiled` does not imply complete workbook coverage.")
    lines.extend(["", "See `profile.json` for column names, missing values, distinct counts, and duplicates.",
                  "", "## Limitations", ""])
    lines.extend(f"- {item}" for item in dataset.limitations)
    if dataset.id == "efsa-pesticides-it":
        rows = profile["files"][0]["record_count"]
        columns = {column["name"]: column for column in profile["files"][0]["columns"]}
        res_val = rows - columns["resVal"]["null_count"]
        res_val_rec = rows - columns["resValRec"]["null_count"]
        lines.extend(["", "## Record interpretation and proposed use", "",
                      "The publisher describes analytical results from national competent authorities. "
                      "A row should not be treated as a unique food sample without checking the SSD2 identifiers. "
                      "`sampY` is sampling year, `resVal` is the result value, `resUnit` the result unit, "
                      "and `resType` the type of result; see the linked SSD2 reporting documentation.", "",
                      "Potential use: examine reported testing patterns by sample year and commodity. "
                      f"`resVal` is populated in {res_val:,} of {rows:,} rows, while `resValRec` is populated in "
                      f"{res_val_rec:,} rows. Verify the documented restrictions before interpreting these as "
                      "measurements or treating below-quantification results as zero or absence. "
                      "A relationship with the EU annual residue report is a candidate for review. "
                      "Confirm programme filters, result qualifiers, and reporting denominators before comparing results. "
                      "See the repository's `decisions/methodology.yaml`."])
    elif dataset.id == "eea-air-quality" or dataset.id.startswith("eea-air-quality-"):
        lines.extend(["", "## Record interpretation and proposed use", "",
                      "The EEA schema describes `Value` as a pollutant measurement for the `Start`–`End` "
                      "interval, expressed in `Unit`. `Validity` and `Verification` are source flags. "
                      "See the linked EEA download guide for field definitions and vocabulary references.", "",
                      "Potential use: examine the measurements returned for the requested area and period. "
                      "Review station identifiers and flag definitions before linking to station metadata "
                      "or other air quality products. The summary count is not a filtered coverage guarantee."])
    elif dataset.id.startswith("istat-popolazione-residente-comuni-"):
        lines.extend(["", "## Record interpretation and proposed use", "",
                      "This source is a wide 20-column municipal table: there are no `Sesso` or "
                      "`Stato civile` source columns. Sex and marital status are encoded in wide "
                      "column groups. The six marital-status columns with null cells are "
                      "statistical-secrecy missing/combined values; preserve null as missing, never "
                      "zero. `Totale maschi`, `Totale femmine` and `Totale` are subtotals/grand total "
                      "of the detail columns and must not be added to detail columns; `Età=999` is an "
                      "aggregate total row, not an age. Do not join cross-year municipal identifiers "
                      "to a different boundary vintage without a reviewed crosswalk."])
    elif dataset.id == "ispra-mosaico":
        lines.extend(["", "## Record interpretation and proposed use", "",
                      "The WFS layer describes remediation procedures, with fields for procedure status, "
                      "contamination status, the responsible authority and municipality identifiers. "
                      "Preserve the original Italian classifications. A procedure record is not a confirmed "
                      "contamination finding, and frequency counts are not prevalence estimates. "
                      "The coordinates use the WFS requested CRS, not necessarily WGS84 longitude/latitude.", "",
                      "Potential use: review procedures by region and status, or propose a relationship "
                      "with administrative boundaries and contaminated-site reporting. Validate the release "
                      "date, territorial completeness and classification definitions before comparisons."])
    lines.extend(["", "Technical profiling does not establish scientific comparability.", ""])
    write_text(output / "README.md", "\n".join(lines))
    write_json(output / "profile.json", profile)
