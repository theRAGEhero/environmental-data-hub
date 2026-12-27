import hashlib
import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile


def now() -> str:
    return datetime.now(UTC).isoformat()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def write_json(path: Path, data: object) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path, algorithm: str = "sha256") -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, lambda: hashlib.new(algorithm, usedforsecurity=False)).hexdigest()


def storage_bytes(root: Path) -> int:
    return sum(path.stat().st_size for path in root.rglob("*") if path.is_file() and not path.is_symlink())


def check_space(root: Path, needed: int, cap: int) -> None:
    existing = next(path for path in (root, *root.parents) if path.exists())
    available = min(cap - storage_bytes(root), shutil.disk_usage(existing).free)
    if needed > available:
        raise ValueError(f"operation needs {needed:,} additional bytes; budget available: {max(available, 0):,}")


def snapshots(root: Path, dataset_id: str = "*"):
    for path in sorted((root / "raw").glob(f"{dataset_id}/*/manifest.json")):
        yield path.parent, read_json(path)
