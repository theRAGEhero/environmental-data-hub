"""Bounded structural reader for pinned ISTAT municipal boundary shapefiles.

The reader is deliberately independent of the legacy WS1 profiler and of the
publication path. It selects only caller-named ZIP members, keeps raw bytes
untouched, pairs SHP/SHX/DBF by feature ordinal without dropping deleted DBF
rows into another feature's slot, validates the mandatory PRJ through pyproj
without reprojection, evaluates topology through Shapely without repairing
invalid geometry, and writes a bounded typed GeoParquet table to a caller-owned
staging path.

Optional runtime dependencies (pyshp, Shapely, pyproj, DuckDB) are imported
only when the corresponding operation is called.
"""

from __future__ import annotations

import io
import json
import os
import struct
import tempfile
import zipfile
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_ENTRY_BYTES = 128 * 1024 * 1024
DEFAULT_MAX_FEATURES = 100_000
GEOPARQUET_VERSION = "1.1.0"
SHAPEFILE_SUFFIXES = ("shp", "shx", "dbf", "prj")
VALID_GEOMETRY_STATUSES = frozenset({"valid", "invalid_geometry", "null_geometry"})


class GeometryContractError(ValueError):
    """A structural boundary input or output contract was violated."""


@dataclass(frozen=True, slots=True)
class GeometryException:
    feature_ordinal: int
    pro_com_t: str | None
    name: str | None
    snapshot_id: str
    boundary_vintage: str
    status: str
    reason: str


@dataclass(frozen=True, slots=True)
class BoundaryFeature:
    pro_com_t: str
    name: str | None
    feature_ordinal: int
    snapshot_id: str
    boundary_vintage: str
    geometry_status: str
    geometry_reason: str | None
    geometry_type: str | None
    geometry_wkb: bytes | None


@dataclass(frozen=True, slots=True)
class BoundaryCollection:
    features: tuple[BoundaryFeature, ...]
    exceptions: tuple[GeometryException, ...]
    snapshot_id: str
    boundary_vintage: str
    crs_epsg: int | None
    crs_name: str
    crs_projjson: str


@dataclass(frozen=True, slots=True)
class _DbfField:
    name: str
    kind: str
    length: int


@dataclass(frozen=True, slots=True)
class _DbfRow:
    ordinal: int
    deleted: bool
    values: dict[str, str]


