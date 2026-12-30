import hashlib
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import pytest

# The shared worktree .venv editable install points at the primary checkout's
# src/; prepend this worktree's src so the local module under test is imported.
_SRC_ROOT = Path(__file__).resolve().parents[1] / "src"
if _SRC_ROOT.is_dir() and str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

from edh.citizen_basemap import (
    ATTRIBUTION,
    BOUNDS_LIST,
    CLIP_BBOX,
    LABEL_TYPE_ORDER,
    PMTILES_ATTRIBUTION,
    PMTILES_FILE,
    PMTILES_LICENSE,
    PMTILES_SIDECAR_FILE,
    BasemapError,
    build_basemap,
    build_city_labels,
    build_country_labels,
    canonical_json_bytes,
    city_label_size,
    city_minzoom,
    country_label_size,
    country_minzoom,
    finalize_labels,
    lake_minzoom,
    map_city_name,
    map_region_name,
    mountain_label_size,
    mountain_minzoom,
    point_in_bbox,
    river_minzoom,
    round_coord,
    round_geometry_coords,
)

SOURCE_FILES = (
    "ne_50m_admin_0_countries.geojson",
    "ne_50m_populated_places.geojson",
    "ne_50m_geography_regions_polys.geojson",
    "ne_10m_admin_1_states_provinces.geojson",
    "ne_10m_lakes.geojson",
    "ne_10m_rivers_lake_centerlines.geojson",
)
TERRAIN_BYTES = b"\xff\xd8\xff\xe0" + b"0" * 32


# ----------------------------------------------------------------------
# Pure helper tests (run without Shapely)
# ----------------------------------------------------------------------
def test_canonical_json_is_sorted_compact_and_rejects_nan():
    first = canonical_json_bytes({"b": 1, "a": {"z": 2, "é": "ità"}})
    second = canonical_json_bytes({"a": {"é": "ità", "z": 2}, "b": 1})
    assert first == second
    assert first.decode("utf-8") == '{"a":{"z":2,"é":"ità"},"b":1}'
    with pytest.raises(ValueError):
        canonical_json_bytes({"x": float("nan")})
    with pytest.raises(ValueError):
        canonical_json_bytes({"x": float("inf")})


def test_round_coord_normalises_negative_zero_and_rounds_to_three():
    assert round_coord(-0.00001) == 0.0
    assert str(round_coord(-0.00001)) == "0.0"
    assert round_coord(12.34567) == 12.346
    assert round_coord(-12.34567) == -12.346


def test_round_geometry_coords_recurses_and_ignores_extra_keys():
    geometry = {
        "type": "Polygon",
        "bbox": [0, 0, 1, 1],
        "coordinates": [
            [[8.123456, 42.987654], [12.0004, 42.0],
             [12.0, 46.0], [8.0, 46.0], [8.123456, 42.987654]],
            [[9.111111, 43.222222], [9.5, 43.5],
             [9.25, 43.75], [9.111111, 43.222222]],
        ],
    }
    rounded = round_geometry_coords(geometry)
    assert rounded["type"] == "Polygon"
    assert "bbox" not in rounded
    assert rounded["coordinates"][0][0] == [8.123, 42.988]
    assert rounded["coordinates"][1][0] == [9.111, 43.222]
    collection = round_geometry_coords({
        "type": "GeometryCollection",
        "geometries": [
            {"type": "Point", "coordinates": [1.23456, 2.34567]},
            {"type": "LineString", "coordinates": [[0.0, 0.0], [1.0, 1.0]]},
        ],
    })
    assert collection["geometries"][0]["coordinates"] == [1.235, 2.346]
    assert round_geometry_coords(None) is None
    assert round_geometry_coords({"type": "Point"}) is None


def test_point_in_bbox_is_inclusive():
    assert point_in_bbox(CLIP_BBOX[0], CLIP_BBOX[1])
    assert point_in_bbox(CLIP_BBOX[2], CLIP_BBOX[3])
    assert not point_in_bbox(CLIP_BBOX[0] - 0.001, 45.0)
    assert not point_in_bbox(12.0, CLIP_BBOX[3] + 0.001)


def test_map_region_name_translates_apulia_and_sicily_only():
    assert map_region_name("Apulia") == "Puglia"
    assert map_region_name("Sicily") == "Sicilia"
    assert map_region_name("Lombardia") == "Lombardia"
    assert map_region_name("") == ""


