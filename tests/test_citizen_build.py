import copy
import math
import re

import pytest

from edh.citizen_build import (
    AIR_VARIABLE_KEYS,
    BASE_SOURCES,
    CATEGORIES,
    CURATED_SUBSTANCES,
    LAND_CLASSES,
    STATION_TYPE_CLASSES,
    STATION_VARIABLE_CLASSES,
    TERM_ALLOWED_FIELDS,
    V2_CATEGORIES,
    V2_COUNT_INT_FIELDS,
    V2_GLOBAL_LIMITATIONS,
    V2_NEW_LAYER_ORDER,
    WASTE_CLASSES,
    CitizenBuildError,
    _guard_output_dir,
    assemble_municipality_projection,
    build_municipalities_geojson,
    build_meta,
    build_stations_projection,
    build_terms_projection,
    canonical_json_bytes,
    parse_decimal_dot,
    summarize_atlas,
    validate_counts,
)

REAL_COUNTS = {
    "municipalities": 7896,
    "valid_geometries": 7892,
    "invalid_geometries": 4,
    "invalid_geometry_municipalities": [
        {"code": "072037", "name": "Rutigliano"},
        {"code": "072040", "name": "Sannicandro di Bari"},
        {"code": "081019", "name": "Santa Ninfa"},
        {"code": "087009", "name": "Bronte"},
    ],
    "land_rows": 7896,
    "land_rows_matched_to_boundary": 7896,
    "land_rows_unmatched_to_boundary": 0,
    "waste_direct": 7762,
    "waste_referral": 114,
    "waste_aggregate": 20,
    "waste_footer": 1,
    "waste_unknown": 1,
    "waste_direct_matched_to_boundary": 7384,
    "waste_direct_unmatched_to_boundary": 378,
    "waste_referral_matched_to_boundary": 114,
    "waste_referral_unmatched_to_boundary": 0,
    "municipalities_without_waste_record": 398,
    "stations": 744,
    "station_grid_rows": 2988648,
    "station_days": 4017,
    "station_support_rows": 42408,
    "station_mean_variable_rows": 5952,
    "station_support_columns": 57,
    "station_climate_columns": 9,
    "stations_with_any_aq": 744,
    "stations_with_aq_by_variable": {
        "no2": 709,
        "pm10": 648,
        "pm25": 351,
        "o3": 401,
        "co": 268,
        "so2": 273,
        "nh3": 1,
        "no": 336,
    },
    "terms": 2352,
    "terms_by_contract": {
        "arpav_river_pesticides": 102,
        "eea_air_quality": 7,
        "efsa_pesticides": 904,
        "fvg_groundwater": 1339,
    },
    "terms_by_domain": {"air": 7, "food": 904, "water": 1441},
    "atlas_datasets": 127,
}


# ----------------------------------------------------------------------
# Number parsing and deterministic serialization
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10.554", 10.554),
        ("0", 0.0),
        ("0.000", 0.0),
        (" 12.5 ", 12.5),
        (".5", 0.5),
        ("1.", 1.0),
        ("-0.25", -0.25),
        (5, 5.0),
        (0, 0.0),
    ],
)
def test_parse_decimal_dot_accepts_dot_decimals(raw, expected):
    value = parse_decimal_dot(raw)
    assert value == expected
    if expected == 0.0:
        assert value == 0.0 and value is not None


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "",
        "   ",
        "abc",
        "1,5",
        "1.234,56",
        "NaN",
        "Infinity",
        "1e3",
        "12 34",
        True,
        float("nan"),
        float("inf"),
        float("-inf"),
        [],
    ],
)
def test_parse_decimal_dot_rejects_non_dot_or_non_finite(raw):
    assert parse_decimal_dot(raw) is None


def test_canonical_json_is_sorted_utf8_and_rejects_nan():
    first = canonical_json_bytes({
        "b": 1,
        "a": {"z": 2, "é": "ità"},
    })
    second = canonical_json_bytes({
        "a": {"é": "ità", "z": 2},
        "b": 1,
    })
    assert first == second
    assert first.decode("utf-8") == '{"a":{"z":2,"é":"ità"},"b":1}'
    with pytest.raises(ValueError):
        canonical_json_bytes({"x": float("nan")})
    with pytest.raises(ValueError):
        canonical_json_bytes({"x": float("inf")})


# ----------------------------------------------------------------------
# Classes and curated substances
# ----------------------------------------------------------------------
def test_visualization_classes_breaks_labels_and_distinct_colors():
    expected = (
        (LAND_CLASSES, [(0, 2), (2, 5), (5, 10), (10, 20), (20, 35),
                        (35, 55), (55, 100)]),
        (WASTE_CLASSES, [(0, 250), (250, 1000), (1000, 3000),
                         (3000, 8000), (8000, 20000), (20000, 60000),
                         (60000, None)]),
        (STATION_VARIABLE_CLASSES, [(0, 0), (1, 500), (501, 1500),
                                    (1501, 3000), (3001, None)]),
    )
    for classes, breaks in expected:
        assert len(classes) == len(breaks)
        colors = [item["color"] for item in classes]
        assert len(set(colors)) == len(colors)
        for item, (minimum, maximum) in zip(classes, breaks):
            assert set(item) == {"min", "max", "label", "color"}
            assert item["min"] == minimum
            assert item["max"] == maximum
            assert isinstance(item["label"], str) and item["label"]
            assert re.fullmatch(r"#[0-9a-fA-F]{6}", item["color"])

    assert [item["value"] for item in STATION_TYPE_CLASSES] == [
        "background", "traffic", "industrial",
    ]
    assert [item["label"] for item in STATION_TYPE_CLASSES] == [
        "Background", "Traffico", "Industriale",
    ]
    station_colors = [item["color"] for item in STATION_TYPE_CLASSES]
    assert len(set(station_colors)) == 3


