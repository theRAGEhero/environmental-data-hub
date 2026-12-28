import csv
import hashlib
import io
import json
import math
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
            elif payload.suffix.lower() in {".geojson", ".json"}:
                members = [profile_geojson(payload, dataset.id, manifest.get("crs"))]
            else:
                raise ValueError(f"no profiler for {payload.suffix}; raw snapshot is preserved")
        profile = {
            "dataset_id": dataset.id,
            "snapshot_id": manifest["snapshot_id"],
            "sha256": manifest["sha256"],
            "method": "full-table counts and distinct rows; no sampling of reported statistics",
            "duckdb_version": duckdb.__version__,
            "file_count": len(members),
            "profiled_file_count": sum("record_count" in member for member in members),
            "files": members,
            "technical_validation": {
                "checksum_verified": True,
                "nonempty_supported_tables": any("record_count" in member for member in members),
                "all_files_profiled": all(
                    "record_count" in member
                    or member.get("profile_status") in {
                        "shapefile_companion_metadata", "supporting_metadata_file"}
                    for member in members),
            },
            "scientific_validation": "not_performed",
        }
        write_documentation(dataset, manifest, profile, root)
        return profile


def profile_ods(path: Path, work: Path, disk_budget: int, dataset_id: str,
                max_rows: int = 250_000) -> dict:
    """Profile the first ODS table by materializing raw cell text as CSV in the work area."""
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
    return profile_materialized_rows(rows, work, disk_budget, dataset_id, "ods")


def profile_materialized_rows(rows: list[list[str]], work: Path, disk_budget: int,
                              dataset_id: str, prefix: str) -> dict:
    """Materialize raw cell text as CSV in the work area and run the tabular profile."""
    width = max(len(row) for row in rows)
    header = rows[0] + [""] * (width - len(rows[0]))
    seen: Counter[str] = Counter()
    names: list[str] = []
    for index, value in enumerate(header):
        name = value.strip() or f"column_{index + 1}"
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
        while row and row[-1] == "":
            row.pop()
        if row:
            rows.append(row)
    if not rows:
        raise ValueError("CSV has no records after preamble skip")
    width = max(len(row) for row in rows)
    while len(rows[0]) < width:
        rows[0].append("")
    return profile_materialized_rows(rows, work, disk_budget, dataset_id, "csv")


_SHP_MIN_CONTENT_BYTES = {
    0: 4, 1: 20, 3: 44, 5: 44, 8: 40, 11: 36, 13: 44, 15: 44,
    18: 40, 21: 28, 23: 44, 25: 44, 28: 40,
}


def _shapefile_companion(path: Path, suffix: str) -> Path | None:
    candidate = path.with_suffix(suffix)
    if candidate.is_file():
        return candidate
    try:
        entries = sorted(path.parent.iterdir(), key=lambda item: item.name)
    except OSError:
        return None
    for entry in entries:
        if (entry != path and entry.is_file()
                and entry.stem.casefold() == path.stem.casefold()
                and entry.suffix.casefold() == suffix.casefold()):
            return entry
    return None