@pytest.mark.parametrize(
    ("source", "iso_a2", "expected"),
    [
        ("Rome", "IT", "Roma"),
        ("Milan", "IT", "Milano"),
        ("Naples", "IT", "Napoli"),
        ("Turin", "IT", "Torino"),
        ("Florence", "IT", "Firenze"),
        ("Genoa", "IT", "Genova"),
        ("Venice", "IT", "Venezia"),
        ("Padua", "IT", "Padova"),
        ("Syracuse", "IT", "Siracusa"),
        ("Leghorn", "IT", "Livorno"),
        ("Mantua", "IT", "Mantova"),
        ("Bozen", "IT", "Bolzano"),
        ("Aoste", "IT", "Aosta"),
        ("Lecco", "IT", "Lecco"),
        ("Como", "IT", "Como"),
        ("Pavia", "IT", "Pavia"),
        ("Cremona", "IT", "Cremona"),
        ("Verona", "IT", "Verona"),
        ("Vicenza", "IT", "Vicenza"),
        ("Treviso", "IT", "Treviso"),
        ("Udine", "IT", "Udine"),
        ("Trieste", "IT", "Trieste"),
        ("Trento", "IT", "Trento"),
        ("Bolzano/Bozen", "IT", "Bolzano/Bozen"),
        ("Aosta/Aoste", "IT", "Aosta/Aoste"),
        ("Bari", "IT", "Bari"),
        ("Palermo", "IT", "Palermo"),
        ("Catania", "IT", "Catania"),
        ("Cagliari", "IT", "Cagliari"),
        ("Sassari", "IT", "Sassari"),
        ("Bologna", "IT", "Bologna"),
        ("Modena", "IT", "Modena"),
        ("Parma", "IT", "Parma"),
        ("Reggio Emilia", "IT", "Reggio Emilia"),
        ("London", "GB", "Londra"),
        ("Paris", "FR", "Parigi"),
        ("Berlin", "DE", "Berlino"),
        ("Munich", "DE", "Monaco di Baviera"),
        ("Vienna", "AT", "Vienna"),
        ("Zurich", "CH", "Zurigo"),
        ("Zürich", "CH", "Zurigo"),
        ("Geneva", "CH", "Ginevra"),
        ("Brussels", "BE", "Bruxelles"),
        ("Amsterdam", "NL", "Amsterdam"),
        ("Copenhagen", "DK", "Copenaghen"),
        ("København", "DK", "Copenaghen"),
        ("Prague", "CZ", "Praga"),
        ("Warsaw", "PL", "Varsavia"),
        ("Budapest", "HU", "Budapest"),
        ("Bucharest", "RO", "Bucarest"),
        ("Belgrade", "RS", "Belgrado"),
        ("Athens", "GR", "Atene"),
        ("Lisbon", "PT", "Lisbona"),
        ("Madrid", "ES", "Madrid"),
        ("Barcelona", "ES", "Barcellona"),
        ("Tunis", "TN", "Tunisi"),
        ("Algiers", "DZ", "Algeri"),
        ("Stockholm", "SE", "Stoccolma"),
        ("Oslo", "NO", "Oslo"),
        ("Helsinki", "FI", "Helsinki"),
        ("Moscow", "RU", "Mosca"),
        ("Rome", "FR", "Rome"),
        ("London", "IT", "London"),
        ("", "IT", ""),
    ],
)
def test_map_city_name_italian_and_curated_exonyms(source, iso_a2, expected):
    assert map_city_name(source, iso_a2) == expected


@pytest.mark.parametrize(
    ("rank", "minzoom", "size"),
    [(0, 3.2, 3), (2, 3.2, 3), (3, 3.8, 2), (4, 3.8, 2),
     (5, 4.5, 1), (8, 4.5, 1)],
)
def test_country_zoom_and_size_rules(rank, minzoom, size):
    assert country_minzoom(rank) == minzoom
    assert country_label_size(rank) == size


@pytest.mark.parametrize(
    ("rank", "minzoom", "size"),
    [(0, 3.4, 3), (2, 3.4, 3), (3, 4.2, 2), (4, 4.9, 2),
     (5, 5.6, 1), (6, 6.3, 1), (7, 7.0, 1), (10, 7.0, 1)],
)
def test_city_zoom_and_size_rules(rank, minzoom, size):
    assert city_minzoom(rank) == minzoom
    assert city_label_size(rank) == size


def test_mountain_lake_and_river_zoom_rules():
    assert (mountain_minzoom(1), mountain_minzoom(2)) == (4.8, 4.8)
    assert mountain_minzoom(3) == 5.4
    assert mountain_minzoom(4) == 6.0
    assert mountain_label_size(1) == 2
    assert mountain_label_size(3) == 1
    assert (lake_minzoom(5), lake_minzoom(6)) == (4.8, 5.6)
    assert lake_minzoom(7) == 5.6
    assert lake_minzoom(8) == 6.5
    assert (river_minzoom(4), river_minzoom(5)) == (5.0, 5.8)
    assert river_minzoom(6) == 5.8
    assert river_minzoom(7) == 6.5


def test_build_country_labels_uses_italian_name_zoom_and_bbox():
    features = [
        {
            "type": "Feature",
            "properties": {
                "NAME": "Italy",
                "NAME_IT": "Italia",
                "LABELRANK": 2,
                "LABEL_X": 11.076907,
                "LABEL_Y": 44.732482,
            },
            "geometry": None,
        },
        {
            "type": "Feature",
            "properties": {
                "NAME": "France",
                "NAME_IT": "",
                "LABELRANK": 4,
                "LABEL_X": 2.552275,
                "LABEL_Y": 46.696113,
            },
            "geometry": None,
        },
        {
            "type": "Feature",
            "properties": {
                "NAME": "Iceland",
                "NAME_IT": "Islanda",
                "LABELRANK": 3,
                "LABEL_X": -18.67,
                "LABEL_Y": 64.78,
            },
            "geometry": None,
        },
        {
            "type": "Feature",
            "properties": {
                "NAME": "No coords",
                "NAME_IT": "",
                "LABELRANK": 1,
                "LABEL_X": None,
                "LABEL_Y": None,
            },
            "geometry": None,
        },
        {
            "type": "Feature",
            "properties": {
                "NAME": "",
                "NAME_IT": "",
                "LABELRANK": 1,
                "LABEL_X": 10.0,
                "LABEL_Y": 45.0,
            },
            "geometry": None,
        },
    ]
    labels = build_country_labels(features)
    assert [label["name"] for label in labels] == ["Italia", "France"]
    italia, france = labels
    assert italia == {
        "type": "country", "name": "Italia", "lon": 11.077, "lat": 44.732,
        "minzoom": 3.2, "maxzoom": 7, "rank": 2, "size": 3,
    }
    assert france["minzoom"] == 3.8
    assert france["size"] == 2
    assert france["rank"] == 4


