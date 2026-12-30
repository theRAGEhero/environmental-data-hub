"""Deterministic local Natural Earth basemap builder for Terra Italia v2.

``build_basemap(source_dir, output_dir)`` reads only pinned Natural Earth
GeoJSON layers from ``source_dir`` and writes the static basemap files into
``output_dir/basemap/``. No network access is performed and the source
directory is never modified.

Shapely is an optional dependency and is imported only when a build is
requested, so importing this module works without it. Pillow is imported
lazily only when ``terrain.jpg`` is missing and the shaded-relief TIFF has to
be regenerated.

Output is deterministic: sorted features, sorted labels with stable ids,
coordinates rounded to three decimals, sorted JSON keys, compact separators
and no timestamps.
"""

from __future__ import annotations

import errno
import hashlib
import io
import json
import math
import os
import re
import stat
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterable, Mapping

BOUNDS = (-15.0, 27.0, 41.0, 66.0)
BOUNDS_LIST = [-15, 27, 41, 66]
CLIP_BBOX = (-16.0, 26.0, 42.0, 67.0)
ATTRIBUTION = "Natural Earth (pubblico dominio) — naturalearthdata.com"
GENERATED_BY = "edh.citizen_basemap"

PMTILES_FILE = "italy.pmtiles"
PMTILES_SIDECAR_FILE = "italy.pmtiles.json"
MAX_PMTILES_BYTES = 8 * 1024 * 1024 * 1024
MAX_PMTILES_SIDECAR_BYTES = 1024 * 1024
PMTILES_SOURCE = "Protomaps Basemap v4 (OpenStreetMap-derived)"
PMTILES_ATTRIBUTION = "© OpenStreetMap contributors"
PMTILES_LICENSE = (
    "ODbL (OpenStreetMap data); Protomaps basemap code BSD-3-Clause / design CC0"
)
_SHA256_HEX = re.compile(r"[0-9a-fA-F]{64}")
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)

COORD_DIGITS = 3
COUNTRY_TOLERANCE = 0.02
REGION_TOLERANCE = 0.01
LAKE_TOLERANCE = 0.01
RIVER_TOLERANCE = 0.01

COUNTRY_SOURCE = "ne_50m_admin_0_countries.geojson"
PLACES_SOURCE = "ne_50m_populated_places.geojson"
GEOGRAPHY_REGIONS_SOURCE = "ne_50m_geography_regions_polys.geojson"
ADMIN1_SOURCE = "ne_10m_admin_1_states_provinces.geojson"
LAKES_SOURCE = "ne_10m_lakes.geojson"
RIVERS_SOURCE = "ne_10m_rivers_lake_centerlines.geojson"
TERRAIN_FILE = "terrain.jpg"
TERRAIN_TIFF = "NE1_50M_SR_W/NE1_50M_SR_W.tif"
TERRAIN_TIFF_WORLD_FILE = "NE1_50M_SR_W/NE1_50M_SR_W.tfw"
TERRAIN_WIDTH = 1680
TERRAIN_HEIGHT = 1820  # Web Mercator aspect for 56° lon x [27°, 66°] lat
TERRAIN_JPEG_QUALITY = 82
TERRAIN_PROJECTION = "EPSG:3857 (Web Mercator)"

REGION_NAME_MAP = {"Apulia": "Puglia", "Sicily": "Sicilia"}
LABEL_TYPE_ORDER = ("country", "region", "city", "mountain", "lake", "river")
MOUNTAIN_FEATURECLAS = frozenset({"Range/mtn", "Plateau"})

# UI Italian exonyms for English Natural Earth populated-place names. These
# are display labels only; the source name is preserved in ``source_name``
# when the display name differs. Italian cities use Italian names; other
# cities use a small curated set of common Italian exonyms.
ITALIAN_CITY_NAME_IT = {
    "Rome": "Roma",
    "Milan": "Milano",
    "Naples": "Napoli",
    "Turin": "Torino",
    "Florence": "Firenze",
    "Genoa": "Genova",
    "Venice": "Venezia",
    "Padua": "Padova",
    "Syracuse": "Siracusa",
    "Leghorn": "Livorno",
    "Mantua": "Mantova",
    "Bozen": "Bolzano",
    "Aoste": "Aosta",
}

NON_ITALIAN_CITY_NAME_IT = {
    "London": "Londra",
    "Paris": "Parigi",
    "Berlin": "Berlino",
    "Munich": "Monaco di Baviera",
    "Vienna": "Vienna",
    "Zurich": "Zurigo",
    "Zürich": "Zurigo",
    "Geneva": "Ginevra",
    "Brussels": "Bruxelles",
    "Amsterdam": "Amsterdam",
    "Copenhagen": "Copenaghen",
    "København": "Copenaghen",
    "Prague": "Praga",
    "Warsaw": "Varsavia",
    "Budapest": "Budapest",
    "Bucharest": "Bucarest",
    "Belgrade": "Belgrado",
    "Athens": "Atene",
    "Lisbon": "Lisbona",
    "Madrid": "Madrid",
    "Barcelona": "Barcellona",
    "Tunis": "Tunisi",
    "Algiers": "Algeri",
    "Stockholm": "Stoccolma",
    "Oslo": "Oslo",
    "Helsinki": "Helsinki",
    "Moscow": "Mosca",
}


class BasemapError(RuntimeError):
    """A basemap input or output contract could not be satisfied."""


