#!/usr/bin/env python3
"""Rebuild release-scoped WS2 metadata; never write into the shared archive."""
import argparse
import csv
import importlib.metadata
import io
import json
import re
import shutil
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
import openpyxl
import yaml

from edh.acquire import logical_content_digest
from edh.catalog import load_catalogue
from edh.profile import quote_identifier as ident
from edh.storage import digest, read_json, snapshots, storage_bytes, write_json

ROOT = Path(__file__).resolve().parents[2]
CONFIG = yaml.safe_load(Path(__file__).with_name("families.yaml").read_text())

# These are field-discovery rules, not semantic mappings. Human-scoped identifiers
# and record values are not exported. Full lexical inventories only for these roles.
VOCABULARIES = {
    "CAS_claim": r"^cas$",
    "parameter_or_substance": r"^(?:pollutant|inquinante(?:_misurato)?|parametro|param_abbrev|paramcode(?:\.base\.param)?|nome_standard|prova|radionuclide|parametri)$",
    "unit": r"^(?:unita_misura|um|unit|unità di misura(?: incertezza)?|resunit)$",
    "qualifier": r"^(?:restype|resqualvalue|segno|valore_segno|valore_testuale|exprrestype|dati_insuff|pres_superam|validity|verification|esito del campionamento|esito verifiche|superamenti)$",
    "matrix_or_context": r"^(?:matrice|sampmattype|codice matrice|tipologia_di_acqua_campionata|sampstrategy|samppoint|progtype|aggtype|tipo_prova|contesto campionamento|tipo campione|tipologia monitoraggio|tipologia_di_stazione|categoria acque)$",
    "classification": r"^(?:stato (?:chimico|ecologico)|stato/potenziale ecologico|qualità 2025|qualita$|classe_? ?(?:qualita|limeco)|stato_corrente|stato (?:impianto|depuratore|scarico|unita))",
}
ROLE_FIELDS = {
    "limit_or_uncertainty": r"(^limite|limit[ei]|^res(?:lod|loq|lc|valuncert)|^cc(?:alpha|beta)$|^mar$|incertezza|^sqama$|^sqacma$)",
    "territory": r"(comun[ei]|provincia|regione|country|^prov$|^cod_(?:rip|reg|prov|cm|uts)$|^pro_com(?:_t)?$)",
    "coordinates": r"(longitud|latitud|wgs84|gauss boaga|^geo_[xy]$|^utm_[xy]$|^coord_|coordinate|^shape_)",
    "entity_identifier": r"(stazione|station|campion[ei]|^samp.*id|^resid|^codice|corpo.idrico|^cod_ci|samplingpoint|^id$|^id_|^sit_id$|^objectid$|^chiave$|^punto$|identificativo|accettazione|^cod_impianto$|^unit_locale$)",
    "sampling_context": r"(depth|profondit|rete|monitoraggio|metodo|meth|strateg|frazionegranul|tipopunti|prelev|categoria|sampunit|^prog|aggtype)",
    "result": r"(risultat|^resval|^value$|^valore|^attività specifica|^media|^numero campioni|^enterococchi|^escherichia)",
}
UNIT_HEADER = re.compile(r"(?:\b(?:[µμu]g|mg|ng|g|Bq|cell|cells|kg)\s*[/·]\s*(?:L|m[³3]|kg|g)\b|(?<=\()(?:m|t|%|AE|°C)(?=\))|\bettari(?=\]))", re.I)
GRINS_CLIMATE_UNITS = {"CL_lai_hv": "m²/m²", "CL_lai_lv": "m²/m²", "CL_rh": "%",
                       "CL_ssr": "J/m²", "CL_t2m": "°C", "CL_tp": "mm",
                       "CL_windspeed": "m/s"}
GEOGRAPHIC_ROLES = {
    "region_token": r"^(?:regione|regione_del_comune_principale|nome_regione|cod_reg)$",
    "province_token": r"^(?:prov|provincia|provincia prelievo|provincia_del_comune_principale|cod_prov|nome_provincia|sigla_provincia)$",
    "sampling_country_token": r"^(?:sampCountry|origCountry|repCountry)$",
}


def family_of(dataset_id):
    return next((family for family, pattern in CONFIG["groups"].items()
                 if re.search(pattern, dataset_id)), dataset_id)