def test_build_city_labels_applies_scalerank_and_italian_population_filter():
    def place(name, scalerank, iso_a2, pop, lon, lat):
        return {
            "type": "Feature",
            "properties": {
                "NAME": name,
                "SCALERANK": scalerank,
                "ISO_A2": iso_a2,
                "POP_MAX": pop,
                "LONGITUDE": lon,
                "LATITUDE": lat,
            },
            "geometry": None,
        }

    features = [
        place("Rome", 2, "IT", 2000000, 12.496366, 41.902782),
        place("Bari", 5, "IT", 300000, 16.872758, 41.11422),
        place("Piccola", 8, "IT", 60000, 11.0, 43.0),
        place("London", 1, "GB", 8567000, -0.118668, 51.501941),
        place("SottoSoglia", 8, "IT", 49999, 10.0, 43.0),
        place("Estera", 8, "FR", 100000, 2.0, 46.0),
        place("Fuori", 5, "FR", 200000, 50.0, 50.0),
        place("", 3, "IT", 200000, 10.0, 44.0),
    ]
    labels = build_city_labels(features)
    assert [label["name"] for label in labels] == [
        "Roma", "Bari", "Piccola", "Londra"]
    roma, bari, piccola, londra = labels
    assert roma["source_name"] == "Rome"
    assert roma["minzoom"] == 3.4
    assert roma["size"] == 3
    assert roma["rank"] == 2
    assert roma["maxzoom"] == 14
    assert roma["lon"] == 12.496 and roma["lat"] == 41.903
    assert "source_name" not in bari
    assert bari["minzoom"] == 5.6
    assert bari["size"] == 1
    assert bari["maxzoom"] == 14
    assert piccola["rank"] == 8
    assert piccola["minzoom"] == 7.0
    assert piccola["size"] == 1
    assert piccola["maxzoom"] == 14
    assert "source_name" not in piccola
    assert londra["source_name"] == "London"
    assert londra["minzoom"] == 3.4
    assert londra["size"] == 3
    assert londra["rank"] == 1
    assert londra["maxzoom"] == 14


def test_build_city_labels_keep_cities_to_local_zoom():
    features = [
        {
            "type": "Feature",
            "properties": {
                "NAME": "Rome",
                "SCALERANK": 2,
                "ISO_A2": "IT",
                "POP_MAX": 2000000,
                "LONGITUDE": 12.496366,
                "LATITUDE": 41.902782,
            },
            "geometry": None,
        },
        {
            "type": "Feature",
            "properties": {
                "NAME": "Terni",
                "SCALERANK": 8,
                "ISO_A2": "IT",
                "POP_MAX": 110000,
                "LONGITUDE": 12.646361,
                "LATITUDE": 42.563616,
            },
            "geometry": None,
        },
    ]
    labels = build_city_labels(features)
    assert [label["name"] for label in labels] == ["Roma", "Terni"]
    assert all(label["maxzoom"] == 14 for label in labels)


def test_finalize_labels_dedupes_sorts_and_assigns_stable_ids():
    def label(label_type, name, lon, lat, rank=1, size=1,
              minzoom=5.0, maxzoom=10):
        return {
            "type": label_type, "name": name, "lon": lon, "lat": lat,
            "minzoom": minzoom, "maxzoom": maxzoom,
            "rank": rank, "size": size,
        }

    candidates = [
        label("river", "Po", 10.0, 45.0),
        label("city", "Roma", 12.4964, 41.9028),
        label("country", "Italia", 11.0769, 44.7325),
        label("city", "Bari", 16.8728, 41.1142),
        label("city", "Roma", 12.4964, 41.9028),  # duplicate point
        label("region", "Puglia", 16.0, 41.0),
        label("lake", "Garda", 10.7, 45.6),
        label("mountain", "Alpi", 10.0, 46.0),
        label("unknown", "Ignored", 1.0, 1.0),
    ]
    result = finalize_labels(candidates)
    assert [item["type"] for item in result] == [
        "country", "region", "city", "city",
        "mountain", "lake", "river"]
    assert [item["name"] for item in result] == [
        "Italia", "Puglia", "Bari", "Roma",
        "Alpi", "Garda", "Po"]
    assert [item["id"] for item in result] == [
        "country-1", "region-1", "city-1", "city-2",
        "mountain-1", "lake-1", "river-1"]
    assert all(
        set(item) == {"id", "type", "name", "lon", "lat",
                      "minzoom", "maxzoom", "rank", "size"}
        for item in result
    )
    # Same candidates in another order yield identical labels and ids.
    assert finalize_labels(reversed(candidates)) == result
    assert [t for t in LABEL_TYPE_ORDER] == [
        "country", "region", "city", "mountain", "lake", "river"]


def test_finalize_labels_preserves_optional_source_name():
    candidate = {
        "type": "city", "name": "Roma", "source_name": "Rome",
        "lon": 12.4964, "lat": 41.9028,
        "minzoom": 3.4, "maxzoom": 12, "rank": 2, "size": 3,
    }
    result = finalize_labels([candidate, dict(candidate)])
    assert len(result) == 1
    assert result[0]["id"] == "city-1"
    assert result[0]["name"] == "Roma"
    assert result[0]["source_name"] == "Rome"
    assert set(result[0]) == {
        "id", "type", "name", "lon", "lat",
        "minzoom", "maxzoom", "rank", "size", "source_name",
    }


def test_build_basemap_rejects_output_inside_source(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(BasemapError, match="must not be inside"):
        build_basemap(source, source)
    with pytest.raises(BasemapError, match="must not be inside"):
        build_basemap(source, source / "nested")


def test_build_basemap_rejects_missing_source_dir(tmp_path):
    with pytest.raises(BasemapError, match="source directory not found"):
        build_basemap(tmp_path / "missing", tmp_path / "out")


@pytest.mark.skipif(
    importlib.util.find_spec("shapely") is not None,
    reason="Shapely installed; missing dependency error path not applicable",
)
def test_build_basemap_requires_shapely_when_absent(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "out"
    with pytest.raises(BasemapError, match="shapely"):
        build_basemap(source, output)
    assert not (output / "basemap").exists()


# ----------------------------------------------------------------------
# Synthetic source fixtures and Shapely-dependent build tests
# ----------------------------------------------------------------------
def _feature(geometry, properties):
    return {
        "type": "Feature",
        "properties": properties,
        "geometry": geometry,
    }


def _polygon(coords):
    return {"type": "Polygon", "coordinates": [coords]}


def _write_geojson(path, features):
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features},
                   ensure_ascii=False),
        encoding="utf-8",
    )


