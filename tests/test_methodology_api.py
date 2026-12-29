import base64
import hashlib
import http.client
import json
import re
import socket
import threading
from decimal import Decimal
from html.parser import HTMLParser
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import pytest
import yaml

from edh import methodology_api
from edh.methodology import (
    MAX_CURSOR_OFFSET,
    MethodologyQuery,
    MethodologyQueryError,
)
from edh.methodology_api import create_server
from edh.municipal_waste import parse_italian_decimal

CSP = (
    "default-src 'self'; style-src 'self'; img-src 'self' data:; "
    "script-src 'self'; connect-src 'self'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)
REPO_ROOT = Path(__file__).resolve().parents[1]


def _request_record(request_id, **overrides):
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


def _write_queue(path, records):
    path.write_text(
        yaml.safe_dump({"requests": records}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def _synthetic_records():
    return [
        _request_record(
            "alpha",
            category="scientific_methodology",
            affected_datasets=["dataset-one", "dataset-two"],
            problem="Exact alpha problem.",
            evidence=["https://example.invalid/alpha", "docs/alpha.md"],
            representative_examples=[],
            proposal="Proposal alpha.",
            alternatives=["Alt alpha."],
            potential_interpretations=["Interpretation alpha."],
            required_expertise="Specialist Alpha",
            disciplines=["environmental_chemistry"],
            visualisation_consequences=["Keep alpha caveat."],
            questions_for_experts=["Question alpha?"],
        ),
        _request_record(
            "alpha-two",
            category="documentary_clarification",
            affected_datasets=["dataset-two"],
            problem="Prefix alpha-two problem.",
            evidence=["docs/alpha-two.md"],
            representative_examples=["Original example alpha-two."],
            proposal="Proposal alpha-two.",
            alternatives=[],
            potential_interpretations=[],
            required_expertise="Specialist Two",
            disciplines=["hydrology"],
            visualisation_consequences=["Keep alpha-two caveat."],
            questions_for_experts=["Question alpha-two?"],
        ),
        _request_record(
            "beta-alpha",
            category="technical_issue",
            affected_datasets=["dataset-three"],
            problem="Beta-alpha id contains the word.",
            evidence=["docs/beta-alpha.md"],
            representative_examples=["Original example beta-alpha."],
            proposal="Proposal beta-alpha.",
            alternatives=[],
            potential_interpretations=[],
            required_expertise="Specialist Beta",
            disciplines=["environmental_statistics"],
            visualisation_consequences=["Keep beta caveat."],
            questions_for_experts=["Question beta-alpha?"],
        ),
        _request_record(
            "gamma",
            category="scientific_methodology",
            affected_datasets=["dataset-one"],
            problem="Problème qualité.",
            evidence=["https://example.invalid/gamma", "docs/gamma.md"],
            representative_examples=["Fixture example for gamma."],
            proposal="Proposition café.",
            alternatives=["Alt gamma."],
            potential_interpretations=["Interpretation gamma."],
            required_expertise="Specialist Gamma",
            disciplines=["environmental_chemistry", "environmental_statistics"],
            visualisation_consequences=["Keep gamma caveat."],
            questions_for_experts=["Question gamma?"],
        ),
        _request_record(
            "delta",
            category="technical_issue",
            affected_datasets=["dataset-four"],
            problem="Delta alpha problem.",
            evidence=["docs/delta.md"],
            representative_examples=["Original example delta."],
            proposal="Proposal delta.",
            alternatives=[],
            potential_interpretations=[],
            required_expertise="Specialist Delta",
            disciplines=["hydrology"],
            visualisation_consequences=["Keep delta caveat."],
            questions_for_experts=["Question delta?"],
        ),
    ]


def _synthetic_examples():
    return {
        "schema_version": 1,
        "scope": "Internal consultation preparation only.",
        "records": {
            "alpha": {
                "prepared_examples": ["Prepared alpha example."],
                "representations": [
                    {
                        "stage": "source",
                        "label": "Rappresentazione originale",
                        "content": "Source alpha content.",
                    }
                ],
                "visual_comparisons": [],
                "related_links": [
                    {
                        "label": "Portale locale",
                        "url": "http://127.0.0.1:8768/platform/",
                        "note": "Link locale.",
                    }
                ],
            },
            "gamma": {
                "prepared_examples": ["Prepared gamma sample."],
                "representations": [],
                "visual_comparisons": [
                    {
                        "title": "Gamma visual",
                        "caption": "Illustrativo.",
                        "unit": "conteggi",
                        "max_value": 100,
                        "items": [
                            {
                                "label": "A",
                                "value": 10,
                                "display": "10",
                                "note": "Nota A.",
                            },
                            {
                                "label": "B",
                                "value": None,
                                "display": "n.d.",
                                "note": "Non disponibile.",
                            },
                        ],
                    }
                ],
                "related_links": [
                    {
                        "label": "Fonte esterna sicura",
                        "url": "https://example.org/path?x=1",
                        "note": "Link esterno sicuro.",
                    }
                ],
            },
        },
    }


def _write_examples(path, document=None):
    path.write_text(
        json.dumps(document or _synthetic_examples(), ensure_ascii=False),
        encoding="utf-8",
    )


def _write_static_root(root):
    files = {
        "methodology/index.html": "<!doctype html><title>Methodology</title>",
        "methodology/methodology.css": "body { color: #111; }",
        "methodology/methodology.js": "window.methodologyReady = true;",
        "platform/index.html": "<!doctype html><title>Platform</title>",
        "platform/platform.css": ".platform { display: block; }",
        "atlas/index.html": "<!doctype html><title>Atlas</title>",
        "atlas/atlas.css": ".atlas { display: block; }",
        "atlas/atlas.js": "window.atlasReady = true;",
    }
    for relative, content in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return files


@pytest.fixture
def methodology_files(tmp_path):
    queue = tmp_path / "methodology.yaml"
    examples = tmp_path / "methodology-examples.json"
    _write_queue(queue, _synthetic_records())
    _write_examples(examples)
    static_root = tmp_path / "web"
    static_files = _write_static_root(static_root)
    return queue, examples, static_root, static_files


def _forge_cursor(*, release, query, filters, limit, offset):
    payload = {
        "v": 1,
        "release": release,
        "kind": "methodology_questions",
        "query": query,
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


def test_queue_examples_load_merge_and_validation(tmp_path, methodology_files):
    queue_path, examples_path, _static_root, _files = methodology_files
    raw = queue_path.read_bytes()
    expected_sha = hashlib.sha256(raw).hexdigest()
    query = MethodologyQuery(queue_path, examples_path)
    assert query.queue_sha256 == expected_sha
    assert query.product_release == "methodology-" + expected_sha[:16]

    alpha = query.get_question("alpha")
    assert alpha is not None
    assert alpha["id"] == "alpha"
    assert alpha["status"] == "awaiting_human_review"
    assert alpha["category"] == "scientific_methodology"
    assert alpha["evidence"]["citations"] == [
        "https://example.invalid/alpha", "docs/alpha.md"
    ]
    assert alpha["evidence"]["representative_examples"] == []
    assert alpha["prepared"]["examples"] == ["Prepared alpha example."]
    assert alpha["prepared"]["representations"] == [{
        "stage": "source",
        "label": "Rappresentazione originale",
        "content": "Source alpha content.",
    }]
    assert alpha["prepared"]["visual_comparisons"] == []
    assert alpha["prepared"]["related_links"] == [{
        "label": "Portale locale",
        "url": "http://127.0.0.1:8768/platform/",
        "note": "Link locale.",
    }]
    assert alpha["unresolved_decision"]["proposal_status"] == "not_approved"
    assert alpha["unresolved_decision"]["proposal"] == "Proposal alpha."
    assert alpha["unresolved_decision"]["alternatives"] == ["Alt alpha."]
    assert alpha["unresolved_decision"]["potential_interpretations"] == [
        "Interpretation alpha."
    ]
    assert alpha["required_expertise"] == "Specialist Alpha"
    assert alpha["proposed_interview_questions"] == ["Question alpha?"]
    assert alpha["visualisation_consequences"] == ["Keep alpha caveat."]
    assert alpha["decision_history"] == []
    assert alpha["decision_history_status"] == "no_recorded_decisions"

    gamma = query.get_question("gamma")
    assert gamma["evidence"]["representative_examples"] == [
        "Fixture example for gamma."
    ]
    assert gamma["prepared"]["examples"] == ["Prepared gamma sample."]
    assert len(gamma["prepared"]["visual_comparisons"]) == 1
    comparison = gamma["prepared"]["visual_comparisons"][0]
    assert comparison["max_value"] == 100
    assert comparison["items"][1]["value"] is None
    assert gamma["prepared"]["related_links"][0]["url"] == (
        "https://example.org/path?x=1"
    )
    assert query.get_question("beta-alpha")["prepared"] == {
        "examples": [],
        "representations": [],
        "visual_comparisons": [],
        "related_links": [],
    }
    assert query.get_question("missing") is None
    assert query.get_question(id="alpha") == query.get_question("alpha")

    summary = query.summary()
    assert set(summary) == {
        "total_questions",
        "status_counts",
        "category_counts",
        "dataset_count",
        "missing_original_examples_count",
        "prepared_examples_count",
        "visual_comparison_count",
        "decision_history_count",
        "decision_history_status",
        "approved_by_agents",
        "queue_status",
        "visibility",
        "publication_state",
        "product_release",
        "queue_sha256",
    }
    assert summary["total_questions"] == 5
    assert summary["status_counts"] == {"awaiting_human_review": 5}
    assert summary["category_counts"] == {
        "documentary_clarification": 1,
        "scientific_methodology": 2,
        "technical_issue": 2,
    }
    assert summary["dataset_count"] == 4
    assert summary["missing_original_examples_count"] == 1
    assert summary["prepared_examples_count"] == 2
    assert summary["visual_comparison_count"] == 1
    assert summary["decision_history_count"] == 0
    assert summary["decision_history_status"] == "no_recorded_decisions"
    assert summary["approved_by_agents"] == 0
    assert summary["queue_status"] == "all_pending"
    assert summary["visibility"] == "internal_only"
    assert summary["publication_state"] == "withheld"
    assert summary["product_release"] == query.product_release
    assert summary["queue_sha256"] == expected_sha

    provenance = query.provenance()
    assert provenance[0] == {
        "source": "decisions/methodology.yaml",
        "queue_sha256": expected_sha,
        "kind": "methodology_queue",
    }
    assert provenance[1]["source"] == "docs/ws3/methodology-examples.json"
    assert provenance[1]["kind"] == "methodology_examples"
    assert provenance[1]["examples_sha256"] == hashlib.sha256(
        examples_path.read_bytes()
    ).hexdigest()
    limitations = query.limitations()
    assert len(limitations) == 6
    assert query.limitations() == limitations
    assert query.limitations() is not limitations
    joined = "\n".join(limitations).casefold()
    for needle in (
        "internal_only", "withheld", "non sono approvati",
        "5 domande", "revisione umana", "nessuna decisione",
        "evidenza interna sigillata", "illustrativi", "pubblicazione",
    ):
        assert needle in joined
    assert "22 domande" not in joined
    assert f"{summary['total_questions']} domande" in joined

    # Queue without examples still works with empty prepared lists.
    query_no_examples = MethodologyQuery(queue_path)
    assert query_no_examples.summary()["prepared_examples_count"] == 0
    assert query_no_examples.summary()["visual_comparison_count"] == 0
    assert query_no_examples.provenance() == [provenance[0]]
    assert query_no_examples.get_question("alpha")["prepared"] == {
        "examples": [],
        "representations": [],
        "visual_comparisons": [],
        "related_links": [],
    }

    # Optional category key can be omitted from a request.
    optional_queue = tmp_path / "optional.yaml"
    record = _request_record("no-category")
    del record["category"]
    del record["representative_examples"]
    del record["potential_interpretations"]
    _write_queue(optional_queue, [record])
    optional = MethodologyQuery(optional_queue)
    item = optional.get_question("no-category")
    assert "category" not in item
    assert item["evidence"]["representative_examples"] == []
    assert item["unresolved_decision"]["potential_interpretations"] == []


def test_limitations_reflect_loaded_queue_counts(tmp_path):
    mixed_queue = tmp_path / "mixed.yaml"
    _write_queue(
        mixed_queue,
        [
            _request_record("pending"),
            _request_record("blocked", status="blocked"),
        ],
    )
    query = MethodologyQuery(mixed_queue)
    summary = query.summary()
    assert summary["total_questions"] == 2
    assert summary["status_counts"] == {
        "awaiting_human_review": 1,
        "blocked": 1,
    }
    assert summary["queue_status"] == "not_all_pending"
    joined = "\n".join(query.limitations()).casefold()
    assert "contiene 2 domande" in joined
    assert "1 in attesa di revisione umana" in joined
    assert "1 con altri stati" in joined
    assert "tutte le 2 domande" not in joined


def test_invalid_queue_and_examples_rejected(tmp_path, methodology_files):
    queue_path, examples_path, _static_root, _files = methodology_files

    missing = tmp_path / "missing.yaml"
    with pytest.raises(MethodologyQueryError, match="missing") as info:
        MethodologyQuery(missing)
    assert info.value.code == "invalid_queue"

    duplicate = tmp_path / "duplicate.yaml"
    _write_queue(duplicate, [_request_record("same"), _request_record("same")])
    with pytest.raises(MethodologyQueryError, match="duplicate request id") as info:
        MethodologyQuery(duplicate)
    assert info.value.code == "invalid_queue"

    malformed = tmp_path / "malformed.yaml"
    malformed.write_text("not_requests: []\n", encoding="utf-8")
    with pytest.raises(MethodologyQueryError) as info:
        MethodologyQuery(malformed)
    assert info.value.code == "invalid_queue"

    for field in (
        "id", "status", "disciplines", "affected_datasets", "problem",
        "evidence", "proposal", "required_expertise",
        "questions_for_experts", "visualisation_consequences",
    ):
        record = _request_record("missing-field")
        del record[field]
        path = tmp_path / f"missing-{field}.yaml"
        _write_queue(path, [record])
        with pytest.raises(MethodologyQueryError) as info:
            MethodologyQuery(path)
        assert info.value.code == "invalid_queue"

    empty_evidence = tmp_path / "empty-evidence.yaml"
    _write_queue(
        empty_evidence,
        [_request_record("empty", evidence=[])],
    )
    with pytest.raises(MethodologyQueryError, match="evidence") as info:
        MethodologyQuery(empty_evidence)
    assert info.value.code == "invalid_queue"

    bad_yaml = tmp_path / "bad.yaml"
    bad_yaml.write_text("requests: [unclosed\n", encoding="utf-8")
    with pytest.raises(MethodologyQueryError) as info:
        MethodologyQuery(bad_yaml)
    assert info.value.code == "invalid_queue"

    duplicate_key_yaml = tmp_path / "duplicate-key.yaml"
    duplicate_key_yaml.write_text(
        "requests: []\nrequests: []\n", encoding="utf-8"
    )
    with pytest.raises(MethodologyQueryError, match="could not read") as info:
        MethodologyQuery(duplicate_key_yaml)
    assert info.value.code == "invalid_queue"

    # Examples validation failures.
    def check_examples(document, match):
        path = tmp_path / "bad-examples.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(MethodologyQueryError, match=match) as info:
            MethodologyQuery(queue_path, path)
        assert info.value.code == "invalid_examples"

    base = _synthetic_examples()
    extra_representation = json.loads(json.dumps(base))
    extra_representation["records"]["alpha"]["representations"][0][
        "extra"
    ] = "not allowed"
    check_examples(extra_representation, "representation keys")

    extra_link = json.loads(json.dumps(base))
    extra_link["records"]["alpha"]["related_links"][0][
        "extra"
    ] = "not allowed"
    check_examples(extra_link, "related link keys")

    missing_link_note = json.loads(json.dumps(base))
    del missing_link_note["records"]["alpha"]["related_links"][0]["note"]
    check_examples(missing_link_note, "related link keys")

    check_examples({"schema_version": 2, "records": {}}, "schema_version")
    check_examples({"schema_version": 1, "records": []}, "records")
    check_examples({
        "schema_version": 1,
        "records": {"unknown-id": {"prepared_examples": []}},
    }, "unknown request id")
    check_examples({
        "schema_version": 1,
        "records": {"alpha": {"unknown_key": []}},
    }, "unknown keys")
    check_examples({
        "schema_version": 1,
        "records": {"alpha": {"prepared_examples": "not-a-list"}},
    }, "prepared_examples")
    check_examples({
        "schema_version": 1,
        "records": {"alpha": {"representations": [{"stage": "source"}]}},
    }, "representation")
    check_examples({
        "schema_version": 1,
        "records": {
            "alpha": {
                "visual_comparisons": [{
                    "title": "T", "caption": "C", "unit": "u",
                    "max_value": 0, "items": [],
                }]
            }
        },
    }, "max_value")
    check_examples({
        "schema_version": 1,
        "records": {
            "alpha": {
                "visual_comparisons": [{
                    "title": "T", "caption": "C", "unit": "u",
                    "max_value": 10,
                    "items": [{
                        "label": "A", "value": "bad",
                        "display": "A", "note": "N",
                    }],
                }]
            }
        },
    }, "value")
    # Verify a valid null visual comparison is accepted before testing URLs.
    valid_null_path = tmp_path / "valid-null.json"
    valid_null_path.write_text(json.dumps({
        "schema_version": 1,
        "records": {
            "alpha": {
                "visual_comparisons": [{
                    "title": "T", "caption": "C", "unit": "u",
                    "max_value": None,
                    "items": [{
                        "label": "A", "value": None,
                        "display": "A", "note": "N",
                    }],
                }]
            }
        },
    }), encoding="utf-8")
    assert MethodologyQuery(queue_path, valid_null_path).get_question(
        "alpha"
    )["prepared"]["visual_comparisons"][0]["max_value"] is None

    for index, url in enumerate((
        "/relative/path",
        "javascript:alert(1)",
        "ftp://example.org/path",
        "http://user:pass@example.org/path",
        "http://127.0.0.1/platform/",
        "http://example.org/bad path",
        "http://example.org/control\n",
        "http://example.org/control\x85",
        "http://user@example.org/path",
        "http://127.0.0.1:8768/platform/\n",
    )):
        document = json.loads(json.dumps(base))
        document["records"]["alpha"]["related_links"] = [{
            "label": "Bad link", "url": url, "note": "bad",
        }]
        path = tmp_path / f"bad-link-{index}.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(MethodologyQueryError, match="URL") as info:
            MethodologyQuery(queue_path, path)
        assert info.value.code == "invalid_examples"


def test_list_questions_ranking_filters_pagination_and_cursor(
    tmp_path, methodology_files
):
    queue_path, examples_path, _static_root, _files = methodology_files
    query = MethodologyQuery(queue_path, examples_path)

    all_result = query.list_questions()
    assert all_result["query"] == ""
    assert all_result["limit"] == 50
    assert all_result["total"] == 5
    assert all_result["next_cursor"] is None
    assert all_result["filters"] == {
        "status": None, "category": None, "dataset": None
    }
    assert [item["id"] for item in all_result["items"]] == [
        "alpha", "alpha-two", "beta-alpha", "delta", "gamma"
    ]
    for item in all_result["items"]:
        assert item["unresolved_decision"]["proposal_status"] == "not_approved"
        assert item["decision_history"] == []
        assert item["decision_history_status"] == "no_recorded_decisions"

    ranked = query.list_questions(q="alpha")
    assert [item["id"] for item in ranked["items"]] == [
        "alpha", "alpha-two", "beta-alpha", "delta"
    ]
    assert ranked["query"] == "alpha"

    case_ranked = query.list_questions(q="ALPHA")
    assert [item["id"] for item in case_ranked["items"]] == [
        "alpha", "alpha-two", "beta-alpha", "delta"
    ]

    accented = query.list_questions(q="probleme qualite")
    assert [item["id"] for item in accented["items"]] == ["gamma"]
    assert query.list_questions(q="QUALITE")["total"] == 1
    assert query.list_questions(q="docs/gamma.md")["total"] == 1
    assert query.list_questions(q="dataset-four")["total"] == 1
    assert query.list_questions(q="fixture example for gamma")["total"] == 1
    assert query.list_questions(q="prepared gamma")["total"] == 1
    assert query.list_questions(q="not-present-anywhere")["total"] == 0

    filtered_status = query.list_questions(status="awaiting_human_review")
    assert filtered_status["total"] == 5
    filtered_category = query.list_questions(category="scientific_methodology")
    assert [item["id"] for item in filtered_category["items"]] == [
        "alpha", "gamma"
    ]
    filtered_dataset = query.list_questions(dataset="dataset-two")
    assert [item["id"] for item in filtered_dataset["items"]] == [
        "alpha", "alpha-two"
    ]
    combined = query.list_questions(
        category="scientific_methodology", dataset="dataset-one"
    )
    assert [item["id"] for item in combined["items"]] == ["alpha", "gamma"]
    assert combined["filters"] == {
        "status": None,
        "category": "scientific_methodology",
        "dataset": "dataset-one",
    }

    for bad_filters in (
        {"status": "approved"},
        {"status": ""},
        {"category": "unknown"},
        {"dataset": "dataset-unknown"},
        {"status": 1},
    ):
        with pytest.raises(MethodologyQueryError) as info:
            query.list_questions(**bad_filters)
        assert info.value.code == "invalid_query"

    page1 = query.list_questions(limit=2)
    assert [item["id"] for item in page1["items"]] == ["alpha", "alpha-two"]
    assert page1["next_cursor"]
    page2 = query.list_questions(limit=2, cursor=page1["next_cursor"])
    assert [item["id"] for item in page2["items"]] == ["beta-alpha", "delta"]
    page3 = query.list_questions(limit=2, cursor=page2["next_cursor"])
    assert [item["id"] for item in page3["items"]] == ["gamma"]
    assert page3["next_cursor"] is None

    cursor = page1["next_cursor"]
    with pytest.raises(MethodologyQueryError) as info:
        query.list_questions(q="alpha", limit=2, cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MethodologyQueryError) as info:
        query.list_questions(limit=3, cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MethodologyQueryError) as info:
        query.list_questions(
            status="awaiting_human_review", limit=2, cursor=cursor
        )
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MethodologyQueryError) as info:
        query.list_questions(limit=2, cursor=cursor + "A")
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MethodologyQueryError) as info:
        query.list_questions(limit=2, cursor="bad!!")
    assert info.value.code == "invalid_cursor"

    other_queue = tmp_path / "other.yaml"
    _write_queue(other_queue, _synthetic_records()[:2])
    other_query = MethodologyQuery(other_queue)
    with pytest.raises(MethodologyQueryError) as info:
        other_query.list_questions(limit=2, cursor=cursor)
    assert info.value.code == "invalid_cursor"

    filters = {"status": None, "category": None, "dataset": None}
    for offset in (10**30, MAX_CURSOR_OFFSET + 1):
        forged = _forge_cursor(
            release=query.product_release,
            query="",
            filters=filters,
            limit=50,
            offset=offset,
        )
        with pytest.raises(MethodologyQueryError) as info:
            query.list_questions(cursor=forged)
        assert info.value.code == "invalid_cursor"

    for bad_limit in (0, 101, -1, True, False, "5", 1.0, None):
        with pytest.raises(MethodologyQueryError) as info:
            query.list_questions(limit=bad_limit)
        assert info.value.code == "invalid_limit"
    for bad_q in (5, None, ["x"], "x" * 201):
        with pytest.raises(MethodologyQueryError) as info:
            query.list_questions(q=bad_q)
        assert info.value.code == "invalid_query"
    assert query.list_questions(q=" \u0301 ")["total"] == 0

    second = MethodologyQuery(queue_path, examples_path)
    payload = {
        "summary": query.summary(),
        "list": query.list_questions(q="alpha", limit=2),
        "question": query.get_question("alpha"),
        "provenance": query.provenance(),
        "limitations": query.limitations(),
    }
    assert json.dumps(payload, ensure_ascii=False, sort_keys=True) == json.dumps(
        {
            "summary": second.summary(),
            "list": second.list_questions(q="alpha", limit=2),
            "question": second.get_question("alpha"),
            "provenance": second.provenance(),
            "limitations": second.limitations(),
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    assert str(tmp_path) not in serialized
    assert "/home/" not in serialized


def _request(server, method, path):
    connection = http.client.HTTPConnection(
        "127.0.0.1", server.server_port, timeout=5
    )
    try:
        connection.request(method, path)
        response = connection.getresponse()
        body = response.read()
        headers = {key.lower(): value for key, value in response.getheaders()}
        return response.status, headers, body
    finally:
        connection.close()


def _raw_request(server, payload):
    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.settimeout(5)
        connection.sendall(payload)
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = connection.recv(65536)
            if not chunk:
                break
            buffer += chunk
        if b"\r\n\r\n" not in buffer:
            return None, {}, buffer
        header, _separator, rest = buffer.partition(b"\r\n\r\n")
        lines = header.split(b"\r\n")
        parts = lines[0].split(b" ", 2)
        status = int(parts[1]) if len(parts) >= 2 else None
        headers = {}
        for line in lines[1:]:
            if b":" in line:
                name, value = line.split(b":", 1)
                headers[name.decode("latin-1").strip().lower()] = (
                    value.decode("latin-1").strip()
                )
        content_length = int(headers.get("content-length", "0"))
        body = rest
        while len(body) < content_length:
            chunk = connection.recv(65536)
            if not chunk:
                break
            body += chunk
        return status, headers, body[:content_length]


def _json(body):
    return json.loads(body.decode("utf-8"))


def _assert_security_headers(headers):
    assert headers["cache-control"] == "no-store"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["content-security-policy"] == CSP


@pytest.fixture
def api_server(methodology_files):
    queue_path, examples_path, static_root, _files = methodology_files
    server = create_server(
        queue_path, examples_path, "127.0.0.1", 0, static_root=static_root
    )
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        yield server, queue_path, examples_path, static_root
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_api_endpoints_envelopes_provenance_and_detail(api_server):
    server, queue_path, examples_path, _static_root = api_server
    assert isinstance(server, ThreadingHTTPServer)
    assert server.product_release == MethodologyQuery(
        queue_path, examples_path
    ).product_release
    assert server.query.product_release == server.product_release

    status, headers, body = _request(
        server, "GET", "/v1/methodology/summary"
    )
    assert status == 200
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    payload = _json(body)
    assert set(payload) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert payload["schema_version"] == 1
    assert payload["product_release"] == server.product_release
    assert payload["data"] == server.query.summary()
    assert payload["limitations"] == server.query.limitations()
    envelope_limitations = "\n".join(payload["limitations"]).casefold()
    assert "5 domande" in envelope_limitations
    assert "22 domande" not in envelope_limitations
    assert len(payload["provenance"]) == 2
    assert payload["provenance"][0]["source"] == "decisions/methodology.yaml"
    assert payload["provenance"][0]["kind"] == "methodology_queue"
    assert payload["provenance"][1]["source"] == (
        "docs/ws3/methodology-examples.json"
    )
    assert payload["provenance"][1]["kind"] == "methodology_examples"
    assert "next_cursor" not in payload

    status, headers, body = _request(
        server, "GET", "/v1/methodology/questions?q=alpha&limit=2"
    )
    assert status == 200
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    listing = _json(body)
    assert set(listing["data"]) == {
        "items", "total", "limit", "query", "filters"
    }
    assert listing["data"]["query"] == "alpha"
    assert [item["id"] for item in listing["data"]["items"]] == [
        "alpha", "alpha-two"
    ]
    assert listing["data"]["total"] == 4
    assert listing["next_cursor"]
    cursor = quote(listing["next_cursor"], safe="")
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/methodology/questions?q=alpha&limit=2&cursor={cursor}",
    )
    assert status == 200
    listing2 = _json(body)
    assert [item["id"] for item in listing2["data"]["items"]] == [
        "beta-alpha", "delta"
    ]
    assert "next_cursor" not in listing2

    status, headers, body = _request(
        server, "GET", "/v1/methodology/questions/alpha"
    )
    assert status == 200
    detail = _json(body)
    assert set(detail) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert detail["data"] == server.query.get_question("alpha")
    assert detail["data"]["prepared"]["examples"] == [
        "Prepared alpha example."
    ]
    assert detail["data"]["decision_history"] == []
    assert "next_cursor" not in detail

    status, headers, body = _request(
        server, "GET", "/v1/methodology/questions/missing-id"
    )
    assert status == 404
    assert _json(body) == {
        "schema_version": 1,
        "error": {"code": "not_found", "message": "Risorsa non disponibile."},
    }


def test_api_head_methods_errors_raw_socket_and_filters(api_server):
    server, _queue, _examples, _static = api_server
    path = "/v1/methodology/questions?limit=2"
    get_status, get_headers, get_body = _request(server, "GET", path)
    head_status, head_headers, head_body = _request(server, "HEAD", path)
    assert head_status == get_status == 200
    assert head_body == b""
    assert head_headers["content-length"] == str(len(get_body))
    for key in (
        "content-type",
        "cache-control",
        "x-content-type-options",
        "referrer-policy",
        "content-security-policy",
    ):
        assert head_headers[key] == get_headers[key]

    for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"):
        status, headers, body = _request(server, method, path)
        assert status == 405
        assert headers["allow"] == "GET, HEAD"
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        assert _json(body) == {
            "schema_version": 1,
            "error": {
                "code": "method_not_allowed",
                "message": "Metodo non consentito.",
            },
        }

    not_found = {
        "schema_version": 1,
        "error": {"code": "not_found", "message": "Risorsa non disponibile."},
    }
    for path_404 in (
        "/nope",
        "/v1/methodology/unknown",
        "/v1/methodology/questions/missing",
        "/v1/methodology/questions/alpha/extra",
        "/v1/methodology/summary/extra",
        "/nope?secret=hidden",
    ):
        status, headers, body = _request(server, "GET", path_404)
        assert status == 404
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        assert _json(body) == not_found
        assert "secret" not in body.decode("utf-8")

    bad_queries = (
        "/v1/methodology/questions?unknown=1",
        "/v1/methodology/questions?limit=0",
        "/v1/methodology/questions?limit=101",
        "/v1/methodology/questions?limit=abc",
        "/v1/methodology/questions?q=a&q=b",
        f"/v1/methodology/questions?q={'x' * 201}",
        "/v1/methodology/questions?status=approved",
        "/v1/methodology/questions?category=unknown",
        "/v1/methodology/questions?dataset=unknown",
        "/v1/methodology/summary?x=1",
        "/v1/methodology/questions/alpha?x=1",
    )
    for path_400 in bad_queries:
        status, headers, body = _request(server, "GET", path_400)
        assert status == 400, path_400
        _assert_security_headers(headers)
        assert _json(body)["error"]["code"] == "invalid_query"

    status, headers, body = _request(
        server, "GET", "/v1/methodology/questions?limit=2"
    )
    cursor = _json(body)["next_cursor"]
    bad_cursors = (
        "/v1/methodology/questions?cursor=bad",
        f"/v1/methodology/questions?limit=2&q=alpha&cursor="
        + quote(cursor, safe=""),
        f"/v1/methodology/questions?limit=3&cursor=" + quote(cursor, safe=""),
        f"/v1/methodology/questions?limit=2&cursor="
        + quote(cursor + "A", safe=""),
    )
    for path_bad in bad_cursors:
        status, headers, body = _request(server, "GET", path_bad)
        assert status == 400
        assert _json(body)["error"]["code"] == "invalid_cursor"

    forged = _forge_cursor(
        release=server.product_release,
        query="",
        filters={"status": None, "category": None, "dataset": None},
        limit=50,
        offset=10**30,
    )
    status, headers, body = _request(
        server,
        "GET",
        "/v1/methodology/questions?cursor=" + quote(forged, safe=""),
    )
    assert status == 400
    assert _json(body)["error"]["code"] == "invalid_cursor"

    for method in ("PROPFIND", "get"):
        status, headers, body = _raw_request(
            server,
            (
                f"{method} /v1/methodology/summary HTTP/1.1\r\n"
                "Host: x\r\nConnection: close\r\n\r\n"
            ).encode("ascii"),
        )
        assert status == 405
        assert headers["allow"] == "GET, HEAD"
        _assert_security_headers(headers)
        assert _json(body)["error"]["code"] == "method_not_allowed"
        assert method.encode("ascii") not in body

    status, headers, body = _raw_request(server, b"GARBAGE\r\n\r\n")
    assert status == 400
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {"code": "invalid_request", "message": "Richiesta non valida."},
    }
    assert b"GARBAGE" not in body
    assert b"<html" not in body.lower()

    status, headers, body = _raw_request(
        server,
        b"GET / HTTP/9.9\r\nHost: x\r\nConnection: close\r\n\r\n",
    )
    assert status == 505
    _assert_security_headers(headers)
    assert _json(body)["error"]["code"] == "invalid_request"
    assert b"HTTP/9.9" not in body


def test_api_static_config_atlas_platform_and_traversal(api_server):
    server, _queue, _examples, static_root = api_server
    assert server.static_root == static_root
    assert "/platform/platform.js" not in methodology_api.STATIC_ROUTES

    status, headers, body = _request(
        server, "GET", "/methodology-config.js"
    )
    assert status == 200
    assert headers["content-type"] == "application/javascript; charset=utf-8"
    _assert_security_headers(headers)
    expected_config = {
        "mode": "internal_read_only",
        "product_release": server.product_release,
        "queue_sha256": server.query.queue_sha256,
        "visibility": "internal_only",
        "publication_state": "withheld",
        "explorer_ports": {
            "platform": 8768,
            "municipality": 8765,
            "stations": 8766,
            "terms": 8767,
            "methodology": 8768,
        },
    }
    text = body.decode("utf-8")
    prefix = "window.EDH_METHODOLOGY_CONFIG = "
    assert text.startswith(prefix)
    assert json.loads(text[len(prefix):].rstrip(";")) == expected_config

    static_routes = {
        "/": "methodology/index.html",
        "/methodology.css": "methodology/methodology.css",
        "/methodology.js": "methodology/methodology.js",
        "/platform/": "platform/index.html",
        "/platform/index.html": "platform/index.html",
        "/platform/platform.css": "platform/platform.css",
        "/atlas/": "atlas/index.html",
        "/atlas/index.html": "atlas/index.html",
        "/atlas/atlas.css": "atlas/atlas.css",
        "/atlas/atlas.js": "atlas/atlas.js",
    }
    for url, relative in static_routes.items():
        status, headers, body = _request(server, "GET", url)
        assert status == 200, url
        assert body == (static_root / relative).read_bytes()
        suffix = Path(relative).suffix
        expected_type = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
        }[suffix]
        assert headers["content-type"] == expected_type
        _assert_security_headers(headers)

    not_found = {
        "schema_version": 1,
        "error": {"code": "not_found", "message": "Risorsa non disponibile."},
    }
    for path in (
        "/../methodology.yaml",
        "/%2e%2e/methodology.yaml",
        "/platform/../methodology/index.html",
        "/methodology.css/",
        "/platform",
        "/platform/platform.js",
        "/atlas/index.html/extra",
        "/index.html",
        "/web/methodology/index.html",
        "/methodology.yaml",
        "/platform/%2e%2e/atlas/index.html",
    ):
        status, headers, body = _request(server, "GET", path)
        assert status == 404, path
        assert _json(body) == not_found
        assert str(static_root) not in body.decode("utf-8")

    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.sendall(
            b"GET // HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n"
        )
        raw = b""
        while True:
            chunk = connection.recv(65536)
            if not chunk:
                break
            raw += chunk
    header, raw_body = raw.split(b"\r\n\r\n", 1)
    assert int(header.split(b" ", 2)[1]) == 404
    assert _json(raw_body) == not_found

    # Missing whitelisted static file returns non-disclosing 404.
    (static_root / "platform/platform.css").unlink()
    status, headers, body = _request(server, "GET", "/platform/platform.css")
    assert status == 404
    assert _json(body) == not_found


def test_api_unexpected_error_and_read_only_determinism(
    tmp_path, methodology_files
):
    queue_path, examples_path, static_root, _files = methodology_files
    before_files = {}
    for path in (
        queue_path,
        examples_path,
        *sorted(static_root.rglob("*")),
    ):
        if path.is_file():
            before_files[path] = (path.read_bytes(), path.stat().st_mtime_ns)
    servers = []
    threads = []
    for _ in range(2):
        server = create_server(
            queue_path, examples_path, "127.0.0.1", 0, static_root=static_root
        )
        thread = threading.Thread(
            target=server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        thread.start()
        servers.append(server)
        threads.append(thread)
    paths = (
        "/v1/methodology/summary",
        "/v1/methodology/questions?q=alpha&limit=2",
        "/v1/methodology/questions/alpha",
        "/methodology-config.js",
        "/",
        "/platform/index.html",
        "/atlas/index.html",
        "/nope",
        "/v1/methodology/questions?limit=0",
    )
    results = []
    try:
        for server in servers:
            server_results = []
            for path in paths:
                status, headers, body = _request(server, "GET", path)
                server_results.append((status, body))
                text = body.decode("utf-8", errors="replace")
                assert str(tmp_path) not in text
                assert "/home/" not in text
                assert "Traceback" not in text
            results.append(server_results)
    finally:
        for server, thread in zip(servers, threads):
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
    assert results[0] == results[1]
    after_files = {}
    for path in (
        queue_path,
        examples_path,
        *sorted(static_root.rglob("*")),
    ):
        if path.is_file():
            after_files[path] = (path.read_bytes(), path.stat().st_mtime_ns)
    assert after_files == before_files

    # Unexpected query errors become generic 500.
    server = create_server(
        queue_path, examples_path, "127.0.0.1", 0, static_root=static_root
    )
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        def boom(*args, **kwargs):
            raise RuntimeError("SECRET /home/private/path")

        server.query.list_questions = boom
        status, headers, body = _request(
            server, "GET", "/v1/methodology/questions"
        )
        assert status == 500
        _assert_security_headers(headers)
        assert _json(body) == {
            "schema_version": 1,
            "error": {"code": "internal_error", "message": "Errore interno."},
        }
        assert b"SECRET" not in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_pinned_waste_percentage_raw_decimal_grammar():
    trailing_percent = parse_italian_decimal("  64,79%")
    assert trailing_percent.raw == "  64,79%"
    assert trailing_percent.value is None
    assert trailing_percent.status == "unparseable"
    assert trailing_percent.reason == "invalid_italian_decimal"

    plain_decimal = parse_italian_decimal(" 64,79 ")
    assert plain_decimal.raw == " 64,79 "
    assert plain_decimal.value == Decimal("64.79")
    assert plain_decimal.status == "value"
    assert plain_decimal.reason is None


def test_real_repository_files_regression():
    queue_path = REPO_ROOT / "decisions/methodology.yaml"
    examples_path = REPO_ROOT / "docs/ws3/methodology-examples.json"
    if not queue_path.is_file() or not examples_path.is_file():
        pytest.skip("repository methodology files are not present")

    query = MethodologyQuery(queue_path, examples_path)
    summary = query.summary()
    assert summary["total_questions"] == 22
    assert summary["status_counts"] == {"awaiting_human_review": 22}
    assert summary["missing_original_examples_count"] == 8
    assert summary["prepared_examples_count"] == 8
    assert summary["visual_comparison_count"] == 8
    assert summary["decision_history_count"] == 0
    assert summary["decision_history_status"] == "no_recorded_decisions"
    assert summary["approved_by_agents"] == 0
    assert summary["queue_status"] == "all_pending"
    assert summary["visibility"] == "internal_only"
    assert summary["publication_state"] == "withheld"

    listing = query.list_questions(limit=100)
    assert listing["total"] == 22
    assert len(listing["items"]) == 22
    expected_record_keys = {
        "id",
        "status",
        "category",
        "disciplines",
        "affected_datasets",
        "problem",
        "evidence",
        "prepared",
        "unresolved_decision",
        "required_expertise",
        "proposed_interview_questions",
        "visualisation_consequences",
        "decision_history",
        "decision_history_status",
    }
    for item in listing["items"]:
        assert set(item) == expected_record_keys
        assert item["status"] == "awaiting_human_review"
        assert item["unresolved_decision"]["proposal_status"] == "not_approved"
        assert item["decision_history"] == []
        assert item["decision_history_status"] == "no_recorded_decisions"

    limitations = query.limitations()
    assert len(limitations) == 6
    joined = "\n".join(limitations).casefold()
    assert "22 domande" in joined
    assert "5 domande" not in joined
    serialized = json.dumps(
        {
            "summary": summary,
            "limitations": limitations,
            "provenance": query.provenance(),
            "items": listing["items"],
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    assert str(REPO_ROOT) not in serialized
    assert "/home/" not in serialized


class _ShellHtmlParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []
        self.aria_current_page_count = 0
        self.has_internal_nav = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if attributes.get("aria-current") == "page":
            self.aria_current_page_count += 1
        classes = (attributes.get("class") or "").split()
        if "internal-nav" in classes:
            self.has_internal_nav = True
        if tag.lower() == "a" and "href" in attributes:
            self.hrefs.append(attributes["href"])


def _parse_shell(path):
    parser = _ShellHtmlParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def test_real_shell_navigation_links_are_local_or_relative():
    local_http = re.compile(
        r"^http://127\.0\.0\.1:(?:8765|8766|8767|8768)/"
    )
    scheme = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
    for relative in (
        "web/atlas/index.html",
        "web/municipality/index.html",
        "web/stations/index.html",
        "web/terms/index.html",
        "web/methodology/index.html",
    ):
        path = REPO_ROOT / relative
        assert path.is_file(), relative
        shell = _parse_shell(path)
        assert shell.aria_current_page_count == 1, relative
        assert shell.has_internal_nav, relative
        for href in shell.hrefs:
            if href.startswith(("http://", "https://")):
                assert local_http.match(href), (relative, href)
            else:
                assert not href.startswith("//"), (relative, href)
                assert scheme.match(href) is None, (relative, href)

    platform_path = REPO_ROOT / "web/platform/index.html"
    assert platform_path.is_file()
    platform = _parse_shell(platform_path)
    expected_links = {
        "http://127.0.0.1:8768/platform/index.html",
        "http://127.0.0.1:8768/atlas/index.html",
        "http://127.0.0.1:8765/",
        "http://127.0.0.1:8766/",
        "http://127.0.0.1:8767/",
        "http://127.0.0.1:8768/",
    }
    assert expected_links <= set(platform.hrefs)
