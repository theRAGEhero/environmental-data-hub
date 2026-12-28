#!/usr/bin/env python3
"""Reproduce candidate links and geometry checks on the frozen WS2 corpus."""
import argparse
import csv
import io
import math
import re
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import openpyxl
import shapefile
from pyproj import CRS, Transformer
from shapely import STRtree, is_valid
from shapely.geometry import Point, shape

from atlas import database
from edh.storage import digest, read_json, write_json


def code(value):
    value = str(value).strip() if value is not None else ""
    return value.zfill(6) if re.fullmatch(r"[0-9]{1,6}", value) else None


def fraction(num, den):
    return round(num / den, 8) if den else None


def keys(left, right):
    """Audit cardinality and overlap in both directions without materializing a join."""
    l = Counter(left)
    r = Counter(right)
    lmissing = l.pop(None, 0)
    rmissing = r.pop(None, 0)
    common = l.keys() & r.keys()
    lmatched = sum(l[k] for k in common)
    rmatched = sum(r[k] for k in common)
    maximum_left = max((l[k] for k in common), default=0)
    maximum_right = max((r[k] for k in common), default=0)
    cardinality = ("none" if not common else f"{'1' if maximum_left == 1 else 'N'}:"
                   f"{'1' if maximum_right == 1 else 'M'}")
    return {"left_rows": l.total() + lmissing, "right_rows": r.total() + rmissing,
            "left_missing_keys": lmissing, "right_missing_keys": rmissing,
            "left_distinct_keys": len(l), "right_distinct_keys": len(r),
            "matched_distinct_keys": len(common), "left_matched_rows": lmatched,
            "right_matched_rows": rmatched, "left_distinct_match_fraction": fraction(len(common), len(l)),
            "right_distinct_match_fraction": fraction(len(common), len(r)),
            "left_row_match_fraction_including_missing": fraction(lmatched, l.total() + lmissing),
            "right_row_match_fraction_including_missing": fraction(rmatched, r.total() + rmissing),
            "max_left_rows_per_matched_key": maximum_left, "max_right_rows_per_matched_key": maximum_right,
            "joined_row_pairs": sum(l[k] * r[k] for k in common), "observed_cardinality": cardinality}


def measure(identifier, left, right, fields, method, use, limits, lvalues, rvalues, kind):
    return {"id": identifier, "left": left, "right": right, "join_fields": fields, "type": kind,
            "transformations": method, "application": use, "limitations": limits,
            "statistics": keys(lvalues, rvalues)}


def source_rows(path, delimiter=",", skip=0):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for _ in range(skip):
            next(stream)
        yield from csv.DictReader(stream, delimiter=delimiter)


def geojson(path):
    return read_json(path)["features"]


def geometries(path):
    audit = []
    with zipfile.ZipFile(path) as archive:
        for member in sorted(item for item in archive.namelist() if item.lower().endswith(".shp")):
            stem = member[:-4]
            with shapefile.Reader(shp=io.BytesIO(archive.read(member)),
                                  shx=io.BytesIO(archive.read(stem + ".shx")),
                                  dbf=io.BytesIO(archive.read(stem + ".dbf")),
                                  encoding="latin-1") as reader:
                geometries = []
                identifiers = []
                geom_types = Counter()
                for record in reader.iterShapeRecords():
                    if record.shape.shapeType == shapefile.NULL:
                        continue
                    geom = shape(record.shape.__geo_interface__)
                    geom_types[geom.geom_type] += 1
                    geometries.append(geom)
                    ids = record.record.as_dict()
                    identifiers.append(code(ids.get("PRO_COM_T", ids.get("PRO_COM"))))
                crs = CRS.from_wkt(archive.read(stem + ".prj").decode("ascii"))
                audit.append({"member": member, "paired_geometry_and_attributes": len(geometries),
                              "shape_index_entries": len(reader), "dbf_rows": reader.numRecords,
                              "invalid_geometries": sum(not is_valid(geom) for geom in geometries),
                              "geometry_types": dict(geom_types), "crs_authority": crs.to_authority()})
            if any(identifiers):
                municipalities = identifiers, geometries, crs
    return municipalities, audit