def _synthetic_source(tmp_path, *, include_terrain=True):
    source = tmp_path / "source"
    source.mkdir(parents=True, exist_ok=True)

    countries = [
        _feature(_polygon([
            [8.123456, 42.0], [12.0, 42.0], [12.0, 46.0],
            [8.0, 46.0], [8.123456, 42.0],
        ]), {
            "NAME": "Italy", "NAME_IT": "Italia", "ISO_A3": "ITA",
            "LABELRANK": 2, "LABEL_X": 11.076907, "LABEL_Y": 44.732482,
        }),
        _feature(_polygon([
            [0.0, 43.0], [8.0, 43.0], [8.0, 48.0],
            [0.0, 48.0], [0.0, 43.0],
        ]), {
            "NAME": "France", "NAME_IT": "Francia", "ISO_A3": "-99",
            "LABELRANK": 3, "LABEL_X": 2.552275, "LABEL_Y": 46.696113,
        }),
        # Crosses the clip bbox east edge (42) and its label is outside.
        _feature(_polygon([
            [40.0, 60.0], [46.0, 60.0], [46.0, 62.0],
            [40.0, 62.0], [40.0, 60.0],
        ]), {
            "NAME": "Farland", "NAME_IT": "Lontano", "ISO_A3": "FAR",
            "LABELRANK": 6, "LABEL_X": 50.0, "LABEL_Y": 61.0,
        }),
        _feature(_polygon([
            [-100.0, 30.0], [-90.0, 30.0], [-90.0, 40.0],
            [-100.0, 40.0], [-100.0, 30.0],
        ]), {
            "NAME": "Outside", "NAME_IT": "Fuori", "ISO_A3": "OUT",
            "LABELRANK": 1, "LABEL_X": -95.0, "LABEL_Y": 35.0,
        }),
        # Self-intersecting bow-tie: skipped as invalid.
        _feature(_polygon([
            [13.0, 43.0], [14.0, 44.0], [14.0, 43.0],
            [13.0, 44.0], [13.0, 43.0],
        ]), {
            "NAME": "Invalid", "NAME_IT": "Invalido", "ISO_A3": "INV",
            "LABELRANK": 6, "LABEL_X": 13.5, "LABEL_Y": 43.5,
        }),
    ]
    admin1 = [
        _feature(_polygon([
            [12.0, 41.0], [13.0, 41.0], [13.0, 42.0],
            [12.0, 42.0], [12.0, 41.0],
        ]), {"adm0_a3": "ITA", "iso_a2": "IT",
             "region": "Apulia", "name": "Bari"}),
        _feature(_polygon([
            [13.0, 41.0], [14.0, 41.0], [14.0, 42.0],
            [13.0, 42.0], [13.0, 41.0],
        ]), {"adm0_a3": "ITA", "iso_a2": "IT",
             "region": "Apulia", "name": "Lecce"}),
        _feature(_polygon([
            [12.0, 37.0], [14.0, 37.0], [14.0, 38.0],
            [12.0, 38.0], [12.0, 37.0],
        ]), {"adm0_a3": "ITA", "iso_a2": "IT",
             "region": "Sicily", "name": "Palermo"}),
        _feature(_polygon([
            [9.0, 45.0], [10.0, 45.0], [10.0, 46.0],
            [9.0, 46.0], [9.0, 45.0],
        ]), {"adm0_a3": "ITA", "iso_a2": "IT",
             "region": "Lombardia", "name": "Milano"}),
        _feature(_polygon([
            [8.5, 42.5], [9.0, 42.5], [9.0, 43.0],
            [8.5, 43.0], [8.5, 42.5],
        ]), {"adm0_a3": "FRA", "iso_a2": "FR",
             "region": "Corse", "name": "Corse"}),
        _feature(_polygon([
            [9.0, 44.0], [9.2, 44.0], [9.2, 44.2],
            [9.0, 44.2], [9.0, 44.0],
        ]), {"adm0_a3": "ITA", "iso_a2": "IT",
             "region": None, "name": "Senza regione"}),
    ]
    places = [
        _feature(None, {
            "NAME": "Rome", "SCALERANK": 2, "ISO_A2": "IT",
            "POP_MAX": 2000000, "LONGITUDE": 12.496366,
            "LATITUDE": 41.902782,
        }),
        _feature(None, {
            "NAME": "Bari", "SCALERANK": 5, "ISO_A2": "IT",
            "POP_MAX": 300000, "LONGITUDE": 16.872758,
            "LATITUDE": 41.11422,
        }),
        _feature(None, {
            "NAME": "Piccola", "SCALERANK": 8, "ISO_A2": "IT",
            "POP_MAX": 60000, "LONGITUDE": 11.0, "LATITUDE": 43.0,
        }),
        _feature(None, {
            "NAME": "SottoSoglia", "SCALERANK": 8, "ISO_A2": "IT",
            "POP_MAX": 49999, "LONGITUDE": 10.0, "LATITUDE": 43.0,
        }),
        _feature(None, {
            "NAME": "Estera", "SCALERANK": 8, "ISO_A2": "FR",
            "POP_MAX": 100000, "LONGITUDE": 2.0, "LATITUDE": 46.0,
        }),
        _feature(None, {
            "NAME": "Fuori", "SCALERANK": 5, "ISO_A2": "FR",
            "POP_MAX": 200000, "LONGITUDE": 50.0, "LATITUDE": 50.0,
        }),
    ]
    geography = [
        _feature(_polygon([
            [6.0, 44.0], [14.0, 44.0], [14.0, 47.0],
            [6.0, 47.0], [6.0, 44.0],
        ]), {"FEATURECLA": "Range/mtn", "NAME": "ALPS",
             "NAME_IT": "Alpi", "SCALERANK": 1}),
        _feature(_polygon([
            [11.0, 40.0], [15.0, 40.0], [15.0, 44.0],
            [11.0, 44.0], [11.0, 40.0],
        ]), {"FEATURECLA": "Range/mtn", "NAME": "APPENNINI",
             "NAME_IT": "Appennino ligure", "SCALERANK": 3}),
        _feature(_polygon([
            [2.0, 44.0], [6.0, 44.0], [6.0, 46.0],
            [2.0, 46.0], [2.0, 44.0],
        ]), {"FEATURECLA": "Plateau", "NAME": "PLATEAU",
             "NAME_IT": "Altopiano", "SCALERANK": 4}),
        _feature(_polygon([
            [0.0, 50.0], [10.0, 50.0], [10.0, 55.0],
            [0.0, 55.0], [0.0, 50.0],
        ]), {"FEATURECLA": "Continent", "NAME": "EUROPE",
             "NAME_IT": "Europa", "SCALERANK": 0}),
        _feature(_polygon([
            [-100.0, 30.0], [-90.0, 30.0], [-90.0, 40.0],
            [-100.0, 40.0], [-100.0, 30.0],
        ]), {"FEATURECLA": "Range/mtn", "NAME": "FAR RANGE",
             "NAME_IT": "Catena lontana", "SCALERANK": 1}),
    ]
    lakes = [
        _feature(_polygon([
            [10.5, 45.5], [11.0, 45.5], [11.0, 46.0],
            [10.5, 46.0], [10.5, 45.5],
        ]), {"name_it": "Lago di Garda", "name": "Lake Garda",
             "scalerank": 4}),
        _feature(_polygon([
            [12.0, 46.0], [12.2, 46.0], [12.2, 46.2],
            [12.0, 46.2], [12.0, 46.0],
        ]), {"name_it": None, "name": None, "scalerank": 8}),
        _feature(_polygon([
            [12.0, 43.0], [12.3, 43.0], [12.3, 43.3],
            [12.0, 43.3], [12.0, 43.0],
        ]), {"name_it": "", "name": "Trasimeno", "scalerank": 6}),
        # Partly outside the clip bbox east edge (42).
        _feature(_polygon([
            [40.0, 60.0], [46.0, 60.0], [46.0, 62.0],
            [40.0, 62.0], [40.0, 60.0],
        ]), {"name_it": "Edge Lake", "name": "Edge Lake",
             "scalerank": 2}),
        _feature(_polygon([
            [-100.0, 30.0], [-90.0, 30.0], [-90.0, 40.0],
            [-100.0, 40.0], [-100.0, 30.0],
        ]), {"name_it": "Fuori", "name": "Outside", "scalerank": 1}),
    ]
    rivers = [
        _feature({
            "type": "MultiLineString",
            "coordinates": [
                [[7.0, 45.0], [9.0, 45.0]],
                [[10.0, 45.0], [13.0, 45.0]],
            ],
        }, {"name": "Po", "name_en": "Po", "scalerank": 1.0}),
        _feature({
            "type": "LineString",
            "coordinates": [[12.0, 42.0], [12.5, 43.0]],
        }, {"name": "Tevere", "name_en": "Tiber", "scalerank": 5}),
        _feature({
            "type": "LineString",
            "coordinates": [[11.0, 44.0], [12.0, 44.0]],
        }, {"name": None, "name_en": "Fallback River", "scalerank": 7}),
        _feature({
            "type": "LineString",
            "coordinates": [[40.0, 50.0], [46.0, 50.0]],
        }, {"name": "Edge River", "name_en": "Edge River",
            "scalerank": 4}),
        _feature({
            "type": "LineString",
            "coordinates": [[-100.0, 35.0], [-90.0, 35.0]],
        }, {"name": "Outside River", "name_en": "Outside River",
            "scalerank": 1}),
    ]

    _write_geojson(source / SOURCE_FILES[0], countries)
    _write_geojson(source / SOURCE_FILES[1], places)
    _write_geojson(source / SOURCE_FILES[2], geography)
    _write_geojson(source / SOURCE_FILES[3], admin1)
    _write_geojson(source / SOURCE_FILES[4], lakes)
    _write_geojson(source / SOURCE_FILES[5], rivers)
    if include_terrain:
        (source / "terrain.jpg").write_bytes(TERRAIN_BYTES)
    return source


