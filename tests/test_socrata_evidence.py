import pytest

from edh.socrata_evidence import (
    ProviderObservation,
    STATUS_BOUNDED,
    STATUS_DISTINCT,
    STATUS_MATCH,
    STATUS_UNVERIFIED,
    TRANSFER_INTEGRITY_NOT_ASSESSED,
    classify_socrata_receipt,
)

SCOPE = "dati.example.it/resource/abcd-1234?selection=documented"
OTHER_SCOPE = "dati.example.it/resource/abcd-1234?selection=other"
SCHEMA = "publisher-columns-v1"
MARKER = "2026-12-27T10:00:00Z"


def observation(
    *,
    scope=SCOPE,
    schema=SCHEMA,
    marker=MARKER,
    count=42,
):
    return ProviderObservation(
        scope=scope,
        schema=schema,
        updated_marker=marker,
        row_count=count,
    )


def classify(before, after, **overrides):
    options = {
        "observed_row_count": 42,
        "requested_limit": 100,
        "stable_order": True,
        "same_state_assurance": True,
        "authoritative_known_total": 42,
        "authoritative_total_scope": SCOPE,
    }
    options.update(overrides)
    return classify_socrata_receipt(before, after, **options)


def test_same_counts_with_changed_marker_is_distinct():
    result = classify(observation(count=42), observation(marker="2026-12-27T10:05:00Z",
                                                          count=42))
    assert result.status == STATUS_DISTINCT
    assert "marker" in result.reason
    assert result.publisher_completeness == "distinct_state_or_selection"
    assert result.denominator is None


def test_absent_marker_is_not_a_match():
    result = classify(observation(marker=None), observation(marker=None))
    assert result.status == STATUS_UNVERIFIED
    assert "marker" in result.reason

    result = classify(observation(marker=None), observation())
    assert result.status == STATUS_UNVERIFIED


def test_equal_count_and_stable_order_without_same_state_assurance_is_unverified():
    result = classify(
        observation(count=42),
        observation(count=42),
        same_state_assurance=False,
    )
    assert result.status == STATUS_UNVERIFIED
    assert "assurance" in result.reason

    # The flag defaults to false, so even explicit stable ordering is not enough.
    result = classify_socrata_receipt(
        observation(count=42),
        observation(count=42),
        observed_row_count=42,
        requested_limit=100,
        stable_order=True,
    )
    assert result.status == STATUS_UNVERIFIED


def test_unstable_order_is_unverified_even_with_assurance():
    result = classify(
        observation(count=42),
        observation(count=42),
        stable_order=False,
    )
    assert result.status == STATUS_UNVERIFIED
    assert "ordering" in result.reason


def test_different_selection_is_distinct():
    result = classify(observation(scope=SCOPE), observation(scope=OTHER_SCOPE))
    assert result.status == STATUS_DISTINCT
    assert "scope" in result.reason


def test_changed_schema_is_distinct():
    result = classify(observation(schema=SCHEMA), observation(schema="publisher-columns-v2"))
    assert result.status == STATUS_DISTINCT
    assert "schema" in result.reason


def test_changed_provider_count_is_distinct():
    result = classify(observation(count=42), observation(count=43))
    assert result.status == STATUS_DISTINCT
    assert "count" in result.reason


def test_observed_count_mismatch_below_limit_is_distinct():
    result = classify(
        observation(count=42),
        observation(count=42),
        observed_row_count=41,
    )
    assert result.status == STATUS_DISTINCT
    assert "observed" in result.reason


def test_capped_receipt_is_bounded_without_authoritative_total():
    result = classify(
        observation(count=100),
        observation(count=100),
        observed_row_count=10,
        requested_limit=10,
        authoritative_known_total=None,
        authoritative_total_scope=None,
    )
    assert result.status == STATUS_BOUNDED
    assert result.publisher_completeness == "bounded_by_limit"
    assert result.denominator is None


def test_capped_receipt_at_equal_provider_count_stays_bounded_without_authority():
    result = classify(
        observation(count=10),
        observation(count=10),
        observed_row_count=10,
        requested_limit=10,
        authoritative_known_total=None,
        authoritative_total_scope=None,
    )
    assert result.status == STATUS_BOUNDED


