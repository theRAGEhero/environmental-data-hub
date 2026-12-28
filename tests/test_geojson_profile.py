import json

from edh.profile import profile_geojson


def write_geojson(path, features):
    path.write_text(json.dumps({
        "type": "FeatureCollection",
        "features": features,
    }, ensure_ascii=False), encoding="utf-8")
    return path


def column_map(profile):
    return {column["name"]: column for column in profile["columns"]}


def test_property_nulls_include_late_reordered_and_explicit_nulls(tmp_path):
    features = [
        {"type": "Feature", "id": 1, "geometry": None, "properties": {"a": "v1"}},
        {"type": "Feature", "id": 2, "geometry": None, "properties": {"b": None, "a": "v2"}},
        {"type": "Feature", "id": 3, "geometry": None, "properties": {"b": "bx", "c": 5}},
        {"type": "Feature", "id": 4, "geometry": None, "properties": {"c": 7, "a": "v1"}},
    ]
    profile = profile_geojson(
        write_geojson(tmp_path / "forward.geojson", features), "synthetic", None)
    reversed_profile = profile_geojson(
        write_geojson(tmp_path / "reversed.geojson", list(reversed(features))), "synthetic", None)

    columns = column_map(profile)
    assert [column["name"] for column in profile["columns"]] == ["a", "b", "c"]
    assert columns["a"]["null_count"] == 1
    assert columns["a"]["distinct_non_null_count"] == 2
    assert columns["b"]["null_count"] == 3
    assert columns["b"]["distinct_non_null_count"] == 1
    assert columns["c"]["null_count"] == 2
    assert columns["c"]["distinct_non_null_count"] == 2
    assert columns["a"]["read_type"] == "null|string"
    assert columns["b"]["read_type"] == "null|string"
    assert columns["c"]["read_type"] == "null|number"
    assert profile["candidate_single_column_keys"] == []

    reversed_columns = column_map(reversed_profile)
    assert {
        name: (column["null_count"], column["distinct_non_null_count"], column["read_type"])
        for name, column in reversed_columns.items()
    } == {
        name: (column["null_count"], column["distinct_non_null_count"], column["read_type"])
        for name, column in columns.items()
    }
    assert [column["name"] for column in reversed_profile["columns"]] == ["c", "a", "b"]
    assert reversed_profile["candidate_single_column_keys"] == []


def test_nested_geometry_collection_uses_native_projected_bounds(tmp_path):
    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "GeometryCollection",
                "geometries": [
                    {"type": "Point", "coordinates": [450000, 5200000]},
                    {
                        "type": "GeometryCollection",
                        "geometries": [
                            {
                                "type": "LineString",
                                "coordinates": [[420000, 5150000, 120.5], [480000, 5250000, 80.25]],
                            },
                            None,
                            {"type": "Point", "coordinates": "not-a-position"},
                        ],
                    },
                    None,
                    {"type": "Point", "coordinates": [10 ** 1000, 5200000]},
                ],
            },
            "properties": {"name": "alpha"},
        },
        {
            "type": "Feature",
            "geometry": None,
            "properties": {"name": "beta"},
        },
    ]

    profile = profile_geojson(
        write_geojson(tmp_path / "nested.geojson", features), "synthetic", "EPSG:32633")

    geometry = profile["geometry"]
    assert geometry["bounds_native_coordinates"] == {
        "x": [420000, 480000],
        "y": [5150000, 5250000],
        "z": [80.25, 120.5],
    }
    assert geometry["null_count"] == 1
    assert geometry["types"] == {"GeometryCollection": 1}
    assert geometry["crs"] == "EPSG:32633"


def test_invalid_coordinates_are_excluded_but_valid_bounds_and_duplicates_preserved(tmp_path):
    invalid_coordinate_features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [1000, 2000]},
            "properties": {"tag": "valid"},
        },
        {
            "type": "Feature",
            "geometry": {
                "type": "MultiPoint",
                "coordinates": [
                    [None, 100000],
                    [200000, None],
                    [float("nan"), 300000],
                    [400000, float("inf")],
                    [True, 500000],
                    [False, -500000],
                    [10 ** 1000, 200000],
                    [6000, 7000, 15],
                ],
            },
            "properties": {"tag": "invalid-mixed"},
        },
        {
            "type": "Feature",
            "geometry": {
                "type": "GeometryCollection",
                "geometries": [
                    {"type": "Point", "coordinates": [3000, 4000, None]},
                    {"type": "Point", "coordinates": [float("-inf"), 8000]},
                    {"type": "Point", "coordinates": [5000, 6000]},
                ],
            },
            "properties": {"tag": "nested-invalid"},
        },
    ]

    profile = profile_geojson(
        write_geojson(tmp_path / "invalid.geojson", invalid_coordinate_features),
        "synthetic", None)
    geometry = profile["geometry"]
    assert geometry["bounds_native_coordinates"] == {
        "x": [1000, 6000],
        "y": [2000, 7000],
        "z": [15, 15],
    }
    assert geometry["types"] == {
        "Point": 1, "MultiPoint": 1, "GeometryCollection": 1,
    }
    assert geometry["null_count"] == 0
    assert profile["duplicate_rows_after_first"] == 0

    duplicate_features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [1000, 2000]},
            "properties": {"tag": "dup"},
        },
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [1000, 2000]},
            "properties": {"tag": "dup"},
        },
    ]
    duplicate_profile = profile_geojson(
        write_geojson(tmp_path / "duplicates.geojson", duplicate_features), "synthetic", None)
    assert duplicate_profile["record_count"] == 2
    assert duplicate_profile["duplicate_rows_after_first"] == 1
