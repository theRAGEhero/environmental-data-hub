import argparse
import csv
import json
import os
import sys
from pathlib import Path

import yaml

from . import acquire as acquisition
from .catalog import Dataset, load_catalogue
from .importing import import_snapshot
from .profile import profile_completeness, profile_snapshot
from .storage import read_json, snapshots, storage_bytes, write_json


def positive_int(value: str) -> int:
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def nonnegative_seconds(value: str) -> float:
    number = float(value)
    if not 0 <= number < float("inf"):
        raise argparse.ArgumentTypeError("must be finite and at least zero")
    return number


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="Environmental Data Hub operator CLI")
    cli.add_argument("--catalogue", type=Path, default=Path("catalog/datasets"))
    cli.add_argument("--storage", type=Path, default=os.environ.get("EDH_STORAGE"))
    cli.add_argument("--storage-limit", type=positive_int, default=10 * 1024**3, help="byte budget")
    cli.add_argument("--transfer-limit", type=positive_int, default=250 * 1024**2, help="bytes per transfer")
    cli.add_argument("--extraction-limit", type=positive_int, default=1024**3, help="expanded bytes per archive")
    cli.add_argument("--request-delay", type=nonnegative_seconds, default=0.25, help="seconds between HTTP requests")
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("list", "export"):
        command = commands.add_parser(name)
        command.add_argument("--domain")
        command.add_argument("--search")
        if name == "export":
            command.add_argument("--format", choices=("json", "csv"), default="json")
    for name in ("verify", "download", "resume", "profile"):
        command = commands.add_parser(name)
        selection = command.add_mutually_exclusive_group(required=True)
        selection.add_argument("dataset", nargs="?")
        selection.add_argument("--all", action="store_true")
        if name in {"download", "resume"}:
            command.add_argument("--dry-run", action="store_true")
    for name in ("status", "coverage", "failures", "reviews", "storage"):
        commands.add_parser(name)
    import_command = commands.add_parser("import-snapshot")
    import_command.add_argument("dataset_id")
    import_command.add_argument("--source", type=Path, required=True)
    import_command.add_argument("--provenance", required=True)
    import_command.add_argument("--expected-sha256")
    import_command.add_argument("--upstream-downloaded-at")
    import_command.add_argument("--original-source-url")
    return cli


def catalogue_rows(catalogue: dict[str, Dataset], root: Path) -> list[dict]:
    rows = {dataset_id: {
        "id": dataset_id, "name": item.name, "publisher": item.publisher, "domain": item.domain,
        "access_status": item.access_status, "download_status": "not_downloaded",
        "profiling_status": "not_profiled", "integration_status": item.integration_status,
        "license": item.license, "geographic_coverage": None,
        "catalogue_temporal_coverage": item.temporal_coverage,
        "measured_sampling_year_min": None, "measured_sampling_year_max": None,
        "measured_observation_start": None, "measured_observation_end": None,
        "measured_spatial_bounds": None,
        "snapshot_count": 0, "profiled_snapshot_count": 0,
        "partial_profile_count": 0, "unprofiled_snapshot_count": 0,
    } for dataset_id, item in catalogue.items()}
    for _, manifest in snapshots(root):
        dataset_id = manifest["dataset_id"]
        if dataset_id not in rows:
            continue
        row = rows[dataset_id]
        row["snapshot_count"] += 1
        row["download_status"] = "downloaded"
        row["geographic_coverage"] = catalogue[dataset_id].geographic_coverage
        path = root / "profiles" / dataset_id / manifest["snapshot_id"] / "profile.json"
        if path.is_file():
            profile = read_json(path)
            for file in profile["files"]:
                checks = file.get("documented_field_checks", {})
                years = checks.get("sampling_year", {})
                for field, key, combine in (("minimum", "measured_sampling_year_min", min),
                                            ("maximum", "measured_sampling_year_max", max)):
                    if (value := years.get(field)) is not None:
                        row[key] = value if row[key] is None else combine(row[key], value)
                for field, combine in (("observation_start", min), ("observation_end", max)):
                    key = f"measured_{field}"
                    if (value := checks.get(field)) is not None:
                        row[key] = value if row[key] is None else combine(row[key], value)
                if geometry := file.get("geometry"):
                    row["measured_spatial_bounds"] = {"crs": geometry["crs"],
                                                      "bounds": geometry["bounds_native_coordinates"]}
            if profile_completeness(profile)["profiling_status"] == "profiled":
                row["profiled_snapshot_count"] += 1
            else:
                row["partial_profile_count"] += 1
        else:
            row["unprofiled_snapshot_count"] += 1
    for row in rows.values():
        if row["snapshot_count"] == 0:
            row["profiling_status"] = "not_profiled"
        elif row["partial_profile_count"] > 0:
            row["profiling_status"] = "partial"
        elif row["profiled_snapshot_count"] == 0:
            row["profiling_status"] = "not_profiled"
        elif row["unprofiled_snapshot_count"] > 0:
            row["profiling_status"] = "partial"
        else:
            row["profiling_status"] = "profiled"
    return list(rows.values())


def failed_runs(root: Path) -> list[dict]:
    logs = (read_json(path) for path in (root / "logs").glob("*/*.json"))
    return sorted((entry for entry in logs if entry["status"] == "failed"),
                  key=lambda entry: entry["timestamp"])