def test_curated_substances_cover_required_entries_and_fields():
    by_id = {item["id"]: item for item in CURATED_SUBSTANCES}
    required = {
        "no2", "pm10", "pm25", "o3", "co", "so2", "nh3", "no",
        "arsenico", "piombo", "mercurio", "pfas", "pesticidi",
    }
    assert required <= set(by_id)
    assert len(by_id) == len(CURATED_SUBSTANCES)
    base_fields = (
        "id", "label", "name", "kind", "grins_variable", "station_property",
        "terms_notation", "available_geographic",
    )
    for item in CURATED_SUBSTANCES:
        for field in base_fields:
            assert field in item

    no2 = by_id["no2"]
    assert no2["label"] == "NO₂"
    assert no2["grins_variable"] == "NO2"
    assert no2["station_property"] == "var_no2"
    assert no2["terms_notation"] == "NO2"
    assert no2["available_geographic"] == "station_variables"

    pm25 = by_id["pm25"]
    assert pm25["label"] == "PM2.5"
    assert pm25["grins_variable"] == "PM2.5"
    assert pm25["station_property"] == "var_pm25"
    assert pm25["terms_notation"] == "PM2.5"

    nh3 = by_id["nh3"]
    assert nh3["label"] == "NH₃"
    assert nh3["grins_variable"] == "NH3"
    assert nh3["station_property"] == "var_nh3"
    assert nh3["terms_notation"] is None

    assert by_id["arsenico"]["terms_match"] == ["arsen"]
    assert by_id["piombo"]["terms_match"] == ["piomb"]
    assert by_id["mercurio"]["terms_match"] == ["mercur"]
    assert by_id["pfas"]["terms_match"] == ["perfluor", "pfoa", "pfos"]
    assert by_id["pesticidi"]["terms_contracts"] == [
        "efsa_pesticides", "arpav_river_pesticides",
    ]
    for key in ("no2", "pm10", "pm25", "o3", "co", "so2", "nh3", "no"):
        assert by_id[key]["available_geographic"] == "station_variables"
    for key in ("arsenico", "piombo", "mercurio", "pfas", "pesticidi"):
        assert by_id[key]["available_geographic"] is None
        assert by_id[key]["grins_variable"] is None
        assert by_id[key]["station_property"] is None
        assert by_id[key]["terms_notation"] is None


# ----------------------------------------------------------------------
# Municipality, station, terms and atlas projections
# ----------------------------------------------------------------------
def _boundary(code, name, status="valid", geometry=b"wkb"):
    return {
        "pro_com_t": code,
        "name": name,
        "boundary_vintage": "2026-01-01",
        "geometry_status": status,
        "geometry": geometry,
    }


def test_municipality_projection_lexical_mapping_and_referral_withholding():
    boundaries = [
        _boundary("001001", "Alpha"),
        _boundary("001002", "Beta"),
        _boundary("001003", "Gamma", status="invalid_geometry", geometry=None),
        _boundary("001004", "Delta"),
    ]
    land_rows = [
        {"pro_com": "1001", "pct_raw_lexeme": "10.5",
         "area_raw_lexeme": "123.45"},
        {"pro_com": "1002", "pct_raw_lexeme": "0",
         "area_raw_lexeme": "0.0"},
        {"pro_com": "1003", "pct_raw_lexeme": "5",
         "area_raw_lexeme": "10"},
    ]
    direct_rows = [
        {
            "candidate_municipality_code": "001001",
            "regione_raw": "Regione A",
            "popolazione_value": "1000",
            "totale_ru_t_value": "0",
        },
        {
            "candidate_municipality_code": "001004",
            "regione_raw": "Regione D",
            "popolazione_value": "500",
            "totale_ru_t_value": "12.75",
        },
        {
            "candidate_municipality_code": "999999",
            "regione_raw": "Regione X",
            "popolazione_value": "1",
            "totale_ru_t_value": "5",
        },
    ]
    # Referral rows intentionally carry numeric keys to prove they are never
    # read into station/municipality properties.
    referral_rows = [
        {
            "candidate_municipality_code": "001002",
            "regione_raw": "Regione B",
            "popolazione_value": "999",
            "totale_ru_t_value": "888",
        },
    ]
    projection = assemble_municipality_projection(
        boundaries, land_rows, direct_rows, referral_rows
    )
    rows = projection["rows"]
    assert [row["code"] for row in rows] == ["001001", "001002", "001004"]
    assert projection["invalid_municipalities"] == [
        {"code": "001003", "name": "Gamma"}
    ]
    assert projection["counts"] == {
        "municipalities": 4,
        "valid_geometries": 3,
        "invalid_geometries": 1,
        "invalid_geometry_municipalities": [
            {"code": "001003", "name": "Gamma"}
        ],
        "land_rows": 3,
        "land_rows_matched_to_boundary": 3,
        "land_rows_unmatched_to_boundary": 0,
        "waste_direct_matched_to_boundary": 2,
        "waste_direct_unmatched_to_boundary": 1,
        "waste_referral_matched_to_boundary": 1,
        "waste_referral_unmatched_to_boundary": 0,
        "municipalities_without_waste_record": 1,
    }

    alpha = rows[0]["properties"]
    assert set(alpha) == {
        "code", "name", "boundary_vintage", "geometry_status", "land_pct",
        "land_area_ha", "land_row_present", "waste_scope", "waste_total",
        "waste_population", "waste_region",
    }
    assert alpha["geometry_status"] == "valid"
    assert alpha["land_pct"] == 10.5
    assert alpha["land_area_ha"] == 123.45
    assert alpha["land_row_present"] is True
    assert alpha["waste_scope"] == "direct"
    assert alpha["waste_total"] == 0.0
    assert alpha["waste_population"] == 1000.0
    assert alpha["waste_region"] == "Regione A"

    beta = rows[1]["properties"]
    assert beta["land_pct"] == 0.0
    assert beta["land_row_present"] is True
    assert beta["waste_scope"] == "referral"
    assert beta["waste_total"] is None
    assert beta["waste_population"] is None
    assert beta["waste_region"] == "Regione B"

    delta = rows[2]["properties"]
    assert delta["land_pct"] is None
    assert delta["land_area_ha"] is None
    assert delta["land_row_present"] is False
    assert delta["waste_scope"] == "direct"
    assert delta["waste_total"] == 12.75
    assert delta["waste_population"] == 500.0

    # The referral numeric tokens must not survive anywhere in the output.
    encoded = canonical_json_bytes([row["properties"] for row in rows])
    assert b"888" not in encoded
    assert b"999" not in encoded


