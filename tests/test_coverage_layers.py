import json
import sys
from pathlib import Path

import yaml

from edh import cli
from edh.catalog import load_catalogue
from edh.storage import read_json, write_json


def catalogue_for(tmp_path, dataset_ids):
    directory = tmp_path / "repo" / "catalog" / "datasets"
    directory.mkdir(parents=True)
    entries = [
        {"id": dataset_id, "name": f"Synthetic {dataset_id}", "domain": "water"}
        for dataset_id in dataset_ids
    ]
    (directory / "synthetic.yaml").write_text(
        yaml.safe_dump(entries, sort_keys=False), encoding="utf-8")
    return directory, load_catalogue(directory)


def member(name, *, crs=None, bounds=None, checks=None):
    result = {"name": name, "record_count": 1}
    if checks is not None:
        result["documented_field_checks"] = checks
    if crs is not None:
        result["geometry"] = {
            "crs": crs,
            "bounds_native_coordinates": bounds,
            "types": {"Polygon": 1},
            "null_count": 0,
        }
    return result


def write_snapshot(root, dataset_id, snapshot_id, files, *, all_files_profiled=True):
    raw = root / "raw" / dataset_id / snapshot_id
    raw.mkdir(parents=True)
    write_json(raw / "manifest.json", {
        "dataset_id": dataset_id,
        "snapshot_id": snapshot_id,
    })
    (raw / "payload.bin").write_bytes(f"synthetic archive {dataset_id} {snapshot_id}".encode())
    write_json(root / "profiles" / dataset_id / snapshot_id / "profile.json", {
        "files": files,
        "technical_validation": {"all_files_profiled": all_files_profiled},
    })


def bounds(x, y, z=(None, None)):
    return {"x": list(x), "y": list(y), "z": list(z)}


def test_catalogue_rows_keeps_per_layer_native_geometry_and_only_single_legacy_bounds(tmp_path):
    _, catalogue = catalogue_for(
        tmp_path, ["no-geometry", "one-geometry", "multi-geometry"])
    root = tmp_path / "storage"

    write_snapshot(root, "no-geometry", "snap-1", [
        member("table.csv", checks={"sampling_year": {"minimum": 2020, "maximum": 2021}}),
    ])

    one_bounds = bounds((10, 20), (30, 40), (5, 6))
    write_snapshot(root, "one-geometry", "snap-1", [
        member("table.csv"),
        member("only.geojson", crs="EPSG:32632", bounds=one_bounds),
    ])

    first_bounds = bounds((1, 2), (3, 4))
    second_bounds = bounds((500000, 510000), (4500000, 4510000))
    third_bounds = bounds((-10, 10), (-20, 20))
    write_snapshot(root, "multi-geometry", "snap-a", [
        member("z-first.geojson", crs="EPSG:4326", bounds=first_bounds),
        member("table.csv"),
        member("a-second.geojson", crs="EPSG:32632", bounds=second_bounds),
    ])
    write_snapshot(root, "multi-geometry", "snap-b", [
        member("layer.shp", crs="EPSG:25832", bounds=third_bounds),
    ])

    rows = {row["id"]: row for row in cli.catalogue_rows(catalogue, root)}

    no_geometry = rows["no-geometry"]
    assert no_geometry["measured_spatial_layers"] == []
    assert no_geometry["measured_spatial_bounds"] is None
    assert no_geometry["measured_sampling_year_min"] == 2020
    assert no_geometry["measured_sampling_year_max"] == 2021

    one_geometry = rows["one-geometry"]
    assert one_geometry["measured_spatial_layers"] == [{
        "snapshot_id": "snap-1",
        "member": "only.geojson",
        "crs": "EPSG:32632",
        "bounds": one_bounds,
    }]
    assert one_geometry["measured_spatial_bounds"] == {
        "crs": "EPSG:32632",
        "bounds": one_bounds,
    }
    assert set(one_geometry["measured_spatial_layers"][0]) == {
        "snapshot_id", "member", "crs", "bounds"}

    multi_geometry = rows["multi-geometry"]
    assert multi_geometry["measured_spatial_layers"] == [
        {
            "snapshot_id": "snap-a",
            "member": "z-first.geojson",
            "crs": "EPSG:4326",
            "bounds": first_bounds,
        },
        {
            "snapshot_id": "snap-a",
            "member": "a-second.geojson",
            "crs": "EPSG:32632",
            "bounds": second_bounds,
        },
        {
            "snapshot_id": "snap-b",
            "member": "layer.shp",
            "crs": "EPSG:25832",
            "bounds": third_bounds,
        },
    ]
    assert multi_geometry["measured_spatial_bounds"] is None
    assert multi_geometry["snapshot_count"] == 2
    assert multi_geometry["profiled_snapshot_count"] == 2

    assert rows == {row["id"]: row for row in cli.catalogue_rows(catalogue, root)}
    serialized = json.dumps(list(rows.values()), ensure_ascii=False, sort_keys=True)
    assert serialized == json.dumps(
        list({row["id"]: row for row in cli.catalogue_rows(catalogue, root)}.values()),
        ensure_ascii=False, sort_keys=True)