def _iter_positions(value):
    if isinstance(value, list):
        if value and all(isinstance(item, (int, float)) for item in value):
            yield value
            return
        for item in value:
            yield from _iter_positions(item)


def _assert_rounded_geometry(geometry):
    for position in _iter_positions(geometry["coordinates"]):
        for coordinate in position:
            assert coordinate == round(coordinate, 3)


def test_build_basemap_end_to_end_and_deterministic(tmp_path):
    pytest.importorskip("shapely")
    source = _synthetic_source(tmp_path)
    source_hashes = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in source.iterdir()
    }
    output_a = tmp_path / "out_a"
    output_b = tmp_path / "out_b"

    summary_a = build_basemap(source, output_a)
    summary_b = build_basemap(source, output_b)

    expected_files = [
        "countries.geojson", "italy_regions.geojson", "labels.json",
        "lakes.geojson", "rivers.geojson", "sources.json", "terrain.jpg",
    ]
    for output in (output_a, output_b):
        basemap_dir = output / "basemap"
        assert sorted(path.name for path in basemap_dir.iterdir()) == (
            expected_files
        )
    for filename in expected_files:
        assert (output_a / "basemap" / filename).read_bytes() == (
            output_b / "basemap" / filename
        ).read_bytes()
    assert summary_a == summary_b
    assert (output_a / "basemap" / "terrain.jpg").read_bytes() == TERRAIN_BYTES

    # Source directory untouched.
    assert {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in source.iterdir()
    } == source_hashes

    # Summary contract.
    assert summary_a["bounds"] == BOUNDS_LIST
    assert summary_a["attribution"] == ATTRIBUTION
    assert summary_a["counts"]["countries"] == 3
    assert summary_a["counts"]["regions"] == 3
    assert summary_a["counts"]["lakes"] == 4
    assert summary_a["counts"]["rivers"] == 4
    assert summary_a["counts"]["labels"] == {
        "country": 2, "region": 3, "city": 3,
        "mountain": 3, "lake": 3, "river": 4,
    }
    assert summary_a["counts"]["labels_total"] == 18
    assert sorted(summary_a["files"]) == expected_files
    assert "pmtiles" not in summary_a
    for filename in expected_files:
        data = (output_a / "basemap" / filename).read_bytes()
        assert summary_a["files"][filename]["bytes"] == len(data)
        assert summary_a["files"][filename]["sha256"] == (
            hashlib.sha256(data).hexdigest()
        )

    basemap_dir = output_a / "basemap"
    # Canonical JSON outputs round-trip byte-for-byte.
    for filename in ("countries.geojson", "italy_regions.geojson",
                     "lakes.geojson", "rivers.geojson",
                     "labels.json", "sources.json"):
        raw = (basemap_dir / filename).read_bytes()
        assert canonical_json_bytes(json.loads(raw.decode("utf-8"))) == raw

    countries = json.loads(
        (basemap_dir / "countries.geojson").read_text(encoding="utf-8"))
    assert [feature["properties"]["name"]
            for feature in countries["features"]] == [
        "Francia", "Lontano", "Italia"]
    for feature in countries["features"]:
        _assert_rounded_geometry(feature["geometry"])
        for x, y in _iter_positions(feature["geometry"]["coordinates"]):
            assert CLIP_BBOX[0] - 1e-9 <= x <= CLIP_BBOX[2] + 1e-9
            assert CLIP_BBOX[1] - 1e-9 <= y <= CLIP_BBOX[3] + 1e-9
        assert set(feature["properties"]) == {
            "name", "iso", "labelrank", "label_lon", "label_lat"}
    farland = next(feature for feature in countries["features"]
                   if feature["properties"]["iso"] == "FAR")
    assert max(x for x, _ in _iter_positions(
        farland["geometry"]["coordinates"])) == 42.0
    italia = next(feature for feature in countries["features"]
                  if feature["properties"]["iso"] == "ITA")
    assert italia["properties"]["label_lon"] == 11.077
    assert italia["properties"]["label_lat"] == 44.732
    assert italia["properties"]["labelrank"] == 2

    regions = json.loads(
        (basemap_dir / "italy_regions.geojson").read_text(encoding="utf-8"))
    assert [feature["properties"]["name"]
            for feature in regions["features"]] == [
        "Lombardia", "Puglia", "Sicilia"]
    for feature in regions["features"]:
        _assert_rounded_geometry(feature["geometry"])
        assert feature["properties"] == {
            "name": feature["properties"]["name"], "iso": "IT"}
    puglia = next(feature for feature in regions["features"]
                  if feature["properties"]["name"] == "Puglia")
    puglia_positions = list(
        _iter_positions(puglia["geometry"]["coordinates"]))
    assert min(x for x, _ in puglia_positions) == 12.0
    assert max(x for x, _ in puglia_positions) == 14.0
    assert min(y for _, y in puglia_positions) == 41.0
    assert max(y for _, y in puglia_positions) == 42.0

    lakes = json.loads(
        (basemap_dir / "lakes.geojson").read_text(encoding="utf-8"))
    assert [feature["properties"]["name"]
            for feature in lakes["features"]] == [
        "", "Edge Lake", "Lago di Garda", "Trasimeno"]
    for feature in lakes["features"]:
        _assert_rounded_geometry(feature["geometry"])
        assert set(feature["properties"]) == {"name", "scalerank"}
    edge_lake = next(feature for feature in lakes["features"]
                     if feature["properties"]["name"] == "Edge Lake")
    assert max(x for x, _ in _iter_positions(
        edge_lake["geometry"]["coordinates"])) == 42.0

    rivers = json.loads(
        (basemap_dir / "rivers.geojson").read_text(encoding="utf-8"))
    assert [feature["properties"]["name"]
            for feature in rivers["features"]] == [
        "Edge River", "Fallback River", "Po", "Tevere"]
    for feature in rivers["features"]:
        _assert_rounded_geometry(feature["geometry"])
        assert feature["geometry"]["type"] in (
            "LineString", "MultiLineString")
        assert set(feature["properties"]) == {"name", "scalerank"}
    edge_river = next(feature for feature in rivers["features"]
                      if feature["properties"]["name"] == "Edge River")
    assert max(x for x, _ in _iter_positions(
        edge_river["geometry"]["coordinates"])) == 42.0

    labels = json.loads(
        (basemap_dir / "labels.json").read_text(encoding="utf-8"))
    assert len(labels) == 18
    type_order = {label_type: index
                  for index, label_type in enumerate(LABEL_TYPE_ORDER)}
    assert labels == sorted(
        labels,
        key=lambda item: (
            type_order[item["type"]], item["name"], item["lon"], item["lat"]),
    )
    assert [(item["type"], item["id"]) for item in labels] == [
        ("country", "country-1"), ("country", "country-2"),
        ("region", "region-1"), ("region", "region-2"),
        ("region", "region-3"),
        ("city", "city-1"), ("city", "city-2"), ("city", "city-3"),
        ("mountain", "mountain-1"), ("mountain", "mountain-2"),
        ("mountain", "mountain-3"),
        ("lake", "lake-1"), ("lake", "lake-2"), ("lake", "lake-3"),
        ("river", "river-1"), ("river", "river-2"),
        ("river", "river-3"), ("river", "river-4"),
    ]
    base_label_keys = {
        "id", "type", "name", "lon", "lat",
        "minzoom", "maxzoom", "rank", "size",
    }
    by_type = {}
    for item in labels:
        by_type.setdefault(item["type"], {})[item["name"]] = item
        assert set(item) - {"source_name"} == base_label_keys
        assert point_in_bbox(item["lon"], item["lat"])
        assert re.fullmatch(rf"{item['type']}-\d+", item["id"])
    assert set(by_type["city"]["Roma"]) == base_label_keys | {"source_name"}
    assert by_type["city"]["Roma"]["source_name"] == "Rome"
    assert set(by_type["city"]["Bari"]) == base_label_keys
    assert by_type["country"]["Italia"]["minzoom"] == 3.2
    assert by_type["country"]["Italia"]["size"] == 3
    assert by_type["country"]["Francia"]["minzoom"] == 3.8
    assert by_type["region"]["Puglia"]["minzoom"] == 5.0
    assert by_type["region"]["Puglia"]["maxzoom"] == 9.5
    assert by_type["region"]["Puglia"]["rank"] == 1
    assert by_type["region"]["Puglia"]["size"] == 2
    assert by_type["city"]["Piccola"]["minzoom"] == 7.0
    assert by_type["city"]["Roma"]["maxzoom"] == 14
    assert all(item["maxzoom"] == 14 for item in by_type["city"].values())
    assert by_type["mountain"]["Alpi"]["minzoom"] == 4.8
    assert by_type["mountain"]["Alpi"]["size"] == 2
    assert by_type["mountain"]["Appennino ligure"]["minzoom"] == 5.4
    assert by_type["mountain"]["Altopiano"]["minzoom"] == 6.0
    assert by_type["lake"]["Lago di Garda"]["minzoom"] == 4.8
    assert by_type["lake"]["Trasimeno"]["minzoom"] == 5.6
    assert by_type["lake"]["Edge Lake"]["maxzoom"] == 10
    po = by_type["river"]["Po"]
    assert (po["lon"], po["lat"]) == (11.5, 45.0)
    assert po["minzoom"] == 5.0
    assert by_type["river"]["Tevere"]["minzoom"] == 5.8
    assert by_type["river"]["Fallback River"]["minzoom"] == 6.5
    assert by_type["river"]["Edge River"]["lon"] == 41.0
    assert all(math.isfinite(item["lon"]) and math.isfinite(item["lat"])
               for item in labels)

    sources_doc = json.loads(
        (basemap_dir / "sources.json").read_text(encoding="utf-8"))
    assert sources_doc["bounds"] == [-15, 27, 41, 66]
    assert sources_doc["attribution"] == ATTRIBUTION
    assert sources_doc["generated_by"] == "edh.citizen_basemap"
    assert sources_doc["terrain"] == {
        "projection": "EPSG:3857 (Web Mercator)",
        "lonlat_bounds": [-15, 27, 41, 66],
        "pixel_size": [1680, 1820],
    }
    assert "pmtiles" not in sources_doc
    listed = sources_doc["sources"]
    assert [entry["filename"] for entry in listed] == sorted(
        entry["filename"] for entry in listed)
    assert [entry["filename"] for entry in listed] == sorted(
        list(SOURCE_FILES) + ["terrain.jpg"])
    for entry in listed:
        raw = (source / entry["filename"]).read_bytes()
        assert entry["bytes"] == len(raw)
        assert entry["sha256"] == hashlib.sha256(raw).hexdigest()