def test_municipality_projection_rejects_conflicts_and_bad_inputs():
    boundary = [_boundary("001001", "Alpha")]
    with pytest.raises(CitizenBuildError, match="direct and referral"):
        assemble_municipality_projection(
            boundary,
            [],
            [{"candidate_municipality_code": "001001",
              "regione_raw": "A", "popolazione_value": "1",
              "totale_ru_t_value": "1"}],
            [{"candidate_municipality_code": "001001",
              "regione_raw": "A"}],
        )
    with pytest.raises(CitizenBuildError, match="multiple rows"):
        assemble_municipality_projection(
            boundary,
            [
                {"pro_com": "1001", "pct_raw_lexeme": "1",
                 "area_raw_lexeme": "1"},
                {"pro_com": "001001", "pct_raw_lexeme": "2",
                 "area_raw_lexeme": "2"},
            ],
            [],
            [],
        )
    with pytest.raises(CitizenBuildError, match="WKB"):
        assemble_municipality_projection(
            [_boundary("001001", "Alpha", geometry=None)], [], [], []
        )


def _station(code, longitude, latitude, **overrides):
    row = {
        "station_code": code,
        "longitude": longitude,
        "latitude": latitude,
        "altitude_raw": "10",
        "altitude_status": "parsed",
        "station_type_raw": "background",
        "station_area_raw": "urban",
        "coordinate_status": "valid",
        "registry_municipality_code": "001001",
        "registry_municipality_name": "Alpha",
    }
    row.update(overrides)
    return row


def _support(code, pollutant, column, finite, **overrides):
    row = {
        "station_code": code,
        "source_column": column,
        "pollutant_or_parameter": pollutant,
        "grid_slots": 100,
        "raw_missing_tokens": 100 - finite,
        "finite_parse_values": finite,
        "finite_zero_values": 0,
        "documented_units": "µg/m³",
        "units_status": "documented",
        "eligibility_status": "withheld_pending_reviewed_rule",
    }
    row.update(overrides)
    return row


def test_station_projection_zero_vs_missing_and_withheld_values():
    stations = [
        _station("S2", 11.0, 45.0),
        _station("S1", 10.5, 44.2),
        _station("S3", 12.0, 46.0),
    ]
    support = [
        _support("S1", "NO2", "AQ_mean_NO2", 0),
        _support("S1", "CO", "AQ_mean_CO", 25,
                 documented_units=None, units_status="documented_conflict"),
        _support("S2", "PM10", "AQ_mean_PM10", 5),
    ]
    projection = build_stations_projection(stations, support)
    features = projection["geojson"]["features"]
    assert [item["properties"]["code"] for item in features] == [
        "S1", "S2", "S3",
    ]
    assert projection["geojson"]["type"] == "FeatureCollection"
    assert projection["counts"] == {
        "stations_with_any_aq": 2,
        "stations_with_aq_by_variable": {
            "no2": 0, "pm10": 1, "pm25": 0, "o3": 0,
            "co": 1, "so2": 0, "nh3": 0, "no": 0,
        },
        "station_mean_variable_rows": 3,
    }

    s1 = features[0]
    assert s1["geometry"] == {
        "type": "Point", "coordinates": [10.5, 44.2],
    }
    s1_props = s1["properties"]
    assert set(s1_props) == {
        "code", "municipality", "municipality_code", "station_type",
        "station_area", "altitude_raw", "altitude_status",
        "coordinate_status", "variable_count", "var_no2", "var_pm10",
        "var_pm25", "var_o3", "var_co", "var_so2", "var_nh3", "var_no",
        "variables",
    }
    assert s1_props["variable_count"] == 2
    assert s1_props["var_no2"] == 0
    assert s1_props["var_co"] == 25
    assert s1_props["var_pm10"] is None
    assert s1_props["var_pm25"] is None
    assert set(s1_props["variables"]) == {"no2", "co"}
    no2 = s1_props["variables"]["no2"]
    assert set(no2) == {
        "source_column", "grid_slots", "finite", "raw_missing_tokens",
        "finite_zero_values", "unit", "units_status", "eligibility_status",
    }
    assert no2 == {
        "source_column": "AQ_mean_NO2",
        "grid_slots": 100,
        "finite": 0,
        "raw_missing_tokens": 100,
        "finite_zero_values": 0,
        "unit": "µg/m³",
        "units_status": "documented",
        "eligibility_status": "withheld_pending_reviewed_rule",
    }
    assert "eligible_values" not in no2
    assert s1_props["variables"]["co"]["unit"] is None
    assert s1_props["variables"]["co"]["units_status"] == (
        "documented_conflict"
    )

    s2_props = features[1]["properties"]
    assert s2_props["variable_count"] == 1
    assert s2_props["var_pm10"] == 5
    assert s2_props["var_no2"] is None
    assert set(s2_props["variables"]) == {"pm10"}

    s3_props = features[2]["properties"]
    assert s3_props["variable_count"] == 0
    assert s3_props["variables"] == {}
    for key in AIR_VARIABLE_KEYS:
        assert s3_props[f"var_{key}"] is None


def test_station_projection_rejects_invalid_support_and_coordinates():
    base_station = [_station("S1", 10.5, 44.2)]
    with pytest.raises(CitizenBuildError, match="pollutant"):
        build_stations_projection(
            base_station,
            [_support("S1", "BENZENE", "AQ_mean_C6H6", 3)],
        )
    with pytest.raises(CitizenBuildError, match="coordinate"):
        build_stations_projection(
            [_station("S1", 10.5, 44.2, coordinate_status="invalid")],
            [],
        )
    with pytest.raises(CitizenBuildError, match="station_code"):
        build_stations_projection(
            [_station("S1", 1.0, 2.0), _station("S1", 3.0, 4.0)],
            [],
        )
    with pytest.raises(CitizenBuildError, match="repeats"):
        build_stations_projection(
            base_station,
            [
                _support("S1", "NO2", "AQ_mean_NO2", 1),
                _support("S1", "NO2", "AQ_mean_NO2_alt", 2),
            ],
        )
    with pytest.raises(CitizenBuildError, match="absent"):
        build_stations_projection(
            base_station,
            [_support("OTHER", "NO2", "AQ_mean_NO2", 1)],
        )