def _validate_shx(path: Path, shape_type: int, shp_length: int,
                  shp_records: list[tuple[int, int]]) -> dict:
    size = path.stat().st_size
    if size % 2:
        raise ValueError("SHX file length is not even-byte aligned")
    with path.open("rb") as file:
        header = file.read(100)
        if len(header) < 100:
            raise ValueError("SHX file is shorter than its 100-byte header")
        if int.from_bytes(header[0:4], "big") != 9994:
            raise ValueError("invalid SHX file code")
        file_length_words = int.from_bytes(header[24:28], "big")
        declared_bytes = file_length_words * 2
        if file_length_words < 50:
            raise ValueError("SHX declared file length is shorter than its 100-byte header")
        if declared_bytes != size:
            raise ValueError(
                f"SHX file length mismatch: header declares {declared_bytes} bytes, "
                f"file has {size} bytes")
        if (size - 100) % 8:
            raise ValueError("SHX index section is not 8-byte aligned")
        if struct.unpack_from("<i", header, 32)[0] != shape_type:
            raise ValueError("SHX shape type does not match SHP")
        count = (size - 100) // 8
        if count != len(shp_records):
            raise ValueError(
                f"SHX index count {count} does not match SHP record count {len(shp_records)}")
        for ordinal, (expected_offset, expected_content_words) in enumerate(shp_records, start=1):
            pair = file.read(8)
            if len(pair) < 8:
                raise ValueError(f"truncated SHX index pair at record {ordinal}")
            offset_words, content_words = struct.unpack(">ii", pair)
            if offset_words < 50 or content_words < 2:
                raise ValueError(f"invalid SHX index pair at record {ordinal}")
            offset = offset_words * 2
            content_length = content_words * 2
            if offset + 8 + content_length > shp_length:
                raise ValueError(f"SHX index pair at record {ordinal} exceeds SHP file length")
            if offset != expected_offset or content_words != expected_content_words:
                raise ValueError(
                    f"SHX index pair at record {ordinal} does not match SHP record "
                    "offset/content length")
        if file.read(1):
            raise ValueError("SHX file has trailing bytes")
    return {
        "present": True,
        "status": "index_matches_shp_records",
        "size_bytes": size,
        "declared_length_bytes": declared_bytes,
        "index_entry_count": count,
        "index_matches_shp_records": True,
    }