def test_capped_receipt_requires_justified_assurance_for_authoritative_total():
    result = classify(
        observation(count=10),
        observation(count=10),
        observed_row_count=10,
        requested_limit=10,
        same_state_assurance=False,
        authoritative_known_total=10,
        authoritative_total_scope=SCOPE,
    )
    assert result.status == STATUS_BOUNDED


def test_capped_receipt_ignores_authoritative_total_for_different_scope():
    result = classify(
        observation(count=10),
        observation(count=10),
        observed_row_count=10,
        requested_limit=10,
        authoritative_known_total=10,
        authoritative_total_scope=OTHER_SCOPE,
    )
    assert result.status == STATUS_BOUNDED


def test_capped_receipt_with_same_scope_authority_and_assurance_matches():
    result = classify(
        observation(count=10),
        observation(count=10),
        observed_row_count=10,
        requested_limit=10,
        same_state_assurance=True,
        authoritative_known_total=10,
        authoritative_total_scope=SCOPE,
    )
    assert result.status == STATUS_MATCH
    assert result.denominator == 10


def test_fully_documented_matching_case_has_exact_denominator():
    before = ProviderObservation(
        scope=SCOPE,
        schema=SCHEMA,
        updated_marker=MARKER,
        row_count=42,
    )
    after = ProviderObservation(
        scope=SCOPE,
        schema=SCHEMA,
        updated_marker=MARKER,
        row_count=42,
    )

    result = classify_socrata_receipt(
        before,
        after,
        observed_row_count=42,
        requested_limit=100,
        stable_order=True,
        same_state_assurance=True,
        authoritative_known_total=42,
        authoritative_total_scope=SCOPE,
    )

    assert result.status == STATUS_MATCH
    assert result.publisher_completeness == "consistent_for_documented_selection"
    assert result.denominator == 42
    assert result.transfer_integrity == TRANSFER_INTEGRITY_NOT_ASSESSED
    assert result.row_identity_established is False
    assert any("row identity" in limitation for limitation in result.limitations)


def test_transfer_integrity_is_separate_from_publisher_status():
    matched = classify(observation(), observation())
    bounded = classify(
        observation(count=100),
        observation(count=100),
        observed_row_count=10,
        requested_limit=10,
        authoritative_known_total=None,
        authoritative_total_scope=None,
    )
    assert matched.status == STATUS_MATCH
    assert bounded.status == STATUS_BOUNDED
    assert matched.transfer_integrity == TRANSFER_INTEGRITY_NOT_ASSESSED
    assert bounded.transfer_integrity == TRANSFER_INTEGRITY_NOT_ASSESSED


def test_nullable_evidence_and_missing_observations_are_unverified():
    assert classify(None, observation()).status == STATUS_UNVERIFIED
    assert classify(observation(), None).status == STATUS_UNVERIFIED
    assert classify(observation(count=None), observation(count=None)).status == STATUS_UNVERIFIED
    assert classify(
        observation(),
        observation(),
        observed_row_count=None,
    ).status == STATUS_UNVERIFIED
    assert classify(
        observation(schema=None),
        observation(schema=None),
    ).status == STATUS_UNVERIFIED
    assert classify(
        observation(scope=None),
        observation(scope=None),
    ).status == STATUS_UNVERIFIED


def test_invalid_structural_inputs_raise_value_error():
    with pytest.raises(ValueError, match="requested_limit"):
        classify(observation(), observation(), requested_limit=0)
    with pytest.raises(ValueError, match="requested_limit"):
        classify(observation(), observation(), requested_limit=True)
    with pytest.raises(ValueError, match="same_state_assurance"):
        classify(observation(), observation(), same_state_assurance="yes")
    with pytest.raises(ValueError, match="stable_order"):
        classify(observation(), observation(), stable_order=1)
    with pytest.raises(ValueError, match="authoritative_known_total"):
        classify(observation(), observation(), authoritative_known_total=-1)