def database(work):
    return duckdb.connect(config={"threads": "2", "memory_limit": "1GB",
                                  "autoload_known_extensions": "false",
                                  "autoinstall_known_extensions": "false",
                                  "temp_directory": str(work),
                                  "max_temp_directory_size": "6GB"})


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No records for {path.name}")
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False, sort_keys=True)
                             if isinstance(value, (list, dict)) else value
                             for key, value in row.items()})


def csv_table(db, path, work, profile, options):
    if options:
        parsed = list(csv.reader(io.StringIO(decoded_text(path)), delimiter=options.delimiter or ","))
        trimmed = [row for row in parsed[options.skip_rows:] if any(row)]
        width = max(len(row) for row in trimmed)
        path = work / "prepared.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            for row in trimmed:
                writer.writerow(row + [""] * (width - len(row)))
    elif profile.get("profile_source_encoding") == "latin-1":
        converted = work / "decoded.csv"
        converted.write_text(path.read_bytes().decode("latin-1"), encoding="utf-8")
        path = converted
    return db.read_csv(str(path), header=True, all_varchar=True, normalize_names=False,
                       sample_size=20480)


def decoded_text(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_bytes().decode("latin-1")


def ods_table(db, path, work):
    # XML inventories also record other ODS tables. Use first table for WS1 alignment.
    from xml.etree import ElementTree as ET
    from edh.profile import ODS_NS

    office, table, text = ("{" + ODS_NS[key] + "}" for key in ("office", "table", "text"))
    with zipfile.ZipFile(path) as book:
        doc = ET.fromstring(book.read("content.xml"))
    sheets = doc.findall(f"./{office}body/{office}spreadsheet/{table}table")
    rows = []
    for row in sheets[0].findall(f"{table}table-row"):
        cells = []
        for cell in row:
            if cell.tag not in {table + "table-cell", table + "covered-table-cell"}:
                continue
            value = next((cell.get(office + kind) for kind in
                          ("value", "date-value", "boolean-value", "string-value")
                          if cell.get(office + kind) is not None), None)
            if value is None:
                value = "\n".join("".join(p.itertext()) for p in cell.findall(text + "p"))
            cells.extend([value] * int(cell.get(table + "number-columns-repeated", "1")))
        while cells and cells[-1] == "":
            cells.pop()
        if cells:
            rows.extend([cells] * int(row.get(table + "number-rows-repeated", "1")))
    out = work / "ods.csv"
    width = max(map(len, rows))
    with out.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(row + [""] * (width - len(row)) for row in rows)
    return csv_table(db, out, work, {}, None), [sheet.get(table + "name") for sheet in sheets]


def date_sql(column):
    value = f"trim(cast({ident(column)} AS VARCHAR))"
    return f"""CASE WHEN regexp_full_match({value}, '(19|20)[0-9]{{2}}')
                    THEN try_cast({value} || '-01-01' AS DATE)
                WHEN regexp_matches({value}, '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}')
                    THEN try_cast(left({value}, 10) AS DATE)
                WHEN regexp_full_match({value}, '[0-9]{{1,2}}/[0-9]{{1,2}}/[0-9]{{2}}')
                    THEN cast(try_strptime({value}, '%d/%m/%y') AS DATE)
                ELSE cast(try_strptime(regexp_replace({value}, ' \\(UTC\\)$', ''),
                       ['%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y',
                       '%d/%m/%Y %H:%M', '%d/%m/%Y %H:%M:%S', '%d-%m-%Y %H:%M:%S',
                       '%Y/%m/%d', '%d/%m/%Y %H:%M:%S.%f']) AS DATE) END"""


def field_roles(columns):
    return {role: [col for col in columns if re.search(pattern, col, re.I)]
            for role, pattern in {**ROLE_FIELDS, **VOCABULARIES}.items()}


def workbook_inventory(path, tag, old, sheets, indicators):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for sheet in book.worksheets:
        # Some publisher dimensions are inflated; read only actual XML rows.
        sheet.reset_dimensions()
        row_count = 0
        first_rows = []
        for index, row in enumerate(sheet.values, 1):
            observed = [value for value in row if value is not None and value != ""]
            row_count += bool(observed)
            if index <= 16:
                first_rows.append(row)
        sheets.append({**tag, "sheet": sheet.title, "state": sheet.sheet_state,
                       "nonempty_physical_rows": row_count,
                       "ws1_selected": sheet.title == old.get("selected_worksheet")})
        # Inventory selected header layouts without exporting data rows.
        if tag["family_id"] == "ispra-emissioni-pol-nfr-2026" and sheet.title.isdecimal():
            for index, units in enumerate(first_rows):
                if "NFR Code" not in units:
                    continue
                first_labels, second_labels = first_rows[index - 2:index]
                for column in range(4, min(len(units), len(first_labels))):
                    second = second_labels[column] if column < len(second_labels) else None
                    label = second or first_labels[column]
                    if label and units[column]:
                        indicators.append({**tag, "origin": f"worksheet header ({sheet.title})",
                            "field": " ".join(str(label).split()), "kind": "inventory_header_candidate",
                            "unit_token": str(units[column]), "header_column_1_based": column + 1})
        if (tag["family_id"] == "ispra-emissioni-ghg-crt-2026" and sheet.title == "Table1"
                and "2024-" in tag["member"]):
            headings, units = first_rows[7:9]
            for index in range(2, 10):
                indicators.append({**tag, "origin": "worksheet header (Table1 2024)",
                    "field": str(headings[index]).strip(), "kind": "inventory_header_candidate",
                    "unit_token": units[index] if index < len(units) else None,
                    "header_column_1_based": index + 1})
        if tag["family_id"] == "iss-lake-monitoring":
            indicators.append({**tag, "origin": "worksheet title", "field": sheet.title,
                               "kind": "campaign_variable_hint", "unit_token": None})
    book.close()


def analyse_table(db, relation, tag, old, candidates, outputs):
    columns = relation.columns
    roles = field_roles(columns)
    relation.create_view("source")
    time_roles = {column: role for role, fields in CONFIG["time_fields"].items() for column in fields}
    for column in columns:
        if column not in time_roles:
            continue
        value = date_sql(column)
        lo, hi, parsed, present, out_of_range, epoch = db.execute(f"""
            SELECT min(dt) FILTER (WHERE year(dt) BETWEEN 1900 AND 2100),
                   max(dt) FILTER (WHERE year(dt) BETWEEN 1900 AND 2100),
                   count(dt), count(raw), count(*) FILTER (WHERE year(dt) NOT BETWEEN 1900 AND 2100),
                   count(*) FILTER (WHERE dt = DATE '1970-01-01')
            FROM (SELECT {value} AS dt, {ident(column)} AS raw FROM source)""").fetchone()
        precision = "year" if time_roles[column].endswith("year") else "calendar_day"
        outputs["temporal-observed"].append({**tag, "field": column, "role": time_roles[column],
            "precision": precision, "min": format_date(lo, precision), "max": format_date(hi, precision),
            "parsed": parsed, "present": present, "implausible_year_count": out_of_range,
            "jan_1970_date_count": epoch})
    for role, fields in roles.items():
        for field in fields:
            outputs["field-inventory"].append({**tag, "role": role, "field": field})
            if role in VOCABULARIES:
                scan_vocabulary(db, tag, field, role, outputs["source-vocabulary"])
    for role, pattern in GEOGRAPHIC_ROLES.items():
        for field in columns:
            if re.fullmatch(pattern, field, re.I):
                scan_vocabulary(db, tag, field, role, outputs["geography-observed"])

    for fields in candidates:
        if not set(fields) <= set(columns):
            continue
        parts = ", ".join(map(ident, fields))
        present = " AND ".join(f"nullif(trim(cast({ident(field)} AS VARCHAR)), '') IS NOT NULL"
                               for field in fields)
        total, nonnull, distinct = db.execute(f"""SELECT count(*),
            count(*) FILTER (WHERE {present}),
            count(DISTINCT ({parts})) FILTER (WHERE {present}) FROM source""").fetchone()
        outputs["candidate-keys"].append({**tag, "fields": fields, "rows": total,
            "nonblank_rows": nonnull, "distinct_nonblank_keys": distinct,
            "unique_complete_for_partition": total == distinct})

    for column in columns:
        if (unit := UNIT_HEADER.search(column)) or re.match(r"^(AQ_|CL_|AQI$|Classe LIMeco|Punteggio LIMeco)", column, re.I):
            field = {**tag, "field": column, "origin": "table header",
                     "kind": "wide_field_candidate", "unit_token": unit[0] if unit else None}
            if tag["family_id"] == "grins-aqclim-daily":
                documented = "µg m−3" if column.startswith("AQ_") else GRINS_CLIMATE_UNITS.get(column)
                if documented is not None:
                    field.update(unit_token=documented,
                                 unit_evidence="https://arxiv.org/html/2602.10749v1#S2.T1")
            outputs["indicators"].append(field)
    count = db.execute("SELECT count(*) FROM source").fetchone()[0]
    metrics = {"rows_reread": count, "ws1_rows_match": count == old.get("record_count")}
    if tag["family_id"] in {"arpa-fvg-aria-no2", "arpa-fvg-aria-pm10", "arpa-puglia-qualita-aria"}:
        fields = ", ".join(map(ident, columns))
        unique, max_mult, repeated = db.execute(f"""SELECT count(*), max(n), count(*) FILTER (WHERE n > 1)
            FROM (SELECT {fields}, count(*) AS n FROM source GROUP BY ALL)""").fetchone()
        metrics.update(distinct_rows_reread=unique, excess_exact_rows=count - unique,
                       max_exact_multiplicity=max_mult, repeated_exact_groups=repeated)
    if tag["family_id"] in {"efsa-chemical-contaminants-it", "efsa-pesticides-it"}:
        metrics["result_counts_by_qualifier"] = db.execute("""SELECT resType, count(*),
            count(resVal), count(resValRec), count(resLOD), count(resLOQ) FROM source
            GROUP BY resType ORDER BY resType""").fetchall()
    if tag["family_id"] == "eea-air-quality":
        metrics["negative_rows"], metrics["minus_9999_rows"] = db.execute(
            'SELECT count(*) FILTER (WHERE "Value" < 0), count(*) FILTER (WHERE "Value" = -9999) FROM source'
        ).fetchone()
    return metrics


def format_date(value, precision):
    if value is None:
        return None
    return str(value.year) if precision == "year" else str(value)


def scan_vocabulary(db, tag, field, role, output):
    expression = f"cast({ident(field)} AS VARCHAR)"
    # Retain exact lexical strings as keys. Free-form result values are excluded;
    # their bounded, explicitly selected examples are queried separately.
    if field == "valore_testuale":
        return
    values = db.execute(f"""SELECT {expression}, count(*) FROM source
        WHERE nullif(trim({expression}), '') IS NOT NULL
        GROUP BY 1 ORDER BY 1""").fetchall()
    output.extend({**tag, "field": field, "role": role, "token": token, "n": count}
                  for token, count in values)


def verify(archive, catalogue, pin):
    if pin:
        locations = [(archive / "raw" / row["dataset_id"] / row["snapshot_id"], row) for row in pin]
    else:
        locations = [(folder, None) for folder, _ in snapshots(archive)]
    for folder, expected in locations:
        manifest_path = folder / "manifest.json"
        manifest = read_json(manifest_path)
        dataset_id = folder.parent.name
        profile_path = archive / "profiles" / dataset_id / folder.name / "profile.json"
        profile = read_json(profile_path)
        payload = folder / manifest["filename"]
        release = catalogue[dataset_id]
        sha = digest(payload)
        logical = logical_content_digest(payload, release.distribution.format)
        publisher = manifest.get("publisher_md5")
        if not (sha == manifest["sha256"] == profile["sha256"]
                and folder.name == manifest["snapshot_id"] == profile["snapshot_id"]
                and dataset_id == manifest["dataset_id"] == profile["dataset_id"]
                and payload.stat().st_size == manifest["size_bytes"]
                and (not publisher or digest(payload, "md5") == publisher)
                and (manifest.get("logical_content_digest_version") != 2
                     or logical == manifest.get("logical_content_sha256"))):
            raise ValueError(f"Local verification failed: {folder}")
        row = {key: manifest.get(key) for key in (
            "dataset_id", "snapshot_id", "filename", "sha256", "size_bytes", "publisher_md5",
            "version", "retrieved_at", "source_url", "request_method", "request_parameters",
            "license", "subset", "crs")}
        row.update(manifest_sha256=digest(manifest_path), profile_sha256=digest(profile_path),
                   logical_sha256_v2=logical, profile_claim_all_files=profile["technical_validation"]["all_files_profiled"],
                   publisher_pin_result="matches_recorded_md5" if publisher else "no_recorded_pin")
        if expected and row != expected:
            raise ValueError(f"Frozen manifest/profile or payload changed: {folder}")
        yield row, payload, manifest, profile


def inspect_snapshot(row, payload, profile, dataset, work, outputs):
    family = family_of(dataset.id)
    candidates = CONFIG["families"][family][2] if len(CONFIG["families"][family]) == 3 else []
    container = zipfile.ZipFile(payload) if payload.suffix.lower() == ".zip" else None
    try:
        for old in profile["files"]:
            tag = {"family_id": family, "dataset_id": dataset.id,
                   "snapshot_id": row["snapshot_id"], "member": old["name"]}
            suffix = Path(old["name"]).suffix.lower()
            metrics = {key: old.get(key) for key in (
                "record_count", "all_null_rows", "duplicate_rows_after_first", "profile_status",
                "geometry", "candidate_single_column_keys", "profile_source_encoding")}
            for old_field in old.get("columns", []):
                outputs["column-profile"].append({**tag, **old_field})
            if suffix not in {".csv", ".parquet", ".xlsx", ".ods", ".geojson"}:
                metrics["ws2_scope"] = "geometry_relation_recheck" if suffix in {".dbf", ".shp"} else "metadata_or_unsupported"
                outputs["partitions"].append({**tag, **metrics})
                continue
            source = payload
            if container:
                source = work / f"payload{suffix}"
                with container.open(old["name"]) as inp, source.open("wb") as out:
                    shutil.copyfileobj(inp, out)
            if suffix == ".xlsx":
                workbook_inventory(source, tag, old, outputs["worksheets"], outputs["indicators"])
                metrics["ws2_scope"] = "physical_all_sheets_semantics_partial"
            else:
                with database(work) as db:
                    if suffix == ".csv":
                        options = dataset.distribution.csv_profile if not container else None
                        relation = csv_table(db, source, work, old, options)
                    elif suffix == ".parquet":
                        relation = db.read_parquet(str(source))
                    elif suffix == ".ods":
                        relation, names = ods_table(db, source, work)
                        for index, name in enumerate(names):
                            outputs["worksheets"].append({**tag, "sheet": name, "state": None,
                                "nonempty_physical_rows": None, "ws1_selected": index == 0})
                    else:
                        document = read_json(source)
                        records = [feature["properties"] for feature in document["features"]]
                        geo_csv = work / "properties.csv"
                        names = list(dict.fromkeys(key for record in records for key in record))
                        with geo_csv.open("w", encoding="utf-8", newline="") as stream:
                            writer = csv.DictWriter(stream, fieldnames=names)
                            writer.writeheader()
                            writer.writerows(records)
                        relation = csv_table(db, geo_csv, work, {}, None)
                    metrics.update(analyse_table(db, relation, tag, old, candidates, outputs))
                    metrics["ws2_scope"] = "full_field_queries"
            outputs["partitions"].append({**tag, **metrics})
    finally:
        if container:
            container.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--pin", type=Path, help="Re-run only these exact snapshots and profile bytes")
    parser.add_argument("--scratch", required=True, type=Path)
    args = parser.parse_args()
    archive = args.archive.resolve(strict=True)
    for path in (args.output, args.scratch):
        if path.resolve().is_relative_to(archive):
            parser.error("output and scratch must be outside the archive")
        path.mkdir(parents=True, exist_ok=True)
    catalogue = load_catalogue(ROOT / "catalog/datasets")
    queue = yaml.safe_load((ROOT / "decisions/methodology.yaml").read_text())["requests"]
    outputs = defaultdict(list)
    pin = read_json(args.pin) if args.pin else None
    frozen = []
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix="atlas-") as directory:
        work = Path(directory)
        for row, source, _, profile in verify(archive, catalogue, pin):
            dataset = catalogue[row["dataset_id"]]
            frozen.append(row)
            inspect_snapshot(row, source, profile, dataset, work, outputs)
            print(dataset.id, row["snapshot_id"][:10], flush=True)
    by_id = defaultdict(list)
    for row in frozen:
        by_id[row["dataset_id"]].append(row)
    catalog_rows, family_rows = describe(catalogue, by_id, queue)
    outputs["catalogue"] = catalog_rows
    outputs["families"] = family_rows
    outputs["geography"] = [{key: row[key] for key in (
        "family_id", "dataset_id", "domain", "catalogue_geography", "spatial_resolution",
        "ws2_geographic_scope", "acquired")} for row in catalog_rows]
    outputs["regional-domain-matrix"] = list(regional_domain_matrix(catalog_rows))
    outputs["temporal-declared"] = [{key: row[key] for key in (
        "family_id", "dataset_id", "catalogue_period", "temporal_resolution", "acquired")}
        for row in catalog_rows]
    outputs["licences"] = [{key: row[key] for key in (
        "family_id", "dataset_id", "catalogue_licence", "recorded_snapshot_licences",
        "rights_evidence", "release_landing", "attribution", "source_documented_attribution",
        "access_restrictions",
        "access_notes", "publication_state", "acquired")} for row in catalog_rows]
    build_inventories(outputs)
    for name, rows in outputs.items():
        write_csv(args.output / f"{name}.csv", rows)
    write_json(args.output / "snapshot-lock.json", frozen)
    write_json(args.output / "baseline.json", {
        "catalogue_entries": len(catalogue),
        "distinct_publisher_labels": len({d.publisher for d in catalogue.values() if d.publisher}),
        "acquired_families": len(family_rows), "catalogue_entries_acquired": len(by_id),
        "snapshots_sha256_and_size_verified": len(frozen),
        "raw_payload_bytes": sum(item["size_bytes"] for item in frozen),
        "managed_file_bytes_at_run_end": storage_bytes(archive),
        "publisher_md5_pins_verified": sum(bool(item["publisher_md5"]) for item in frozen),
        "methodology_status_counts": dict(sorted(Counter(item["status"] for item in queue).items())),
        "snapshot_logical_equivalence_groups": equivalences(frozen),
        "distribution_counts_by_domain": dict(sorted(Counter(
            catalogue[key].domain for key in by_id).items())),
        "families_by_product_kind": dict(sorted(Counter(row["kind"] for row in family_rows).items())),
        "engine_versions": {name: importlib.metadata.version(name) for name in
                            ("duckdb", "openpyxl", "PyYAML")},
    })