def test_terms_projection_allowlist_order_and_verbatim_tokens():
    rows = [
        {
            "term_id": "t3",
            "raw_token": "  Piombo  ",
            "source_contract": "fvg_groundwater",
            "dataset_id": "ds-fvg",
            "publisher": "ARPA FVG",
            "domain": "water",
            "matrix": "groundwater",
            "role": "reported_parameter",
            "release": "2026-12-27",
            "programme": "ARPA FVG groundwater",
            "raw_matrix_label": "GW - Sotterranee",
            "raw_qualifier_label": None,
            "raw_context_label": None,
            "cas_syntax_status": "not_applicable",
            "documented_vocabulary_notation": None,
            "documented_vocabulary_label": None,
            "documented_vocabulary_uri": None,
            "mapping_status": "source_claim_only_unmapped",
            "measurement_comparability": "not_assessed",
            "approved_relationship": False,
            "license": "IODL-2.0",
            "snapshot_id": "SECRET-SNAPSHOT",
            "source_input": "/home/secret/input.csv",
            "raw_unit_label": "µg/l",
        },
        {
            "term_id": "t1",
            "raw_token": "Pesticida A",
            "source_contract": "efsa_pesticides",
            "dataset_id": "ds-efsa",
            "publisher": "EFSA",
            "domain": "food",
            "matrix": "food",
            "role": "reported_parameter_code",
            "release": "2024",
            "programme": "EFSA SSD2 Italy 2024",
            "raw_matrix_label": None,
            "raw_qualifier_label": None,
            "raw_context_label": None,
            "cas_syntax_status": "not_applicable",
            "documented_vocabulary_notation": None,
            "documented_vocabulary_label": None,
            "documented_vocabulary_uri": None,
            "mapping_status": "source_claim_only_unmapped",
            "measurement_comparability": "not_assessed",
            "approved_relationship": False,
            "license": "CC-BY-4.0",
        },
        {
            "term_id": "t2",
            "raw_token": "Arsenico",
            "source_contract": "fvg_groundwater",
            "dataset_id": "ds-fvg",
            "publisher": "ARPA FVG",
            "domain": "water",
            "matrix": "groundwater",
            "role": "reported_parameter",
            "release": "2026-12-27",
            "programme": "ARPA FVG groundwater",
            "raw_matrix_label": "GW - Sotterranee",
            "raw_qualifier_label": None,
            "raw_context_label": None,
            "cas_syntax_status": "not_applicable",
            "documented_vocabulary_notation": None,
            "documented_vocabulary_label": None,
            "documented_vocabulary_uri": None,
            "mapping_status": "source_claim_only_unmapped",
            "measurement_comparability": "not_assessed",
            "approved_relationship": False,
            "license": "IODL-2.0",
        },
    ]
    projection = build_terms_projection(rows)
    terms = projection["terms"]
    assert [item["term_id"] for item in terms] == ["t1", "t2", "t3"]
    assert set(terms[0]) == set(TERM_ALLOWED_FIELDS)
    assert terms[2]["raw_token"] == "  Piombo  "
    assert terms[0]["raw_token"] == "Pesticida A"
    assert terms[0]["approved_relationship"] is False
    assert terms[1]["documented_vocabulary_notation"] is None
    assert projection["terms_by_contract"] == {
        "efsa_pesticides": 1,
        "fvg_groundwater": 2,
    }
    assert projection["terms_by_domain"] == {"food": 1, "water": 2}
    assert [item["id"] for item in projection["sources"]] == [
        "terms-efsa_pesticides",
        "terms-fvg_groundwater",
    ]
    assert projection["sources"][0]["role"] == "terms_index"
    encoded = canonical_json_bytes(terms)
    assert b"SECRET-SNAPSHOT" not in encoded
    assert b"/home/secret" not in encoded
    assert b"raw_unit_label" not in encoded

    with pytest.raises(CitizenBuildError, match="repeats"):
        build_terms_projection([rows[1], rows[1]])
    with pytest.raises(CitizenBuildError, match="invalid term_id"):
        build_terms_projection([{"term_id": None}])


def test_atlas_summary_is_allowlisted_and_always_withheld():
    preview = {
        "schema_version": 1,
        "visibility": "internal_metadata_preview",
        "source_cut": "abc123def",
        "data": [
            {
                "id": "SECRET-DATASET-ID",
                "domain": "water",
                "availability": "archived_in_cut",
                "publication_state": "approved",
                "source_url": "/home/private/path",
                "publisher": "SECRET-PUBLISHER",
            },
            {
                "id": "y",
                "domain": "air",
                "availability": "not_archived_in_cut",
            },
            {
                "id": "z",
                "domain": "water",
                "availability": "archived_in_cut",
            },
        ],
        "extra": "SECRET-EXTRA",
    }
    summary = summarize_atlas(preview)
    assert summary == {
        "schema_version": 1,
        "visibility": "internal_metadata_preview",
        "source_cut": "abc123def",
        "dataset_count": 3,
        "domain_counts": {"air": 1, "water": 2},
        "availability_counts": {
            "archived_in_cut": 2,
            "not_archived_in_cut": 1,
        },
        "publication_state": "withheld",
    }
    encoded = canonical_json_bytes(summary)
    for secret in (
        b"SECRET", b"/home/private", b"approved", b"publisher",
    ):
        assert secret not in encoded

    bad_cases = [
        {**preview, "schema_version": 2},
        {**preview, "data": "nope"},
        {**preview, "visibility": "../escape"},
        {**preview, "source_cut": "a/b"},
        {**preview, "data": [{"domain": "water"}]},
        {**preview, "data": [{"availability": "archived_in_cut"}]},
    ]
    for bad in bad_cases:
        with pytest.raises(CitizenBuildError):
            summarize_atlas(bad)