# ----------------------------------------------------------------------
# Deterministic serialization and numeric helpers
# ----------------------------------------------------------------------
def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic UTF-8 JSON bytes with sorted keys and no NaN."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def round_coord(value: float, digits: int = COORD_DIGITS) -> float:
    """Round a coordinate deterministically and normalise negative zero."""
    rounded = round(float(value), digits)
    return 0.0 if rounded == 0 else rounded


def round_geometry_coords(
    geometry: Mapping[str, Any] | None,
    digits: int = COORD_DIGITS,
) -> dict[str, Any] | None:
    """Return a GeoJSON geometry with every coordinate rounded."""
    if not isinstance(geometry, Mapping):
        return None
    geometry_type = geometry.get("type")
    if not isinstance(geometry_type, str) or not geometry_type:
        return None
    if geometry_type == "GeometryCollection":
        raw_geometries = geometry.get("geometries")
        if not isinstance(raw_geometries, list):
            return None
        geometries = [
            rounded
            for child in raw_geometries
            if (rounded := round_geometry_coords(child, digits)) is not None
        ]
        return {"type": "GeometryCollection", "geometries": geometries}
    if "coordinates" not in geometry:
        return None
    return {
        "type": geometry_type,
        "coordinates": _round_coordinates(geometry["coordinates"], digits),
    }


def _round_coordinates(value: object, digits: int) -> object:
    if isinstance(value, (list, tuple)):
        if value and all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in value
        ):
            return [round_coord(item, digits) for item in value]
        return [_round_coordinates(item, digits) for item in value]
    return value


def _as_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value)
        except ValueError:
            return None
    else:
        return None
    return number if math.isfinite(number) else None


def _as_int(value: object, default: int = 0) -> int:
    number = _as_float(value)
    if number is None:
        return default
    return int(round(number))


def _first_text(*values: object) -> str:
    for value in values:
        if isinstance(value, str):
            text = value.strip()
            if text:
                return text
    return ""


def _round_optional_float(value: object) -> float | None:
    number = _as_float(value)
    if number is None:
        return None
    return round_coord(number)


# ----------------------------------------------------------------------
# BBox, names and zoom rules
# ----------------------------------------------------------------------
def point_in_bbox(
    lon: float,
    lat: float,
    bbox: tuple[float, float, float, float] = CLIP_BBOX,
) -> bool:
    """Return whether a lon/lat point lies within the inclusive bbox."""
    west, south, east, north = bbox
    return west <= lon <= east and south <= lat <= north


def map_region_name(region: str | None) -> str:
    """Map English Natural Earth region names to Italian display names."""
    name = (region or "").strip()
    return REGION_NAME_MAP.get(name, name)


def map_city_name(name: str, iso_a2: str) -> str:
    """Return the Italian display name for a populated-place label."""
    key = (name or "").strip()
    if not key:
        return ""
    if (iso_a2 or "").strip().upper() == "IT":
        return ITALIAN_CITY_NAME_IT.get(key, key)
    return NON_ITALIAN_CITY_NAME_IT.get(key, key)


def country_minzoom(labelrank: int) -> float:
    if labelrank <= 2:
        return 3.2
    if labelrank <= 4:
        return 3.8
    return 4.5


def country_label_size(labelrank: int) -> int:
    if labelrank <= 2:
        return 3
    if labelrank <= 4:
        return 2
    return 1


def city_minzoom(scalerank: int) -> float:
    if scalerank <= 2:
        return 3.4
    if scalerank == 3:
        return 4.2
    if scalerank == 4:
        return 4.9
    if scalerank == 5:
        return 5.6
    if scalerank == 6:
        return 6.3
    return 7.0


def city_label_size(scalerank: int) -> int:
    if scalerank <= 2:
        return 3
    if scalerank <= 4:
        return 2
    return 1


def mountain_minzoom(scalerank: int) -> float:
    if scalerank <= 2:
        return 4.8
    if scalerank <= 3:
        return 5.4
    return 6.0


def mountain_label_size(scalerank: int) -> int:
    return 2 if scalerank <= 2 else 1


def lake_minzoom(scalerank: int) -> float:
    if scalerank <= 5:
        return 4.8
    if scalerank <= 7:
        return 5.6
    return 6.5


def river_minzoom(scalerank: int) -> float:
    if scalerank <= 4:
        return 5.0
    if scalerank <= 6:
        return 5.8
    return 6.5


# ----------------------------------------------------------------------
# Pure label builders (no Shapely required)
# ----------------------------------------------------------------------
def build_country_labels(
    features: Iterable[Mapping[str, Any]],
    bbox: tuple[float, float, float, float] = CLIP_BBOX,
) -> list[dict[str, Any]]:
    """Build country label candidates from admin_0 features in the bbox."""
    labels: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        name = _first_text(props.get("NAME_IT"), props.get("NAME"))
        lon = _as_float(props.get("LABEL_X"))
        lat = _as_float(props.get("LABEL_Y"))
        if not name or lon is None or lat is None:
            continue
        lon = round_coord(lon)
        lat = round_coord(lat)
        if not point_in_bbox(lon, lat, bbox):
            continue
        rank = _as_int(props.get("LABELRANK"), default=99)
        labels.append({
            "type": "country",
            "name": name,
            "lon": lon,
            "lat": lat,
            "minzoom": country_minzoom(rank),
            "maxzoom": 7,
            "rank": rank,
            "size": country_label_size(rank),
        })
    return labels