def station_containment(stations, muni):
    ids, geometries, crs = muni
    transform = Transformer.from_crs("OGC:CRS84", crs, always_xy=True)
    tree = STRtree(geometries)
    counts = dict(records=0, missing_coordinate=0, one_polygon=0, no_polygon=0, multiple_polygons=0,
                  best_unique_same_as_registry=0, best_unique_differs_from_registry=0)
    for row in stations:
        counts["records"] += 1
        try:
            x, y = transform.transform(float(row["Longitude"]), float(row["Latitude"]))
            if not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError
        except (ValueError, TypeError):
            counts["missing_coordinate"] += 1
            continue
        loc = Point(x, y)
        hits = tree.query(loc, predicate="covered_by")
        if len(hits) == 1:
            counts["one_polygon"] += 1
            same = ids[hits[0]] == code(row["PRO_COM_T"])
            counts["best_unique_same_as_registry" if same else "best_unique_differs_from_registry"] += 1
        else:
            counts["multiple_polygons" if len(hits) else "no_polygon"] += 1
    return counts


def from_zip_query(db, path, work, suffix, sql):
    import shutil

    tables = []
    with zipfile.ZipFile(path) as archive:
        for index, name in enumerate(sorted(archive.namelist())):
            if not name.lower().endswith(suffix):
                continue
            file = work / f"query-{index}{suffix}"
            with archive.open(name) as stream, file.open("wb") as out:
                shutil.copyfileobj(stream, out)
            tables.append(str(file))
    if suffix == ".parquet":
        db.read_parquet(tables, union_by_name=True).create_view("source", replace=True)
    else:
        if len(tables) != 1:
            raise ValueError("Expected one CSV table")
        db.read_csv(tables[0], all_varchar=True, header=True).create_view("source", replace=True)
    return db.execute(sql).fetchall()


