"""Read-only methodology consultation queue and prepared-example interface.

The queue YAML and optional prepared-examples JSON are read as immutable
internal evidence. Proposals, prepared examples and illustrative visual
comparisons remain unapproved consultation material; no decisions are recorded
and no approval is ever inferred.
"""

from __future__ import annotations

import base64
import binascii
import copy
import errno
import hashlib
import json
import math
import os
import re
import stat
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml


SCHEMA_VERSION = 1
INTERNAL_VISIBILITY = "internal_only"
PUBLICATION_STATE = "withheld"
QUEUE_SOURCE = "decisions/methodology.yaml"
EXAMPLES_SOURCE = "docs/ws3/methodology-examples.json"
ALLOWED_EXAMPLE_KEYS = frozenset({
    "prepared_examples",
    "representations",
    "visual_comparisons",
    "related_links",
})
MAX_STATIC_BYTES = 5 * 1024 * 1024
MAX_QUEUE_BYTES = 8 * 1024 * 1024
MAX_EXAMPLES_BYTES = 16 * 1024 * 1024
MAX_QUERY_CHARS = 200
MAX_CURSOR_CHARS = 8192
MAX_CURSOR_OFFSET = 1_000_000
CURSOR_VERSION = 1

_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)
_CURSOR_TEXT = re.compile(r"[A-Za-z0-9_-]+")

_LIMITATIONS_PREFIX = (
    "Interfaccia interna di sola lettura per la preparazione della consultazione "
    "(internal_only); pubblicazione ritenuta (withheld).",
    "Proposte, esempi preparati e confronti visuali non sono approvati, non sono "
    "raccomandazioni di esperti e non costituiscono interpretazioni vincolanti.",
)
_LIMITATIONS_SUFFIX = (
    "Gli esempi preparati derivano da evidenza interna sigillata e restano materiale "
    "di preparazione, non decisioni scientifiche o di pubblicazione.",
    "I confronti visuali sono solo illustrativi; non stabiliscono comparabilità, "
    "copertura o conclusioni scientifiche.",
    "Nessuna decisione di pubblicazione o sui diritti viene assunta da questa "
    "interfaccia; i contenuti restano interni e non pubblicati.",
)


def _limitations_for_records(records: list[dict[str, Any]]) -> list[str]:
    total = len(records)
    pending = sum(
        1 for record in records
        if record["status"] == "awaiting_human_review"
    )
    if total > 0 and pending == total:
        status_text = (
            f"Tutte le {total} domande della coda caricata sono in attesa di "
            "revisione umana; nessuna decisione è registrata e nessuna "
            "approvazione viene dedotta."
        )
    else:
        other = total - pending
        status_text = (
            f"La coda caricata contiene {total} domande, di cui {pending} in "
            f"attesa di revisione umana e {other} con altri stati; nessuna "
            "decisione è registrata e nessuna approvazione viene dedotta."
        )
    return [
        *_LIMITATIONS_PREFIX,
        status_text,
        *_LIMITATIONS_SUFFIX,
    ]


class MethodologyQueryError(ValueError):
    """An explicit validation or path-safety failure in the methodology query."""

    def __init__(self, message: str, *, code: str = "methodology_query_error"):
        super().__init__(message)
        self.code = code


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"unsupported JSON constant {value!r}")


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return " ".join(stripped.casefold().split())


class _UniqueKeyLoader(yaml.SafeLoader):
    """YAML loader that rejects duplicate mapping keys instead of overwriting."""