def build_city_labels(
    features: Iterable[Mapping[str, Any]],
    bbox: tuple[float, float, float, float] = CLIP_BBOX,
) -> list[dict[str, Any]]:
    """Build populated-place label candidates filtered by bbox and rank."""
    labels: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        source_name = _first_text(props.get("NAME"))
        lon = _as_float(props.get("LONGITUDE"))
        lat = _as_float(props.get("LATITUDE"))
        if not source_name or lon is None or lat is None:
            continue
        lon = round_coord(lon)
        lat = round_coord(lat)
        if not point_in_bbox(lon, lat, bbox):
            continue
        scalerank = _as_int(props.get("SCALERANK"), default=99)
        iso_a2 = _first_text(props.get("ISO_A2"))
        population = _as_float(props.get("POP_MAX")) or 0.0
        if not (
            scalerank <= 7
            or (iso_a2 == "IT" and population >= 50000)
        ):
            continue
        name = map_city_name(source_name, iso_a2)
        if not name:
            continue
        label = {
            "type": "city",
            "name": name,
            "lon": lon,
            "lat": lat,
            "minzoom": city_minzoom(scalerank),
            "maxzoom": 14,
            "rank": scalerank,
            "size": city_label_size(scalerank),
        }
        if name != source_name:
            label["source_name"] = source_name
        labels.append(label)
    return labels