def test_build_basemap_missing_terrain_raises_clear_error(tmp_path):
    pytest.importorskip("shapely")
    source = _synthetic_source(tmp_path, include_terrain=False)
    output = tmp_path / "out"
    with pytest.raises(BasemapError, match="terrain.jpg"):
        build_basemap(source, output)
    assert not (output / "basemap").exists()


def test_build_basemap_missing_source_file_raises_or_fails_cleanly(tmp_path):
    pytest.importorskip("shapely")
    source = _synthetic_source(tmp_path)
    (source / SOURCE_FILES[0]).unlink()
    with pytest.raises(
        BasemapError, match="ne_50m_admin_0_countries.geojson"):
        build_basemap(source, tmp_path / "out")


def test_build_basemap_optional_pmtiles_copy_metadata_and_determinism(
    tmp_path,
):
    pytest.importorskip("shapely")
    source = _synthetic_source(tmp_path)
    payload = b"PMTiles" + bytes(range(128))
    (source / PMTILES_FILE).write_bytes(payload)
    payload_sha = hashlib.sha256(payload).hexdigest()
    sidecar = {
        "source": "Protomaps Basemap v4 (OpenStreetMap-derived)",
        "source_url": "https://build.protomaps.com/20261230.pmtiles",
        "build_date": "2026-12-30",
        "bbox": [6.63, 36.62, 18.52, 47.09],
        "maxzoom": 13,
        "bytes": len(payload),
        "sha256": payload_sha,
        "custom_operator_note": "kept deterministically",
    }
    (source / PMTILES_SIDECAR_FILE).write_text(
        json.dumps(sidecar), encoding="utf-8"
    )
    source_hashes = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in source.iterdir()
    }
    output_a = tmp_path / "out_pm_a"
    output_b = tmp_path / "out_pm_b"

    summary_a = build_basemap(source, output_a)
    summary_b = build_basemap(source, output_b)

    expected_files = sorted([
        "countries.geojson", "italy.pmtiles", "italy_regions.geojson",
        "labels.json", "lakes.geojson", "rivers.geojson", "sources.json",
        "terrain.jpg",
    ])
    for output in (output_a, output_b):
        basemap_dir = output / "basemap"
        assert sorted(path.name for path in basemap_dir.iterdir()) == (
            expected_files
        )
        assert (basemap_dir / PMTILES_FILE).read_bytes() == payload
    assert summary_a == summary_b
    assert sorted(summary_a["files"]) == expected_files
    assert summary_a["files"][PMTILES_FILE] == {
        "bytes": len(payload),
        "sha256": payload_sha,
    }
    pmtiles = summary_a["pmtiles"]
    assert pmtiles["filename"] == PMTILES_FILE
    assert pmtiles["bytes"] == len(payload)
    assert pmtiles["sha256"] == payload_sha
    assert pmtiles["source"] == (
        "Protomaps Basemap v4 (OpenStreetMap-derived)"
    )
    assert pmtiles["source_url"] == (
        "https://build.protomaps.com/20261230.pmtiles"
    )
    assert pmtiles["build_date"] == "2026-12-30"
    assert pmtiles["bbox"] == [6.63, 36.62, 18.52, 47.09]
    assert pmtiles["maxzoom"] == 13
    assert pmtiles["license"] == PMTILES_LICENSE
    assert pmtiles["attribution"] == PMTILES_ATTRIBUTION
    assert pmtiles["custom_operator_note"] == "kept deterministically"
    sources_doc = json.loads(
        (output_a / "basemap" / "sources.json").read_text(encoding="utf-8")
    )
    assert sources_doc["pmtiles"] == pmtiles
    raw_sources = (output_a / "basemap" / "sources.json").read_bytes()
    assert canonical_json_bytes(sources_doc) == raw_sources
    assert {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in source.iterdir()
    } == source_hashes