def report(catalogue: dict[str, Dataset], root: Path) -> dict:
    rows = catalogue_rows(catalogue, root)
    return {
        "catalogued_datasets": len(rows),
        "identified_publishers": len({row["publisher"] for row in rows if row["publisher"]}),
        "distributions_with_verified_headers": sum(row["access_status"] == "verified_headers" for row in rows),
        "distributions_with_verified_api": sum(row["access_status"] == "verified_api" for row in rows),
        "datasets_with_verified_wfs": sum(row["access_status"] == "verified_wfs" for row in rows),
        "documented_access_paths": sum(row["access_status"] == "documented" for row in rows),
        "unverified_discovery_leads": sum(row["access_status"] == "discovered" for row in rows),
        "datasets_downloaded": sum(row["snapshot_count"] > 0 for row in rows),
        "datasets_profiled": sum(row["profiling_status"] == "profiled" for row in rows),
        "datasets_partially_profiled": sum(row["profiling_status"] == "partial" for row in rows),
        "local_storage_bytes": storage_bytes(root),
        "acquired_domains": sorted({row["domain"] for row in rows if row["snapshot_count"]}),
        "datasets": [{**row, "access_notes": catalogue[row["id"]].access_notes,
                      "access_restrictions": catalogue[row["id"]].access_restrictions,
                      "human_review_required": catalogue[row["id"]].human_review_required} for row in rows],
        "failed_runs": failed_runs(root),
    }


def print_json(data: object) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def select(args, catalogue: dict[str, Dataset], root: Path) -> list[Dataset]:
    if not args.all:
        if args.dataset not in catalogue:
            raise ValueError(f"unknown dataset: {args.dataset}")
        return [catalogue[args.dataset]]
    if args.command == "profile":
        ids = {manifest["dataset_id"] for _, manifest in snapshots(root)}
    elif args.command == "resume":
        ids = {path.parent.parent.name for path in (root / "staging").glob("*/*/transfer.json")}
    elif args.command == "verify":
        ids = {item.id for item in catalogue.values() if item.distribution is not None}
    else:
        ids = {item.id for item in catalogue.values() if item.eligible}
    return [dataset for dataset in catalogue.values() if dataset.id in ids]


def run_operation(args, catalogue: dict[str, Dataset], root: Path) -> int:
    failed = False
    for dataset in select(args, catalogue, root):
        try:
            if args.command == "verify":
                if dataset.distribution is None:
                    raise ValueError("no catalogued distribution; review official documentation")
                with acquisition.session(args.request_delay) as client:
                    print_json({"dataset_id": dataset.id, **acquisition.preflight(client, dataset.distribution)})
            elif args.command == "profile":
                found = list(snapshots(root, dataset.id))
                if not found:
                    raise ValueError("no acquired snapshots")
                for directory, manifest in found:
                    result = profile_snapshot(dataset, directory, manifest, root, args.storage_limit,
                                              args.extraction_limit)
                    print(f"{dataset.id} {manifest['snapshot_id']}: "
                          f"{result['profiled_file_count']}/{result['file_count']} files profiled")
            else:
                result = acquisition.acquire(dataset, root, args.storage_limit, args.transfer_limit,
                                             args.request_delay, args.dry_run)
                print_json(result)
        except Exception as error:
            failed = True
            print(f"{dataset.id}: {error}", file=sys.stderr)
            if args.command == "profile":
                acquisition.log(root, dataset.id, {"status": "failed", "operation": "profile", "error": str(error)})
    return int(failed)


def run(args) -> int:
    catalogue = load_catalogue(args.catalogue)
    repository = args.catalogue.resolve().parent.parent
    project_root = Path(__file__).resolve().parents[2]
    root = (args.storage or repository.parent / "environmental-data-storage").expanduser().resolve()
    if (repository == root or repository in root.parents
            or project_root == root or project_root in root.parents):
        raise ValueError("data storage must be outside the repository")
    if args.command == "import-snapshot":
        if args.dataset_id not in catalogue:
            raise ValueError(f"unknown dataset: {args.dataset_id}")
        print_json(import_snapshot(
            catalogue[args.dataset_id], root, args.source,
            provenance_note=args.provenance,
            expected_sha256=args.expected_sha256,
            original_retrieved_at=args.upstream_downloaded_at,
            original_source_url=args.original_source_url,
            cap=args.storage_limit,
        ))
        return 0
    if args.command in {"verify", "download", "resume", "profile"}:
        return run_operation(args, catalogue, root)
    if args.command in {"list", "export"}:
        rows = [row for row in catalogue_rows(catalogue, root)
                if (not args.domain or args.domain == row["domain"])
                and (not args.search or args.search.casefold() in
                     f"{row['id']} {row['name']} {row['publisher']}".casefold())]
        if args.command == "list":
            for row in rows:
                print(f"{row['id']}\t{row['access_status']}\t{row['profiling_status']}\t{row['name']}")
        elif args.format == "csv":
            fields = list(rows[0]) if rows else list(next(iter(catalogue_rows(catalogue, root)), {"id": None}))
            writer = csv.DictWriter(sys.stdout, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        else:
            print_json(rows)
    elif args.command == "storage":
        print_json({"path": str(root), "bytes": storage_bytes(root), "limit_bytes": args.storage_limit})
    elif args.command == "failures":
        print_json(failed_runs(root))
    elif args.command == "reviews":
        print_json(yaml.safe_load((repository / "decisions" / "methodology.yaml").read_text(encoding="utf-8")))
    else:
        data = report(catalogue, root)
        write_json(root / "metadata" / f"{args.command}.json", data)
        print_json(data)
    return 0


def main() -> int:
    args = parser().parse_args()
    try:
        return run(args)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