def finalize_labels(
    candidates: Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Deduplicate, sort and assign stable per-type ids to labels.

    Duplicate keys are ``(type, name, rounded lon, rounded lat)``. Labels are
    ordered by the fixed type order, then name, lon and lat; ids are
    ``<type>-<n>`` with one-based counters after sorting.
    """
    type_order = {label_type: index
                  for index, label_type in enumerate(LABEL_TYPE_ORDER)}
    seen: set[tuple[str, str, float, float]] = set()
    cleaned: list[dict[str, Any]] = []
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            continue
        label_type = str(candidate.get("type", ""))
        if label_type not in type_order:
            continue
        name = str(candidate.get("name", ""))
        lon = round_coord(float(candidate["lon"]))
        lat = round_coord(float(candidate["lat"]))
        key = (label_type, name, lon, lat)
        if key in seen:
            continue
        seen.add(key)
        cleaned_label = {
            "type": label_type,
            "name": name,
            "lon": lon,
            "lat": lat,
            "minzoom": float(candidate["minzoom"]),
            "maxzoom": candidate["maxzoom"],
            "rank": int(candidate["rank"]),
            "size": int(candidate["size"]),
        }
        source_name = candidate.get("source_name")
        if isinstance(source_name, str) and source_name:
            cleaned_label["source_name"] = source_name
        cleaned.append(cleaned_label)
    cleaned.sort(
        key=lambda label: (
            type_order[label["type"]],
            label["name"],
            label["lon"],
            label["lat"],
        )
    )
    counters = {label_type: 0 for label_type in LABEL_TYPE_ORDER}
    finalized: list[dict[str, Any]] = []
    for label in cleaned:
        counters[label["type"]] += 1
        finalized_label = {
            "id": f"{label['type']}-{counters[label['type']]}",
            "type": label["type"],
            "name": label["name"],
            "lon": label["lon"],
            "lat": label["lat"],
            "minzoom": label["minzoom"],
            "maxzoom": label["maxzoom"],
            "rank": label["rank"],
            "size": label["size"],
        }
        if "source_name" in label:
            finalized_label["source_name"] = label["source_name"]
        finalized.append(finalized_label)
    return finalized


# ----------------------------------------------------------------------
# Optional Shapely helpers and geometry layers
# ----------------------------------------------------------------------
def _shapely() -> SimpleNamespace:
    """Import Shapely lazily and fail with a clear error when absent."""
    try:
        from shapely.geometry import MultiLineString, box, mapping, shape
        from shapely.ops import unary_union
    except ImportError as exc:
        raise BasemapError(
            "shapely is required to build the citizen basemap; install the "
            "optional 'geo' dependencies"
        ) from exc
    return SimpleNamespace(
        box=box,
        mapping=mapping,
        shape=shape,
        unary_union=unary_union,
        MultiLineString=MultiLineString,
    )


def _feature_shape(feature: Mapping[str, Any], shape_fn: Any) -> Any | None:
    geometry = feature.get("geometry")
    if not isinstance(geometry, Mapping):
        return None
    try:
        geom = shape_fn(geometry)
    except Exception:
        return None
    try:
        if geom is None or geom.is_empty or not geom.is_valid:
            return None
    except Exception:
        return None
    return geom


def _representative_point(geometry: Any) -> Any | None:
    try:
        point = geometry.representative_point()
    except Exception:
        try:
            point = geometry.centroid
        except Exception:
            return None
    try:
        if point is None or point.is_empty:
            return None
        if not (math.isfinite(point.x) and math.isfinite(point.y)):
            return None
    except Exception:
        return None
    return point


def _line_parts(geometry: Any) -> list[Any]:
    if geometry is None:
        return []
    try:
        if geometry.is_empty:
            return []
        geometry_type = geometry.geom_type
    except Exception:
        return []
    if geometry_type == "LineString":
        return [geometry]
    if geometry_type == "MultiLineString":
        return list(geometry.geoms)
    if geometry_type == "GeometryCollection":
        parts: list[Any] = []
        for part in geometry.geoms:
            parts.extend(_line_parts(part))
        return parts
    return []


def _clip_to_bbox(geometry: Any, bbox_geom: Any) -> Any | None:
    try:
        if not geometry.intersects(bbox_geom):
            return None
        clipped = geometry.intersection(bbox_geom)
    except Exception:
        return None
    try:
        if clipped.is_empty or not clipped.is_valid:
            return None
    except Exception:
        return None
    return clipped


def _build_countries(
    features: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    shapely = _shapely()
    bbox_geom = shapely.box(*CLIP_BBOX)
    output_features: list[dict[str, Any]] = []
    intersecting: list[Mapping[str, Any]] = []
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        geom = _feature_shape(feature, shapely.shape)
        if geom is None:
            continue
        clipped = _clip_to_bbox(geom, bbox_geom)
        if clipped is None:
            continue
        try:
            simplified = clipped.simplify(
                COUNTRY_TOLERANCE, preserve_topology=True)
        except Exception:
            continue
        if simplified.is_empty:
            continue
        rounded = round_geometry_coords(shapely.mapping(simplified))
        if rounded is None:
            continue
        name = _first_text(props.get("NAME_IT"), props.get("NAME"))
        iso = _first_text(props.get("ISO_A3"))
        labelrank = _as_int(props.get("LABELRANK"), default=99)
        output_features.append({
            "type": "Feature",
            "properties": {
                "name": name,
                "iso": iso,
                "labelrank": labelrank,
                "label_lon": _round_optional_float(props.get("LABEL_X")),
                "label_lat": _round_optional_float(props.get("LABEL_Y")),
            },
            "geometry": rounded,
        })
        intersecting.append(feature)
    output_features.sort(
        key=lambda item: (
            str(item["properties"]["iso"]),
            item["properties"]["name"],
        )
    )
    return output_features, build_country_labels(intersecting)


def _build_regions(
    features: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    shapely = _shapely()
    groups: dict[str, list[Any]] = {}
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        if not (
            props.get("adm0_a3") == "ITA" or props.get("iso_a2") == "IT"
        ):
            continue
        region = _first_text(props.get("region"))
        if not region:
            continue
        geom = _feature_shape(feature, shapely.shape)
        if geom is None:
            continue
        groups.setdefault(region, []).append(geom)
    output_features: list[dict[str, Any]] = []
    label_candidates: list[dict[str, Any]] = []
    for region in sorted(groups):
        try:
            merged = shapely.unary_union(groups[region])
        except Exception:
            continue
        try:
            if merged.is_empty or not merged.is_valid:
                continue
            simplified = merged.simplify(
                REGION_TOLERANCE, preserve_topology=True)
        except Exception:
            continue
        if simplified.is_empty:
            continue
        rounded = round_geometry_coords(shapely.mapping(simplified))
        if rounded is None:
            continue
        name = map_region_name(region)
        output_features.append({
            "type": "Feature",
            "properties": {"name": name, "iso": "IT"},
            "geometry": rounded,
        })
        point = _representative_point(merged)
        if point is not None:
            lon = round_coord(point.x)
            lat = round_coord(point.y)
            if point_in_bbox(lon, lat):
                label_candidates.append({
                    "type": "region",
                    "name": name,
                    "lon": lon,
                    "lat": lat,
                    "minzoom": 5.0,
                    "maxzoom": 9.5,
                    "rank": 1,
                    "size": 2,
                })
    output_features.sort(key=lambda item: item["properties"]["name"])
    return output_features, label_candidates


def _build_lakes(
    features: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    shapely = _shapely()
    bbox_geom = shapely.box(*CLIP_BBOX)
    output_features: list[dict[str, Any]] = []
    labels: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        geom = _feature_shape(feature, shapely.shape)
        if geom is None:
            continue
        clipped = _clip_to_bbox(geom, bbox_geom)
        if clipped is None:
            continue
        try:
            simplified = clipped.simplify(
                LAKE_TOLERANCE, preserve_topology=True)
        except Exception:
            continue
        if simplified.is_empty:
            continue
        rounded = round_geometry_coords(shapely.mapping(simplified))
        if rounded is None:
            continue
        name = _first_text(props.get("name_it"), props.get("name"))
        rank = _as_int(props.get("scalerank"), default=99)
        output_features.append({
            "type": "Feature",
            "properties": {"name": name, "scalerank": rank},
            "geometry": rounded,
        })
        if name:
            point = _representative_point(clipped)
            if point is not None:
                lon = round_coord(point.x)
                lat = round_coord(point.y)
                if point_in_bbox(lon, lat):
                    labels.append({
                        "type": "lake",
                        "name": name,
                        "lon": lon,
                        "lat": lat,
                        "minzoom": lake_minzoom(rank),
                        "maxzoom": 10,
                        "rank": rank,
                        "size": 1,
                    })
    output_features.sort(
        key=lambda item: (
            item["properties"]["name"],
            item["properties"]["scalerank"],
        )
    )
    return output_features, labels


def _build_rivers(
    features: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    shapely = _shapely()
    bbox_geom = shapely.box(*CLIP_BBOX)
    output_features: list[dict[str, Any]] = []
    labels: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        geom = _feature_shape(feature, shapely.shape)
        if geom is None:
            continue
        clipped = _clip_to_bbox(geom, bbox_geom)
        if clipped is None:
            continue
        parts = _line_parts(clipped)
        if not parts:
            continue
        try:
            line_geom = (
                parts[0]
                if len(parts) == 1
                else shapely.MultiLineString(parts)
            )
            simplified = line_geom.simplify(
                RIVER_TOLERANCE, preserve_topology=True)
        except Exception:
            continue
        if simplified.is_empty:
            continue
        rounded = round_geometry_coords(shapely.mapping(simplified))
        if rounded is None:
            continue
        name = _first_text(props.get("name"), props.get("name_en"))
        rank = _as_int(props.get("scalerank"), default=99)
        output_features.append({
            "type": "Feature",
            "properties": {"name": name, "scalerank": rank},
            "geometry": rounded,
        })
        if name:
            longest = max(parts, key=lambda part: part.length)
            try:
                midpoint = (
                    longest.interpolate(0.5, normalized=True)
                    if longest.length > 0
                    else None
                )
            except Exception:
                midpoint = None
            if midpoint is not None and not midpoint.is_empty:
                lon = round_coord(midpoint.x)
                lat = round_coord(midpoint.y)
                if point_in_bbox(lon, lat):
                    labels.append({
                        "type": "river",
                        "name": name,
                        "lon": lon,
                        "lat": lat,
                        "minzoom": river_minzoom(rank),
                        "maxzoom": 11,
                        "rank": rank,
                        "size": 1,
                    })
    output_features.sort(
        key=lambda item: (
            item["properties"]["name"],
            item["properties"]["scalerank"],
        )
    )
    return output_features, labels


def _build_mountain_labels(
    features: Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    shapely = _shapely()
    bbox_geom = shapely.box(*CLIP_BBOX)
    labels: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, Mapping):
            continue
        raw_props = feature.get("properties")
        props = raw_props if isinstance(raw_props, Mapping) else {}
        if props.get("FEATURECLA") not in MOUNTAIN_FEATURECLAS:
            continue
        name = _first_text(props.get("NAME_IT"), props.get("NAME"))
        if not name:
            continue
        geom = _feature_shape(feature, shapely.shape)
        if geom is None:
            continue
        clipped = _clip_to_bbox(geom, bbox_geom)
        if clipped is None:
            continue
        point = _representative_point(clipped)
        if point is None:
            continue
        lon = round_coord(point.x)
        lat = round_coord(point.y)
        if not point_in_bbox(lon, lat):
            continue
        rank = _as_int(props.get("SCALERANK"), default=99)
        labels.append({
            "type": "mountain",
            "name": name,
            "lon": lon,
            "lat": lat,
            "minzoom": mountain_minzoom(rank),
            "maxzoom": 8.5,
            "rank": rank,
            "size": mountain_label_size(rank),
        })
    return labels


# ----------------------------------------------------------------------
# Source loading, terrain and writing
# ----------------------------------------------------------------------
def _resolve_paths(
    source_dir: str | Path,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    source = Path(source_dir)
    if not source.is_dir():
        raise BasemapError(f"basemap source directory not found: {source}")
    output = Path(output_dir)
    basemap_dir = output / "basemap"
    source_resolved = source.resolve(strict=False)
    basemap_resolved = basemap_dir.resolve(strict=False)
    if (
        basemap_resolved == source_resolved
        or basemap_resolved.is_relative_to(source_resolved)
    ):
        raise BasemapError(
            "output_dir/basemap must not be inside the basemap source dir"
        )
    if output.exists() and not output.is_dir():
        raise BasemapError("output_dir exists and is not a directory")
    return source, basemap_dir


def _file_record(filename: str, raw: bytes) -> dict[str, Any]:
    return {
        "filename": filename,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
    }


def _open_regular_file(
    path: Path, label: str, max_bytes: int
) -> tuple[int, os.stat_result]:
    try:
        descriptor = os.open(path, _OPEN_FLAGS)
    except FileNotFoundError as error:
        raise BasemapError(f"{label} is missing") from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise BasemapError(
                f"{label} must be a regular file, not a symlink"
            ) from error
        raise BasemapError(f"{label} cannot be opened") from error
    try:
        info = os.fstat(descriptor)
    except OSError as error:
        os.close(descriptor)
        raise BasemapError(f"{label} cannot be inspected") from error
    if not stat.S_ISREG(info.st_mode):
        os.close(descriptor)
        raise BasemapError(f"{label} is not a regular file")
    if info.st_size <= 0:
        os.close(descriptor)
        raise BasemapError(f"{label} is empty")
    if info.st_size > max_bytes:
        os.close(descriptor)
        raise BasemapError(
            f"{label} exceeds the maximum size of {max_bytes} bytes"
        )
    return descriptor, info


def _read_regular_bytes(
    path: Path, label: str, max_bytes: int
) -> bytes:
    descriptor, info = _open_regular_file(path, label, max_bytes)
    try:
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            data = handle.read(max_bytes + 1)
        after = os.fstat(descriptor)
    except OSError as error:
        raise BasemapError(f"{label} cannot be read") from error
    finally:
        os.close(descriptor)
    if (
        len(data) != info.st_size
        or after.st_size != info.st_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise BasemapError(f"{label} changed while being read")
    if len(data) > max_bytes:
        raise BasemapError(
            f"{label} exceeds the maximum size of {max_bytes} bytes"
        )
    return data


def _load_pmtiles_sidecar(source_dir: Path) -> dict[str, Any]:
    path = source_dir / PMTILES_SIDECAR_FILE
    if not path.exists() and not path.is_symlink():
        return {}
    raw = _read_regular_bytes(
        path, PMTILES_SIDECAR_FILE, MAX_PMTILES_SIDECAR_BYTES
    )
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise BasemapError(
            f"{PMTILES_SIDECAR_FILE} is not valid JSON: {error}"
        ) from error
    if not isinstance(document, dict):
        raise BasemapError(
            f"{PMTILES_SIDECAR_FILE} must contain a JSON object"
        )
    return document


def _validate_pmtiles_sidecar(document: Mapping[str, Any]) -> None:
    if "sha256" in document:
        value = document["sha256"]
        if not isinstance(value, str) or _SHA256_HEX.fullmatch(value) is None:
            raise BasemapError(
                f"{PMTILES_SIDECAR_FILE} sha256 must be a 64-char hex digest"
            )
    if "bytes" in document:
        value = document["bytes"]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise BasemapError(
                f"{PMTILES_SIDECAR_FILE} bytes must be a non-negative integer"
            )
    for key in (
        "filename",
        "source",
        "source_url",
        "build_date",
        "license",
        "attribution",
    ):
        if key in document:
            value = document[key]
            if value is not None and not isinstance(value, str):
                raise BasemapError(
                    f"{PMTILES_SIDECAR_FILE} {key} must be a string or null"
                )
    if "bbox" in document and document["bbox"] is not None:
        bbox = document["bbox"]
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            raise BasemapError(
                f"{PMTILES_SIDECAR_FILE} bbox must be four numbers"
            )
        for coordinate in bbox:
            if (
                isinstance(coordinate, bool)
                or not isinstance(coordinate, (int, float))
                or not math.isfinite(float(coordinate))
            ):
                raise BasemapError(
                    f"{PMTILES_SIDECAR_FILE} bbox must be four finite numbers"
                )
    if "maxzoom" in document and document["maxzoom"] is not None:
        value = document["maxzoom"]
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or not 0 <= value <= 24
        ):
            raise BasemapError(
                f"{PMTILES_SIDECAR_FILE} maxzoom must be an integer 0-24"
            )


def _prepare_pmtiles(source_dir: Path) -> dict[str, Any] | None:
    """Validate and hash optional ``italy.pmtiles`` without keeping bytes."""
    path = source_dir / PMTILES_FILE
    if not path.exists() and not path.is_symlink():
        return None
    descriptor, info = _open_regular_file(
        path, PMTILES_FILE, MAX_PMTILES_BYTES
    )
    try:
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            magic = handle.read(7)
            if magic != b"PMTiles":
                raise BasemapError(
                    f"{PMTILES_FILE} is not a PMTiles archive "
                    "(invalid magic bytes)"
                )
            handle.seek(0)
            digest = hashlib.sha256()
            total = 0
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
                total += len(chunk)
        after = os.fstat(descriptor)
    except BasemapError:
        raise
    except OSError as error:
        raise BasemapError(f"{PMTILES_FILE} cannot be read") from error
    finally:
        os.close(descriptor)
    if (
        total != info.st_size
        or after.st_size != info.st_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise BasemapError(f"{PMTILES_FILE} changed while being read")
    digest_hex = digest.hexdigest()
    sidecar = _load_pmtiles_sidecar(source_dir)
    _validate_pmtiles_sidecar(sidecar)
    if "sha256" in sidecar and sidecar["sha256"].lower() != digest_hex:
        raise BasemapError(
            f"{PMTILES_SIDECAR_FILE} sha256 does not match {PMTILES_FILE}"
        )
    if "bytes" in sidecar and sidecar["bytes"] != info.st_size:
        raise BasemapError(
            f"{PMTILES_SIDECAR_FILE} bytes does not match {PMTILES_FILE}"
        )
    metadata: dict[str, Any] = {
        "filename": PMTILES_FILE,
        "bytes": int(info.st_size),
        "sha256": digest_hex,
        "source": PMTILES_SOURCE,
        "source_url": None,
        "build_date": None,
        "bbox": None,
        "maxzoom": None,
        "license": PMTILES_LICENSE,
        "attribution": PMTILES_ATTRIBUTION,
    }
    for key in sorted(sidecar):
        if key in {"filename", "bytes", "sha256"}:
            continue
        metadata[key] = sidecar[key]
    for key, default in (
        ("source", PMTILES_SOURCE),
        ("attribution", PMTILES_ATTRIBUTION),
        ("license", PMTILES_LICENSE),
    ):
        value = metadata.get(key)
        if not isinstance(value, str) or not value.strip():
            metadata[key] = default
    metadata["filename"] = PMTILES_FILE
    metadata["bytes"] = int(info.st_size)
    metadata["sha256"] = digest_hex
    return metadata


def _copy_pmtiles_atomic(
    source_dir: Path, destination: Path, metadata: Mapping[str, Any]
) -> None:
    path = source_dir / PMTILES_FILE
    descriptor, info = _open_regular_file(
        path, PMTILES_FILE, MAX_PMTILES_BYTES
    )
    temporary: Path | None = None
    try:
        if int(info.st_size) != int(metadata["bytes"]):
            raise BasemapError(
                f"{PMTILES_FILE} changed after verification"
            )
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            if handle.read(7) != b"PMTiles":
                raise BasemapError(
                    f"{PMTILES_FILE} is not a PMTiles archive "
                    "(invalid magic bytes)"
                )
            handle.seek(0)
            destination.parent.mkdir(parents=True, exist_ok=True)
            temp_descriptor, temp_name = tempfile.mkstemp(
                dir=destination.parent,
                prefix=f".{destination.name}.",
                suffix=".tmp",
            )
            temporary = Path(temp_name)
            digest = hashlib.sha256()
            total = 0
            try:
                with os.fdopen(temp_descriptor, "wb") as target:
                    temp_descriptor = -1
                    while True:
                        chunk = handle.read(1024 * 1024)
                        if not chunk:
                            break
                        target.write(chunk)
                        digest.update(chunk)
                        total += len(chunk)
                    target.flush()
                    os.fsync(target.fileno())
            finally:
                if temp_descriptor >= 0:
                    os.close(temp_descriptor)
            after = os.fstat(descriptor)
            if (
                total != info.st_size
                or after.st_size != info.st_size
                or after.st_mtime_ns != info.st_mtime_ns
                or after.st_ino != info.st_ino
            ):
                raise BasemapError(
                    f"{PMTILES_FILE} changed while being copied"
                )
            if digest.hexdigest() != metadata["sha256"]:
                raise BasemapError(
                    f"{PMTILES_FILE} hash changed during copy"
                )
            os.replace(temporary, destination)
            temporary = None
    except BasemapError:
        raise
    except OSError as error:
        raise BasemapError(f"{PMTILES_FILE} could not be copied") from error
    finally:
        os.close(descriptor)
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _load_geojson_features(
    source_dir: Path,
    filename: str,
    records: dict[str, dict[str, Any]],
) -> list[Any]:
    path = source_dir / filename
    if not path.is_file():
        raise BasemapError(f"missing required basemap source file: {filename}")
    raw = path.read_bytes()
    records[filename] = _file_record(filename, raw)
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BasemapError(
            f"invalid JSON in basemap source file {filename}: {exc}"
        ) from exc
    if not isinstance(document, dict) or not isinstance(
        document.get("features"), list
    ):
        raise BasemapError(
            f"basemap source file {filename} is not a GeoJSON FeatureCollection"
        )
    return document["features"]


def _prepare_terrain(
    source_dir: Path,
    records: dict[str, dict[str, Any]],
) -> bytes:
    prepared = source_dir / TERRAIN_FILE
    if prepared.is_file():
        raw = prepared.read_bytes()
        if len(raw) < 3 or not raw.startswith(b"\xff\xd8\xff"):
            raise BasemapError(
                "terrain.jpg is empty or is not a JPEG image")
        records[TERRAIN_FILE] = _file_record(TERRAIN_FILE, raw)
        return raw
    tiff_path = source_dir / TERRAIN_TIFF
    if not tiff_path.is_file():
        raise BasemapError(
            "terrain.jpg is missing and the fallback TIFF "
            f"{TERRAIN_TIFF} is unavailable"
        )
    try:
        from PIL import Image, ImageEnhance
    except ImportError as exc:
        raise BasemapError(
            "terrain.jpg is missing and Pillow is not installed; cannot "
            "regenerate the terrain image from the TIFF fallback"
        ) from exc
    raw_tiff = tiff_path.read_bytes()
    records[TERRAIN_TIFF] = _file_record(TERRAIN_TIFF, raw_tiff)
    try:
        Image.MAX_IMAGE_PIXELS = None
        with Image.open(io.BytesIO(raw_tiff)) as source_image:
            left, top, right, bottom = _terrain_crop_pixels(
                source_dir, source_image.size)
            cropped = source_image.crop((left, top, right, bottom))
            image = cropped.convert("RGB")
        resampling = getattr(
            getattr(Image, "Resampling", Image), "LANCZOS", 1)
        image = image.resize((TERRAIN_WIDTH, image.height), resampling)
        image = ImageEnhance.Color(image).enhance(0.42)
        image = ImageEnhance.Contrast(image).enhance(0.92)
        image = ImageEnhance.Brightness(image).enhance(1.08)
        tint = Image.new("RGB", image.size, (232, 239, 236))
        image = Image.blend(image, tint, 0.32)
        image = _warp_terrain_to_mercator(image)
    except BasemapError:
        raise
    except Exception as exc:
        raise BasemapError(
            f"cannot regenerate terrain.jpg from {TERRAIN_TIFF}: {exc}"
        ) from exc
    data = b""
    for quality in range(TERRAIN_JPEG_QUALITY, 59, -5):
        buffer = io.BytesIO()
        image.save(
            buffer,
            format="JPEG",
            quality=quality,
            optimize=True,
            progressive=True,
        )
        data = buffer.getvalue()
        if len(data) <= 500 * 1024 or quality <= 60:
            return data
    return data


def _mercator_y(latitude: float) -> float:
    return math.log(
        math.tan(math.pi / 4.0 + math.radians(latitude) / 2.0)
    )


def _warp_terrain_to_mercator(image: Any) -> Any:
    """Warp an equirectangular crop of BOUNDS to linear Web Mercator rows.

    MapLibre image sources interpolate texture rows linearly in Web Mercator,
    so the source raster must be warped by latitude before serving.
    """
    from PIL import Image  # type: ignore

    west, south, east, north = BOUNDS
    source_width, source_height = image.size
    latitude_span = north - south
    degrees_per_row = latitude_span / source_height
    m_top = _mercator_y(north)
    m_bottom = _mercator_y(south)
    output = Image.new("RGB", (TERRAIN_WIDTH, TERRAIN_HEIGHT))
    for row in range(TERRAIN_HEIGHT):
        fraction = (row + 0.5) / TERRAIN_HEIGHT
        mercator = m_top - fraction * (m_top - m_bottom)
        latitude = math.degrees(
            2.0 * math.atan(math.exp(mercator)) - math.pi / 2.0
        )
        source_row = (north - latitude) / degrees_per_row - 0.5
        lower = int(math.floor(source_row))
        weight = source_row - lower
        lower = max(0, min(source_height - 1, lower))
        upper = max(0, min(source_height - 1, lower + 1))
        lower_strip = image.crop((0, lower, source_width, lower + 1))
        if upper != lower and weight > 0:
            upper_strip = image.crop((0, upper, source_width, upper + 1))
            lower_strip = Image.blend(lower_strip, upper_strip, weight)
        output.paste(lower_strip, (0, row))
    return output


def _terrain_crop_pixels(
    source_dir: Path,
    image_size: tuple[int, int],
) -> tuple[int, int, int, int]:
    world_file = source_dir / TERRAIN_TIFF_WORLD_FILE
    x_origin = -180.0
    y_origin = 90.0
    pixel_x = 360.0 / image_size[0]
    pixel_y = -180.0 / image_size[1]
    if world_file.is_file():
        try:
            values = [
                float(line.strip())
                for line in world_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            if len(values) >= 6 and values[0] > 0 and values[3] < 0:
                pixel_x, _, _, pixel_y, x_origin, y_origin = values[:6]
        except (OSError, UnicodeDecodeError, ValueError):
            pass
    west, south, east, north = BOUNDS
    left = int(round((west - x_origin) / pixel_x))
    right = int(round((east - x_origin) / pixel_x))
    top = int(round((north - y_origin) / pixel_y))
    bottom = int(round((south - y_origin) / pixel_y))
    width, height = image_size
    left = max(0, min(width, left))
    right = max(0, min(width, right))
    top = max(0, min(height, top))
    bottom = max(0, min(height, bottom))
    if right <= left or bottom <= top:
        raise BasemapError("terrain TIFF world file gives an empty crop")
    return left, top, right, bottom


def build_basemap(
    source_dir: str | Path,
    output_dir: str | Path,
) -> dict[str, Any]:
    """Build the deterministic local Natural Earth basemap assets.

    Reads only ``source_dir`` and writes the seven Natural Earth basemap
    files under ``output_dir/basemap/`` plus, when present in ``source_dir``,
    a validated copy of ``italy.pmtiles``. Returns a summary with bounds,
    attribution, output file sizes/hashes and feature/label counts.
    """
    source, basemap_dir = _resolve_paths(source_dir, output_dir)
    _shapely()
    pmtiles_metadata = _prepare_pmtiles(source)

    records: dict[str, dict[str, Any]] = {}
    countries_source = _load_geojson_features(
        source, COUNTRY_SOURCE, records)
    places_source = _load_geojson_features(
        source, PLACES_SOURCE, records)
    geography_source = _load_geojson_features(
        source, GEOGRAPHY_REGIONS_SOURCE, records)
    admin1_source = _load_geojson_features(
        source, ADMIN1_SOURCE, records)
    lakes_source = _load_geojson_features(
        source, LAKES_SOURCE, records)
    rivers_source = _load_geojson_features(
        source, RIVERS_SOURCE, records)
    terrain_bytes = _prepare_terrain(source, records)

    country_features, country_labels = _build_countries(countries_source)
    region_features, region_labels = _build_regions(admin1_source)
    lake_features, lake_labels = _build_lakes(lakes_source)
    river_features, river_labels = _build_rivers(rivers_source)
    city_labels = build_city_labels(places_source)
    mountain_labels = _build_mountain_labels(geography_source)

    labels = finalize_labels(
        country_labels
        + region_labels
        + city_labels
        + mountain_labels
        + lake_labels
        + river_labels
    )

    sources_document = {
        "bounds": BOUNDS_LIST,
        "attribution": ATTRIBUTION,
        "generated_by": GENERATED_BY,
        "sources": [records[name] for name in sorted(records)],
        "terrain": {
            "projection": TERRAIN_PROJECTION,
            "lonlat_bounds": BOUNDS_LIST,
            "pixel_size": [TERRAIN_WIDTH, TERRAIN_HEIGHT],
        },
    }
    if pmtiles_metadata is not None:
        sources_document["pmtiles"] = dict(pmtiles_metadata)

    outputs: dict[str, bytes] = {
        TERRAIN_FILE: terrain_bytes,
        "countries.geojson": canonical_json_bytes({
            "type": "FeatureCollection",
            "features": country_features,
        }),
        "italy_regions.geojson": canonical_json_bytes({
            "type": "FeatureCollection",
            "features": region_features,
        }),
        "lakes.geojson": canonical_json_bytes({
            "type": "FeatureCollection",
            "features": lake_features,
        }),
        "rivers.geojson": canonical_json_bytes({
            "type": "FeatureCollection",
            "features": river_features,
        }),
        "labels.json": canonical_json_bytes(labels),
        "sources.json": canonical_json_bytes(sources_document),
    }

    basemap_dir.mkdir(parents=True, exist_ok=True)
    if pmtiles_metadata is not None:
        _copy_pmtiles_atomic(
            source, basemap_dir / PMTILES_FILE, pmtiles_metadata
        )
    for filename in sorted(outputs):
        (basemap_dir / filename).write_bytes(outputs[filename])

    label_counts = {
        label_type: sum(1 for label in labels
                        if label["type"] == label_type)
        for label_type in LABEL_TYPE_ORDER
    }
    summary_files = {
        filename: {
            "bytes": len(outputs[filename]),
            "sha256": hashlib.sha256(outputs[filename]).hexdigest(),
        }
        for filename in sorted(outputs)
    }
    if pmtiles_metadata is not None:
        summary_files[PMTILES_FILE] = {
            "bytes": int(pmtiles_metadata["bytes"]),
            "sha256": pmtiles_metadata["sha256"],
        }
    summary: dict[str, Any] = {
        "bounds": list(BOUNDS_LIST),
        "attribution": ATTRIBUTION,
        "files": summary_files,
        "counts": {
            "countries": len(country_features),
            "regions": len(region_features),
            "lakes": len(lake_features),
            "rivers": len(river_features),
            "labels": label_counts,
            "labels_total": len(labels),
        },
    }
    if pmtiles_metadata is not None:
        summary["pmtiles"] = dict(pmtiles_metadata)
    return summary
