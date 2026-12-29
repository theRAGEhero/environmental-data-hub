"""Read-only structural reader for the ISPRA municipal-waste CSV layout.

The reader accepts in-memory bytes or text only.  It does not open paths,
contact publishers or inspect the acquisition archive.  It preserves the
source tokens it reads (BOM presence, title preamble, raw header, raw row
cells, whitespace and ragged row widths) and keeps every parsed data record,
including duplicates and blank records, in original source order.

Scope labels are classified only through the fixed source prefixes
``Comune``, ``Vedi aggregazione`` and ``Aggregazione``.  Where the source
uses a colon, the prefix before the first colon selects the scope and the
remaining target label is retained verbatim without a crosswalk.  Only a
final single-field textual row beginning with the literal ``Note:`` prefix is
classified as ``footer``; other one-cell notes and blank rows stay explicit
``unknown``.  No municipality join, geographic equivalence, aggregate-to-
member copy, unit conversion, scientific interpretation or deduplication is
performed here.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Iterator, Mapping

DEFAULT_MAX_ROWS = 100_000

WHITELISTED_COLUMNS: tuple[str, ...] = (
    "IstatComune",
    "Dato riferito a",
    "Regione",
    "Provincia",
    "Comune",
    "Popolazione",
    "Totale RU (t)",
    "Percentuale RD (%)",
)

SOURCE_SCOPE_LABELS: Mapping[str, str] = MappingProxyType({
    "Comune": "direct",
    "Vedi aggregazione": "referral",
    "Aggregazione": "aggregate",
})

SCOPES: tuple[str, ...] = (
    "direct",
    "referral",
    "aggregate",
    "footer",
    "unknown",
)

_EIGHT_ASCII_DIGITS = re.compile(r"[0-9]{8}")
# Strict Italian decimal syntax: optional sign, grouped thousands with '.'
# only in exact groups of three (or ungrouped digits), optional ',' decimals.
# Scientific notation, dot decimals, spaces inside numbers and bare separators
# are rejected.
_ITALIAN_DECIMAL = re.compile(
    r"^[+-]?(?:(?:[0-9]{1,3}(?:\.[0-9]{3})+)|(?:[0-9]+))(?:,[0-9]+)?$"
)


class MunicipalWasteError(ValueError):
    """Explicit structural failure while reading the municipal-waste CSV."""

    default_code = "municipal_waste_error"

    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message)
        self.code = code or self.default_code


class MunicipalWasteFormatError(MunicipalWasteError):
    default_code = "format_error"


class MunicipalWasteLimitError(MunicipalWasteError):
    default_code = "row_limit_exceeded"


@dataclass(frozen=True, slots=True)
class DecimalParseResult:
    """Result of strict Italian decimal syntax parsing.

    ``status`` is ``value``, ``absent`` or ``unparseable``.  ``raw`` is the
    exact source lexeme (``None`` when the cell was not present in a ragged
    row).  A reported zero is a value with ``Decimal("0")`` and is never
    collapsed into absence.  A dash token is not treated as zero or silently
    promoted to absence; it has its own unparseable reason.
    """

    raw: str | None
    value: Decimal | None
    status: str
    reason: str | None


@dataclass(frozen=True, slots=True)
class MunicipalWasteHeader:
    had_bom: bool
    preamble_raw: tuple[str, ...]
    raw_header: tuple[str, ...]
    header: tuple[str, ...]
    header_trailing_empty_separator: bool


@dataclass(frozen=True, slots=True)
class MunicipalWasteRecord:
    row_ordinal: int
    data_ordinal: int
    field_count: int
    logical_field_count: int
    expected_field_count: int
    ragged: bool
    trailing_empty_separator: bool
    raw_cells: tuple[str, ...]
    raw_fields: Mapping[str, str | None]
    istat_comune_trimmed: str | None
    scope_label_raw: str | None
    scope_label: str | None
    scope_prefix: str | None
    scope_target_raw: str | None
    scope_target: str | None
    scope: str
    scope_reason: str | None
    footer_note_raw: str | None
    candidate_region_prefix: str | None
    candidate_municipality_code: str | None
    candidate_code_status: str
    popolazione: DecimalParseResult
    totale_ru_t: DecimalParseResult
    percentuale_rd: DecimalParseResult


@dataclass(frozen=True, slots=True)
class MunicipalWasteParse:
    header: MunicipalWasteHeader
    records: tuple[MunicipalWasteRecord, ...]
    scope_counts: Mapping[str, int]
    ragged_record_count: int

    @property
    def record_count(self) -> int:
        return len(self.records)


def parse_italian_decimal(raw: str | None) -> DecimalParseResult:
    """Parse one source cell using strict Italian decimal syntax.

    Leading/trailing whitespace is ignored for syntax only; ``raw`` remains
    unchanged in the result.  The returned ``Decimal`` is exact and preserves
    the parsed decimal scale (no quantisation or float conversion).
    """

    if raw is None:
        return DecimalParseResult(
            raw=None, value=None, status="absent", reason="cell_absent")
    stripped = raw.strip()
    if stripped == "":
        return DecimalParseResult(
            raw=raw, value=None, status="absent", reason="blank_cell")
    if stripped == "-":
        return DecimalParseResult(
            raw=raw, value=None, status="unparseable", reason="dash_token")
    if _ITALIAN_DECIMAL.fullmatch(stripped) is None:
        return DecimalParseResult(
            raw=raw, value=None, status="unparseable",
            reason="invalid_italian_decimal")
    canonical = stripped.replace(".", "").replace(",", ".")
    try:
        value = Decimal(canonical)
    except InvalidOperation:
        return DecimalParseResult(
            raw=raw, value=None, status="unparseable",
            reason="invalid_italian_decimal")
    return DecimalParseResult(raw=raw, value=value, status="value", reason=None)


def _check_max_rows(value: object) -> int:
    if (not isinstance(value, int) or isinstance(value, bool)
            or value < 0):
        raise ValueError("max_rows must be a non-negative integer")
    return value


def _decode_source(source: bytes | str) -> tuple[str, bool]:
    if isinstance(source, bytes):
        had_bom = source.startswith(b"\xef\xbb\xbf")
        try:
            return source.decode("utf-8-sig"), had_bom
        except UnicodeDecodeError as error:
            raise MunicipalWasteFormatError(
                "source bytes are not valid UTF-8",
                code="invalid_encoding") from error
    if isinstance(source, str):
        had_bom = source.startswith("\ufeff")
        text = source[1:] if had_bom else source
        return text, had_bom
    raise TypeError("source must be bytes or str")


def _strip_optional_trailing_separator(
        cells: tuple[str, ...]) -> tuple[tuple[str, ...], bool]:
    if cells and cells[-1] == "":
        return cells[:-1], True
    return cells, False


def _open_csv(text: str, *, had_bom: bool) -> tuple[
        Iterator[list[str]], MunicipalWasteHeader, dict[str, int]]:
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=";")
    try:
        preamble = tuple(next(reader))
    except StopIteration as error:
        raise MunicipalWasteFormatError(
            "CSV is empty; expected a title preamble and header",
            code="missing_preamble_and_header") from error
    try:
        raw_header = tuple(next(reader))
    except StopIteration as error:
        raise MunicipalWasteFormatError(
            "CSV lacks a header row after the title preamble",
            code="missing_header") from error

    header, header_trailing = _strip_optional_trailing_separator(raw_header)
    index: dict[str, int] = {}
    for position, name in enumerate(header):
        if name in WHITELISTED_COLUMNS:
            if name in index:
                raise MunicipalWasteFormatError(
                    f"duplicate whitelisted header column {name!r}",
                    code="duplicate_header_column")
            index[name] = position
    missing = [name for name in WHITELISTED_COLUMNS if name not in index]
    if missing:
        raise MunicipalWasteFormatError(
            "header is missing required columns: " + ", ".join(missing),
            code="missing_header_column")

    info = MunicipalWasteHeader(
        had_bom=had_bom,
        preamble_raw=preamble,
        raw_header=raw_header,
        header=header,
        header_trailing_empty_separator=header_trailing,
    )
    return reader, info, index


def _trimmed_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _build_record(
        raw_row: list[str], *, row_ordinal: int, data_ordinal: int,
        expected_field_count: int, column_indexes: Mapping[str, int],
        is_last: bool) -> MunicipalWasteRecord:
    raw_cells = tuple(raw_row)
    trailing = (len(raw_cells) == expected_field_count + 1
                and raw_cells[-1] == "")
    if (not trailing and len(raw_cells) == 2 and raw_cells[-1] == ""
            and raw_cells[0].startswith("Note:")):
        # The canonical single-field footer may also end with the optional
        # trailing separator without changing its width-one semantics.
        trailing = True
    logical_cells = raw_cells[:-1] if trailing else raw_cells
    logical_count = len(logical_cells)
    ragged = logical_count != expected_field_count

    raw_fields = {
        name: (logical_cells[column_indexes[name]]
               if column_indexes[name] < logical_count else None)
        for name in WHITELISTED_COLUMNS
    }
    frozen_fields: Mapping[str, str | None] = MappingProxyType(raw_fields)

    raw_code = raw_fields["IstatComune"]
    istat_comune_trimmed = _trimmed_or_none(raw_code)
    raw_label = raw_fields["Dato riferito a"]
    scope_label = _trimmed_or_none(raw_label)

    has_code = istat_comune_trimmed is not None
    has_scope_label = scope_label is not None
    has_content = any(cell.strip() for cell in logical_cells)

    if raw_label is not None and ":" in raw_label:
        prefix_raw, target_raw = raw_label.split(":", 1)
        scope_prefix = _trimmed_or_none(prefix_raw)
        scope_target_raw = target_raw
        scope_target = _trimmed_or_none(target_raw)
    elif scope_label is not None:
        scope_prefix = scope_label
        scope_target_raw = None
        scope_target = None
    else:
        scope_prefix = None
        scope_target_raw = None
        scope_target = None

    footer_note_raw = None
    if scope_prefix in SOURCE_SCOPE_LABELS:
        scope = SOURCE_SCOPE_LABELS[scope_prefix]
        scope_reason = None
    elif has_scope_label:
        scope = "unknown"
        scope_reason = "unrecognized_scope_label"
    elif not has_content:
        scope = "unknown"
        scope_reason = "empty_record"
    elif (is_last and logical_count == 1 and not has_scope_label
          and logical_cells[0].startswith("Note:")):
        scope = "footer"
        scope_reason = "footer_record_without_code_or_scope"
        footer_note_raw = logical_cells[0]
    elif (logical_count == 1 and not has_scope_label
          and _EIGHT_ASCII_DIGITS.fullmatch(
              istat_comune_trimmed or "") is None):
        scope = "unknown"
        scope_reason = "single_field_note_without_footer_prefix"
    elif not has_code:
        scope = "unknown"
        scope_reason = "missing_code_and_scope"
    else:
        scope = "unknown"
        scope_reason = "missing_scope_label"

    if scope not in {"direct", "referral"}:
        candidate_region_prefix = None
        candidate_municipality_code = None
        candidate_code_status = "not_applicable_scope"
    elif not has_code:
        candidate_region_prefix = None
        candidate_municipality_code = None
        candidate_code_status = "missing_code"
    elif _EIGHT_ASCII_DIGITS.fullmatch(istat_comune_trimmed) is None:
        candidate_region_prefix = None
        candidate_municipality_code = None
        candidate_code_status = "unrecognized_code_format"
    else:
        candidate_region_prefix = istat_comune_trimmed[:2]
        candidate_municipality_code = istat_comune_trimmed[-6:]
        candidate_code_status = "derived"

    return MunicipalWasteRecord(
        row_ordinal=row_ordinal,
        data_ordinal=data_ordinal,
        field_count=len(raw_cells),
        logical_field_count=logical_count,
        expected_field_count=expected_field_count,
        ragged=ragged,
        trailing_empty_separator=trailing,
        raw_cells=raw_cells,
        raw_fields=frozen_fields,
        istat_comune_trimmed=istat_comune_trimmed,
        scope_label_raw=raw_label,
        scope_label=scope_label,
        scope_prefix=scope_prefix,
        scope_target_raw=scope_target_raw,
        scope_target=scope_target,
        scope=scope,
        scope_reason=scope_reason,
        footer_note_raw=footer_note_raw,
        candidate_region_prefix=candidate_region_prefix,
        candidate_municipality_code=candidate_municipality_code,
        candidate_code_status=candidate_code_status,
        popolazione=parse_italian_decimal(raw_fields["Popolazione"]),
        totale_ru_t=parse_italian_decimal(raw_fields["Totale RU (t)"]),
        percentuale_rd=parse_italian_decimal(raw_fields["Percentuale RD (%)"]),
    )


def _iter_records(
        reader: Iterator[list[str]], *, expected_field_count: int,
        column_indexes: Mapping[str, int], start_row_ordinal: int,
        max_rows: int) -> Iterator[MunicipalWasteRecord]:
    row_ordinal = start_row_ordinal
    seen = 0
    pending: tuple[int, int, list[str]] | None = None
    for raw_row in reader:
        row_ordinal += 1
        seen += 1
        if seen > max_rows:
            raise MunicipalWasteLimitError(
                f"row limit exceeded: {seen} > max_rows={max_rows}",
                code="row_limit_exceeded")
        if pending is not None:
            pending_ordinal, pending_data, pending_row = pending
            yield _build_record(
                pending_row,
                row_ordinal=pending_ordinal,
                data_ordinal=pending_data,
                expected_field_count=expected_field_count,
                column_indexes=column_indexes,
                is_last=False,
            )
        pending = (row_ordinal, seen, raw_row)
    if pending is not None:
        pending_ordinal, pending_data, pending_row = pending
        yield _build_record(
            pending_row,
            row_ordinal=pending_ordinal,
            data_ordinal=pending_data,
            expected_field_count=expected_field_count,
            column_indexes=column_indexes,
            is_last=True,
        )


def iter_municipal_waste(
        source: bytes | str, *,
        max_rows: int = DEFAULT_MAX_ROWS) -> Iterator[MunicipalWasteRecord]:
    """Yield typed records for all parsed data rows in source order.

    ``row_ordinal`` is the one-based CSV record ordinal in the original
    source, counting the title preamble (1) and header (2), so the first data
    row is 3.  ``data_ordinal`` is one-based among data records.  Limits and
    header validation are explicit; nothing is filtered or deduplicated.
    """

    max_rows = _check_max_rows(max_rows)
    text, had_bom = _decode_source(source)
    reader, info, indexes = _open_csv(text, had_bom=had_bom)
    yield from _iter_records(
        reader,
        expected_field_count=len(info.header),
        column_indexes=indexes,
        start_row_ordinal=2,
        max_rows=max_rows,
    )


def parse_municipal_waste(
        source: bytes | str, *,
        max_rows: int = DEFAULT_MAX_ROWS) -> MunicipalWasteParse:
    """Parse all bounded records and return header evidence and scope counts."""

    max_rows = _check_max_rows(max_rows)
    text, had_bom = _decode_source(source)
    reader, info, indexes = _open_csv(text, had_bom=had_bom)
    records = tuple(_iter_records(
        reader,
        expected_field_count=len(info.header),
        column_indexes=indexes,
        start_row_ordinal=2,
        max_rows=max_rows,
    ))
    counts = {scope: 0 for scope in SCOPES}
    ragged_count = 0
    for record in records:
        counts[record.scope] += 1
        if record.ragged:
            ragged_count += 1
    return MunicipalWasteParse(
        header=info,
        records=records,
        scope_counts=MappingProxyType(counts),
        ragged_record_count=ragged_count,
    )
