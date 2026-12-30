#!/usr/bin/env python3
"""Deterministic operator helper for the optional Protomaps PMTiles basemap.

This script is never run by the citizen build or by the read-only server. It
verifies a downloaded PMTiles archive, writes its deterministic sidecar
``italy.pmtiles.json``, and can print (or explicitly execute) the pinned
go-pmtiles ``extract`` command for the Italy bounding box.

Pinned acquisition parameters (measured archive sizes: maxzoom 12 ~550 MiB,
maxzoom 13 ~1.2 GB):
    source URL: https://build.protomaps.com/20261230.pmtiles
    bbox:       [6.63, 36.62, 18.52, 47.09]
    maxzoom:    13

No network access happens at import time or during ``verify`` /
``write-sidecar``. ``extract`` only prints the command unless ``--execute`` is
explicitly passed.

Usage:
    python3 scripts/citizen_basemap_tiles.py verify italy.pmtiles \
        [--expected-sha256 HEX]
    python3 scripts/citizen_basemap_tiles.py write-sidecar italy.pmtiles
    python3 scripts/citizen_basemap_tiles.py extract \
        --pmtiles-bin /path/to/pmtiles --output italy.pmtiles [--execute]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Mapping

SOURCE_URL = "https://build.protomaps.com/20261230.pmtiles"
BBOX = [6.63, 36.62, 18.52, 47.09]
# Measured archive sizes: maxzoom 12 ~550 MiB; maxzoom 13 ~1.2 GB.
MAXZOOM = 13
BUILD_DATE = "2026-12-30"
# Fill with the pinned SHA-256 once the archive hash is known; verify_pmtiles
# also accepts --expected-sha256 or a sidecar sha256 field.
EXPECTED_SHA256 = "462e4446a53532d77d185e18d69255821429067061ff9e04d3aae3a60b0a6865"

MAX_PMTILES_BYTES = 8 * 1024 * 1024 * 1024
MAX_SIDECAR_BYTES = 1024 * 1024
PMTILES_MAGIC = b"PMTiles"
CHUNK_BYTES = 1024 * 1024
DEFAULT_BBOX_TEXT = ",".join(f"{value:g}" for value in BBOX)
SHA256_HEX = re.compile(r"[0-9a-fA-F]{64}")

SOURCE = "Protomaps Basemap v4 (OpenStreetMap-derived)"
ATTRIBUTION = "© OpenStreetMap contributors"
LICENSE = (
    "ODbL (OpenStreetMap data); Protomaps basemap code BSD-3-Clause / design CC0"
)


class TilesError(ValueError):
    """A PMTiles verification or sidecar contract failed."""


def sha256_file(path: str | Path) -> str:
    """Stream-hash a file with SHA-256 without loading it into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _sidecar_path(path: str | Path) -> Path:
    candidate = Path(path)
    if candidate.suffix == ".json":
        return candidate
    return Path(str(candidate) + ".json")


def read_sidecar(path: str | Path) -> dict[str, Any] | None:
    """Read an optional sidecar JSON object; return None when absent."""
    sidecar = _sidecar_path(path)
    if not sidecar.exists() and not sidecar.is_symlink():
        return None
    if sidecar.is_symlink() or not sidecar.is_file():
        raise TilesError(f"sidecar is not a regular file: {sidecar}")
    try:
        info = sidecar.stat()
        if info.st_size > MAX_SIDECAR_BYTES:
            raise TilesError(f"sidecar exceeds {MAX_SIDECAR_BYTES} bytes")
        raw = sidecar.read_bytes()
    except OSError as error:
        raise TilesError(f"sidecar cannot be read: {sidecar}") from error
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise TilesError(f"sidecar is not valid JSON: {sidecar}") from error
    if not isinstance(document, dict):
        raise TilesError(f"sidecar must be a JSON object: {sidecar}")
    return document