def _construct_unique_mapping(
    loader: _UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False
) -> dict[object, object]:
    loader.flatten_mapping(node)
    mapping: dict[object, object] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError as error:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                "found an unhashable mapping key",
                key_node.start_mark,
            ) from error
        if duplicate:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate mapping key {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def _read_bytes(path: str | Path, label: str, max_bytes: int, code: str) -> bytes:
    raw_path = Path(path)
    try:
        resolved = raw_path.resolve(strict=False)
    except (OSError, RuntimeError) as error:
        raise MethodologyQueryError(
            f"{label} cannot be resolved", code=code
        ) from error
    if "environmental-data-storage" in resolved.parts:
        raise MethodologyQueryError(
            f"{label} must not be inside the environmental-data-storage archive",
            code=code,
        )
    try:
        descriptor = os.open(resolved, _OPEN_FLAGS)
    except FileNotFoundError as error:
        raise MethodologyQueryError(f"{label} is missing", code=code) from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise MethodologyQueryError(
                f"{label} is a symlink and is not accepted", code=code
            ) from error
        raise MethodologyQueryError(
            f"{label} cannot be opened: {error.strerror or error}", code=code
        ) from error
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise MethodologyQueryError(
                f"{label} is not a regular file", code=code
            )
        if info.st_size > max_bytes:
            raise MethodologyQueryError(
                f"{label} exceeds the bounded read limit", code=code
            )
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            data = file.read(max_bytes + 1)
        after = os.fstat(descriptor)
    except MethodologyQueryError:
        raise
    except OSError as error:
        raise MethodologyQueryError(
            f"{label} cannot be read: {error.strerror or error}", code=code
        ) from error
    finally:
        os.close(descriptor)
    if (
        len(data) != info.st_size
        or after.st_size != info.st_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise MethodologyQueryError(
            f"{label} changed while being read", code=code
        )
    return data


def _require_string(value: object, field: str, request_id: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MethodologyQueryError(
            f"request {request_id!r}: {field} must be a non-empty string",
            code="invalid_queue",
        )
    return value


def _require_string_list(value: object, field: str, request_id: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise MethodologyQueryError(
            f"request {request_id!r}: {field} must be a non-empty list",
            code="invalid_queue",
        )
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise MethodologyQueryError(
                f"request {request_id!r}: {field} entries must be non-empty strings",
                code="invalid_queue",
            )
        result.append(item)
    return result


def _optional_string_list(value: object, field: str, request_id: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise MethodologyQueryError(
            f"request {request_id!r}: {field} must be a list when present",
            code="invalid_queue",
        )
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise MethodologyQueryError(
                f"request {request_id!r}: {field} entries must be non-empty strings",
                code="invalid_queue",
            )
        result.append(item)
    return result


def _parse_queue(raw: bytes) -> tuple[list[dict[str, Any]], str]:
    queue_sha256 = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise MethodologyQueryError(
            "queue YAML is not valid UTF-8", code="invalid_queue"
        ) from error
    try:
        document = yaml.load(text, Loader=_UniqueKeyLoader)
    except yaml.YAMLError as error:
        raise MethodologyQueryError(
            "could not read queue YAML", code="invalid_queue"
        ) from error
    if not isinstance(document, dict) or "requests" not in document:
        raise MethodologyQueryError(
            "queue must be a mapping containing a requests list",
            code="invalid_queue",
        )
    requests = document["requests"]
    if not isinstance(requests, list):
        raise MethodologyQueryError(
            "queue requests must be a list", code="invalid_queue"
        )
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, request in enumerate(requests):
        if not isinstance(request, dict):
            raise MethodologyQueryError(
                f"request at index {index} must be a mapping",
                code="invalid_queue",
            )
        request_id = request.get("id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise MethodologyQueryError(
                f"request at index {index}: id must be a non-empty string",
                code="invalid_queue",
            )
        if request_id in seen_ids:
            raise MethodologyQueryError(
                f"duplicate request id: {request_id}",
                code="invalid_queue",
            )
        seen_ids.add(request_id)
        record: dict[str, Any] = {
            "id": request_id,
            "status": _require_string(
                request.get("status"), "status", request_id
            ),
        }
        if "category" in request:
            record["category"] = _require_string(
                request.get("category"), "category", request_id
            )
        record["disciplines"] = _require_string_list(
            request.get("disciplines"), "disciplines", request_id
        )
        record["affected_datasets"] = _require_string_list(
            request.get("affected_datasets"), "affected_datasets", request_id
        )
        record["problem"] = _require_string(
            request.get("problem"), "problem", request_id
        )
        record["evidence"] = {
            "citations": _require_string_list(
                request.get("evidence"), "evidence", request_id
            ),
            "representative_examples": _optional_string_list(
                request.get("representative_examples"),
                "representative_examples",
                request_id,
            ),
        }
        record["prepared"] = {
            "examples": [],
            "representations": [],
            "visual_comparisons": [],
            "related_links": [],
        }
        record["unresolved_decision"] = {
            "proposal_status": "not_approved",
            "proposal": _require_string(
                request.get("proposal"), "proposal", request_id
            ),
            "alternatives": _optional_string_list(
                request.get("alternatives"), "alternatives", request_id
            ),
            "potential_interpretations": _optional_string_list(
                request.get("potential_interpretations"),
                "potential_interpretations",
                request_id,
            ),
        }
        record["required_expertise"] = _require_string(
            request.get("required_expertise"), "required_expertise", request_id
        )
        record["proposed_interview_questions"] = _require_string_list(
            request.get("questions_for_experts"),
            "questions_for_experts",
            request_id,
        )
        record["visualisation_consequences"] = _require_string_list(
            request.get("visualisation_consequences"),
            "visualisation_consequences",
            request_id,
        )
        record["decision_history"] = []
        record["decision_history_status"] = "no_recorded_decisions"
        records.append(record)
    records.sort(key=lambda record: record["id"])
    return records, queue_sha256


def _is_number(value: object) -> bool:
    return (
        type(value) in (int, float)
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _validate_safe_url(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    if any(
        ord(char) < 0x20
        or 0x7F <= ord(char) <= 0x9F
        or char.isspace()
        for char in value
    ):
        return False
    if "\\" in value:
        return False
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return False
    if parsed.scheme not in {"http", "https"}:
        return False
    if not parsed.netloc or not parsed.hostname:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    if "@" in parsed.netloc:
        return False
    if port is not None and not (0 < port <= 65535):
        return False
    if parsed.hostname in {"127.0.0.1", "localhost"}:
        if port is None or not parsed.path.startswith("/"):
            return False
    return True


def _validate_prepared_examples(value: object, request_id: str) -> list[str]:
    if not isinstance(value, list):
        raise MethodologyQueryError(
            f"examples {request_id!r}: prepared_examples must be a list",
            code="invalid_examples",
        )
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise MethodologyQueryError(
                f"examples {request_id!r}: prepared_examples entries must be non-empty strings",
                code="invalid_examples",
            )
        result.append(item)
    return result


def _validate_representations(value: object, request_id: str) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise MethodologyQueryError(
            f"examples {request_id!r}: representations must be a list",
            code="invalid_examples",
        )
    result: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {
            "stage", "label", "content",
        }:
            raise MethodologyQueryError(
                f"examples {request_id!r}: representation keys are invalid",
                code="invalid_examples",
            )
        for key in ("stage", "label", "content"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise MethodologyQueryError(
                    f"examples {request_id!r}: representation {key} is invalid",
                    code="invalid_examples",
                )
        result.append({
            "stage": item["stage"],
            "label": item["label"],
            "content": item["content"],
        })
    return result


def _validate_visual_comparisons(
    value: object, request_id: str
) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise MethodologyQueryError(
            f"examples {request_id!r}: visual_comparisons must be a list",
            code="invalid_examples",
        )
    result: list[dict[str, Any]] = []
    for comparison in value:
        if not isinstance(comparison, dict) or set(comparison) != {
            "title", "caption", "unit", "max_value", "items",
        }:
            raise MethodologyQueryError(
                f"examples {request_id!r}: visual comparison keys are invalid",
                code="invalid_examples",
            )
        for key in ("title", "caption", "unit"):
            if not isinstance(comparison[key], str) or not comparison[key].strip():
                raise MethodologyQueryError(
                    f"examples {request_id!r}: visual comparison {key} is invalid",
                    code="invalid_examples",
                )
        max_value = comparison["max_value"]
        if max_value is not None and not (
            _is_number(max_value) and max_value > 0
        ):
            raise MethodologyQueryError(
                f"examples {request_id!r}: visual comparison max_value is invalid",
                code="invalid_examples",
            )
        items = comparison["items"]
        if not isinstance(items, list):
            raise MethodologyQueryError(
                f"examples {request_id!r}: visual comparison items must be a list",
                code="invalid_examples",
            )
        validated_items: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict) or set(item) != {
                "label", "value", "display", "note",
            }:
                raise MethodologyQueryError(
                    f"examples {request_id!r}: visual comparison item keys are invalid",
                    code="invalid_examples",
                )
            if not isinstance(item["label"], str) or not item["label"].strip():
                raise MethodologyQueryError(
                    f"examples {request_id!r}: visual item label is invalid",
                    code="invalid_examples",
                )
            if not isinstance(item["display"], str):
                raise MethodologyQueryError(
                    f"examples {request_id!r}: visual item display is invalid",
                    code="invalid_examples",
                )
            if not isinstance(item["note"], str):
                raise MethodologyQueryError(
                    f"examples {request_id!r}: visual item note is invalid",
                    code="invalid_examples",
                )
            item_value = item["value"]
            if item_value is not None and not _is_number(item_value):
                raise MethodologyQueryError(
                    f"examples {request_id!r}: visual item value is invalid",
                    code="invalid_examples",
                )
            validated_items.append(copy.deepcopy(item))
        result.append({
            "title": comparison["title"],
            "caption": comparison["caption"],
            "unit": comparison["unit"],
            "max_value": max_value,
            "items": validated_items,
        })
    return result


def _validate_related_links(value: object, request_id: str) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise MethodologyQueryError(
            f"examples {request_id!r}: related_links must be a list",
            code="invalid_examples",
        )
    result: list[dict[str, Any]] = []
    for link in value:
        if not isinstance(link, dict) or set(link) != {
            "label", "url", "note",
        }:
            raise MethodologyQueryError(
                f"examples {request_id!r}: related link keys are invalid",
                code="invalid_examples",
            )
        if not isinstance(link["label"], str) or not link["label"].strip():
            raise MethodologyQueryError(
                f"examples {request_id!r}: related link label is invalid",
                code="invalid_examples",
            )
        if not _validate_safe_url(link["url"]):
            raise MethodologyQueryError(
                f"examples {request_id!r}: related link URL is not allowed",
                code="invalid_examples",
            )
        if not isinstance(link["note"], str):
            raise MethodologyQueryError(
                f"examples {request_id!r}: related link note is invalid",
                code="invalid_examples",
            )
        result.append({
            "label": link["label"],
            "url": link["url"],
            "note": link["note"],
        })
    return result


def _parse_examples(
    raw: bytes, queue_ids: set[str]
) -> tuple[dict[str, dict[str, list[Any]]], str]:
    examples_sha256 = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise MethodologyQueryError(
            "examples JSON is not valid UTF-8", code="invalid_examples"
        ) from error
    try:
        document = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError, RecursionError) as error:
        raise MethodologyQueryError(
            "examples JSON is not valid JSON", code="invalid_examples"
        ) from error
    if not isinstance(document, dict):
        raise MethodologyQueryError(
            "examples JSON must be an object", code="invalid_examples"
        )
    if type(document.get("schema_version")) is not int or document[
        "schema_version"
    ] != 1:
        raise MethodologyQueryError(
            "examples JSON schema_version must be 1", code="invalid_examples"
        )
    records = document.get("records")
    if not isinstance(records, dict):
        raise MethodologyQueryError(
            "examples JSON records must be a mapping", code="invalid_examples"
        )
    parsed: dict[str, dict[str, list[Any]]] = {}
    for request_id, record in records.items():
        if not isinstance(request_id, str) or request_id not in queue_ids:
            raise MethodologyQueryError(
                f"examples JSON references unknown request id {request_id!r}",
                code="invalid_examples",
            )
        if not isinstance(record, dict):
            raise MethodologyQueryError(
                f"examples record {request_id!r} must be an object",
                code="invalid_examples",
            )
        unknown = set(record) - ALLOWED_EXAMPLE_KEYS
        if unknown:
            raise MethodologyQueryError(
                f"examples record {request_id!r} contains unknown keys",
                code="invalid_examples",
            )
        examples = (
            _validate_prepared_examples(record["prepared_examples"], request_id)
            if "prepared_examples" in record else []
        )
        representations = (
            _validate_representations(record["representations"], request_id)
            if "representations" in record else []
        )
        visual = (
            _validate_visual_comparisons(
                record["visual_comparisons"], request_id
            )
            if "visual_comparisons" in record else []
        )
        links = (
            _validate_related_links(record["related_links"], request_id)
            if "related_links" in record else []
        )
        parsed[request_id] = {
            "examples": examples,
            "representations": representations,
            "visual_comparisons": visual,
            "related_links": links,
        }
    return parsed, examples_sha256


class MethodologyQuery:
    """Read-only query facade for a validated methodology queue."""

    def __init__(
        self,
        queue_path: str | Path,
        examples_path: str | Path | None = None,
    ):
        queue_raw = _read_bytes(
            queue_path, "queue file", MAX_QUEUE_BYTES, "invalid_queue"
        )
        records, queue_sha256 = _parse_queue(queue_raw)
        self.queue_sha256 = queue_sha256
        self.product_release = "methodology-" + queue_sha256[:16]
        self._examples_path = (
            Path(examples_path) if examples_path is not None else None
        )
        self.examples_sha256: str | None = None
        queue_ids = {record["id"] for record in records}
        prepared_by_id: dict[str, dict[str, list[Any]]] = {}
        if examples_path is not None:
            examples_raw = _read_bytes(
                examples_path,
                "examples file",
                MAX_EXAMPLES_BYTES,
                "invalid_examples",
            )
            prepared_by_id, self.examples_sha256 = _parse_examples(
                examples_raw, queue_ids
            )
        for record in records:
            prepared = prepared_by_id.get(record["id"])
            if prepared is not None:
                record["prepared"] = {
                    "examples": prepared["examples"],
                    "representations": prepared["representations"],
                    "visual_comparisons": prepared["visual_comparisons"],
                    "related_links": prepared["related_links"],
                }
        self._records = records
        self._limitations = _limitations_for_records(records)
        self._records_by_id = {record["id"]: record for record in records}
        self._statuses = sorted({record["status"] for record in records})
        self._categories = sorted({
            record["category"] for record in records if "category" in record
        })
        self._datasets = sorted({
            dataset
            for record in records
            for dataset in record["affected_datasets"]
        })

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------
    def provenance(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = [{
            "source": QUEUE_SOURCE,
            "queue_sha256": self.queue_sha256,
            "kind": "methodology_queue",
        }]
        if self.examples_sha256 is not None:
            items.append({
                "source": EXAMPLES_SOURCE,
                "examples_sha256": self.examples_sha256,
                "kind": "methodology_examples",
            })
        return items

    def limitations(self) -> list[str]:
        return list(self._limitations)

    # ------------------------------------------------------------------
    # Summary and detail
    # ------------------------------------------------------------------
    def summary(self) -> dict[str, Any]:
        status_counts = dict(sorted(Counter(
            record["status"] for record in self._records
        ).items()))
        category_counts = dict(sorted(Counter(
            record["category"] for record in self._records if "category" in record
        ).items()))
        dataset_count = len({
            dataset
            for record in self._records
            for dataset in record["affected_datasets"]
        })
        missing_original_examples_count = sum(
            1 for record in self._records
            if not record["evidence"]["representative_examples"]
        )
        prepared_examples_count = sum(
            1 for record in self._records
            if record["prepared"]["examples"]
        )
        visual_comparison_count = sum(
            1 for record in self._records
            if record["prepared"]["visual_comparisons"]
        )
        all_pending = bool(self._records) and all(
            record["status"] == "awaiting_human_review"
            for record in self._records
        )
        queue_status = (
            "all_pending"
            if all_pending
            else ("empty" if not self._records else "not_all_pending")
        )
        return {
            "total_questions": len(self._records),
            "status_counts": status_counts,
            "category_counts": category_counts,
            "dataset_count": dataset_count,
            "missing_original_examples_count": missing_original_examples_count,
            "prepared_examples_count": prepared_examples_count,
            "visual_comparison_count": visual_comparison_count,
            "decision_history_count": 0,
            "decision_history_status": "no_recorded_decisions",
            "approved_by_agents": 0,
            "queue_status": queue_status,
            "visibility": INTERNAL_VISIBILITY,
            "publication_state": PUBLICATION_STATE,
            "product_release": self.product_release,
            "queue_sha256": self.queue_sha256,
        }

    def get_question(self, id: object) -> dict[str, Any] | None:  # noqa: A002
        if not isinstance(id, str) or not id:
            return None
        record = self._records_by_id.get(id)
        if record is None:
            return None
        return copy.deepcopy(record)

    # ------------------------------------------------------------------
    # List / search
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_limit(limit: object) -> int:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
            or limit > 100
        ):
            raise MethodologyQueryError(
                "limit must be an integer between 1 and 100",
                code="invalid_limit",
            )
        return limit

    @staticmethod
    def _validate_q(q: object) -> tuple[str, str]:
        if not isinstance(q, str):
            raise MethodologyQueryError("q must be a string", code="invalid_query")
        trimmed = q.strip()
        if len(trimmed) > MAX_QUERY_CHARS:
            raise MethodologyQueryError(
                f"q must be at most {MAX_QUERY_CHARS} characters",
                code="invalid_query",
            )
        return trimmed, _normalize(trimmed)

    def _validate_filters(
        self, status: object, category: object, dataset: object
    ) -> dict[str, str | None]:
        def check(value: object, label: str, allowed: list[str]) -> str | None:
            if value is None:
                return None
            if not isinstance(value, str) or value not in allowed:
                raise MethodologyQueryError(
                    f"invalid {label} filter", code="invalid_query"
                )
            return value

        return {
            "status": check(status, "status", self._statuses),
            "category": check(category, "category", self._categories),
            "dataset": check(dataset, "dataset", self._datasets),
        }

    def _encode_cursor(
        self,
        *,
        normalized_query: str,
        filters: dict[str, str | None],
        limit: int,
        offset: int,
    ) -> str:
        payload = {
            "v": CURSOR_VERSION,
            "release": self.product_release,
            "kind": "methodology_questions",
            "query": normalized_query,
            "filters": filters,
            "limit": limit,
            "offset": offset,
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        payload["integrity"] = hashlib.sha256(
            b"edh-methodology-cursor-v1:" + canonical
        ).hexdigest()[:32]
        raw = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    def _decode_cursor(
        self,
        cursor: object,
        *,
        normalized_query: str,
        filters: dict[str, str | None],
        limit: int,
    ) -> int:
        if (
            not isinstance(cursor, str)
            or not cursor
            or len(cursor) > MAX_CURSOR_CHARS
            or _CURSOR_TEXT.fullmatch(cursor) is None
        ):
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        padded = cursor + "=" * (-len(cursor) % 4)
        try:
            raw = base64.b64decode(padded, altchars=b"-_", validate=True)
        except (binascii.Error, ValueError) as error:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            ) from error
        if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != cursor:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        try:
            document = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (
            UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError
        ) as error:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            ) from error
        expected_keys = {
            "v", "release", "kind", "query", "filters", "limit", "offset",
            "integrity",
        }
        if not isinstance(document, dict) or set(document) != expected_keys:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        integrity = document["integrity"]
        payload = {
            key: document[key]
            for key in ("v", "release", "kind", "query", "filters", "limit", "offset")
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        expected_integrity = hashlib.sha256(
            b"edh-methodology-cursor-v1:" + canonical
        ).hexdigest()[:32]
        if not isinstance(integrity, str) or integrity != expected_integrity:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if type(document["v"]) is not int or document["v"] != CURSOR_VERSION:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if (
            document["release"] != self.product_release
            or document["kind"] != "methodology_questions"
        ):
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if document["query"] != normalized_query or document["filters"] != filters:
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if (
            isinstance(document["limit"], bool)
            or type(document["limit"]) is not int
            or document["limit"] != limit
        ):
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        offset = document["offset"]
        if (
            isinstance(offset, bool)
            or type(offset) is not int
            or offset < 0
            or offset > MAX_CURSOR_OFFSET
        ):
            raise MethodologyQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        return offset

    @staticmethod
    def _other_search_text(record: dict[str, Any]) -> str:
        parts: list[str] = [record["problem"]]
        if "category" in record:
            parts.append(record["category"])
        parts.extend(record["affected_datasets"])
        parts.extend(record["evidence"]["citations"])
        parts.extend(record["evidence"]["representative_examples"])
        parts.extend(record["prepared"]["examples"])
        return _normalize(" ".join(parts))

    def list_questions(
        self,
        q: object = "",
        status: object = None,
        category: object = None,
        dataset: object = None,
        limit: object = 50,
        cursor: object = None,
    ) -> dict[str, Any]:
        trimmed_q, normalized_q = self._validate_q(q)
        validated_filters = self._validate_filters(status, category, dataset)
        validated_limit = self._validate_limit(limit)
        offset = 0
        if cursor is not None:
            offset = self._decode_cursor(
                cursor,
                normalized_query=normalized_q,
                filters=validated_filters,
                limit=validated_limit,
            )
        candidates: list[tuple[tuple[object, ...], dict[str, Any]]] = []
        for record in self._records:
            if (
                validated_filters["status"] is not None
                and record["status"] != validated_filters["status"]
            ):
                continue
            if (
                validated_filters["category"] is not None
                and record.get("category") != validated_filters["category"]
            ):
                continue
            if (
                validated_filters["dataset"] is not None
                and validated_filters["dataset"] not in record["affected_datasets"]
            ):
                continue
            if trimmed_q == "":
                sort_key: tuple[object, ...] = (record["id"],)
            else:
                id_key = _normalize(record["id"])
                if normalized_q == "":
                    if record["id"] != trimmed_q:
                        continue
                    rank = 0
                elif normalized_q == id_key:
                    rank = 0
                elif id_key.startswith(normalized_q):
                    rank = 1
                elif normalized_q in id_key:
                    rank = 2
                elif normalized_q in self._other_search_text(record):
                    rank = 3
                else:
                    continue
                sort_key = (rank, record["id"])
            candidates.append((sort_key, copy.deepcopy(record)))
        candidates.sort(key=lambda pair: pair[0])
        total = len(candidates)
        page = [
            item for _key, item in candidates[offset:offset + validated_limit]
        ]
        next_cursor = None
        if offset + validated_limit < total:
            next_cursor = self._encode_cursor(
                normalized_query=normalized_q,
                filters=validated_filters,
                limit=validated_limit,
                offset=offset + validated_limit,
            )
        return {
            "items": page,
            "total": total,
            "limit": validated_limit,
            "query": trimmed_q,
            "filters": validated_filters,
            "next_cursor": next_cursor,
        }