def test_relations(paths, db, work):
    results = []
    statistic = {}
    boundaries = "istat-limiti-amministrativi-2026-generalizzati"
    station = "grins-aqclim-station-registry"
    lau = "grins-aqclim-lau-metadata"
    waste = "ispra-catasto-rifiuti-urbani-comunale-2024"
    soil = "ispra-consumo-suolo-2026-dati-principali"
    mos = "ispra-mosaico"
    muni, geometry = geometries(paths[boundaries])
    stations = list(source_rows(paths[station]))
    grins = [row["AirQualityStation"] for row in stations]
    limits = "2026 generalised boundaries compared with independently timed products; mergers and splits need a historical ISTAT crosswalk."
    for left, field, vals, method in [
        (lau, "PRO_COM_T", [code(r["PRO_COM_T"]) for r in source_rows(paths[lau])], "Trim and pad one to six numeric characters to six."),
        (station, "PRO_COM_T", [code(r["PRO_COM_T"]) for r in stations], "Trim and pad one to six numeric characters to six."),
        (mos, "Codice_Comune_Principale", [code(r["properties"].get("Codice_Comune_Principale"))
             for r in geojson(paths[mos])], "Trim and pad; primary municipality only; no spatial inference."),
        (waste, "IstatComune", [waste_code(r["IstatComune"], r["Dato riferito a"])
                                 for r in source_rows(paths[waste], ";", 1)],
         "Trim whitespace; test region-prefix-plus-six municipal characters; exclude aggregate totals and note rows."),
        (soil, "Comuni_2006_2025.PRO_COM", soil_codes(paths[soil]), "Extract municipality sheet; preserve raw IDs and left-pad."),
    ]:
        results.append(measure(f"{left}--istat", left, boundaries, [field, "Com DBF.PRO_COM_T"],
                               method, "Municipal reference and coverage checks on that boundary vintage.",
                               limits, vals, muni[0], "exact_identifier_match_test"))
    counts = station_containment(stations, muni)
    results.append({"id": "grins-station-point--istat-polygon", "left": station, "right": boundaries,
        "join_fields": ["Longitude, Latitude", "municipal geometry"], "type": "spatial_relationship",
        "transformations": "Transform CRS84 longitude/latitude to .prj CRS (always_xy); Shapely covered_by; report zero/many hits.",
        "application": "Review geometric plausibility of the reported municipal reference.",
        "limitations": limits + " Generalisation and coordinate accuracy affect edge points; spatial membership is not exposure.",
        "statistics": {**counts, "one_polygon_fraction": fraction(counts["one_polygon"], counts["records"])}})
    statistic["istat_geometry"] = geometry

    daily = sorted(key for key in paths if key.startswith("grins-aqclim-20"))
    for key in daily:
        db.read_csv(str(paths[key]), all_varchar=True, header=True).create_view("source", replace=True)
        counts = db.execute("SELECT AirQualityStation, count(*) FROM source GROUP BY 1 ORDER BY 1").fetchall()
        results.append(measure(f"{key}--registry", key, station, ["AirQualityStation", "AirQualityStation"],
            "Exact source station ID. Left weighted by raw station-day rows.", "Station metadata and trends in the derived product.",
            "Release is 2013–2023. Registry positions and types may change; verify station validity periods.",
            (key for key, n in counts for _ in range(n)), grins, "verified_same_product_identifier"))

    eea = "eea-air-quality-it-2024-01"
    pilot = "eea-air-quality"
    eea_sql = """SELECT "Samplingpoint", "Pollutant", cast("Start" AS VARCHAR),
        cast("End" AS VARCHAR), "AggType", cast("Value" AS VARCHAR), "Unit", "Validity", "Verification"
        FROM source"""
    pilot_rows = from_zip_query(db, paths[pilot], work, ".parquet", eea_sql)
    national = from_zip_query(db, paths[eea], work, ".parquet", """SELECT DISTINCT "Samplingpoint" FROM source""")
    results.append(measure("eea-sampling-point--grins-station", eea, station,
        ["Samplingpoint", "AirQualityStation"], "Exact string, no suffix stripping.",
        "Test station reference before any sampled-point-to-station linkage.",
        "Sampling points may be pollutant-/instrument-specific and 2024 is outside GRINS data. A code substring is not an authoritative crosswalk.",
        [r[0] for r in national], grins, "unverified_identifier_hypothesis"))
    # Restrict scan to the pilot keys before bringing the result onto the Python side.
    db.execute("""CREATE TEMP TABLE pilot_keys AS SELECT * FROM (VALUES (?, ?, ?, ?, ?))
                 AS p(sp, pollutant, t0, t1, agg) LIMIT 0""", pilot_rows[0][:5])
    db.executemany("INSERT INTO pilot_keys VALUES (?, ?, ?, ?, ?)", [row[:5] for row in pilot_rows])
    national_slice = db.execute(eea_sql + """ WHERE EXISTS (SELECT 1 FROM pilot_keys
        WHERE sp = cast("Samplingpoint" AS VARCHAR) AND pollutant = cast("Pollutant" AS VARCHAR)
        AND t0 = cast("Start" AS VARCHAR) AND t1 = cast("End" AS VARCHAR) AND agg = cast("AggType" AS VARCHAR))""").fetchall()
    obs = measure("eea-pilot--national-observation", pilot, eea, ["Samplingpoint, Pollutant, Start, End, AggType"] * 2,
        "Exact composite scalar key; right restricted to pilot keys for value/flag comparison.",
        "Use as overlap check; prevent double-counting across selections.", "One restricted January 2024 overlap. Right-side rates describe the restricted reference set.",
        (r[:5] for r in pilot_rows), (r[:5] for r in national_slice), "verified_same_product_identifier")
    obs["statistics"]["pilot_rows_equal_on_key_value_unit_flags"] = sum((Counter(pilot_rows) & Counter(national_slice)).values())
    results.append(obs)

    areas, classes = "arpa-puglia-aree-balneazione", "arpa-puglia-balneazione-classificazione-2024"
    class_rows = list(source_rows(paths[classes], ";"))
    results.append(measure("puglia-bathing-area--classification", classes, areas,
        ["ID_AREA_BALNEAZIONE", "id_area"], "Exact trimmed string; blank remains null.",
        "Audit missing/retired area IDs before a class map.",
        "Geometry and assessment releases differ; assessment header says QUALITÀ 2025, slug says 2024; duplicated rows can multiply features.",
        (r["ID_AREA_BALNEAZIONE"].strip() or None for r in class_rows),
        (r["properties"]["id_area"] for r in geojson(paths[areas])), "exact_identifier_match_test"))

    limeco, pesticides = "arpa-veneto-limeco", "arpa-veneto-fiumi-pesticidi"
    li = list(source_rows(paths[limeco]))
    pe = [r for r in source_rows(paths[pesticides]) if r["Anno"].strip()]
    for identifier, left_keys, right_keys, label in [
        ("veneto-river-body", ["Codice corpo idrico"], ["Codice del corpo idrico"], "Water body reference"),
        ("veneto-site-year", ["CODICE DELLA STAZIONE", "Anno"], ["Codice del sito", "Anno"], "Site × year coverage check"),
    ]:
        results.append(measure(identifier, pesticides, limeco, [left_keys, right_keys],
            "Trim each lexical key; exclude blank padding from the left analysis population.",
            label, "Shared identifiers do not equate pesticide sample rows with LIMeco annual summaries. Confirm scope and code changes.",
            (tuple(r[k].strip() for k in left_keys) if all(r[k].strip() for k in left_keys) else None for r in pe),
            (tuple(r[k].strip() for k in right_keys) if all(r[k].strip() for k in right_keys) else None for r in li),
            "exact_identifier_match_test"))

    fvg_g, fvg_s = "arpa-fvg-acque-sotterranee", "arpa-fvg-acque-superficiali-interne"
    lom_s = "arpa-lombardia-acque-superficiali"
    for target, right_field, role in [(fvg_s, "cas", "CAS"), (lom_s, "cas", "CAS"), (lom_s, "um", "unit")]:
        field = "cas" if role == "CAS" else "um"
        left_values = distinct_source_tokens(db, paths[fvg_g], field, role)
        right_values = distinct_source_tokens(db, paths[target], right_field, role)
        results.append(measure(f"fvg-groundwater--{target}-{role.lower()}", fvg_g, target, [field, right_field],
            "Compare distinct trimmed CAS display strings passing syntax and check digit." if role == "CAS"
            else "Compare distinct exact trimmed unit labels, case and scale preserved.",
            "Vocabulary crosswalk triage only.", "Matrices and methods differ; exact tokens do not confirm analyte identity, substance form, unit equivalence or comparable results.",
            left_values, right_values, "lexical_vocabulary_match"))
    stat, more = documentary_checks(paths, db, work)
    statistic.update(stat)
    results.extend(more)
    return results, statistic