def write_sidecar(
    path: str | Path, document: Mapping[str, Any]
) -> Path:
    """Atomically write deterministic sidecar JSON (sorted keys)."""
    if not isinstance(document, Mapping):
        raise TilesError("sidecar document must be a mapping")
    sidecar = _sidecar_path(path)
    try:
        payload = (
            json.dumps(
                dict(document),
                ensure_ascii=False,
                sort_keys=True,
                indent=2,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise TilesError("sidecar document is not valid JSON") from error
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=sidecar.parent,
        prefix=f".{sidecar.name}.",
        suffix=".tmp",
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, sidecar)
    except OSError as error:
        raise TilesError(f"sidecar cannot be written: {sidecar}") from error
    finally:
        temporary.unlink(missing_ok=True)
    return sidecar


def _inspect_pmtiles_file(path: str | Path) -> tuple[int, str]:
    file_path = Path(path)
    if file_path.is_symlink() or not file_path.is_file():
        raise TilesError(
            f"PMTiles archive is missing or not a regular file: {file_path}"
        )
    try:
        size = file_path.stat().st_size
    except OSError as error:
        raise TilesError(f"PMTiles archive cannot be inspected: {file_path}") from error
    if size <= 0:
        raise TilesError(f"PMTiles archive is empty: {file_path}")
    if size > MAX_PMTILES_BYTES:
        raise TilesError(
            f"PMTiles archive exceeds {MAX_PMTILES_BYTES} bytes: {file_path}"
        )
    try:
        with file_path.open("rb") as handle:
            magic = handle.read(len(PMTILES_MAGIC))
    except OSError as error:
        raise TilesError(f"PMTiles archive cannot be read: {file_path}") from error
    if magic != PMTILES_MAGIC:
        raise TilesError(f"invalid PMTiles magic bytes in {file_path}")
    try:
        digest = sha256_file(file_path)
    except OSError as error:
        raise TilesError(f"PMTiles archive cannot be hashed: {file_path}") from error
    return int(size), digest


def verify_pmtiles(
    path: str | Path,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify magic, size and SHA-256 against argument/constant/sidecar."""
    file_path = Path(path)
    size, digest = _inspect_pmtiles_file(file_path)
    sidecar = read_sidecar(file_path)
    sidecar_sha256: str | None = None
    if sidecar is not None:
        if "sha256" in sidecar:
            value = sidecar["sha256"]
            if (
                not isinstance(value, str)
                or SHA256_HEX.fullmatch(value) is None
            ):
                raise TilesError("sidecar sha256 must be a 64-char hex digest")
            sidecar_sha256 = value.lower()
            if sidecar_sha256 != digest:
                raise TilesError(
                    f"sidecar sha256 mismatch for {file_path}: "
                    f"sidecar {sidecar_sha256}, actual {digest}"
                )
        if "bytes" in sidecar:
            value = sidecar["bytes"]
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value != size
            ):
                raise TilesError(
                    f"sidecar bytes mismatch for {file_path}: "
                    f"sidecar {value!r}, actual {size}"
                )
    expected = expected_sha256
    if expected is None and EXPECTED_SHA256:
        expected = EXPECTED_SHA256
    if expected is not None:
        if (
            not isinstance(expected, str)
            or SHA256_HEX.fullmatch(expected.strip()) is None
        ):
            raise TilesError("expected sha256 must be a 64-char hex digest")
        expected = expected.strip().lower()
        if digest != expected:
            raise TilesError(
                f"sha256 mismatch for {file_path}: "
                f"expected {expected}, actual {digest}"
            )
    elif sidecar_sha256 is not None:
        expected = sidecar_sha256
    return {
        "path": str(file_path),
        "filename": file_path.name,
        "bytes": size,
        "sha256": digest,
        "expected_sha256": expected,
        "verified": expected is not None,
        "sidecar": (
            str(_sidecar_path(file_path)) if sidecar is not None else None
        ),
    }


def build_sidecar_document(
    path: str | Path,
    *,
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a deterministic sidecar document for a verified archive."""
    file_path = Path(path)
    size, digest = _inspect_pmtiles_file(file_path)
    existing = read_sidecar(file_path) or {}
    document: dict[str, Any] = dict(existing)
    defaults: dict[str, Any] = {
        "filename": file_path.name,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "build_date": BUILD_DATE,
        "bbox": list(BBOX),
        "maxzoom": MAXZOOM,
        "license": LICENSE,
        "attribution": ATTRIBUTION,
    }
    for key, value in defaults.items():
        if key not in document or document[key] is None:
            document[key] = value
    if overrides:
        for key, value in overrides.items():
            if value is not None:
                document[key] = value
    document["filename"] = file_path.name
    document["bytes"] = size
    document["sha256"] = digest
    return document


def _parse_bbox(text: str) -> list[float]:
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 4:
        raise TilesError("bbox must have four comma-separated numbers")
    try:
        values = [float(part) for part in parts]
    except ValueError as error:
        raise TilesError("bbox must contain numbers") from error
    if not all(value == value and abs(value) != float("inf") for value in values):
        raise TilesError("bbox must contain finite numbers")
    return values


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify a Protomaps PMTiles archive and manage its deterministic "
            "sidecar for the local Terra Italia basemap."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    verify = subparsers.add_parser(
        "verify", help="Validate magic, size and SHA-256 of a PMTiles archive."
    )
    verify.add_argument("path", type=Path)
    verify.add_argument(
        "--expected-sha256",
        help="Expected SHA-256 hex digest (overrides the sidecar/constant).",
    )

    sidecar = subparsers.add_parser(
        "write-sidecar",
        help="Write <archive>.json with pinned defaults and computed hash.",
    )
    sidecar.add_argument("path", type=Path)
    sidecar.add_argument("--source-url")
    sidecar.add_argument("--build-date")
    sidecar.add_argument("--maxzoom", type=int)
    sidecar.add_argument("--bbox", help="west,south,east,north")
    sidecar.add_argument("--source")
    sidecar.add_argument("--attribution")
    sidecar.add_argument("--license", dest="license_name")

    extract = subparsers.add_parser(
        "extract",
        help=(
            "Print the pinned go-pmtiles extract command; run it only with "
            "--execute."
        ),
    )
    extract.add_argument(
        "--pmtiles-bin",
        required=True,
        type=Path,
        help="Operator-supplied path to the go-pmtiles CLI binary.",
    )
    extract.add_argument(
        "--input",
        default=SOURCE_URL,
        help=f"Input archive path or URL (default: {SOURCE_URL}).",
    )
    extract.add_argument("--output", required=True, type=Path)
    extract.add_argument("--bbox", default=DEFAULT_BBOX_TEXT)
    extract.add_argument("--maxzoom", type=int, default=MAXZOOM)
    extract.add_argument(
        "--execute",
        action="store_true",
        help="Actually run the printed command (may access the network).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            result = verify_pmtiles(args.path, args.expected_sha256)
            sys.stdout.write(
                json.dumps(
                    result,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
                + "\n"
            )
            return 0
        if args.command == "write-sidecar":
            bbox = _parse_bbox(args.bbox) if args.bbox is not None else None
            overrides = {
                "source": args.source,
                "source_url": args.source_url,
                "build_date": args.build_date,
                "bbox": bbox,
                "maxzoom": args.maxzoom,
                "license": args.license_name,
                "attribution": args.attribution,
            }
            document = build_sidecar_document(
                args.path, overrides=overrides
            )
            written = write_sidecar(args.path, document)
            sys.stdout.write(
                json.dumps(
                    {"path": str(written), "sidecar": document},
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
                + "\n"
            )
            return 0
        if args.command == "extract":
            command = [
                str(args.pmtiles_bin),
                "extract",
                str(args.input),
                str(args.output),
                f"--bbox={args.bbox}",
                f"--maxzoom={args.maxzoom}",
            ]
            sys.stdout.write(shlex.join(command) + "\n")
            sys.stdout.flush()
            if args.execute:
                subprocess.run(command, check=True)
            return 0
    except (
        TilesError, OSError, ValueError, subprocess.SubprocessError,
    ) as error:
        print(f"citizen_basemap_tiles: {error}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