def equivalences(frozen):
    groups = defaultdict(list)
    for row in frozen:
        groups[(row["dataset_id"], row["logical_sha256_v2"])].append(row["snapshot_id"])
    return [{"dataset_id": dataset_id, "logical_sha256_v2": sha, "snapshot_ids": ids}
            for (dataset_id, sha), ids in groups.items() if len(ids) > 1]


def describe(catalogue, by_id, queue):
    rows = []
    for key, dataset in sorted(catalogue.items()):
        family = family_of(key) if key in by_id else None
        kind, grain, *_ = CONFIG["families"][family] if family else (None, None)
        review_ids = [item["id"] for item in queue if key in item["affected_datasets"]]
        toscana = key.startswith("arpa-toscana-qualita-aria-")
        rights = ("site_notice_only" if key == "ispra-mosaico" else
                  "layer_terms_unresolved" if key == "arpa-piemonte-classificazione-acqua" else
                  "portal_cc_attribution_version_not_pinned" if toscana else
                  "embedded_cc_by_4_with_additional_notice" if key.startswith("iss-lago-") else
                  "embedded_cc_by_4" if key.startswith("comune-firenze-") else
                  "catalogue_claim_requires_distribution_check" if dataset.license else "unknown")
        scope = next((region for prefix, region in CONFIG["regional_scopes"].items()
                      if key.startswith(prefix)), dataset.geographic_coverage) if key in by_id else None
        rows.append({"dataset_id": key, "family_id": family, "acquired": key in by_id,
            "title": dataset.name, "publisher": dataset.publisher, "domain": dataset.domain,
            "matrix": dataset.matrix, "kind": kind, "record_grain_interpretation": grain,
            "catalogue_geography": dataset.geographic_coverage, "spatial_resolution": dataset.spatial_resolution,
            "ws2_geographic_scope": scope,
            "catalogue_period": dataset.temporal_coverage, "temporal_resolution": dataset.temporal_resolution,
            "release_landing": dataset.landing_page, "documentation_url": dataset.documentation_url,
            "access_status": dataset.access_status, "catalogue_licence": dataset.license,
            "recorded_snapshot_licences": sorted({r["license"] for r in by_id.get(key, []) if r["license"]}),
            "rights_evidence": rights, "attribution": dataset.attribution,
            "source_documented_attribution": "Comune di Monsummano Terme via Regione Toscana" if toscana else None,
            "access_restrictions": dataset.access_restrictions, "access_notes": dataset.access_notes,
            "publication_state": "withhold_pending_terms" if rights in {
                "site_notice_only", "layer_terms_unresolved", "unknown"} else "metadata_only_pending_release_review",
            "review_ids": review_ids, "limitations": dataset.limitations, "established_primary_key": None})
    families = []
    for family, (kind, grain, *candidates) in sorted(CONFIG["families"].items()):
        members = [row for row in rows if row["family_id"] == family]
        if not members:
            raise ValueError(f"No acquired members for {family}")
        families.append({"family_id": family, "kind": kind, "record_grain_interpretation": grain,
            "domains": sorted({row["domain"] for row in members}),
            "matrices": sorted({row["matrix"] for row in members if row["matrix"]}),
            "partitions": [row["dataset_id"] for row in members],
            "snapshot_count": sum(len(by_id[row["dataset_id"]]) for row in members),
            "established_primary_key": None, "candidate_composites": candidates[0] if candidates else [],
            "scientific_review_status": "not_approved",
            "review_ids": sorted({rid for row in members for rid in row["review_ids"]})})
    return rows, families