def profile_shp(path: Path, prj_text: str | None = None, shx_path: Path | None = None,
                component_presence: dict[str, bool] | None = None) -> dict:
    """Profile shapefile geometry header, record counts and geometry types without simplifying geometry."""
    actual_size = path.stat().st_size
    with path.open("rb") as file:
        header = file.read(100)
        if len(header) < 100:
            raise ValueError("SHP file is shorter than its 100-byte header")
        file_code = int.from_bytes(header[0:4], "big")
        if file_code != 9994:
            raise ValueError("invalid SHP file code")
        if actual_size % 2:
            raise ValueError("SHP file length is not even-byte aligned")
        file_length_words = int.from_bytes(header[24:28], "big")
        file_length_bytes = file_length_words * 2
        if file_length_words < 50:
            raise ValueError("SHP declared file length is shorter than its 100-byte header")
        if file_length_bytes != actual_size:
            raise ValueError(
                f"SHP file length mismatch: header declares {file_length_bytes} bytes, "
                f"file has {actual_size} bytes")
        shape_type = struct.unpack_from("<i", header, 32)[0]
        xmin, ymin, xmax, ymax = struct.unpack_from("<4d", header, 36)
        zmin, zmax, mmin, mmax = struct.unpack_from("<4d", header, 68)
        bounds = (xmin, ymin, xmax, ymax, zmin, zmax, mmin, mmax)
        if not all(math.isfinite(value) for value in bounds):
            raise ValueError("SHP header bounds are not finite")
        if xmin > xmax or ymin > ymax or zmin > zmax or mmin > mmax:
            raise ValueError("SHP header bounds are inconsistent")
        types: Counter[str] = Counter()
        records = 0
        null_shapes = 0
        record_index: list[tuple[int, int]] = []
        while file.tell() < file_length_bytes:
            position = file.tell()
            remaining = file_length_bytes - position
            if remaining < 8:
                raise ValueError("truncated SHP record header")
            record_header = file.read(8)
            if len(record_header) < 8:
                raise ValueError("truncated SHP record header")
            _, content_words = struct.unpack(">ii", record_header)
            if content_words < 2:
                raise ValueError("truncated SHP record: content length below minimum")
            content_length = content_words * 2
            if position + 8 + content_length > file_length_bytes:
                raise ValueError("truncated SHP record: record exceeds declared file length")
            content = file.read(content_length)
            if len(content) < content_length:
                raise ValueError("truncated SHP record")
            record_type = struct.unpack_from("<i", content, 0)[0]
            minimum = _SHP_MIN_CONTENT_BYTES.get(record_type, 4)
            if content_length < minimum:
                raise ValueError(
                    f"truncated SHP record: shape type {record_type} content is "
                    f"shorter than {minimum} bytes")
            types[str(record_type)] += 1
            records += 1
            if record_type == 0:
                null_shapes += 1
            record_index.append((position, content_words))
        if file.tell() != file_length_bytes:
            raise ValueError("SHP file does not end at its declared file length")
    if shx_path is None:
        shx_path = _shapefile_companion(path, ".shx")
    if shx_path is not None:
        shx_evidence = _validate_shx(shx_path, shape_type, file_length_bytes, record_index)
    else:
        shx_evidence = {
            "present": False, "status": "absent",
            "index_matches_shp_records": None,
        }
    presence = {
        "shp": True,
        "shx": shx_path is not None,
        "dbf": _shapefile_companion(path, ".dbf") is not None,
        "prj": prj_text is not None or _shapefile_companion(path, ".prj") is not None,
        "cpg": _shapefile_companion(path, ".cpg") is not None,
    }
    if component_presence:
        presence.update({key: bool(value) for key, value in component_presence.items()})
    crs_name = None
    if prj_text:
        match = re.search(r'^(?:PROJCS|GEOGCS)\["([^"]+)"', prj_text.strip())
        crs_name = match.group(1) if match else prj_text.strip().splitlines()[0][:120]
    return {
        "name": path.name, "size_bytes": actual_size, "format": "shp",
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
        "component_presence": presence,
        "shx": shx_evidence,
        "validation_scope": {
            "header_and_record_bounds": "checked",
            "shx_index": "checked" if shx_path is not None else "not_present",
            "topology": "not_validated",
            "crs": "not_validated",
            "scientific": "not_performed",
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
    """Profile the first non-index data worksheet of an XLSX workbook as raw text."""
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
        sheets: list[tuple[str, str | None]] = []
        for element in sheet_elements:
            name = element.get("name", "")
            target = relationship_targets.get(element.get(f"{{{XLSX_REL}}}id"), "")
            target_path = None
            if target:
                target_path = (target.lstrip("/") if target.startswith("/")
                               else posixpath.normpath("xl/" + target))
                if target_path not in names:
                    target_path = None
            sheets.append((name, target_path))
        cover_name = re.compile(
            r"^(?:index|indice|titolo|descrizione.*|copertina|cover|serie storiche.*)$", re.I)
        chosen = next(((name, sheet_path) for name, sheet_path in sheets
                       if sheet_path and not cover_name.match(name)), None)
        if chosen is None:
            chosen = next(((name, sheet_path) for name, sheet_path in sheets if sheet_path), None)
        if chosen is None:
            candidates = sorted(name for name in names
                                if name.startswith("xl/worksheets/sheet") and name.endswith(".xml"))
            if not candidates:
                raise ValueError("XLSX workbook contains no worksheet XML")
            chosen = ("first_worksheet", candidates[0])
        selected_worksheet, sheet_path = chosen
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
    result["worksheet_count"] = len(sheets)
    result["selected_worksheet"] = selected_worksheet
    result["worksheet_names"] = [name for name, _ in sheets]
    return result


def profile_geojson(path: Path, dataset_id: str, manifest_crs: str | None) -> dict:
    import math

    with path.open(encoding="utf-8-sig") as file:
        document = json.load(file)
    if document.get("type") != "FeatureCollection" or not isinstance(document.get("features"), list):
        raise ValueError("GeoJSON payload is not a FeatureCollection")
    features = document["features"]
    if not features:
        raise ValueError("GeoJSON FeatureCollection has no features")

    count = len(features)
    names: list[str] = []
    non_null_counts: Counter[str] = Counter()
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

    def finite_number(value) -> bool:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        try:
            return math.isfinite(value)
        except OverflowError:
            return False

    def update_bounds(value):
        if not isinstance(value, list):
            return
        if value and all(finite_number(item) for item in value):
            if 2 <= len(value) <= 3:
                for axis, coordinate in zip(("x", "y", "z"), value):
                    low, high = bounds[axis]
                    bounds[axis] = [coordinate if low is None else min(low, coordinate),
                                    coordinate if high is None else max(high, coordinate)]
            return
        if any(not isinstance(item, list) for item in value):
            return
        for item in value:
            update_bounds(item)

    def update_geometry_bounds(geometry):
        if not isinstance(geometry, dict):
            return
        if geometry.get("type") == "GeometryCollection":
            geometries = geometry.get("geometries")
            if isinstance(geometries, list):
                for child in geometries:
                    update_geometry_bounds(child)
            return
        update_bounds(geometry.get("coordinates"))

    for feature in features:
        if not isinstance(feature, dict):
            raise ValueError("GeoJSON feature is not an object")
        if feature.get("id") is not None:
            feature_ids.add(canonical(feature["id"]))
        geometry = feature.get("geometry")
        if isinstance(geometry, dict):
            geometry_types[str(geometry.get("type", "Unknown"))] += 1
            update_geometry_bounds(geometry)
        else:
            geometry_nulls += 1
        properties = feature.get("properties") or {}
        if not isinstance(properties, dict):
            raise ValueError("GeoJSON feature properties are not an object")
        for name, value in properties.items():
            if name not in distinct:
                names.append(name)
                distinct[name] = set()
                types[name] = set()
                frequencies[name] = Counter()
            if value is not None:
                non_null_counts[name] += 1
                encoded = canonical(value)
                distinct[name].add(encoded)
                types[name].add(observed(value))
                if len(frequencies[name]) <= 100:
                    frequencies[name][encoded] += 1
        rows.add(hashlib.sha256(canonical(
            {"id": feature.get("id"), "geometry": geometry, "properties": properties}).encode()).hexdigest())

    nulls = {name: count - non_null_counts[name] for name in names}

    columns = [{
        "name": name, "read_type": "|".join(sorted(types[name] | ({"null"} if nulls[name] else set()))),
        "null_count": nulls[name], "distinct_non_null_count": len(distinct[name]),
    } for name in names]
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
                base = member.filename[:-4].lower()
                prj_name = archive_names.get(base + ".prj")
                shx_name = archive_names.get(base + ".shx")
                dbf_name = archive_names.get(base + ".dbf")
                cpg_name = archive_names.get(base + ".cpg")
                prj_text = (archive.read(prj_name).decode("latin-1", "replace")
                            if prj_name else None)
                directory = work / str(index)
                directory.mkdir()
                extracted = directory / "data.shp"
                with archive.open(member) as source, extracted.open("xb") as destination:
                    shutil.copyfileobj(source, destination, length=1024 * 1024)
                shx_extracted = None
                try:
                    if shx_name:
                        shx_extracted = directory / "data.shx"
                        with archive.open(shx_name) as source, \
                                shx_extracted.open("xb") as destination:
                            shutil.copyfileobj(source, destination, length=1024 * 1024)
                    metadata.update(profile_shp(
                        extracted, prj_text, shx_path=shx_extracted,
                        component_presence={
                            "shp": True,
                            "shx": shx_name is not None,
                            "dbf": dbf_name is not None,
                            "prj": prj_name is not None,
                            "cpg": cpg_name is not None,
                        }))
                finally:
                    extracted.unlink(missing_ok=True)
                    if shx_extracted is not None:
                        shx_extracted.unlink(missing_ok=True)
                metadata["name"] = member.filename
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
    metadata = dataset.model_dump(mode="json")
    metadata["snapshot_id"] = manifest["snapshot_id"]
    metadata["download_status"] = "downloaded"
    metadata["profiling_status"] = "profiled" if profile["technical_validation"]["all_files_profiled"] else "partial"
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
