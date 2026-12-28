#!/usr/bin/env python3
"""Read-only targeted evidence and offline test fixtures for the WS1 audit."""
import argparse
import csv
import io
import re
import struct
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, Mock

import openpyxl

from atlas import database, date_sql, decoded_text, ident, ods_table
from edh.acquire import transfer, validate_payload
from edh.catalog import Distribution
from edh.profile import profile_geojson, profile_shp
from edh.storage import digest, read_json, write_json


def fixture_checks(work):
    p = work / "ordinary-source-error.csv"
    p.write_text('{"message":"source temporarily unavailable"}', encoding="utf-8")
    distribution = Distribution(url="https://example.invalid/data.csv", filename="data.csv", format="csv")
    validate_payload(p, distribution)

    pending = work / "transfer.csv"
    results = {}
    for label, etag_before, etag_after in [
        ("changed_weak_to_weak", 'W/"old"', 'W/"new"'),
        ("missing_get_validator_after_strong_head", '"old"', None),
        ("changed_strong_to_weak", '"old"', 'W/"new"'),
    ]:
        response = Mock(status_code=200)
        response.headers = {"ETag": etag_after} if etag_after else {}
        response.iter_content.return_value = iter([b"id\n1\n"])
        client = MagicMock()
        client.get.return_value.__enter__.return_value = response
        expected = {"size_bytes": 5, "source_url": distribution.url, "http": {"ETag": etag_before}}
        try:
            transfer(client, pending, expected, checksum_pinned=False)
            results[label] = "accepted_by_default_policy"
        except ValueError as error:
            results[label] = str(error)
        pending.unlink(missing_ok=True)

    shp = work / "missing-tail.shp"
    header = bytearray(100)
    struct.pack_into(">i", header, 0, 9994)
    struct.pack_into(">i", header, 24, 70)
    struct.pack_into("<ii", header, 28, 1000, 1)
    shp.write_bytes(header)
    geo = work / "late-property.geojson"
    write_json(geo, {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": None, "properties": {"a": 1}},
        {"type": "Feature", "geometry": None, "properties": {"b": 2}},
    ]})
    stats = profile_geojson(geo, "fixture", None)
    return {"csv_validator_accepted_json_message": True, "default_etag_policy_cases": results,
            "shp_with_missing_tail_accepted": profile_shp(shp)["record_count"] == 0,
            "geojson_late_field_b_nulls_expected": 1,
            "geojson_late_field_b_nulls_reported": stats["columns"][1]["null_count"]}


def spreadsheet_evidence(paths, work):
    result = {}
    nfr = openpyxl.load_workbook(paths["ispra-emissioni-pol-nfr-2026"], read_only=True, data_only=True)
    result["nfr_2024"] = {
        "edition_and_period_header": [[value for value in row if value is not None]
            for row in nfr["2024"].iter_rows(min_row=4, max_row=7, values_only=True)],
        "pollutant_and_unit_headers": [list(row) for row in nfr["2024"].iter_rows(
            min_row=11, max_row=13, max_col=33, values_only=True)],
    }
    nfr.close()
    with zipfile.ZipFile(paths["ispra-emissioni-ghg-crt-2026"]) as archive:
        member = next(name for name in archive.namelist() if re.search(r"2024.*\.xlsx$", name, re.I))
        book = openpyxl.load_workbook(io.BytesIO(archive.read(member)), read_only=True, data_only=True)
        sheet = book["Table1"]
        rows = list(sheet.iter_rows(max_row=8, max_col=22, values_only=True))
        result["crt_2024"] = {"member": member, "sheet": sheet.title, "header_tokens": [
            str(v) for row in rows for v in row if isinstance(v, str)]}
        book.close()
    for key in ("iss-lago-albano-2018-2019", "iss-lago-trasimeno-2020"):
        with zipfile.ZipFile(paths[key]) as archive:
            result[key] = {"metadata_members": [name for name in archive.namelist() if name.endswith(".txt")]}
    with database(work) as db:
        relation, _ = ods_table(db, paths["arpa-veneto-pfas-acque-prelevate"], work)
        col = next(name for name in relation.columns if name.startswith("Somma di 4 PFAS"))
        relation.create_view("pfas")
        # Examples limited to standalone qualifier tokens rather than sampling records.
        columns = [name for name in relation.columns if re.search(r"\((?:ng|µg|mg)/[lL]\)", name)]
        counts = db.execute("""SELECT count(*) FILTER (WHERE v = '< LOQ'),
            count(*) FILTER (WHERE v = '<10'), count(*) FILTER (WHERE v = '(-)'),
            count(*) FILTER (WHERE v IS NULL) FROM pfas UNPIVOT INCLUDE NULLS (v FOR c IN ("""
            + ", ".join('"' + name.replace('"', '""') + '"' for name in columns) + "))").fetchone()
        result["pfas"] = {"example_sum_field": col, "matched_header_fields": len(columns),
                          "exact_literal_cell_counts": dict(zip(("< LOQ", "<10", "(-)", "null"), counts, strict=True))}
    return result