# ----------------------------------------------------------------------
# Meta schema, counts validation, curated classes
# ----------------------------------------------------------------------
def _assert_meta_contract(meta, counts):
    assert set(meta) == {
        "schema_version", "visibility", "publication_state", "categories",
        "layers", "substances", "counts", "sources", "limitations",
        "missing_requirements",
    }
    assert meta["schema_version"] == 1
    assert meta["visibility"] == "internal_only"
    assert meta["publication_state"] == "withheld"
    assert meta["categories"] == list(CATEGORIES)
    assert meta["counts"] == counts
    assert meta["substances"] == [
        copy.deepcopy(dict(item)) for item in CURATED_SUBSTANCES
    ]
    layers = meta["layers"]
    assert set(layers) == {
        "suolo-consumo", "suolo-rifiuti", "aria-stazioni",
        "aria-variabili", "acqua-indice", "cibo-indice", "industrie-info",
    }
    for key, layer in layers.items():
        assert layer["id"] == key
        assert isinstance(layer["description"], str) and layer["description"]
        assert isinstance(layer["caveat"], str) and layer["caveat"]
        for field in ("limitations", "provenance"):
            assert isinstance(layer[field], list) and layer[field]
            assert all(isinstance(item, str) and item for item in layer[field])

    assert set(layers["suolo-consumo"]) == {
        "id", "category", "label", "short_label", "kind", "available",
        "property", "value_format", "period", "period_label", "source",
        "source_short", "unit", "description", "caveat", "limitations",
        "provenance", "classes", "missing_label", "missing_note",
    }
    assert layers["suolo-consumo"]["label"] == "Consumo di suolo 2025"
    assert layers["suolo-consumo"]["short_label"] == "Consumo di suolo"
    assert layers["suolo-consumo"]["kind"] == "municipality_choropleth"
    assert layers["suolo-consumo"]["available"] is True
    assert layers["suolo-consumo"]["property"] == "land_pct"
    assert layers["suolo-consumo"]["value_format"] == "percent"
    assert layers["suolo-consumo"]["period"] == "2025"
    assert layers["suolo-consumo"]["period_label"] == "2025"
    assert layers["suolo-consumo"]["source"] == (
        "ISPRA/SNPA — Dati principali consumo di suolo 2026"
    )
    assert layers["suolo-consumo"]["source_short"] == "ISPRA/SNPA · 2025"
    assert layers["suolo-consumo"]["unit"] == "% del territorio comunale"
    assert layers["suolo-consumo"]["classes"] == list(LAND_CLASSES)
    assert layers["suolo-consumo"]["missing_label"] == (
        "Valore di consumo suolo non disponibile"
    )
    assert "geom" not in layers["suolo-consumo"]["missing_label"].lower()
    assert layers["suolo-consumo"]["missing_note"] == (
        "4 comuni con geometria non valida non sono rappresentati sulla mappa."
    )

    assert set(layers["suolo-rifiuti"]) == set(layers["suolo-consumo"])
    assert layers["suolo-rifiuti"]["label"] == "Rifiuti urbani 2024"
    assert layers["suolo-rifiuti"]["short_label"] == "Rifiuti urbani"
    assert layers["suolo-rifiuti"]["property"] == "waste_total"
    assert layers["suolo-rifiuti"]["value_format"] == "tonnes"
    assert layers["suolo-rifiuti"]["period"] == "2024"
    assert layers["suolo-rifiuti"]["source"] == (
        "ISPRA — Catasto rifiuti urbani comunale 2024"
    )
    assert layers["suolo-rifiuti"]["source_short"] == "ISPRA · 2024"
    assert layers["suolo-rifiuti"]["unit"] == "tonnellate (record diretti)"
    assert layers["suolo-rifiuti"]["classes"] == list(WASTE_CLASSES)
    assert layers["suolo-rifiuti"]["missing_label"] == (
        "Record diretto senza valore numerico pubblicato"
    )
    assert "record diretto" in layers["suolo-rifiuti"]["missing_label"].lower()
    assert "senza valore" in layers["suolo-rifiuti"]["missing_label"].lower()
    assert layers["suolo-rifiuti"]["caveat"] == (
        "Solo 7.384 dei 7.762 record diretti di rifiuti urbani "
        "corrispondono a un confine comunale 2026-01-01 tramite join "
        "lessicale candidato (non approvato); 378 record diretti restano "
        "senza corrispondenza e non sono mostrati né attribuiti. I rinvii "
        "ad aggregazione (114) sono ritenuti (withheld) e non espongono "
        "valori numerici; gli aggregati (20) non sono attribuiti ai comuni. "
        "I valori sono assoluti in tonnellate, non pro capite. Le classi "
        "cromatiche sono classi di visualizzazione, non soglie."
    )
    assert layers["suolo-rifiuti"]["missing_note"] == (
        "Rinvii ad aggregazione (114) sono ritenuti (withheld), gli "
        "aggregati (20) e i comuni senza record diretto non sono "
        "attribuiti; valori assoluti in tonnellate, non pro capite. Solo "
        "7.384 dei 7.762 record diretti corrispondono a un confine comunale "
        "2026-01-01 tramite join lessicale candidato; 378 record diretti "
        "sono senza corrispondenza e non sono mostrati né attribuiti."
    )
    waste_limitations = layers["suolo-rifiuti"]["limitations"]
    assert waste_limitations[0] == (
        "Solo 7.384 dei 7.762 record diretti di rifiuti urbani "
        "corrispondono a un confine comunale 2026-01-01 tramite join "
        "lessicale candidato non approvato; 378 record diretti sono senza "
        "corrispondenza e non sono mostrati né attribuiti."
    )
    assert waste_limitations[1] == (
        "I rinvii ad aggregazione (114) sono ritenuti (withheld): i loro "
        "valori numerici non sono selezionati né esposti; gli aggregati "
        "(20) non sono attribuiti ai comuni."
    )
    assert waste_limitations[2] == (
        "Valori assoluti in tonnellate, non pro capite e non normalizzati "
        "per popolazione."
    )

    assert set(layers["aria-stazioni"]) == {
        "id", "category", "label", "short_label", "kind", "available",
        "color_by", "period", "period_label", "source", "source_short",
        "unit", "description", "caveat", "limitations", "provenance",
        "classes",
    }
    assert layers["aria-stazioni"]["label"] == (
        "Stazioni di monitoraggio GRINS"
    )
    assert layers["aria-stazioni"]["short_label"] == "Stazioni GRINS"
    assert layers["aria-stazioni"]["kind"] == "station_points"
    assert layers["aria-stazioni"]["color_by"] == "station_type"
    assert layers["aria-stazioni"]["period"] == "2013-2023"
    assert layers["aria-stazioni"]["period_label"] == "2013–2023"
    assert layers["aria-stazioni"]["source"] == (
        "GRINS AQCLIM — Zenodo 17605148"
    )
    assert layers["aria-stazioni"]["source_short"] == "GRINS · 2013–2023"
    assert layers["aria-stazioni"]["unit"] == "registro stazioni"
    assert layers["aria-stazioni"]["classes"] == list(STATION_TYPE_CLASSES)

    assert set(layers["aria-variabili"]) == {
        "id", "category", "label", "short_label", "kind", "available",
        "default_substance", "period", "period_label", "source",
        "source_short", "unit", "description", "caveat", "limitations",
        "provenance", "classes", "no_value_label",
    }
    assert layers["aria-variabili"]["label"] == (
        "Disponibilità variabili GRINS"
    )
    assert layers["aria-variabili"]["kind"] == "station_variables"
    assert layers["aria-variabili"]["default_substance"] == "no2"
    assert layers["aria-variabili"]["unit"] == (
        "celle giornaliere con valore numerico"
    )
    assert layers["aria-variabili"]["classes"] == list(
        STATION_VARIABLE_CLASSES
    )
    assert layers["aria-variabili"]["no_value_label"] == (
        "Nessun valore numerico"
    )
    assert "57 colonne di supporto" in layers["aria-variabili"]["description"]
    assert "9 covariate climatiche" in layers["aria-variabili"]["description"]
    assert "4.017 giorni per stazione" in " ".join(
        layers["aria-variabili"]["provenance"]
    )

    terms_layers = {
        "acqua-indice": {
            "label": "Acqua — indice delle sostanze",
            "short_label": "Indice sostanze",
            "terms_domain": "water",
            "period": "2010-2025",
            "period_label": "2010–2025 (fonti)",
            "source": (
                "Indice termini: FVG acque sotterranee, ARPAV acque "
                "superficiali"
            ),
            "source_short": "Indice termini · acqua",
            "unit": "nessun dato geografico",
        },
        "cibo-indice": {
            "label": "Cibo — indice delle sostanze",
            "short_label": "Indice sostanze",
            "terms_domain": "food",
            "period": "2024",
            "period_label": "2024 (fonte)",
            "source": "EFSA — pesticide residues terms",
            "source_short": "Indice termini · cibo",
            "unit": "nessun dato geografico",
        },
    }
    for key, expected in terms_layers.items():
        layer = layers[key]
        assert set(layer) == {
            "id", "category", "label", "short_label", "kind", "available",
            "terms_domain", "period", "period_label", "source",
            "source_short", "unit", "description", "caveat", "limitations",
            "provenance", "missing_requirements",
        }
        assert layer["kind"] == "terms_index"
        assert layer["available"] is False
        for field, value in expected.items():
            assert layer[field] == value
        assert isinstance(layer["missing_requirements"], list)
        assert layer["missing_requirements"]
        assert all(
            isinstance(item, str) and item
            for item in layer["missing_requirements"]
        )

    industry = layers["industrie-info"]
    assert set(industry) == {
        "id", "category", "label", "short_label", "kind", "available",
        "period", "period_label", "source", "source_short", "unit",
        "description", "caveat", "limitations", "provenance",
        "missing_requirements",
    }
    assert industry["label"] == (
        "Industrie ed emissioni — dati non disponibili"
    )
    assert industry["short_label"] == "Dati non disponibili"
    assert industry["kind"] == "unavailable"
    assert industry["available"] is False
    assert industry["period"] == "—"
    assert industry["period_label"] == "Dato non acquisito"
    assert industry["source"] == "Nessun dataset verificato"
    assert industry["source_short"] == "Dato mancante"
    assert industry["unit"] == "nessun dato geografico"
    assert industry["missing_requirements"]

    assert set(meta["missing_requirements"]) >= {
        "acqua", "cibo", "industrie", "pfas", "siti_contaminati",
    }
    for entries in meta["missing_requirements"].values():
        assert isinstance(entries, list) and entries
        assert all(isinstance(item, str) and item for item in entries)

    assert meta["limitations"] and all(
        isinstance(item, str) and item for item in meta["limitations"]
    )
    assert meta["sources"][:len(BASE_SOURCES)] == [
        dict(item) for item in BASE_SOURCES
    ]
    assert meta["sources"][-1]["id"] == "atlas-preview"
    serialized = canonical_json_bytes(meta)
    for forbidden in (
        b"/home/", b"ws3-review", b"snapshot_id", b"environmental-data-"
        b"storage", b"raw/",
    ):
        assert forbidden not in serialized


