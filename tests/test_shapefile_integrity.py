import struct
import zipfile

import pytest

from edh.profile import profile_archive, profile_shp


def shp_header(length_bytes, shape_type=1, bounds=(10.0, 20.0, 10.0, 20.0),
               z=(0.0, 0.0), m=(0.0, 0.0)):
    header = bytearray(100)
    struct.pack_into(">i", header, 0, 9994)
    struct.pack_into(">i", header, 24, length_bytes // 2)
    struct.pack_into("<i", header, 28, 1000)
    struct.pack_into("<i", header, 32, shape_type)
    struct.pack_into("<4d", header, 36, *bounds)
    struct.pack_into("<4d", header, 68, z[0], z[1], m[0], m[1])
    return bytes(header)


def record(shape_type, payload, number=1, content_words=None):
    content = struct.pack("<i", shape_type) + payload
    if content_words is None:
        content_words = len(content) // 2
    return struct.pack(">ii", number, content_words) + content


def point_layer():
    content = struct.pack("<2d", 10.0, 20.0)
    body = record(1, content, 1)
    shp = shp_header(100 + len(body), 1) + body
    index = struct.pack(">ii", 100 // 2, len(content) // 2 + 2)
    shx = shp_header(100 + len(index), 1) + index
    return shp, shx


def write_pair(tmp_path, shp_bytes, shx_bytes, stem="layer", shx_suffix=".shx"):
    shp_path = tmp_path / f"{stem}.shp"
    shp_path.write_bytes(shp_bytes)
    if shx_bytes is not None:
        (tmp_path / f"{stem}{shx_suffix}").write_bytes(shx_bytes)
    return shp_path


def make_archive(path, members):
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members:
            archive.writestr(name, data)


def test_standalone_shp_preserves_existing_fixture_behaviour_and_scope(tmp_path):
    shp_bytes, _ = point_layer()
    path = write_pair(tmp_path, shp_bytes, None, stem="standalone")
    profile = profile_shp(
        path, 'PROJCS["WGS_1984_UTM_Zone_32N",GEOGCS["WGS 84"]]')
    assert profile["record_count"] == 1
    assert profile["geometry_types"] == {"1": 1}
    assert profile["geometry"]["bounds_native_coordinates"]["x"] == [10.0, 10.0]
    assert profile["geometry"]["bounds_native_coordinates"]["y"] == [20.0, 20.0]
    assert profile["geometry"]["crs"] == "WGS_1984_UTM_Zone_32N"
    assert profile["component_presence"] == {
        "shp": True, "shx": False, "dbf": False, "prj": True, "cpg": False}
    assert profile["shx"] == {
        "present": False, "status": "absent", "index_matches_shp_records": None}
    assert profile["validation_scope"] == {
        "header_and_record_bounds": "checked",
        "shx_index": "not_present",
        "topology": "not_validated",
        "crs": "not_validated",
        "scientific": "not_performed",
    }


def test_valid_synthetic_pair_is_validated_and_presence_is_separate(tmp_path):
    shp_bytes, shx_bytes = point_layer()
    path = write_pair(tmp_path, shp_bytes, shx_bytes)
    (tmp_path / "layer.prj").write_text(
        'PROJCS["WGS_1984_UTM_Zone_32N",GEOGCS["WGS 84"]]', encoding="ascii")
    profile = profile_shp(path)
    assert profile["record_count"] == 1
    assert profile["shx"]["present"] is True
    assert profile["shx"]["status"] == "index_matches_shp_records"
    assert profile["shx"]["index_entry_count"] == 1
    assert profile["shx"]["index_matches_shp_records"] is True
    assert profile["component_presence"] == {
        "shp": True, "shx": True, "dbf": False, "prj": True, "cpg": False}
    assert profile["geometry"]["crs"] == "unspecified"
    assert profile["validation_scope"]["topology"] == "not_validated"
    assert profile["validation_scope"]["crs"] == "not_validated"
    assert profile["validation_scope"]["shx_index"] == "checked"


def test_mate_lookup_is_case_insensitive_for_standalone_path(tmp_path):
    shp_bytes, shx_bytes = point_layer()
    path = write_pair(tmp_path, shp_bytes, shx_bytes, stem="upper", shx_suffix=".SHX")
    profile = profile_shp(path)
    assert profile["component_presence"]["shx"] is True
    assert profile["shx"]["status"] == "index_matches_shp_records"


def test_rejects_truncated_or_trailing_shp_file_length(tmp_path):
    shp_bytes, _ = point_layer()
    truncated_declared = bytearray(shp_bytes[:100])
    struct.pack_into(">i", truncated_declared, 24, (len(shp_bytes) + 28) // 2)
    path = write_pair(tmp_path, bytes(truncated_declared), None, stem="tail")
    with pytest.raises(ValueError, match="SHP file length mismatch"):
        profile_shp(path)

    path = write_pair(tmp_path, shp_bytes + b"\x00\x00", None, stem="extra")
    with pytest.raises(ValueError, match="SHP file length mismatch"):
        profile_shp(path)

    short_header = bytearray(shp_bytes[:100])
    struct.pack_into(">i", short_header, 24, 49)
    path = write_pair(tmp_path, bytes(short_header), None, stem="short")
    with pytest.raises(ValueError, match="shorter than its 100-byte header"):
        profile_shp(path)


def test_rejects_odd_aligned_shp_file(tmp_path):
    shp_bytes, _ = point_layer()
    path = write_pair(tmp_path, shp_bytes + b"\x00", None, stem="odd")
    with pytest.raises(ValueError, match="even-byte aligned"):
        profile_shp(path)


def test_rejects_truncated_record_headers_and_minimum_content(tmp_path):
    shp_bytes, _ = point_layer()
    header = shp_header(104)
    path = write_pair(tmp_path, header + b"\x00\x00\x00\x00", None, stem="rheader")
    with pytest.raises(ValueError, match="truncated SHP record header"):
        profile_shp(path)

    # Declared record extends past the declared file length.
    body = struct.pack(">ii", 1, 10) + b"\x00\x00\x00\x00"
    path = write_pair(tmp_path, shp_header(100 + len(body)) + body, None, stem="overflow")
    with pytest.raises(ValueError, match="exceeds declared file length"):
        profile_shp(path)

    # Content length in words must cover at least the 4-byte shape type.
    body = struct.pack(">ii", 1, 1) + b"\x00\x00"
    path = write_pair(tmp_path, shp_header(100 + len(body)) + body, None, stem="tiny")
    with pytest.raises(ValueError, match="content length below minimum"):
        profile_shp(path)

    # A point record shorter than its minimum 20 bytes is rejected.
    body = record(1, b"", 1, content_words=2)
    path = write_pair(tmp_path, shp_header(100 + len(body)) + body, None, stem="point")
    with pytest.raises(ValueError, match="shape type 1 content is shorter"):
        profile_shp(path)


def test_rejects_inconsistent_or_nonfinite_declared_header_bounds(tmp_path):
    shp_bytes, _ = point_layer()
    reversed_header = bytearray(shp_bytes[:100])
    struct.pack_into("<4d", reversed_header, 36, 20.0, 20.0, 10.0, 10.0)
    path = write_pair(tmp_path, bytes(reversed_header) + shp_bytes[100:], None,
                      stem="bounds")
    with pytest.raises(ValueError, match="bounds are inconsistent"):
        profile_shp(path)

    nonfinite_header = bytearray(shp_bytes[:100])
    struct.pack_into("<d", nonfinite_header, 36, float("nan"))
    path = write_pair(tmp_path, bytes(nonfinite_header) + shp_bytes[100:], None,
                      stem="nanbounds")
    with pytest.raises(ValueError, match="bounds are not finite"):
        profile_shp(path)


def test_rejects_corrupt_shx_offset_and_content_length(tmp_path):
    shp_bytes, shx_bytes = point_layer()

    body = record(1, struct.pack("<2d", 10.0, 20.0), 1) + record(
        1, struct.pack("<2d", 30.0, 40.0), 2)
    two_shp = shp_header(100 + len(body), 1) + body
    index = struct.pack(">ii", 50, 10) + struct.pack(">ii", 64, 10)
    two_shx = shp_header(100 + len(index), 1) + index

    out_of_bounds = bytearray(shx_bytes)
    struct.pack_into(">i", out_of_bounds, 100, 51)
    path = write_pair(tmp_path, shp_bytes, bytes(out_of_bounds), stem="offsetbounds")
    with pytest.raises(ValueError, match="exceeds SHP file length"):
        profile_shp(path)

    wrong_offset = bytearray(two_shx)
    struct.pack_into(">i", wrong_offset, 100, 64)
    path = write_pair(tmp_path, two_shp, bytes(wrong_offset), stem="offset")
    with pytest.raises(ValueError, match="SHX index pair at record 1 does not match"):
        profile_shp(path)

    wrong_size = bytearray(shx_bytes)
    struct.pack_into(">i", wrong_size, 104, 9)
    path = write_pair(tmp_path, shp_bytes, bytes(wrong_size), stem="size")
    with pytest.raises(ValueError, match="SHX index pair at record 1 does not match"):
        profile_shp(path)

    wrong_length = bytearray(shx_bytes)
    struct.pack_into(">i", wrong_length, 24, (len(shx_bytes) + 2) // 2)
    path = write_pair(tmp_path, shp_bytes, bytes(wrong_length), stem="shxlen")
    with pytest.raises(ValueError, match="SHX file length mismatch"):
        profile_shp(path)

    truncated = shx_bytes[:-1]
    path = write_pair(tmp_path, shp_bytes, truncated, stem="shxtrunc")
    with pytest.raises(ValueError, match="even-byte aligned"):
        profile_shp(path)

    wrong_type = bytearray(shx_bytes)
    struct.pack_into("<i", wrong_type, 32, 5)
    path = write_pair(tmp_path, shp_bytes, bytes(wrong_type), stem="shxtype")
    with pytest.raises(ValueError, match="SHX shape type does not match SHP"):
        profile_shp(path)


def test_archive_valid_pair_reports_presence_and_leaves_archive_and_work_clean(tmp_path):
    shp_bytes, shx_bytes = point_layer()
    archive_path = tmp_path / "layers.zip"
    make_archive(archive_path, [
        ("layer.shp", shp_bytes),
        ("layer.shx", shx_bytes),
        ("layer.prj", 'PROJCS["WGS_1984_UTM_Zone_32N",GEOGCS["WGS 84"]]'),
        ("layer.cpg", "UTF-8"),
    ])
    before = archive_path.read_bytes()
    work = tmp_path / "work"
    work.mkdir()
    root = tmp_path / "root"
    root.mkdir()
    members = profile_archive(archive_path, work, root, 1_000_000, 10_000, "fixture")
    assert archive_path.read_bytes() == before
    assert not list(work.rglob("data.*"))
    by_name = {member["name"]: member for member in members}
    layer = by_name["layer.shp"]
    assert layer["record_count"] == 1
    assert layer["component_presence"] == {
        "shp": True, "shx": True, "dbf": False, "prj": True, "cpg": True}
    assert layer["shx"]["present"] is True
    assert layer["shx"]["status"] == "index_matches_shp_records"
    assert layer["geometry"]["crs"] == "WGS_1984_UTM_Zone_32N"
    assert layer["validation_scope"]["topology"] == "not_validated"
    assert layer["validation_scope"]["crs"] == "not_validated"
    assert by_name["layer.shx"]["profile_status"] == "shapefile_companion_metadata"
    assert by_name["layer.prj"]["profile_status"] == "shapefile_companion_metadata"


def test_archive_corrupt_shx_rejects_while_archive_bytes_are_preserved(tmp_path):
    shp_bytes, shx_bytes = point_layer()
    bad_shx = bytearray(shx_bytes)
    struct.pack_into(">i", bad_shx, 100, 51)
    archive_path = tmp_path / "bad.zip"
    make_archive(archive_path, [
        ("layer.shp", shp_bytes),
        ("layer.shx", bytes(bad_shx)),
    ])
    before = archive_path.read_bytes()
    work = tmp_path / "work"
    work.mkdir()
    root = tmp_path / "root"
    root.mkdir()
    with pytest.raises(ValueError, match="SHX index pair at record 1 exceeds SHP file length"):
        profile_archive(archive_path, work, root, 1_000_000, 10_000, "fixture")
    assert archive_path.read_bytes() == before
    assert not list(work.rglob("data.*"))