def measured(paths, work):
    result = {}
    with database(work) as db:
        path = work / "puglia-dates.csv"
        path.write_text(decoded_text(paths["arpa-puglia-acque-potabili-2024"]), encoding="utf-8")
        db.read_csv(str(path), delimiter=";", all_varchar=True, header=True).create_view("source")
        field = date_sql("DATA")
        result["puglia_water_2024_date_anomalies"] = db.execute(f"""SELECT DATA, cast(dt AS VARCHAR), count(*)
            FROM (SELECT DATA, {field} AS dt FROM source) WHERE year(dt) <> 2024 OR dt IS NULL
            GROUP BY DATA, dt ORDER BY DATA""").fetchall()
        for key, example_fields in (
            ("arpa-fvg-aria-no2", ("data_misura", "param_abbrev", "ora_media_oraria_max")),
            ("arpa-puglia-qualita-aria-2023-01", ("data_di_misurazione", "inquinante_misurato")),
        ):
            relation = db.read_csv(str(paths[key]), header=True, all_varchar=True)
            relation.create_view("source", replace=True)
            fields = ", ".join(map(ident, relation.columns))
            example = ", ".join(map(ident, example_fields))
            examples = db.execute(f"""SELECT DISTINCT {example}, n
                FROM (SELECT {fields}, count(*) AS n FROM source GROUP BY ALL)
                WHERE n > 1 ORDER BY n DESC, {example} LIMIT 3""").fetchall()
            result[key] = {"example_fields": [*example_fields, "exact_multiplicity"],
                           "top_multiplicity_examples": examples}
    for key in ("comune-firenze-controlli-rumore-2013", "comune-firenze-superamenti-rumore-2013"):
        with zipfile.ZipFile(paths[key]) as archive:
            name, = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            reader = csv.reader(io.StringIO(archive.read(name).decode("latin-1")))
            next(reader)
            absolute, fraction = list(reader)
            result[key] = {"member": name, "row_labels": [absolute[0], fraction[0]],
                           "sum_of_numeric_source_category_counts": sum(int(n) for n in absolute[1:] if n.isdecimal()),
                           "embedded_licence_file": any(name.endswith("/licenza.txt") for name in archive.namelist())}
    radon = list(csv.DictReader(io.StringIO(decoded_text(paths["arpa-puglia-radon"]))))
    result["puglia_radon"] = [{"location_kind": r["tipo"], "reported_count": r["N misurazioni"],
                             "reported_mean": r["Media"], "reported_year": r["anno"]} for r in radon]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "pin", "output", "scratch"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    if any(path.resolve().is_relative_to(args.archive.resolve()) for path in (args.output, args.scratch)):
        parser.error("output and scratch must be outside the archive")
    paths = {}
    for row in read_json(args.pin):
        path = args.archive / "raw" / row["dataset_id"] / row["snapshot_id"] / row["filename"]
        if digest(path) != row["sha256"]:
            raise ValueError(f"Pinned payload checksum mismatch: {path}")
        paths.setdefault(row["dataset_id"], path)
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix="audit-fixtures-") as directory:
        work = Path(directory)
        write_json(args.output, {"offline_fixtures": fixture_checks(work), "measured": measured(paths, work),
                                "spreadsheet_evidence": spreadsheet_evidence(paths, work)})


if __name__ == "__main__":
    main()