def test_validate_counts_and_meta_build_are_deterministic():
    counts = copy.deepcopy(REAL_COUNTS)
    validate_counts(counts)
    terms_sources = [{
        "id": "terms-fvg_groundwater",
        "label": "ARPA FVG groundwater",
        "publisher": "ARPA FVG",
        "period": "2026-12-27",
        "dataset_id": "arpa-fvg-acque-sotterranee",
        "role": "terms_index",
        "license": "IODL-2.0",
    }]
    meta = build_meta(counts, terms_sources=terms_sources)
    _assert_meta_contract(meta, counts)
    assert canonical_json_bytes(meta) == canonical_json_bytes(
        build_meta(copy.deepcopy(counts), terms_sources=terms_sources)
    )

    bad_cases = []
    missing_field = copy.deepcopy(counts)
    del missing_field["stations"]
    bad_cases.append(missing_field)
    bool_value = copy.deepcopy(counts)
    bool_value["municipalities"] = True
    bad_cases.append(bool_value)
    negative = copy.deepcopy(counts)
    negative["terms"] = -1
    bad_cases.append(negative)
    bad_geometry_sum = copy.deepcopy(counts)
    bad_geometry_sum["valid_geometries"] = 1
    bad_cases.append(bad_geometry_sum)
    bad_invalid_list = copy.deepcopy(counts)
    bad_invalid_list["invalid_geometry_municipalities"] = []
    bad_cases.append(bad_invalid_list)
    bad_direct_sum = copy.deepcopy(counts)
    bad_direct_sum["waste_direct_unmatched_to_boundary"] = 0
    bad_cases.append(bad_direct_sum)
    bad_terms_sum = copy.deepcopy(counts)
    bad_terms_sum["terms_by_contract"] = {"a": 1}
    bad_cases.append(bad_terms_sum)
    bad_station_keys = copy.deepcopy(counts)
    del bad_station_keys["stations_with_aq_by_variable"]["no2"]
    bad_cases.append(bad_station_keys)
    bad_station_count = copy.deepcopy(counts)
    bad_station_count["stations_with_any_aq"] = 745
    bad_cases.append(bad_station_count)
    for bad in bad_cases:
        with pytest.raises(CitizenBuildError):
            validate_counts(bad)


def test_waste_layer_counts_are_computed_from_actual_counts():
    counts = copy.deepcopy(REAL_COUNTS)
    counts.update({
        "waste_direct": 10,
        "waste_direct_matched_to_boundary": 7,
        "waste_direct_unmatched_to_boundary": 3,
        "waste_referral": 2,
        "waste_referral_matched_to_boundary": 2,
        "waste_referral_unmatched_to_boundary": 0,
        "waste_aggregate": 5,
    })
    validate_counts(counts)
    meta = build_meta(counts)
    layer = meta["layers"]["suolo-rifiuti"]
    combined = "\n".join([
        layer["caveat"],
        layer["missing_note"],
        *layer["limitations"],
    ])
    for expected in (
        "Solo 7 dei 10 record diretti",
        "3 record diretti",
        "aggregazione (2) sono ritenuti (withheld)",
        "aggregati (5)",
        "assoluti in tonnellate, non pro capite",
    ):
        assert expected in combined
    for stale in ("7.384", "7.762", "378", "aggregazione (114)"):
        assert stale not in combined
    assert "Solo 7 dei 10 record diretti" in layer["caveat"]
    assert "Solo 7 dei 10 record diretti" in layer["missing_note"]
    assert "aggregazione (2) sono ritenuti (withheld)" in layer["caveat"]
    assert "aggregazione (2) sono ritenuti (withheld)" in layer["missing_note"]
    assert "aggregati (5)" in layer["caveat"]
    assert "aggregati (5)" in layer["missing_note"]