def test_build_basemap_pmtiles_defaults_without_sidecar(tmp_path):
    pytest.importorskip("shapely")
    source = _synthetic_source(tmp_path)
    payload = b"PMTiles" + b"z" * 16
    (source / PMTILES_FILE).write_bytes(payload)
    summary = build_basemap(source, tmp_path / "out")
    pmtiles = summary["pmtiles"]
    assert pmtiles["filename"] == PMTILES_FILE
    assert pmtiles["bytes"] == len(payload)
    assert pmtiles["sha256"] == hashlib.sha256(payload).hexdigest()
    assert pmtiles["source"] == (
        "Protomaps Basemap v4 (OpenStreetMap-derived)"
    )
    assert pmtiles["attribution"] == PMTILES_ATTRIBUTION
    assert pmtiles["license"] == PMTILES_LICENSE
    assert pmtiles["source_url"] is None
    assert pmtiles["build_date"] is None
    assert pmtiles["bbox"] is None
    assert pmtiles["maxzoom"] is None


def test_build_basemap_rejects_invalid_pmtiles_magic_and_sidecar(tmp_path):
    pytest.importorskip("shapely")
    source = _synthetic_source(tmp_path)
    pmtiles_path = source / PMTILES_FILE
    sidecar_path = source / PMTILES_SIDECAR_FILE
    output = tmp_path / "out_bad_magic"
    pmtiles_path.write_bytes(b"NotPmTiles" + b"0" * 32)
    with pytest.raises(BasemapError, match="magic"):
        build_basemap(source, output)
    assert not (output / "basemap").exists()

    payload = b"PMTiles" + b"1" * 32
    pmtiles_path.write_bytes(payload)
    sidecar_path.write_text("{not json", encoding="utf-8")
    output = tmp_path / "out_bad_sidecar"
    with pytest.raises(BasemapError, match="sidecar|JSON"):
        build_basemap(source, output)
    assert not (output / "basemap").exists()

    sidecar_path.write_text(
        json.dumps({"sha256": "0" * 64}), encoding="utf-8"
    )
    output = tmp_path / "out_bad_sidecar_hash"
    with pytest.raises(BasemapError, match="sha256"):
        build_basemap(source, output)
    assert not (output / "basemap").exists()

    sidecar_path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    output = tmp_path / "out_bad_sidecar_object"
    with pytest.raises(BasemapError, match="JSON object"):
        build_basemap(source, output)
    assert not (output / "basemap").exists()


