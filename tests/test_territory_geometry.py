import json
import struct
import warnings
import zipfile

import pytest

from edh.territory_geometry import (
    GeometryContractError,
    parse_boundary_components,
    read_boundary_archive,
    read_selected_entries,
    write_geoparquet,
)

LAYER = "Com01012026_g/Com01012026_g_WGS84"
FIELDS = (("PRO_COM_T", "C", 6), ("COMUNE", "C", 30))


def shp_header(length_bytes, shape_type=5, bounds=(0.0, 0.0, 30.0, 30.0)):
    header = bytearray(100)
    struct.pack_into(">i", header, 0, 9994)
    struct.pack_into(">i", header, 24, length_bytes // 2)
    struct.pack_into("<i", header, 28, 1000)
    struct.pack_into("<i", header, 32, shape_type)
    struct.pack_into("<4d", header, 36, *bounds)
    return bytes(header)


def polygon_content(points):
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    parts = [0]
    content = struct.pack("<i", 5)
    content += struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    content += struct.pack("<i", len(parts))
    content += struct.pack("<i", len(points))
    content += b"".join(struct.pack("<i", part) for part in parts)
    content += b"".join(struct.pack("<2d", x, y) for x, y in points)
    return content


def null_content():
    return struct.pack("<i", 0)


def build_shp_shx(contents, shape_type=5, bounds=(0.0, 0.0, 30.0, 30.0)):
    body = bytearray()
    index = bytearray()
    offset = 100
    for number, content in enumerate(contents, start=1):
        body.extend(struct.pack(">ii", number, len(content) // 2))
        body.extend(content)
        index.extend(struct.pack(">ii", offset // 2, len(content) // 2))
        offset += 8 + len(content)
    shp = shp_header(100 + len(body), shape_type, bounds) + bytes(body)
    shx = shp_header(100 + len(index), shape_type, bounds) + bytes(index)
    return shp, shx


def build_dbf(fields, rows):
    header_length = 32 + 32 * len(fields) + 1
    record_length = 1 + sum(length for _, _, length in fields)
    header = bytearray(32)
    header[0] = 0x03
    struct.pack_into("<I", header, 4, len(rows))
    struct.pack_into("<H", header, 8, header_length)
    struct.pack_into("<H", header, 10, record_length)
    output = bytearray(header)
    for name, kind, length in fields:
        descriptor = bytearray(32)
        encoded_name = name.encode("ascii")
        descriptor[0:len(encoded_name)] = encoded_name
        descriptor[11:12] = kind.encode("ascii")
        descriptor[16] = length
        output.extend(descriptor)
    output.append(0x0D)
    for deleted, values in rows:
        output.extend(b"*" if deleted else b" ")
        for (_, kind, length), value in zip(fields, values, strict=True):
            raw = value.encode("utf-8")
            if len(raw) > length:
                raise ValueError("fixture value exceeds DBF field length")
            output.extend(raw.ljust(length, b" ") if kind == "C"
                          else raw.rjust(length, b" "))
    output.append(0x1A)
    return bytes(output)


def prj_bytes(epsg=32632):
    import pyproj

    return pyproj.CRS.from_epsg(epsg).to_wkt().encode("utf-8")


def boundary_members(contents, rows, *, fields=FIELDS, epsg=32632,
                     prj_override=None, include_prj=True, shape_type=5):
    shp, shx = build_shp_shx(contents, shape_type=shape_type)
    dbf = build_dbf(fields, rows)
    members = [
        (f"{LAYER}.dbf", dbf),
        (f"{LAYER}.shx", shx),
        (f"{LAYER}.shp", shp),
    ]
    if include_prj:
        members.append((
            f"{LAYER}.prj",
            prj_bytes(epsg) if prj_override is None else prj_override,
        ))
    return members


def write_zip(path, members):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(path, "w") as archive:
            for name, payload in members:
                archive.writestr(name, payload)


def square(x=0.0, y=0.0, size=4.0):
    return polygon_content([
        (x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y),
    ])


def bowtie(x=0.0, y=0.0, size=4.0):
    return polygon_content([
        (x, y), (x + size, y + size), (x + size, y), (x, y + size), (x, y),
    ])


def sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def duckdb_read_connection(duckdb):
    base = {
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
    }
    try:
        return duckdb.connect(config={**base, "enable_geoparquet_conversion": "false"})
    except Exception:
        return duckdb.connect(config=base)


def test_selected_zip_reader_is_bounded_selective_and_rejects_duplicates(tmp_path):
    archive_path = tmp_path / "members.zip"
    write_zip(archive_path, [
        ("chosen.txt", b"data"),
        ("unselected.bin", b"x" * 100),
        ("dup.txt", b"first"),
        ("dup.txt", b"second"),
    ])
    selected = read_selected_entries(
        archive_path, ["chosen.txt"], max_entry_bytes=10)
    assert selected == {"chosen.txt": b"data"}
    with pytest.raises(GeometryContractError, match="duplicate required archive member"):
        read_selected_entries(archive_path, ["dup.txt"], max_entry_bytes=1000)
    with pytest.raises(GeometryContractError, match="missing required archive member"):
        read_selected_entries(archive_path, ["missing.prj"], max_entry_bytes=1000)
    with pytest.raises(GeometryContractError, match="exceeds max_entry_bytes"):
        read_selected_entries(archive_path, ["unselected.bin"], max_entry_bytes=10)


def test_istat_parquet_metadata_wkb_leading_zero_and_invalid_geometry(tmp_path):
    pytest.importorskip("shapefile")
    pytest.importorskip("shapely")
    pytest.importorskip("pyproj")
    pytest.importorskip("duckdb")
    import duckdb
    import pyproj
    import shapely.wkb

    archive_path = tmp_path / "Limiti01012026_g.zip"
    members = boundary_members(
        [square(), bowtie(), null_content()],
        [
            (False, ["001001", "Comune Uno"]),
            (False, ["010002", "Comune Due"]),
            (False, ["001003", "Comune Tre"]),
        ],
    )
    write_zip(archive_path, members)
    original_archive = archive_path.read_bytes()

    collection = read_boundary_archive(
        archive_path,
        layer=LAYER,
        snapshot_id="snapshot-fixture",
        boundary_vintage="2026-01-01",
        expected_crs="EPSG:32632",
    )
    assert archive_path.read_bytes() == original_archive
    assert [feature.feature_ordinal for feature in collection.features] == [1, 2, 3]
    assert [feature.pro_com_t for feature in collection.features] == [
        "001001", "010002", "001003"]
    assert all(isinstance(feature.pro_com_t, str) for feature in collection.features)
    assert collection.features[0].pro_com_t == "001001"
    assert [feature.name for feature in collection.features] == [
        "Comune Uno", "Comune Due", "Comune Tre"]
    assert all(feature.snapshot_id == "snapshot-fixture"
               and feature.boundary_vintage == "2026-01-01"
               for feature in collection.features)

    valid, invalid, null = collection.features
    assert valid.geometry_status == "valid"
    assert valid.geometry_type == "Polygon"
    assert isinstance(valid.geometry_wkb, bytes)
    decoded = shapely.wkb.loads(valid.geometry_wkb)
    assert decoded.is_valid
    assert decoded.area == pytest.approx(16.0)
    assert decoded.bounds == (0.0, 0.0, 4.0, 4.0)

    assert invalid.pro_com_t == "010002"
    assert invalid.geometry_status == "invalid_geometry"
    assert invalid.geometry_wkb is None
    assert invalid.geometry_type is None
    assert "intersection" in invalid.geometry_reason.lower()

    assert null.pro_com_t == "001003"
    assert null.geometry_status == "null_geometry"
    assert null.geometry_wkb is None
    assert "null" in null.geometry_reason.lower()

    exception_by_ordinal = {
        exception.feature_ordinal: exception for exception in collection.exceptions}
    assert set(exception_by_ordinal) == {2, 3}
    assert exception_by_ordinal[2].status == "invalid_geometry"
    assert exception_by_ordinal[2].pro_com_t == "010002"
    assert exception_by_ordinal[3].status == "null_geometry"
    assert exception_by_ordinal[3].pro_com_t == "001003"

    output = write_geoparquet(collection, tmp_path / "staging" / "boundaries.parquet")
    second = write_geoparquet(
        collection, tmp_path / "staging-two" / "boundaries.parquet")
    assert output.read_bytes() == second.read_bytes()
    assert archive_path.read_bytes() == original_archive

    with duckdb_read_connection(duckdb) as database:
        schema = {
            row[0]: row[1]
            for row in database.execute(
                f"DESCRIBE SELECT * FROM read_parquet({sql_literal(output)})"
            ).fetchall()
        }
        assert schema["pro_com_t"] == "VARCHAR"
        assert schema["feature_ordinal"] == "INTEGER"
        assert schema["geometry_status"] == "VARCHAR"
        assert schema["geometry"] == "BLOB" or schema["geometry"].startswith("GEOMETRY")
        physical_type, = database.execute(
            "SELECT type FROM parquet_schema(?) WHERE name = 'geometry'", [str(output)]
        ).fetchone()
        assert physical_type == "BYTE_ARRAY"

        rows = database.execute(f"""
            SELECT pro_com_t, name, feature_ordinal, snapshot_id,
                   boundary_vintage, geometry_status, geometry_reason,
                   geometry_type, geometry
            FROM read_parquet({sql_literal(output)})
            ORDER BY feature_ordinal
        """).fetchall()
        assert [row[0] for row in rows] == ["001001", "010002", "001003"]
        assert all(isinstance(row[0], str) for row in rows)
        assert [row[4] for row in rows] == ["2026-01-01"] * 3
        assert rows[0][5] == "valid"
        assert isinstance(rows[0][8], (bytes, bytearray))
        assert shapely.wkb.loads(bytes(rows[0][8])).area == pytest.approx(16.0)
        assert rows[1][5] == "invalid_geometry"
        assert rows[1][8] is None
        assert rows[2][5] == "null_geometry"
        assert rows[2][8] is None

        metadata_rows = database.execute(
            f"SELECT key, value FROM parquet_kv_metadata({sql_literal(output)})"
        ).fetchall()
        metadata = {key.decode() if isinstance(key, bytes) else key: value
                    for key, value in metadata_rows}
        raw_geo = metadata["geo"]
        if isinstance(raw_geo, memoryview):
            raw_geo = bytes(raw_geo)
        if isinstance(raw_geo, (bytes, bytearray)):
            raw_geo = raw_geo.decode("utf-8")
        geo = json.loads(raw_geo)
        assert geo["version"] == "1.1.0"
        assert geo["primary_column"] == "geometry"
        geometry_meta = geo["columns"]["geometry"]
        assert geometry_meta["encoding"] == "WKB"
        assert geometry_meta["geometry_types"] == ["Polygon"]
        crs_object = geometry_meta["crs"]
        assert isinstance(crs_object, dict)
        encoded_crs = json.dumps(crs_object, ensure_ascii=False)
        if hasattr(pyproj.CRS, "from_json"):
            metadata_crs = pyproj.CRS.from_json(encoded_crs)
        else:
            metadata_crs = pyproj.CRS.from_user_input(encoded_crs)
        assert metadata_crs.equals(
            pyproj.CRS.from_epsg(32632), ignore_axis_order=True)

    with pytest.raises(GeometryContractError, match="exceeds max_features"):
        write_geoparquet(
            collection, tmp_path / "staging" / "too-many.parquet", max_features=1)


def test_wrong_missing_and_blank_prj_are_rejected(tmp_path):
    pytest.importorskip("shapefile")
    pytest.importorskip("shapely")
    pytest.importorskip("pyproj")

    wrong = tmp_path / "wrong-prj.zip"
    write_zip(wrong, boundary_members(
        [square()], [(False, ["001001", "Comune Uno"])], epsg=4326))
    with pytest.raises(GeometryContractError, match="does not match expected"):
        read_boundary_archive(
            wrong, layer=LAYER, snapshot_id="snap-fixture",
            boundary_vintage="2026-01-01", expected_crs="EPSG:32632")

    missing = tmp_path / "missing-prj.zip"
    write_zip(missing, boundary_members(
        [square()], [(False, ["001001", "Comune Uno"])], include_prj=False))
    with pytest.raises(GeometryContractError, match="missing required archive member.*prj"):
        read_boundary_archive(
            missing, layer=LAYER, snapshot_id="snap-fixture",
            boundary_vintage="2026-01-01", expected_crs="EPSG:32632")

    blank = tmp_path / "blank-prj.zip"
    write_zip(blank, boundary_members(
        [square()], [(False, ["001001", "Comune Uno"])], prj_override=b"   \n"))
    with pytest.raises(GeometryContractError, match="PRJ is empty"):
        read_boundary_archive(
            blank, layer=LAYER, snapshot_id="snap-fixture",
            boundary_vintage="2026-01-01", expected_crs="EPSG:32632")


def test_dbf_deleted_record_is_explicit_and_never_shifts_rows(tmp_path):
    pytest.importorskip("shapefile")
    pytest.importorskip("shapely")
    pytest.importorskip("pyproj")
    import shapely.wkb

    archive_path = tmp_path / "deleted.zip"
    write_zip(archive_path, boundary_members(
        [square(0.0), square(10.0), square(20.0)],
        [
            (False, ["001001", "Comune Uno"]),
            (True, ["001002", "Comune Due"]),
            (False, ["001003", "Comune Tre"]),
        ],
    ))
    collection = read_boundary_archive(
        archive_path,
        layer=LAYER,
        snapshot_id="snap-fixture",
        boundary_vintage="2026-01-01",
        expected_crs="EPSG:32632",
    )
    assert [feature.feature_ordinal for feature in collection.features] == [1, 3]
    assert [feature.pro_com_t for feature in collection.features] == [
        "001001", "001003"]
    third = collection.features[1]
    assert third.name == "Comune Tre"
    assert shapely.wkb.loads(third.geometry_wkb).bounds == (20.0, 0.0, 24.0, 4.0)
    assert len(collection.exceptions) == 1
    deleted = collection.exceptions[0]
    assert deleted.feature_ordinal == 2
    assert deleted.pro_com_t == "001002"
    assert deleted.name == "Comune Due"
    assert deleted.status == "deleted_dbf_record"
    assert "deletion flag" in deleted.reason.lower()

    output = write_geoparquet(
        collection, tmp_path / "staging" / "deleted.parquet")
    pytest.importorskip("duckdb")
    import duckdb

    with duckdb_read_connection(duckdb) as database:
        rows = database.execute(f"""
            SELECT pro_com_t, feature_ordinal
            FROM read_parquet({sql_literal(output)})
            ORDER BY feature_ordinal
        """).fetchall()
    assert rows == [("001001", 1), ("001003", 3)]


def test_rejects_shx_mismatch_and_dbf_record_count_mismatch(tmp_path):
    pytest.importorskip("shapefile")
    pytest.importorskip("shapely")
    pytest.importorskip("pyproj")

    shp, shx = build_shp_shx([square(), square(10.0)])
    dbf = build_dbf(FIELDS, [
        (False, ["001001", "Comune Uno"]),
        (False, ["001002", "Comune Due"]),
    ])
    bad_shx = bytearray(shx)
    struct.pack_into(">i", bad_shx, 100, 9999)
    with pytest.raises(GeometryContractError, match="SHX index pair"):
        parse_boundary_components(
            shp_bytes=shp,
            shx_bytes=bytes(bad_shx),
            dbf_bytes=dbf,
            prj_bytes=prj_bytes(),
            snapshot_id="snap-fixture",
            boundary_vintage="2026-01-01",
            expected_crs="EPSG:32632",
        )

    with pytest.raises(
        GeometryContractError,
        match="DBF record count 1 does not match SHP record count 2",
    ):
        parse_boundary_components(
            shp_bytes=shp,
            shx_bytes=shx,
            dbf_bytes=build_dbf(FIELDS, [(False, ["001001", "Comune Uno"])]),
            prj_bytes=prj_bytes(),
            snapshot_id="snap-fixture",
            boundary_vintage="2026-01-01",
            expected_crs="EPSG:32632",
        )