def regional_domain_matrix(catalog_rows):
    regions = ("Abruzzo", "Basilicata", "Calabria", "Campania", "Emilia-Romagna",
               "Friuli-Venezia Giulia", "Lazio", "Liguria", "Lombardia", "Marche", "Molise",
               "Piemonte", "Puglia", "Sardegna", "Sicilia", "Toscana", "Trentino-Alto Adige/Südtirol",
               "Umbria", "Valle d'Aosta/Vallée d'Aoste", "Veneto")
    for region in regions:
        for domain in sorted({row["domain"] for row in catalog_rows}):
            entries = [row for row in catalog_rows if row["acquired"] and row["domain"] == domain
                       and (row["ws2_geographic_scope"] or "").split(" (", 1)[0] == region]
            yield {"region": region, "catalogue_domain": domain,
                   "dedicated_acquired_entries": len(entries),
                   "families": sorted({row["family_id"] for row in entries}),
                   "entries": [row["dataset_id"] for row in entries],
                   "scope": "Dedicated regional/local products only; national footprints excluded"}


def build_inventories(outputs):
    for row in outputs["source-vocabulary"]:
        if row["role"] == "unit":
            outputs["units"].append({**row, "origin": "column values", "canonical_id": None})
        if row["role"] in {"CAS_claim", "parameter_or_substance"}:
            outputs["substances"].append({**row, "origin": "column values",
                "identity": "unreviewed_source_token", "canonical_id": None})
    for row in outputs["indicators"]:
        tag = {key: row[key] for key in ("family_id", "dataset_id", "snapshot_id", "member", "field")}
        tag["header_locator"] = row["origin"]
        if row["unit_token"]:
            outputs["units"].append({**tag, "role": "unit", "token": row["unit_token"],
                                    "n": None, "origin": "documentation" if row.get("unit_evidence") else "header",
                                    "unit_evidence": row.get("unit_evidence"), "canonical_id": None})
        if (row["unit_token"] and row["family_id"] in {
                "arpa-veneto-fiumi-pesticidi", "arpa-veneto-laghi-pesticidi",
                "arpa-veneto-pfas-acque-prelevate", "arpa-veneto-limeco",
                "ispra-emissioni-pol-nfr-2026", "ispra-emissioni-ghg-crt-2026"}
                and row["unit_token"].strip() not in {"TJ NCV"}
                or row["field"].startswith("AQ_mean_")):
            outputs["substances"].append({**tag, "role": "header_parameter_candidate",
                "token": row["field"], "n": None, "origin": "header",
                "identity": "unreviewed_source_token", "canonical_id": None})
    outputs["entities"] = [row for row in outputs["field-inventory"] if row["role"] in {
        "entity_identifier", "coordinates", "territory"}]


if __name__ == "__main__":
    main()