def _load_tiles_script():
    script_path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "citizen_basemap_tiles.py"
    )
    spec = importlib.util.spec_from_file_location(
        "citizen_basemap_tiles_test", script_path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_citizen_basemap_tiles_script_verify_sidecar_and_extract(
    tmp_path, capsys
):
    module = _load_tiles_script()
    # The pinned constant is for the real archive; this synthetic fixture has
    # its own sidecar/argument hash, so clear it for the fixture checks.
    module.EXPECTED_SHA256 = ""
    pmtiles = tmp_path / "italy.pmtiles"
    payload = b"PMTiles" + b"q" * 48
    pmtiles.write_bytes(payload)
    result = module.verify_pmtiles(pmtiles)
    assert result["filename"] == "italy.pmtiles"
    assert result["bytes"] == len(payload)
    assert result["sha256"] == hashlib.sha256(payload).hexdigest()
    assert result["verified"] is False

    bad = tmp_path / "bad.pmtiles"
    bad.write_bytes(b"BAD" + b"q" * 48)
    with pytest.raises(module.TilesError, match="magic"):
        module.verify_pmtiles(bad)

    document = module.build_sidecar_document(pmtiles)
    assert document["sha256"] == hashlib.sha256(payload).hexdigest()
    assert document["bytes"] == len(payload)
    assert document["bbox"] == module.BBOX
    written = module.write_sidecar(pmtiles, document)
    assert written == tmp_path / "italy.pmtiles.json"
    verified = module.verify_pmtiles(pmtiles)
    assert verified["verified"] is True
    assert verified["expected_sha256"] == hashlib.sha256(payload).hexdigest()
    with pytest.raises(module.TilesError, match="sha256 mismatch"):
        module.verify_pmtiles(pmtiles, "0" * 64)

    assert module.main([
        "extract",
        "--pmtiles-bin", "/usr/bin/pmtiles",
        "--output", str(tmp_path / "out.pmtiles"),
    ]) == 0
    captured = capsys.readouterr().out
    assert "/usr/bin/pmtiles extract" in captured
    assert "https://build.protomaps.com/20261230.pmtiles" in captured
    assert "--bbox=6.63,36.62,18.52,47.09" in captured
    assert "--maxzoom=13" in captured
    assert not (tmp_path / "out.pmtiles").exists()
