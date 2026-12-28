import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/export_consultation.py"
QUEUE = ROOT / "decisions/methodology.yaml"


def load_module():
    spec = importlib.util.spec_from_file_location("export_consultation", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


export_consultation = load_module()


def request_record(request_id: str, **overrides):
    record = {
        "id": request_id,
        "status": "awaiting_human_review",
        "category": "scientific_methodology",
        "affected_datasets": [f"dataset-{request_id}"],
        "problem": f"Problem for {request_id}.",
        "evidence": [f"https://example.invalid/{request_id}", f"docs/{request_id}.md"],
        "proposal": f"Proposal for {request_id} (not a rule).",
        "alternatives": ["Recorded alternative interpretation."],
        "required_expertise": "Fixture specialist",
        "disciplines": ["environmental_chemistry", "environmental_statistics"],
        "representative_examples": [f"Fixture example for {request_id}."],
        "potential_interpretations": ["Recorded potential interpretation."],
        "visualisation_consequences": ["Do not draw an unsupported chart."],
        "questions_for_experts": [f"Question for {request_id}?"],
    }
    record.update(overrides)
    return record


def write_queue(path: Path, records):
    path.write_text(
        yaml.safe_dump({"requests": records}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


@pytest.fixture
def fixture_queue(tmp_path):
    queue = tmp_path / "queue.yaml"
    records = [
        request_record("z-last", problem="Problème qualité.", proposal="Proposition café."),
        {
            "id": "a-first",
            "status": "awaiting_human_review",
            "affected_datasets": ["dataset-a"],
            "problem": "Minimal fixture record.",
            "evidence": ["https://example.invalid/a"],
            "proposal": "Minimal proposal.",
            "required_expertise": "Fixture specialist",
            "disciplines": ["hydrology"],
            "visualisation_consequences": ["Keep the source label."],
            "questions_for_experts": ["What does the label mean?"],
        },
    ]
    write_queue(queue, records)
    return queue


def test_json_export_is_sorted_versioned_and_preserves_source_content(fixture_queue):
    records = export_consultation.load_queue(fixture_queue)
    assert [record["id"] for record in records] == ["a-first", "z-last"]

    payload = export_consultation.build_payload(records)
    assert payload["version"] == 1
    assert [record["id"] for record in payload["records"]] == ["a-first", "z-last"]

    first, last = payload["records"]
    assert first["evidence"]["representative_examples"] == []
    assert first["unresolved_decision"]["alternatives"] == []
    assert first["unresolved_decision"]["potential_interpretations"] == []
    assert first["proposed_interview_questions"] == ["What does the label mean?"]

    assert last["problem"] == "Problème qualité."
    assert last["evidence"]["citations"] == [
        "https://example.invalid/z-last",
        "docs/z-last.md",
    ]
    assert last["evidence"]["representative_examples"] == [
        "Fixture example for z-last."
    ]
    assert last["unresolved_decision"]["proposal"] == "Proposition café."
    assert last["unresolved_decision"]["proposal_status"] == "not_approved"
    assert last["unresolved_decision"]["alternatives"] == [
        "Recorded alternative interpretation."
    ]
    assert last["unresolved_decision"]["potential_interpretations"] == [
        "Recorded potential interpretation."
    ]
    assert last["proposed_interview_questions"] == ["Question for z-last?"]
    assert last["visualisation_consequences"] == ["Do not draw an unsupported chart."]

    rendered = export_consultation.render_json(payload)
    assert rendered == export_consultation.render_json(payload)
    assert "Problème qualité." in rendered
    assert "\\u00e9" not in rendered
    parsed = json.loads(rendered)
    assert parsed == payload


def test_markdown_export_is_short_sectioned_and_labels_proposal_unapproved(fixture_queue):
    records = export_consultation.load_queue(fixture_queue)
    rendered = export_consultation.render_markdown(
        export_consultation.build_payload(records)
    )
    assert rendered == export_consultation.render_markdown(
        export_consultation.build_payload(records)
    )
    assert rendered.startswith("# Methodology consultation export\n\nVersion: 1\n")
    assert "Records: 2" in rendered
    assert rendered.index("## `a-first`") < rendered.index("## `z-last`")
    assert "**Proposal (not approved):** Proposition café." in rendered
    assert "Alternatives recorded in the queue:" in rendered
    assert "Potential interpretations recorded in the queue:" in rendered
    assert "### Proposed interview questions" in rendered
    assert "### Visualisation consequences" in rendered
    assert "Problème qualité." in rendered


@pytest.mark.parametrize("output_format", ["json", "markdown"])
def test_cli_writes_only_selected_format_to_stdout(fixture_queue, output_format):
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--queue",
            str(fixture_queue),
            "--format",
            output_format,
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert result.stderr == ""
    if output_format == "json":
        payload = json.loads(result.stdout)
        assert payload["version"] == 1
        assert [record["id"] for record in payload["records"]] == [
            "a-first",
            "z-last",
        ]
    else:
        assert "## `a-first`" in result.stdout
        assert "**Proposal (not approved):**" in result.stdout


def test_rejects_duplicate_ids(tmp_path):
    queue = tmp_path / "duplicate.yaml"
    write_queue(queue, [request_record("same"), request_record("same")])
    with pytest.raises(ValueError, match="duplicate request id: same"):
        export_consultation.load_queue(queue)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--queue", str(queue), "--format", "json"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "duplicate request id: same" in result.stderr
    assert result.stdout == ""


def test_rejects_missing_inputs_and_required_fields(tmp_path):
    missing = tmp_path / "absent.yaml"
    with pytest.raises(ValueError, match="queue file is missing"):
        export_consultation.load_queue(missing)

    malformed = tmp_path / "malformed.yaml"
    malformed.write_text("not_requests: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="requests list"):
        export_consultation.load_queue(malformed)

    for field in (
        "id",
        "status",
        "affected_datasets",
        "problem",
        "evidence",
        "proposal",
        "required_expertise",
        "disciplines",
        "visualisation_consequences",
        "questions_for_experts",
    ):
        record = request_record("missing-field")
        del record[field]
        queue = tmp_path / f"missing-{field}.yaml"
        write_queue(queue, [record])
        with pytest.raises(ValueError):
            export_consultation.load_queue(queue)

    empty_list_record = request_record("empty-evidence", evidence=[])
    queue = tmp_path / "empty-list.yaml"
    write_queue(queue, [empty_list_record])
    with pytest.raises(ValueError, match="evidence must be a non-empty list"):
        export_consultation.load_queue(queue)


def test_actual_queue_has_22_sorted_records_in_both_formats():
    records = export_consultation.load_queue(QUEUE)
    assert len(records) == 22
    ids = [record["id"] for record in records]
    assert ids == sorted(ids)
    assert len(ids) == len(set(ids))

    payload = export_consultation.build_payload(records)
    json_rendered = export_consultation.render_json(payload)
    parsed = json.loads(json_rendered)
    assert parsed["version"] == 1
    assert len(parsed["records"]) == 22
    assert parsed["records"] == records

    markdown_rendered = export_consultation.render_markdown(payload)
    assert "Records: 22" in markdown_rendered
    for record_id in ids:
        assert f"## `{record_id}`" in markdown_rendered
    assert "**Proposal (not approved):**" in markdown_rendered
    assert all(
        record["unresolved_decision"]["proposal_status"] == "not_approved"
        for record in records
    )
