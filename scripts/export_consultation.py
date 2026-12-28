#!/usr/bin/env python3
"""Export the methodology consultation queue as deterministic JSON or Markdown.

The export is a rendering of the queue only. Proposals remain explicitly labelled
as unapproved proposals and the source wording, citations and examples are
preserved without inference.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

VERSION = 1


def _require_string(value: Any, field: str, request_id: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"request {request_id!r}: {field} must be a non-empty string")
    return value


def _require_string_list(value: Any, field: str, request_id: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"request {request_id!r}: {field} must be a non-empty list")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(
                f"request {request_id!r}: {field} entries must be non-empty strings"
            )
        result.append(item)
    return result


def _optional_string_list(value: Any, field: str, request_id: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"request {request_id!r}: {field} must be a list when present")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(
                f"request {request_id!r}: {field} entries must be non-empty strings"
            )
        result.append(item)
    return result


def load_queue(path: Path) -> list[dict[str, Any]]:
    """Load, validate and sort methodology requests by stable id."""
    if not path.is_file():
        raise ValueError(f"queue file is missing: {path}")

    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ValueError(f"could not read queue YAML: {error}") from error

    if not isinstance(document, dict) or "requests" not in document:
        raise ValueError("queue must be a mapping containing a requests list")
    requests = document["requests"]
    if not isinstance(requests, list):
        raise ValueError("queue requests must be a list")

    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, request in enumerate(requests):
        if not isinstance(request, dict):
            raise ValueError(f"request at index {index} must be a mapping")

        request_id = request.get("id")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError(f"request at index {index}: id must be a non-empty string")
        if request_id in seen_ids:
            raise ValueError(f"duplicate request id: {request_id}")
        seen_ids.add(request_id)

        record: dict[str, Any] = {
            "id": request_id,
            "status": _require_string(request.get("status"), "status", request_id),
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
        records.append(record)

    records.sort(key=lambda record: record["id"])
    return records


def build_payload(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {"version": VERSION, "records": records}


def render_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _markdown_list(items: list[str], indent: str = "") -> list[str]:
    return [f"{indent}- {item}" for item in items]


def render_markdown(payload: dict[str, Any]) -> str:
    records = payload["records"]
    lines = [
        "# Methodology consultation export",
        "",
        f"Version: {payload['version']}",
        "",
        f"Records: {len(records)}",
        "",
    ]
    for record in records:
        lines.append(f"## `{record['id']}`")
        lines.append("")
        lines.append(f"- **Status:** `{record['status']}`")
        if "category" in record:
            lines.append(f"- **Category:** `{record['category']}`")
        lines.append(
            "- **Disciplines:** " + ", ".join(f"`{item}`" for item in record["disciplines"])
        )
        lines.append(
            "- **Affected datasets:** "
            + ", ".join(f"`{item}`" for item in record["affected_datasets"])
        )
        lines.append(f"- **Required expertise:** {record['required_expertise']}")
        lines.extend(["", "### Problem", "", record["problem"]])
        lines.extend(["", "### Evidence", ""])
        lines.append("Citations:")
        lines.extend(_markdown_list(record["evidence"]["citations"]))
        if record["evidence"]["representative_examples"]:
            lines.append("")
            lines.append("Representative examples:")
            lines.extend(_markdown_list(record["evidence"]["representative_examples"]))
        decision = record["unresolved_decision"]
        lines.extend(["", "### Unresolved decision", ""])
        lines.append(f"**Proposal (not approved):** {decision['proposal']}")
        if decision["alternatives"]:
            lines.extend(["", "Alternatives recorded in the queue:"])
            lines.extend(_markdown_list(decision["alternatives"]))
        if decision["potential_interpretations"]:
            lines.extend(["", "Potential interpretations recorded in the queue:"])
            lines.extend(_markdown_list(decision["potential_interpretations"]))
        lines.extend(["", "### Proposed interview questions", ""])
        lines.extend(_markdown_list(record["proposed_interview_questions"]))
        lines.extend(["", "### Visualisation consequences", ""])
        lines.extend(_markdown_list(record["visualisation_consequences"]))
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export the methodology consultation queue to stdout."
    )
    parser.add_argument(
        "--queue",
        required=True,
        type=Path,
        help="Path to decisions/methodology.yaml",
    )
    parser.add_argument(
        "--format",
        required=True,
        choices=("json", "markdown"),
        help="Output format written to stdout",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        records = load_queue(args.queue)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    payload = build_payload(records)
    output = render_json(payload) if args.format == "json" else render_markdown(payload)
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