def _positive_int(value: object, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise GeometryContractError(f"{name} must be a positive integer")
    return value


def _explicit_label(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GeometryContractError(f"{name} must be a non-empty explicit string")
    return value


def read_selected_entries(
    archive_path: str | Path,
    names: Sequence[str],
    *,
    max_entry_bytes: int = DEFAULT_MAX_ENTRY_BYTES,
) -> dict[str, bytes]:
    """Read only the caller-selected ZIP entries, each bounded in bytes.

    Only metadata from the central directory is inspected for unselected
    entries. Selected names must occur exactly once as file entries; missing
    or duplicate required names fail closed. No entry is extracted to disk.
    """
    _positive_int(max_entry_bytes, "max_entry_bytes")
    if isinstance(names, str) or not isinstance(names, Sequence):
        raise GeometryContractError("names must be a sequence of archive member names")
    requested = list(names)
    if not requested:
        raise GeometryContractError("no archive members selected")
    if any(not isinstance(name, str) or not name for name in requested):
        raise GeometryContractError("archive member names must be non-empty strings")
    if len(set(requested)) != len(requested):
        raise GeometryContractError("duplicate name in requested archive members")

    path = Path(archive_path)
    if not path.is_file():
        raise GeometryContractError(f"archive not found: {path.name}")
    try:
        with zipfile.ZipFile(path) as archive:
            matches: dict[str, list[zipfile.ZipInfo]] = {
                name: [] for name in requested}
            for info in archive.infolist():
                if info.filename in matches and not info.is_dir():
                    matches[info.filename].append(info)
            missing = [name for name, found in matches.items() if not found]
            if missing:
                raise GeometryContractError(
                    "missing required archive member(s): " + ", ".join(missing))
            duplicates = [name for name, found in matches.items() if len(found) > 1]
            if duplicates:
                raise GeometryContractError(
                    "duplicate required archive member(s): " + ", ".join(duplicates))
            selected: dict[str, bytes] = {}
            for name in requested:
                info = matches[name][0]
                if info.file_size > max_entry_bytes:
                    raise GeometryContractError(
                        f"archive member {name!r} declared size {info.file_size} "
                        f"exceeds max_entry_bytes={max_entry_bytes}")
                chunks: list[bytes] = []
                total = 0
                try:
                    with archive.open(info) as stream:
                        while True:
                            chunk = stream.read(65_536)
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > max_entry_bytes:
                                raise GeometryContractError(
                                    f"archive member {name!r} exceeds "
                                    f"max_entry_bytes={max_entry_bytes}")
                            chunks.append(chunk)
                except GeometryContractError:
                    raise
                except (zipfile.BadZipFile, RuntimeError, OSError, EOFError,
                        NotImplementedError, zlib.error) as error:
                    raise GeometryContractError(
                        f"cannot read archive member {name!r}: {error}") from error
                selected[name] = b"".join(chunks)
            return selected
    except GeometryContractError:
        raise
    except zipfile.BadZipFile as error:
        raise GeometryContractError(
            f"{path.name}: not a readable ZIP archive: {error}") from error


def read_boundary_archive(
    archive_path: str | Path,
    *,
    layer: str,
    snapshot_id: str,
    boundary_vintage: str,
    expected_crs: object,
    max_entry_bytes: int = DEFAULT_MAX_ENTRY_BYTES,
    max_features: int = DEFAULT_MAX_FEATURES,
) -> BoundaryCollection:
    """Read one explicitly selected shapefile layer from a pinned ZIP archive.

    ``layer`` is the archive base path without extension, for example
    ``Com01012026_g/Com01012026_g_WGS84``. The four SHP/SHX/DBF/PRJ members are
    selected explicitly; unrelated archive members are never read.
    """
    if not isinstance(layer, str) or not layer.strip():
        raise GeometryContractError("layer must be a non-empty archive base path")
    names = [f"{layer}.{suffix}" for suffix in SHAPEFILE_SUFFIXES]
    entries = read_selected_entries(
        archive_path, names, max_entry_bytes=max_entry_bytes)
    return parse_boundary_components(
        shp_bytes=entries[names[0]],
        shx_bytes=entries[names[1]],
        dbf_bytes=entries[names[2]],
        prj_bytes=entries[names[3]],
        snapshot_id=snapshot_id,
        boundary_vintage=boundary_vintage,
        expected_crs=expected_crs,
        max_features=max_features,
    )


def parse_boundary_components(
    *,
    shp_bytes: bytes,
    shx_bytes: bytes,
    dbf_bytes: bytes,
    prj_bytes: bytes,
    snapshot_id: str,
    boundary_vintage: str,
    expected_crs: object,
    max_features: int = DEFAULT_MAX_FEATURES,
) -> BoundaryCollection:
    """Pair validated SHP/SHX/DBF/PRJ bytes into typed feature records."""
    snapshot_id = _explicit_label(snapshot_id, "snapshot_id")
    boundary_vintage = _explicit_label(boundary_vintage, "boundary_vintage")
    max_features = _positive_int(max_features, "max_features")

    shape_type, shp_records = _parse_shp(shp_bytes)
    _validate_shx(shx_bytes, shape_type, len(shp_bytes), shp_records)
    dbf_rows = _parse_dbf(dbf_bytes, max_features=max_features)
    if len(dbf_rows.rows) != len(shp_records):
        raise GeometryContractError(
            f"DBF record count {len(dbf_rows.rows)} does not match SHP record count "
            f"{len(shp_records)}")
    crs_epsg, crs_name, crs_projjson = _read_prj(prj_bytes, expected_crs)

    import shapefile

    fields: dict[str, str] = {}
    for field in dbf_rows.fields:
        fields.setdefault(field.name.upper(), field.name)
    if "PRO_COM_T" not in fields:
        raise GeometryContractError("DBF lacks required PRO_COM_T field")
    pro_com_field = fields["PRO_COM_T"]
    name_field = fields.get("COMUNE")

    features: list[BoundaryFeature] = []
    exceptions: list[GeometryException] = []
    reader = None
    try:
        reader = shapefile.Reader(
            shp=io.BytesIO(shp_bytes), shx=io.BytesIO(shx_bytes))
        for row in dbf_rows.rows:
            pro_com_t = row.values.get(pro_com_field)
            name = row.values.get(name_field) if name_field is not None else None
            ordinal = row.ordinal
            if row.deleted:
                exceptions.append(GeometryException(
                    feature_ordinal=ordinal,
                    pro_com_t=pro_com_t,
                    name=name,
                    snapshot_id=snapshot_id,
                    boundary_vintage=boundary_vintage,
                    status="deleted_dbf_record",
                    reason="DBF record deletion flag '*'",
                ))
                continue
            if pro_com_t is None:
                raise GeometryContractError(
                    f"DBF record {ordinal} lacks PRO_COM_T value")
            shape = reader.shape(ordinal - 1)
            feature, exception = _evaluate_shape(
                shape, ordinal=ordinal, pro_com_t=pro_com_t, name=name,
                snapshot_id=snapshot_id, boundary_vintage=boundary_vintage)
            features.append(feature)
            if exception is not None:
                exceptions.append(exception)
    finally:
        if reader is not None:
            try:
                reader.close()
            except Exception:
                pass

    return BoundaryCollection(
        features=tuple(features),
        exceptions=tuple(exceptions),
        snapshot_id=snapshot_id,
        boundary_vintage=boundary_vintage,
        crs_epsg=crs_epsg,
        crs_name=crs_name,
        crs_projjson=crs_projjson,
    )


def write_geoparquet(
    collection: BoundaryCollection,
    output_path: str | Path,
    *,
    max_features: int = DEFAULT_MAX_FEATURES,
) -> Path:
    """Write typed boundary features atomically to caller staging as GeoParquet.

    The GeoParquet v1.1.0 ``geo`` metadata carries the native PROJJSON CRS;
    coordinates are never reprojected. Invalid/null geometries stay as rows
    with identifier and reason, but their serving ``geometry`` BLOB is NULL.
    """
    max_features = _positive_int(max_features, "max_features")
    if len(collection.features) > max_features:
        raise GeometryContractError(
            f"feature count {len(collection.features)} exceeds "
            f"max_features={max_features}")

    import duckdb

    try:
        crs_object = json.loads(collection.crs_projjson)
    except (TypeError, json.JSONDecodeError) as error:
        raise GeometryContractError(
            "collection CRS PROJJSON is not valid JSON") from error

    rows: list[tuple[object, ...]] = []
    geometry_types: set[str] = set()
    for feature in collection.features:
        if not isinstance(feature.pro_com_t, str):
            raise GeometryContractError("PRO_COM_T must be preserved as text")
        if (not isinstance(feature.feature_ordinal, int)
                or isinstance(feature.feature_ordinal, bool)
                or feature.feature_ordinal < 1):
            raise GeometryContractError("feature_ordinal must be a positive integer")
        if feature.geometry_status not in VALID_GEOMETRY_STATUSES:
            raise GeometryContractError(
                f"unknown geometry status {feature.geometry_status!r}")
        if feature.geometry_status == "valid":
            if not isinstance(feature.geometry_wkb, (bytes, bytearray)):
                raise GeometryContractError(
                    f"valid feature {feature.feature_ordinal} lacks WKB geometry")
            wkb = bytes(feature.geometry_wkb)
            if feature.geometry_type:
                geometry_types.add(feature.geometry_type)
        else:
            if feature.geometry_wkb is not None:
                raise GeometryContractError(
                    f"feature {feature.feature_ordinal} has status "
                    f"{feature.geometry_status!r} but carries serving WKB bytes")
            wkb = None
        rows.append((
            feature.pro_com_t,
            feature.name,
            feature.feature_ordinal,
            feature.snapshot_id,
            feature.boundary_vintage,
            feature.geometry_status,
            feature.geometry_reason,
            feature.geometry_type,
            wkb,
        ))

    geo_metadata = {
        "version": GEOPARQUET_VERSION,
        "primary_column": "geometry",
        "columns": {
            "geometry": {
                "encoding": "WKB",
                "geometry_types": sorted(geometry_types),
                "crs": crs_object,
            },
        },
    }
    geo_json = json.dumps(
        geo_metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    destination = Path(output_path)
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=parent, prefix=f".{destination.name}.", suffix=".parquet.tmp")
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
            database.execute("""
                CREATE TABLE boundary_features (
                    pro_com_t VARCHAR,
                    name VARCHAR,
                    feature_ordinal INTEGER,
                    snapshot_id VARCHAR,
                    boundary_vintage VARCHAR,
                    geometry_status VARCHAR,
                    geometry_reason VARCHAR,
                    geometry_type VARCHAR,
                    geometry BLOB
                )
            """)
            if rows:
                database.executemany(
                    "INSERT INTO boundary_features VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    rows)
            database.execute(
                f"COPY boundary_features TO {_sql_literal(str(temporary))} "
                "(FORMAT PARQUET, KV_METADATA "
                f"{{geo: {_sql_literal(geo_json)}}})")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _parse_shp(data: bytes) -> tuple[int, list[tuple[int, int]]]:
    if len(data) < 100:
        raise GeometryContractError("SHP file is shorter than its 100-byte header")
    if len(data) % 2:
        raise GeometryContractError("SHP file length is not even-byte aligned")
    if int.from_bytes(data[0:4], "big") != 9994:
        raise GeometryContractError("invalid SHP file code")
    file_length_words = int.from_bytes(data[24:28], "big")
    declared_bytes = file_length_words * 2
    if file_length_words < 50:
        raise GeometryContractError(
            "SHP declared file length is shorter than its 100-byte header")
    if declared_bytes != len(data):
        raise GeometryContractError(
            f"SHP file length mismatch: header declares {declared_bytes} bytes, "
            f"file has {len(data)} bytes")
    shape_type = struct.unpack_from("<i", data, 32)[0]
    records: list[tuple[int, int]] = []
    position = 100
    while position < len(data):
        if len(data) - position < 8:
            raise GeometryContractError("truncated SHP record header")
        _, content_words = struct.unpack_from(">ii", data, position)
        if content_words < 2:
            raise GeometryContractError(
                "truncated SHP record: content length below minimum")
        content_length = content_words * 2
        if position + 8 + content_length > len(data):
            raise GeometryContractError(
                "truncated SHP record: record exceeds declared file length")
        records.append((position, content_words))
        position += 8 + content_length
    if position != len(data):
        raise GeometryContractError("SHP file does not end at its declared file length")
    return shape_type, records


def _validate_shx(
    data: bytes,
    shape_type: int,
    shp_length: int,
    shp_records: list[tuple[int, int]],
) -> None:
    if len(data) < 100:
        raise GeometryContractError("SHX file is shorter than its 100-byte header")
    if len(data) % 2:
        raise GeometryContractError("SHX file length is not even-byte aligned")
    if int.from_bytes(data[0:4], "big") != 9994:
        raise GeometryContractError("invalid SHX file code")
    file_length_words = int.from_bytes(data[24:28], "big")
    declared_bytes = file_length_words * 2
    if file_length_words < 50:
        raise GeometryContractError(
            "SHX declared file length is shorter than its 100-byte header")
    if declared_bytes != len(data):
        raise GeometryContractError(
            f"SHX file length mismatch: header declares {declared_bytes} bytes, "
            f"file has {len(data)} bytes")
    if (len(data) - 100) % 8:
        raise GeometryContractError("SHX index section is not 8-byte aligned")
    if struct.unpack_from("<i", data, 32)[0] != shape_type:
        raise GeometryContractError("SHX shape type does not match SHP")
    count = (len(data) - 100) // 8
    if count != len(shp_records):
        raise GeometryContractError(
            f"SHX index count {count} does not match SHP record count "
            f"{len(shp_records)}")
    position = 100
    for ordinal, (expected_offset, expected_words) in enumerate(shp_records, start=1):
        offset_words, content_words = struct.unpack_from(">ii", data, position)
        position += 8
        if offset_words < 50 or content_words < 2:
            raise GeometryContractError(f"invalid SHX index pair at record {ordinal}")
        offset = offset_words * 2
        content_length = content_words * 2
        if offset + 8 + content_length > shp_length:
            raise GeometryContractError(
                f"SHX index pair at record {ordinal} exceeds SHP file length")
        if offset != expected_offset or content_words != expected_words:
            raise GeometryContractError(
                f"SHX index pair at record {ordinal} does not match SHP record "
                "offset/content length")


def _parse_dbf(data: bytes, *, max_features: int) -> _DbfTable:
    if len(data) < 32:
        raise GeometryContractError("DBF file is too short")
    num_records = struct.unpack_from("<I", data, 4)[0]
    header_length = struct.unpack_from("<H", data, 8)[0]
    record_length = struct.unpack_from("<H", data, 10)[0]
    if num_records > max_features:
        raise GeometryContractError(
            f"DBF record count {num_records} exceeds max_features={max_features}")
    if header_length < 33 or header_length > len(data):
        raise GeometryContractError("DBF header length is invalid")
    if record_length < 1:
        raise GeometryContractError("DBF record length is invalid")
    fields: list[_DbfField] = []
    position = 32
    while position < header_length - 1:
        if data[position] == 0x0D:
            break
        if position + 32 > header_length - 1:
            raise GeometryContractError("truncated DBF field descriptor")
        descriptor = data[position:position + 32]
        name = descriptor[0:11].split(b"\0", 1)[0].decode("ascii", "replace")
        kind = chr(descriptor[11]) if descriptor[11] else "?"
        length = descriptor[16]
        if not name or length <= 0:
            raise GeometryContractError("invalid DBF field descriptor")
        fields.append(_DbfField(name=name, kind=kind, length=length))
        position += 32
    if data[header_length - 1:header_length] != b"\x0d":
        raise GeometryContractError("DBF header terminator is missing")
    if not fields:
        raise GeometryContractError("DBF file has no field descriptors")
    if 1 + sum(field.length for field in fields) != record_length:
        raise GeometryContractError(
            "DBF record length does not match field descriptors")
    required_bytes = header_length + num_records * record_length
    if len(data) < required_bytes:
        raise GeometryContractError("truncated DBF record data")
    rows: list[_DbfRow] = []
    offset = header_length
    for ordinal in range(1, num_records + 1):
        record = data[offset:offset + record_length]
        offset += record_length
        marker = record[:1]
        if marker == b"*":
            deleted = True
        elif marker == b" ":
            deleted = False
        else:
            raise GeometryContractError(
                f"invalid DBF deletion marker at record {ordinal}")
        field_offset = 1
        values: dict[str, str] = {}
        for field in fields:
            raw = record[field_offset:field_offset + field.length]
            field_offset += field.length
            values[field.name] = _decode_dbf_value(raw, field.kind)
        rows.append(_DbfRow(ordinal=ordinal, deleted=deleted, values=values))
    return _DbfTable(fields=tuple(fields), rows=tuple(rows))


@dataclass(frozen=True, slots=True)
class _DbfTable:
    fields: tuple[_DbfField, ...]
    rows: tuple[_DbfRow, ...]


def _decode_dbf_value(raw: bytes, kind: str) -> str:
    if kind in {"C", "M"}:
        raw = raw.rstrip(b" \x00")
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("latin-1")
    return raw.decode("latin-1").strip(" \x00")


def _read_prj(prj_bytes: bytes, expected_crs: object) -> tuple[int | None, str, str]:
    try:
        text = prj_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise GeometryContractError("PRJ is not valid UTF-8 text") from error
    text = text.strip()
    if not text:
        raise GeometryContractError("PRJ is empty")
    import pyproj

    try:
        crs = pyproj.CRS.from_wkt(text)
    except Exception as error:
        raise GeometryContractError(f"PRJ WKT cannot be decoded: {error}") from error
    if isinstance(expected_crs, pyproj.CRS):
        expected = expected_crs
    elif isinstance(expected_crs, int) and not isinstance(expected_crs, bool):
        try:
            expected = pyproj.CRS.from_epsg(expected_crs)
        except Exception as error:
            raise GeometryContractError(
                f"invalid expected_crs {expected_crs!r}: {error}") from error
    elif isinstance(expected_crs, str) and expected_crs.strip():
        try:
            expected = pyproj.CRS.from_user_input(expected_crs)
        except Exception as error:
            raise GeometryContractError(
                f"invalid expected_crs {expected_crs!r}: {error}") from error
    else:
        raise GeometryContractError(
            "expected_crs must be an EPSG integer, CRS string or pyproj.CRS")
    matches = crs.equals(expected, ignore_axis_order=True)
    if not matches:
        actual_epsg = crs.to_epsg()
        expected_epsg = expected.to_epsg()
        matches = actual_epsg is not None and actual_epsg == expected_epsg
    if not matches:
        actual = crs.to_epsg()
        actual_label = f"EPSG:{actual}" if actual is not None else crs.name
        raise GeometryContractError(
            f"PRJ CRS {actual_label!r} does not match expected {expected_crs!r}")
    try:
        projjson_object = json.loads(crs.to_json())
    except Exception as error:
        raise GeometryContractError(
            f"PRJ CRS cannot be exported as PROJJSON: {error}") from error
    projjson = json.dumps(
        projjson_object, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return crs.to_epsg(), crs.name, projjson


def _evaluate_shape(
    shape: object,
    *,
    ordinal: int,
    pro_com_t: str,
    name: str | None,
    snapshot_id: str,
    boundary_vintage: str,
) -> tuple[BoundaryFeature, GeometryException | None]:
    def feature(status: str, reason: str | None, geometry_type: str | None,
                wkb: bytes | None) -> BoundaryFeature:
        return BoundaryFeature(
            pro_com_t=pro_com_t,
            name=name,
            feature_ordinal=ordinal,
            snapshot_id=snapshot_id,
            boundary_vintage=boundary_vintage,
            geometry_status=status,
            geometry_reason=reason,
            geometry_type=geometry_type,
            geometry_wkb=wkb,
        )

    def exception(status: str, reason: str) -> GeometryException:
        return GeometryException(
            feature_ordinal=ordinal,
            pro_com_t=pro_com_t,
            name=name,
            snapshot_id=snapshot_id,
            boundary_vintage=boundary_vintage,
            status=status,
            reason=reason,
        )

    if shape is None or getattr(shape, "shapeType", None) == 0:
        reason = "null shape record (shape type 0)"
        return (feature("null_geometry", reason, None, None),
                exception("null_geometry", reason))

    from shapely.geometry import shape as shapely_shape
    from shapely.validation import explain_validity

    try:
        geometry = shapely_shape(shape.__geo_interface__)
    except Exception as error:
        reason = f"geometry conversion failed: {error}"
        return (feature("invalid_geometry", reason, None, None),
                exception("invalid_geometry", reason))
    if geometry is None:
        reason = "null geometry after conversion"
        return (feature("null_geometry", reason, None, None),
                exception("null_geometry", reason))
    if geometry.is_empty:
        reason = "empty geometry"
        return (feature("null_geometry", reason, None, None),
                exception("null_geometry", reason))
    if not geometry.is_valid:
        try:
            reason = explain_validity(geometry) or "invalid geometry"
        except Exception:
            reason = "invalid geometry"
        return (feature("invalid_geometry", reason, None, None),
                exception("invalid_geometry", reason))
    return (feature("valid", None, geometry.geom_type, bytes(geometry.wkb)), None)
