"""Pure receipt classifier for one documented, bounded Socrata selection.

This module performs no network access and reads or writes no files. It
classifies publisher-side evidence supplied by the caller for a single
selection. Transfer/byte integrity (for example SHA-256 manifest checks and
HTTP status handling) is deliberately a separate concern: a transport-valid
payload can still be ``bounded``, ``distinct`` or ``unverified`` with respect
to the publisher.

Statuses
--------
``match``
    Required evidence is present and equal before/after (scope, schema,
    provider row-update marker, provider row count), the observed row count
    agrees with the provider count, stable ordering and same-state assurance
    are established, and the selection is below the requested limit. When the
    limit is reached, ``match`` requires a same-scope authoritative known total
    equal to the observed count plus the same ordering/assurance conditions.
    This status is receipt consistency for the documented selection only; it
    never establishes row identity or proves publisher completeness by itself.
``bounded``
    The observed row count reached the requested limit without same-scope
    authoritative total evidence and justified same-state assurance. The
    acquisition is a bounded slice, not evidence of full publisher coverage.
``distinct``
    Explicit evidence shows before/after differ in selection scope, schema,
    provider row count or row-update marker, or observed rows contradict the
    provider count. Results belong to distinct selections or publisher states
    and must not be treated as one state.
``unverified``
    Required evidence is missing, null/blank, or lacks stable ordering or
    same-state assurance. An absent marker is not a match. No consistency is
    claimed, and nullable evidence is never promoted to a positive status.

Equal counts, totals, update timestamps/markers and stable ordering alone never
prove consistency or row identity. Future paginated validation is out of scope.
"""

from dataclasses import dataclass

STATUS_MATCH = "match"
STATUS_BOUNDED = "bounded"
STATUS_DISTINCT = "distinct"
STATUS_UNVERIFIED = "unverified"
STATUSES = frozenset({STATUS_MATCH, STATUS_BOUNDED, STATUS_DISTINCT, STATUS_UNVERIFIED})

TRANSFER_INTEGRITY_NOT_ASSESSED = "not_assessed"

_COMPLETENESS = {
    STATUS_MATCH: "consistent_for_documented_selection",
    STATUS_BOUNDED: "bounded_by_limit",
    STATUS_DISTINCT: "distinct_state_or_selection",
    STATUS_UNVERIFIED: "unverified",
}

LIMITATIONS = (
    "Equal provider counts, update markers, totals and ordering do not establish "
    "row identity or consistency across selections.",
    "Publisher receipt classification is separate from transfer/byte integrity.",
)


@dataclass(frozen=True)
class ProviderObservation:
    """Provider metadata captured immediately before or after a transfer.

    ``scope`` identifies the exact documented Socrata selection (domain, view,
    query/filter and ordering contract), ``schema`` identifies the publisher
    column/schema contract, ``updated_marker`` is the provider's opaque row
    update marker (for example ``rowsUpdatedAt``), and ``row_count`` is the
    provider-reported total row count for that scope. Any field may be ``None``
    when evidence was not captured; nullable evidence is classified as
    unverified rather than guessed.
    """

    scope: str | None
    schema: str | None
    updated_marker: str | None
    row_count: int | None


@dataclass(frozen=True)
class ReceiptClassification:
    """Result of classifying one Socrata receipt.

    ``status`` and ``publisher_completeness`` describe only the publisher
    receipt. ``transfer_integrity`` is intentionally left as
    ``not_assessed`` here so callers cannot conflate transport/byte checks with
    source completeness. ``denominator`` is the exact documented selection row
    count only when status is ``match``; otherwise it is ``None``.
    """

    status: str
    reason: str
    publisher_completeness: str
    transfer_integrity: str = TRANSFER_INTEGRITY_NOT_ASSESSED
    row_identity_established: bool = False
    denominator: int | None = None
    limitations: tuple[str, ...] = LIMITATIONS