def waste_code(value, scope):
    value = value.strip()
    if scope and not scope.startswith("Aggregazione:") and re.fullmatch(
            r"(?:0[1-9]|1[0-9]|20)[0-9]{6}", value):
        return value[-6:]


def soil_codes(path):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = book["Comuni_2006_2025"].values
    assert next(rows)[0] == "PRO_COM"
    result = [code(row[0]) for row in rows if any(cell is not None for cell in row)]
    book.close()
    return result


def valid_cas(token):
    if not re.fullmatch(r"[1-9][0-9]{1,6}-[0-9]{2}-[0-9]", token):
        return False
    digits = token.replace("-", "")
    return sum(i * int(n) for i, n in enumerate(reversed(digits[:-1]), 1)) % 10 == int(digits[-1])


def distinct_source_tokens(db, path, field, role):
    rel = db.read_csv(str(path), all_varchar=True, header=True)
    values = [row[0].strip() for row in rel.select(field).distinct().fetchall() if row[0] and row[0].strip()]
    return sorted(set(token for token in values if role != "CAS" or valid_cas(token)))


def documentary_checks(paths, db, work):
    data = {}
    more = []
    year_rows = []
    for key in sorted(k for k in paths if k.startswith("arpa-toscana-qualita-aria-")):
        db.read_csv(str(paths[key]), delimiter=";", all_varchar=True).create_view("source", replace=True)
        date_hours = db.execute("""WITH days AS (SELECT try_strptime("Data", '%d/%m/%Y') AS d, "Ora" AS t
            FROM source) SELECT count(*), cast(min(d) AS DATE), cast(max(d) AS DATE), count(DISTINCT d),
            count(DISTINCT (d, t)), count(*) FILTER (WHERE try_cast(t AS TIME) IS NULL)
            FROM days""").fetchone()
        minutes = db.execute("""WITH ts AS (
            SELECT DISTINCT try_strptime("Data" || ' ' || "Ora", '%d/%m/%Y %H:%M') AS stamp FROM source),
            diffs AS (SELECT date_diff('minute', lag(stamp) OVER (ORDER BY stamp), stamp) AS gap FROM ts)
            SELECT gap, count(*) FROM diffs WHERE gap IS NOT NULL GROUP BY gap ORDER BY count(*) DESC, gap LIMIT 5""").fetchall()
        year_rows.append({"dataset_id": key, "rows": date_hours[0], "from": str(date_hours[1]),
                          "through": str(date_hours[2]), "distinct_dates": date_hours[3],
                          "distinct_date_times": date_hours[4], "invalid_clock": date_hours[5],
                          "top_minute_intervals": minutes})
    data["toscana_cadence"] = year_rows
    contaminants = "efsa-chemical-contaminants-it-2020"
    revision = contaminants + "-rev"
    a = from_zip_query(db, paths[contaminants], work, ".csv", 'SELECT "resId_A" FROM source')
    b = from_zip_query(db, paths[revision], work, ".csv", 'SELECT "resId_A" FROM source')
    more.append(measure("efsa-2020-release--2020-revision", revision, contaminants,
        ["resId_A", "resId_A"], "Exact unmodified result ID.", "Check whether revision can be unioned or supersedes population.",
        "Even full or zero lexical overlap cannot establish publisher replacement semantics. Preserve both publications.",
        (r[0] for r in b), (r[0] for r in a), "exact_identifier_match_test"))

    # All untested proposals have explicit null metrics rather than invented rates.
    for id_, left, right, fields, kind, transform, use, limits in [
        ("lazio-air--eea-registry", "arpa-lazio-rete-monitoraggio-aria-2024", "eea-air-quality-it-2024-01",
         ["Codice stazione", "Samplingpoint"], "unverified_identifier_hypothesis",
         "Obtain EEA e-reporting sampling-point/station metadata and network validity aliases.", "Reviewed station drilldown.",
         "Station vs sampling point are different entities; the E1a extract has no corresponding coordinate table."),
        ("lazio-wfd--wise", "arpa-lazio-fiumi-2021-2023", "wise-wfd",
         ["Codice Europeo Corpo Idrico", "EU water-body identifier"], "unverified_identifier_hypothesis",
         "Use release-aligned WISE/RBD registry plus status-specific mapping.", "Cross-publisher water-body context.",
         "WISE registry not locally acquired; period and provisional status must be matched."),
        ("veneto-wastewater--river-name", "arpa-veneto-depuratori-acque-reflue-urbane", "arpa-veneto-limeco",
         ["NOME CORPO IDRICO RECETTORE", "Nome del corpo idrico"], "fuzzy_match_hypothesis",
         "Rank normalized names within river district; require coded hydraulic topology and manual verification.",
         "Candidate receiving-body lookup.", "Homonyms and upstream/downstream direction are unresolved; no causal claim."),
        ("waste-facility--industrial-permit", "arpa-lombardia-catasto-impianti-rifiuti", "eea-industrial-releases",
         ["id_ul, dati_atto", "EU facility/installation/site ID"], "unverified_identifier_hypothesis",
         "Crosswalk through authoritative permit and facility IDs, roles and time; never use operator alone.",
         "Facility dossiers.", "National facility release/permit crosswalk absent; no implied emissions or compliance."),
        ("food--veneto-pesticides", "efsa-pesticides-it", "arpa-veneto-fiumi-pesticidi",
         ["paramCode.base.param", "wide pesticide headers"], "fuzzy_match_hypothesis",
         "Resolve current and historical names via SSD2 PARAM and authoritative CAS/EC records; keep groups/salts separate.",
         "Substance browsing across matrices.", "Food residue definitions and aquatic analytes can differ; no concentration join."),
        ("iss--lazio-lakes", "iss-lake-monitoring", "arpa-lazio-laghi-2021-2023",
         ["lake name, station coordinates, dates", "water-body code and assessment period"], "unverified_identifier_hypothesis",
         "Use reviewed hydrological polygons, lake-specific mapping, sheet-defined sampling periods and vintage.",
         "Observation and assessment panels with independently labelled periods.", "ISS campaigns and provisional 2021–2023 WFD assessments are different populations."),
        ("thresholds--results", "arpa-lombardia-acque-superficiali", "arpa-lazio-fiumi-2021-2023",
         ["parameter, unit, matrix, statistic, valid period", "threshold rule and regulatory regime"], "unverified_identifier_hypothesis",
         "Source legal rule applicability, averaging basis and units before comparing any result.", "Versioned rule inspection.",
         "Different waters, timings and classification constructs; numeric similarity is insufficient."),
    ]:
        more.append({"id": id_, "left": left, "right": right, "join_fields": fields, "type": kind,
                     "transformations": transform, "application": use, "limitations": limits, "statistics": None})
    return data, more


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "pin", "output", "scratch"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    if any(path.resolve().is_relative_to(args.archive.resolve()) for path in (args.output, args.scratch)):
        parser.error("output and scratch must be outside the archive")
    pin = sorted(read_json(args.pin), key=lambda row: (row["retrieved_at"], row["snapshot_id"]))
    paths = {}
    for row in pin:
        path = args.archive / "raw" / row["dataset_id"] / row["snapshot_id"] / row["filename"]
        if digest(path) != row["sha256"]:
            raise ValueError(f"Pinned payload checksum mismatch: {path}")
        paths.setdefault(row["dataset_id"], path)
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix="relationships-") as directory:
        work = Path(directory)
        with database(work) as db:
            relationships, audit = test_relations(paths, db, work)
    write_json(args.output / "relationships.json", relationships)
    write_json(args.output / "targeted-checks.json", audit)


if __name__ == "__main__":
    main()