def test_multiple_layers_same_crs_do_not_populate_legacy_bounds(tmp_path):
    _, catalogue = catalogue_for(tmp_path, ["same-crs"])
    root = tmp_path / "storage"
    layer_bounds = bounds((1, 2), (3, 4))
    write_snapshot(root, "same-crs", "snap-1", [
        member("first.shp", crs="EPSG:32632", bounds=layer_bounds),
        member("second.shp", crs="EPSG:32632", bounds=bounds((5, 6), (7, 8))),
    ])

    row = cli.catalogue_rows(catalogue, root)[0]

    assert [layer["member"] for layer in row["measured_spatial_layers"]] == [
        "first.shp", "second.shp"]
    assert row["measured_spatial_layers"][0]["bounds"] == layer_bounds
    assert row["measured_spatial_bounds"] is None


def test_legacy_snapshot_profile_remains_readable(tmp_path):
    _, catalogue = catalogue_for(tmp_path, ["legacy"])
    root = tmp_path / "storage"
    write_snapshot(root, "legacy", "snap-old", [
        {"name": "legacy.csv", "record_count": 1},
    ], all_files_profiled=False)

    row = cli.catalogue_rows(catalogue, root)[0]

    assert row["download_status"] == "downloaded"
    assert row["profiling_status"] == "partial"
    assert row["partial_profile_count"] == 1
    assert row["measured_spatial_layers"] == []
    assert row["measured_spatial_bounds"] is None


def test_cli_export_json_exposes_layers_without_mutating_archive(
        tmp_path, monkeypatch, capsys):
    catalogue_dir, _ = catalogue_for(
        tmp_path, ["no-geometry", "one-geometry", "multi-geometry"])
    root = tmp_path / "storage"
    one_bounds = bounds((10, 20), (30, 40))
    write_snapshot(root, "no-geometry", "snap-1", [member("table.csv")])
    write_snapshot(root, "one-geometry", "snap-1", [
        member("only.geojson", crs="EPSG:32632", bounds=one_bounds),
    ])
    write_snapshot(root, "multi-geometry", "snap-a", [
        member("first.geojson", crs="EPSG:4326", bounds=bounds((1, 2), (3, 4))),
    ])
    write_snapshot(root, "multi-geometry", "snap-b", [
        member("second.shp", crs="EPSG:25832", bounds=bounds((5, 6), (7, 8))),
    ])

    before = {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*")) if path.is_file()
    }
    monkeypatch.setattr(sys, "argv", [
        "edh", "--catalogue", str(catalogue_dir), "--storage", str(root),
        "export", "--format", "json",
    ])
    code = cli.main()
    captured = capsys.readouterr()

    assert code == 0
    assert captured.err == ""
    rows = {row["id"]: row for row in json.loads(captured.out)}
    assert rows["no-geometry"]["measured_spatial_layers"] == []
    assert rows["no-geometry"]["measured_spatial_bounds"] is None
    assert rows["one-geometry"]["measured_spatial_layers"] == [{
        "snapshot_id": "snap-1",
        "member": "only.geojson",
        "crs": "EPSG:32632",
        "bounds": one_bounds,
    }]
    assert rows["one-geometry"]["measured_spatial_bounds"] == {
        "crs": "EPSG:32632",
        "bounds": one_bounds,
    }
    assert rows["multi-geometry"]["measured_spatial_layers"] == [
        {
            "snapshot_id": "snap-a",
            "member": "first.geojson",
            "crs": "EPSG:4326",
            "bounds": bounds((1, 2), (3, 4)),
        },
        {
            "snapshot_id": "snap-b",
            "member": "second.shp",
            "crs": "EPSG:25832",
            "bounds": bounds((5, 6), (7, 8)),
        },
    ]
    assert rows["multi-geometry"]["measured_spatial_bounds"] is None
    assert rows["one-geometry"]["id"] == "one-geometry"
    assert rows["one-geometry"]["name"] == "Synthetic one-geometry"
    assert rows["one-geometry"]["domain"] == "water"
    assert rows["one-geometry"]["license"] is None
    assert rows["one-geometry"]["geographic_coverage"] is None
    assert rows["one-geometry"]["catalogue_temporal_coverage"] is None

    after = {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*")) if path.is_file()
    }
    assert after == before


def test_cli_status_and_coverage_keep_existing_report_fields(tmp_path, monkeypatch, capsys):
    catalogue_dir, _ = catalogue_for(tmp_path, ["one-geometry"])
    root = tmp_path / "storage"
    bounds_value = bounds((10, 20), (30, 40))
    write_snapshot(root, "one-geometry", "snap-1", [
        member("only.geojson", crs="EPSG:32632", bounds=bounds_value),
    ])

    for command in ("status", "coverage"):
        monkeypatch.setattr(sys, "argv", [
            "edh", "--catalogue", str(catalogue_dir), "--storage", str(root), command,
        ])
        code = cli.main()
        captured = capsys.readouterr()
        assert code == 0
        assert captured.err == ""
        data = json.loads(captured.out)
        assert data["catalogued_datasets"] == 1
        assert data["datasets_downloaded"] == 1
        assert data["datasets_profiled"] == 1
        row = data["datasets"][0]
        assert row["measured_spatial_bounds"] == {
            "crs": "EPSG:32632", "bounds": bounds_value}
        assert row["measured_spatial_layers"] == [{
            "snapshot_id": "snap-1",
            "member": "only.geojson",
            "crs": "EPSG:32632",
            "bounds": bounds_value,
        }]
        written = read_json(root / "metadata" / f"{command}.json")
        assert written["datasets"][0]["measured_spatial_layers"] == row["measured_spatial_layers"]
    assert Path(root / "metadata" / "status.json").is_file()
    assert Path(root / "metadata" / "coverage.json").is_file()