def _text(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return value
    return None


def _nonnegative_int(value: object) -> int | None:
    if type(value) is int and value >= 0:
        return value
    return None


def _classify(status: str, reason: str, denominator: int | None = None) -> ReceiptClassification:
    return ReceiptClassification(
        status=status,
        reason=reason,
        publisher_completeness=_COMPLETENESS[status],
        denominator=denominator if status == STATUS_MATCH else None,
    )


def classify_socrata_receipt(
    before: ProviderObservation | None,
    after: ProviderObservation | None,
    *,
    observed_row_count: int | None,
    requested_limit: int,
    stable_order: bool = False,
    same_state_assurance: bool = False,
    authoritative_known_total: int | None = None,
    authoritative_total_scope: str | None = None,
) -> ReceiptClassification:
    """Classify publisher receipt evidence for one bounded Socrata selection.

    ``before`` and ``after`` must describe the same documented selection for a
    ``match``. ``same_state_assurance`` defaults to ``False``: equal counts,
    equal update markers and stable ordering alone are not sufficient.
    ``authoritative_known_total`` is only usable when
    ``authoritative_total_scope`` equals the documented selection scope.
    """

    if type(requested_limit) is not int or requested_limit < 1:
        raise ValueError("requested_limit must be a positive integer")
    if not isinstance(stable_order, bool):
        raise ValueError("stable_order must be a boolean")
    if not isinstance(same_state_assurance, bool):
        raise ValueError("same_state_assurance must be a boolean")
    if authoritative_known_total is not None:
        if type(authoritative_known_total) is not int or authoritative_known_total < 0:
            raise ValueError(
                "authoritative_known_total must be a non-negative integer or None")
    if authoritative_total_scope is not None and not isinstance(authoritative_total_scope, str):
        raise ValueError("authoritative_total_scope must be a string or None")

    if before is None or after is None:
        return _classify(
            STATUS_UNVERIFIED, "before and after provider observations are both required")
    if not isinstance(before, ProviderObservation) or not isinstance(after, ProviderObservation):
        raise TypeError("before and after must be ProviderObservation instances or None")

    b_scope = _text(before.scope)
    a_scope = _text(after.scope)
    b_schema = _text(before.schema)
    a_schema = _text(after.schema)
    b_marker = _text(before.updated_marker)
    a_marker = _text(after.updated_marker)
    b_count = _nonnegative_int(before.row_count)
    a_count = _nonnegative_int(after.row_count)
    observed = _nonnegative_int(observed_row_count)

    # Explicit unequal evidence between the two observations is always distinct.
    if b_scope is not None and a_scope is not None and b_scope != a_scope:
        return _classify(
            STATUS_DISTINCT, "before/after selection scope differs")
    if b_schema is not None and a_schema is not None and b_schema != a_schema:
        return _classify(
            STATUS_DISTINCT, "before/after publisher schema differs")
    if b_marker is not None and a_marker is not None and b_marker != a_marker:
        return _classify(
            STATUS_DISTINCT, "before/after provider row-update marker differs")
    if b_count is not None and a_count is not None and b_count != a_count:
        return _classify(
            STATUS_DISTINCT, "before/after provider row count differs")

    selection_scope = b_scope if b_scope == a_scope else None
    auth_scope = _text(authoritative_total_scope)
    auth_total = _nonnegative_int(authoritative_known_total)
    auth_same_scope = (
        auth_total is not None
        and auth_scope is not None
        and selection_scope is not None
        and auth_scope == selection_scope
        and authoritative_known_total == auth_total
    )
    if auth_same_scope:
        if b_count is not None and b_count != auth_total:
            return _classify(
                STATUS_DISTINCT,
                "same-scope authoritative known total differs from provider row count",
            )
        if a_count is not None and a_count != auth_total:
            return _classify(
                STATUS_DISTINCT,
                "same-scope authoritative known total differs from provider row count",
            )

    # Nullable or malformed evidence is never promoted to a positive status.
    if (
        before.row_count is not None and b_count is None
    ) or (
        after.row_count is not None and a_count is None
    ) or (
        observed_row_count is not None and observed is None
    ):
        return _classify(
            STATUS_UNVERIFIED, "row count evidence is malformed")
    missing = (
        b_scope is None
        or a_scope is None
        or b_schema is None
        or a_schema is None
        or b_marker is None
        or a_marker is None
        or b_count is None
        or a_count is None
        or observed is None
    )
    if missing:
        return _classify(
            STATUS_UNVERIFIED,
            "required scope, schema, row-update marker, provider count or observed count is absent",
        )

    if observed > requested_limit:
        return _classify(
            STATUS_UNVERIFIED, "observed row count exceeds the requested limit")

    limit_reached = observed == requested_limit

    if limit_reached:
        if b_count < observed:
            return _classify(
                STATUS_DISTINCT,
                "observed row count exceeds the provider row count at the requested limit",
            )
        if (
            auth_same_scope
            and auth_total == observed
            and b_count == observed
            and stable_order
            and same_state_assurance
        ):
            return _classify(
                STATUS_MATCH,
                "limit reached but same-scope authoritative known total equals observed rows "
                "with stable ordering and same-state assurance",
                denominator=observed,
            )
        return _classify(
            STATUS_BOUNDED,
            "observed rows reached the requested limit without same-scope authoritative "
            "known total and justified same-state assurance",
        )

    if observed != b_count:
        return _classify(
            STATUS_DISTINCT,
            "observed row count differs from provider row count below the requested limit",
        )
    if not stable_order:
        return _classify(
            STATUS_UNVERIFIED,
            "stable ordering is not confirmed; equal counts and markers alone are insufficient",
        )
    if not same_state_assurance:
        return _classify(
            STATUS_UNVERIFIED,
            "same-state assurance is not established; equal counts, markers and ordering "
            "alone are insufficient",
        )
    return _classify(
        STATUS_MATCH,
        "before/after scope, schema, marker and provider count agree with observed rows "
        "below the requested limit with stable ordering and same-state assurance",
        denominator=observed,
    )


__all__ = [
    "LIMITATIONS",
    "ProviderObservation",
    "ReceiptClassification",
    "STATUSES",
    "STATUS_BOUNDED",
    "STATUS_DISTINCT",
    "STATUS_MATCH",
    "STATUS_UNVERIFIED",
    "TRANSFER_INTEGRITY_NOT_ASSESSED",
    "classify_socrata_receipt",
]