def test_output_guard_rejects_git_archive_and_input_overlap(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    atlas = tmp_path / "platform" / "atlas-preview.json"
    atlas.parent.mkdir()
    atlas.write_text("{}", encoding="utf-8")
    out = tmp_path / "out"
    assert _guard_output_dir(out, [bundle], atlas, repo) == out.resolve()
    for bad in (
        repo / "out",
        bundle / "out",
        tmp_path / "environmental-data-storage" / "out",
        tmp_path / "platform",
    ):
        with pytest.raises(CitizenBuildError):
            _guard_output_dir(bad, [bundle], atlas, repo)


# ----------------------------------------------------------------------
# Optional geometry integration
# ----------------------------------------------------------------------
def test_geometry_transform_simplify_rounding_and_invalid_exclusion():
    pytest.importorskip("shapely")
    pytest.importorskip("pyproj")
    pytest.importorskip("numpy")
    from shapely.geometry import Polygon
    import shapely.wkb

    polygon = Polygon([
        (780000, 4580000),
        (781000, 4580000),
        (782000, 4580000),
        (782000, 4581000),
        (782000, 4582000),
        (781000, 4582000),
        (780000, 4582000),
        (780000, 4581000),
        (780000, 4580000),
    ])
    wkb_bytes = shapely.wkb.dumps(polygon)
    boundaries = [
        _boundary("001002", "Beta", status="invalid_geometry", geometry=None),
        _boundary("001001", "Alpha", geometry=wkb_bytes),
    ]
    projection = assemble_municipality_projection(
        boundaries,
        [{"pro_com": "1001", "pct_raw_lexeme": "12.5",
          "area_raw_lexeme": "200"}],
        [],
        [],
    )
    geojson = build_municipalities_geojson(projection["rows"])
    assert geojson["type"] == "FeatureCollection"
    assert len(geojson["features"]) == 1
    feature = geojson["features"][0]
    assert feature["properties"]["code"] == "001001"
    assert feature["properties"]["geometry_status"] == "valid"
    assert feature["properties"]["waste_scope"] == "none"
    geometry = feature["geometry"]
    assert geometry["type"] == "Polygon"

    def _collect_pairs(value):
        if (
            isinstance(value, list)
            and value
            and isinstance(value[0], (int, float))
            and not isinstance(value[0], bool)
        ):
            return [value]
        pairs = []
        for item in value:
            pairs.extend(_collect_pairs(item))
        return pairs

    pairs = _collect_pairs(geometry["coordinates"])
    assert pairs
    for lon, lat in pairs:
        assert round(lon, 5) == lon
        assert round(lat, 5) == lat
        assert 12.0 < lon < 13.0
        assert 41.0 < lat < 42.0
    ring = geometry["coordinates"][0]
    # Collinear vertices were removed by the 0.002 degree simplification.
    assert len(ring) <= 6
    assert math.isfinite(ring[0][0]) and math.isfinite(ring[0][1])


def test_meta_counts_drive_station_description_and_waste_labels():
    counts = copy.deepcopy(REAL_COUNTS)
    counts["station_support_columns"] = 60
    counts["station_climate_columns"] = 12
    counts["station_days"] = 4000
    meta = build_meta(counts, terms_sources=[])
    layer = meta["layers"]["aria-variabili"]
    assert "60 colonne di supporto" in layer["description"]
    assert "12 covariate climatiche" in layer["description"]
    assert "4.000 giorni per stazione" in " ".join(layer["provenance"])
    # Missing labels must name the missing datum, not geometry/record absence.
    assert "Geometria" not in meta["layers"]["suolo-consumo"]["missing_label"]
    assert "Record diretto senza valore numerico pubblicato" == (
        meta["layers"]["suolo-rifiuti"]["missing_label"]
    )


# ----------------------------------------------------------------------
# v2 meta contract with a fake environment projection
# ----------------------------------------------------------------------
def _fake_v2_counts():
    counts = copy.deepcopy(REAL_COUNTS)
    for field in V2_COUNT_INT_FIELDS:
        counts[field] = 1
    return counts


def _fake_v2_environment(layer_ids=None):
    ids = tuple(V2_NEW_LAYER_ORDER) if layer_ids is None else tuple(layer_ids)
    layers = {}
    for layer_id in ids:
        layers[layer_id] = {
            "id": layer_id,
            "category": "aria",
            "kind": "test_kind",
            "available": True,
            "label": f"Layer {layer_id}",
            "short_label": layer_id,
            "description": "Descrizione del livello di prova.",
            "caveat": "Caveat del livello di prova.",
            "caveat_short": "Caveat breve.",
            "period": "2024",
            "period_label": "2024",
            "unit": "unità di prova",
            "source": "Fonte di prova",
            "source_short": "Fonte · 2024",
            "license": "CC-BY-4.0",
            "limitations": ["Limite di prova."],
            "provenance": ["Provenienza di prova."],
            "quality": {"raw_rows": 1},
        }
    return {
        "layers": layers,
        "sources": [{
            "id": "fake-env-source",
            "label": "Fonte ambiente di prova",
            "publisher": "Test",
            "period": "2024",
            "dataset_id": "fake-dataset",
            "role": "test",
            "license": "CC-BY-4.0",
        }],
        "limitations": ["Limite dinamico di prova dal vocabolario."],
    }


def test_build_meta_v2_categories_layers_sources_basemap_and_determinism():
    counts = _fake_v2_counts()
    validate_counts(counts, v2=True)
    environment = _fake_v2_environment()
    basemap = {
        "bounds": [-15, 27, 41, 66],
        "attribution": "Natural Earth (pubblico dominio) — naturalearthdata.com",
        "files": {"countries.geojson": {"bytes": 1, "sha256": "0" * 64}},
    }
    meta = build_meta(
        counts,
        terms_sources=[],
        v2=True,
        environment=environment,
        basemap=basemap,
    )
    assert meta["categories"] == list(V2_CATEGORIES)
    assert [item.get("short_label") for item in meta["categories"]] == [
        "Suolo", "Aria", "Acqua", "Cibo", "Siti",
    ]
    assert [item["label"] for item in meta["categories"]] == [
        "Suolo", "Aria", "Acqua", "Cibo", "Siti contaminati",
    ]
    assert meta["schema_version"] == 1
    assert meta["visibility"] == "internal_only"
    assert meta["publication_state"] == "withheld"
    assert meta["basemap"] == basemap
    layers = meta["layers"]
    expected_layers = {
        "suolo-consumo", "suolo-rifiuti", "aria-stazioni", "aria-variabili",
        "acqua-indice", "cibo-indice", *V2_NEW_LAYER_ORDER,
    }
    assert set(layers) == expected_layers
    assert "industrie-info" not in layers
    common_fields = (
        "id", "category", "kind", "available", "label", "short_label",
        "description", "period", "period_label", "unit", "source",
        "source_short", "caveat", "limitations", "provenance", "license",
        "caveat_short", "classes", "status_legend",
    )
    for layer_id, layer in layers.items():
        assert layer["id"] == layer_id
        for field in common_fields:
            assert field in layer, (layer_id, field)
        assert isinstance(layer["limitations"], list) and layer["limitations"]
        assert isinstance(layer["provenance"], list) and layer["provenance"]

    # Updated terms layers no longer claim that no water/food data exist.
    for layer_id in ("acqua-indice", "cibo-indice"):
        layer = layers[layer_id]
        assert layer["kind"] == "terms_index"
        assert layer["available"] is False
        assert "livelli dedicati" in layer["description"] or (
            "livelli" in layer["description"]
        )
        joined = " ".join(
            [layer["caveat"], *layer["limitations"]]
        ).lower()
        assert "nessun dato geografico o di concentrazione" not in joined
    cibo_caveat = layers["cibo-indice"]["caveat"]
    assert (
        "non archiviato né verificato rispetto alla release 2024"
        in cibo_caveat
    )
    assert "non acquisito o release-matched" not in cibo_caveat
    assert "vocabolario interno non release-matched" in cibo_caveat

    source_ids = [item["id"] for item in meta["sources"]]
    assert source_ids[:len(BASE_SOURCES)] == [
        item["id"] for item in BASE_SOURCES
    ]
    assert "fake-env-source" in source_ids
    assert "basemap-natural-earth" in source_ids
    assert source_ids[-1] == "atlas-preview"
    basemap_source = meta["sources"][source_ids.index("basemap-natural-earth")]
    assert basemap_source["role"] == "basemap"
    assert basemap_source["publisher"] == "Natural Earth"
    assert basemap_source["license"] == "pubblico dominio"

    assert meta["limitations"][:len(V2_GLOBAL_LIMITATIONS)] == list(
        V2_GLOBAL_LIMITATIONS
    )
    assert "Limite dinamico di prova dal vocabolario." in meta["limitations"]
    joined_limitations = " ".join(meta["limitations"]).lower()
    for expected in (
        "sentinella -9999", "duplicati esatti", "mosaico",
        "foodex2", "natural earth", "conformità",
    ):
        assert expected in joined_limitations, expected
    assert set(meta["missing_requirements"]) >= {
        "acqua", "cibo", "industrie", "pfas", "siti_contaminati",
    }
    assert canonical_json_bytes(meta) == canonical_json_bytes(
        build_meta(
            copy.deepcopy(counts),
            terms_sources=[],
            v2=True,
            environment=environment,
            basemap=basemap,
        )
    )

    bad_environment = _fake_v2_environment(
        [item for item in V2_NEW_LAYER_ORDER if item != "aria-eea"]
    )
    with pytest.raises(CitizenBuildError, match="lacks layers"):
        build_meta(counts, v2=True, environment=bad_environment)
    with pytest.raises(CitizenBuildError, match="requires the environment"):
        build_meta(counts, v2=True)
    missing_count = _fake_v2_counts()
    del missing_count["aria_eea_stations"]
    with pytest.raises(CitizenBuildError, match="counts lacks"):
        validate_counts(missing_count, v2=True)
    with pytest.raises(CitizenBuildError, match="counts lacks"):
        build_meta(missing_count, v2=True, environment=environment)


def test_legacy_build_meta_with_basemap_adds_summary_and_source():
    counts = copy.deepcopy(REAL_COUNTS)
    meta = build_meta(counts, basemap={"bounds": [-15, 27, 41, 66]})
    assert meta["basemap"] == {"bounds": [-15, 27, 41, 66]}
    assert meta["sources"][-2]["id"] == "basemap-natural-earth"
    assert meta["sources"][-1]["id"] == "atlas-preview"
    assert meta["layers"]["industrie-info"]["kind"] == "unavailable"
    assert set(meta) == {
        "schema_version", "visibility", "publication_state", "categories",
        "layers", "substances", "counts", "sources", "limitations",
        "missing_requirements", "basemap",
    }


def test_v31_land_classes_colors_and_plain_caveat_short():
    assert [
        (item["min"], item["max"], item["label"], item["color"])
        for item in LAND_CLASSES
    ] == [
        (0, 2, "0–2%", "#f7e3b5"),
        (2, 5, "2–5%", "#f2c97a"),
        (5, 10, "5–10%", "#eaa94d"),
        (10, 20, "10–20%", "#dd852d"),
        (20, 35, "20–35%", "#c6611e"),
        (35, 55, "35–55%", "#9f3f1a"),
        (55, 100, "55–100%", "#71240f"),
    ]
    counts = _fake_v2_counts()
    meta = build_meta(
        counts,
        v2=True,
        environment=_fake_v2_environment(),
    )
    layer = meta["layers"]["suolo-consumo"]
    assert layer["classes"] == list(LAND_CLASSES)
    assert layer["caveat_short"] == (
        "Consumo di suolo ISPRA/SNPA 2025; abbinamento per codice comunale "
        "non ancora verificato ai confini ISTAT 2026-01-01; classi di colore "
        "non soglie."
    )
    assert "join lessicale" not in layer["caveat_short"]
    assert "candidato" not in layer["caveat_short"].lower()
    assert "vintage" not in layer["caveat_short"].lower()
