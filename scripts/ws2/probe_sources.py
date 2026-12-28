#!/usr/bin/env python3
"""Optional bounded probes; no environmental distribution bodies are fetched."""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import requests
import yaml

from atlas import ROOT
from edh.catalog import load_catalogue
from edh.storage import write_json


def get(url, params=None, limit=500_000):
    with requests.get(url, params=params, timeout=(6, 12), stream=True,
                      headers={"User-Agent": "EnvironmentalDataHub/0.1 WS2 metadata review"}) as response:
        body = bytearray()
        for chunk in response.iter_content(chunk_size=8192):
            body.extend(chunk)
            if len(body) >= limit:
                break
        meta = {"status": response.status_code, "final_url": response.url,
                "content_type": response.headers.get("Content-Type")}
        return meta, bytes(body[:limit])


def reference(item):
    name, url = item
    try:
        meta, body = get(url, limit=131_072)
        title = re.search(rb"<title[^>]*>(.*?)</title>", body, re.I | re.S)
        return {"id": name, "url": url, **meta,
                "title_hint": " ".join(title[1].decode("utf-8", "replace").split())[:220] if title else None}
    except requests.RequestException as error:
        return {"id": name, "url": url, "error_type": type(error).__name__}


def socrata(dataset):
    url = urlsplit(dataset.distribution.url)
    view = Path(url.path).stem
    base = f"{url.scheme}://{url.netloc}"
    meta_url = f"{base}/api/views/{view}.json"
    count_url = f"{base}/resource/{view}.json"
    query = parse_qs(url.query)
    record = {"dataset_id": dataset.id, "view": view, "snapshot_query_limit": query.get("$limit"),
              "snapshot_order": query.get("$order"), "metadata_url": meta_url,
              "count_url": count_url, "count_query": {"$select": "count(*)"}}
    for label, endpoint, params in (("before", meta_url, None),
                                      ("count", count_url, record["count_query"]),
                                      ("after", meta_url, None)):
        try:
            response, body = get(endpoint, params)
            record[label] = response
            if response["status"] != 200:
                continue
            data = json.loads(body)
            if label == "count":
                record[label]["source_count"] = int(data[0]["count"])
            else:
                record[label].update(rowsUpdatedAt=data.get("rowsUpdatedAt"),
                                     viewLastModified=data.get("viewLastModified"),
                                     licence_id=data.get("licenseId"))
        except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as error:
            record.setdefault(label, {})["error_type"] = type(error).__name__
    return record


def toscana_package(dataset):
    endpoint = "https://dati.toscana.it/api/3/action/package_show"
    package_id = dataset.landing_page.rsplit("/", 1)[-1]
    record = {"dataset_id": dataset.id, "package_id": package_id, "endpoint": endpoint}
    try:
        meta, body = get(endpoint, {"id": package_id})
        record.update(meta)
        if meta["status"] == 200:
            data = json.loads(body)["result"]
            record.update(title=data.get("title"), owner=data.get("organization", {}).get("title"),
                          licence_id=data.get("license_id"), licence_url=data.get("license_url"),
                          notes=data.get("notes"), metadata_modified=data.get("metadata_modified"),
                          matching_resource_ids=[r["id"] for r in data["resources"]
                                                 if r["url"] == dataset.distribution.url])
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        record["error_type"] = type(error).__name__
    return record


def zenodo_record(item):
    record_id, datasets = item
    url = f"https://zenodo.org/api/records/{record_id}"
    result = {"record_id": record_id, "url": url}
    try:
        meta, body = get(url)
        result.update(meta)
        if meta["status"] == 200:
            data = json.loads(body)
            files = {file["key"]: file for file in data["files"]}
            result.update(doi=data.get("doi"), version=data["metadata"].get("version"),
                          licence=data["metadata"].get("license"), files=[])
            for entry in datasets:
                distribution = entry.distribution
                filename = unquote(Path(urlsplit(distribution.url).path).name)
                remote = files.get(filename, {})
                result["files"].append({"dataset_id": entry.id, "publisher_filename": filename,
                    "publisher_checksum": remote.get("checksum"), "publisher_size": remote.get("size"),
                    "catalogue_md5": distribution.publisher_md5,
                    "checksum_matches_catalogue": remote.get("checksum") == f"md5:{distribution.publisher_md5}",
                    "size_matches_catalogue": remote.get("size") == distribution.size_bytes})
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        result["error_type"] = type(error).__name__
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    references = yaml.safe_load(Path(__file__).with_name("references.yaml").read_text())
    datasets = load_catalogue(ROOT / "catalog/datasets")
    views = [d for d in datasets.values() if d.distribution and re.search(
        r"/resource/[a-z0-9]{4}-[a-z0-9]{4}\.csv(?:\?|$)", d.distribution.url)]
    zenodo = defaultdict(list)
    for datum in sorted(datasets.values(), key=lambda d: d.id):
        if datum.distribution and datum.distribution.publisher_md5:
            record = re.match(r"https://zenodo\.org/records/([0-9]+)/files/", datum.distribution.url)
            if record:
                zenodo[record[1]].append(datum)
    started = datetime.now(UTC).isoformat()
    with ThreadPoolExecutor(max_workers=8) as pool:
        standards = list(pool.map(reference, references.items()))
        counts = list(pool.map(socrata, sorted(views, key=lambda d: d.id)))
        tuscany = list(pool.map(toscana_package, sorted(
            (d for d in datasets.values() if d.id.startswith("arpa-toscana-qualita-aria-")),
            key=lambda d: d.id)))
        checksums = list(pool.map(zenodo_record, sorted(zenodo.items())))
    write_json(args.output, {"checked_at": started, "references": standards, "socrata": counts,
                             "toscana_ckan": tuscany, "zenodo_records": checksums})


if __name__ == "__main__":
    main()
