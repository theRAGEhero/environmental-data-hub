from decimal import Decimal

import pytest

from edh.municipal_waste import (
    WHITELISTED_COLUMNS,
    MunicipalWasteFormatError,
    MunicipalWasteLimitError,
    iter_municipal_waste,
    parse_italian_decimal,
    parse_municipal_waste,
)

PREAMBLE = "ISPRA Catasto Rifiuti 2024"


def make_csv(rows, *, extra_header_columns=(), trailing_header_separator=False):
    header = list(WHITELISTED_COLUMNS) + list(extra_header_columns)
    header_line = ";".join(header)
    if trailing_header_separator:
        header_line += ";"
    return "\n".join([PREAMBLE, header_line, *rows]) + "\n"


def test_reads_bom_preamble_semicolon_trailing_separator_and_raw_tokens():
    footer_note = "Note: (1) incluso il quantitativo ..."
    rows = [
        "\t01001001;Comune; 01 ;001;Aosta;125000;0,00;0;",
        "01002001;Comune;01;002;Torino;0;12,50;13,25",
        footer_note,
    ]
    text = make_csv(rows, trailing_header_separator=True)
    raw = ("\ufeff" + text).encode("utf-8")
    parsed = parse_municipal_waste(raw)

    assert parsed.header.had_bom is True
    assert parsed.header.preamble_raw == (PREAMBLE,)
    assert parsed.header.header == WHITELISTED_COLUMNS
    assert parsed.header.raw_header == WHITELISTED_COLUMNS + ("",)
    assert parsed.header.header_trailing_empty_separator is True
    assert parsed.record_count == 3
    assert parsed.scope_counts["direct"] == 2
    assert parsed.scope_counts["footer"] == 1
    assert parsed.ragged_record_count == 1

    first = parsed.records[0]
    assert (first.row_ordinal, first.data_ordinal) == (3, 1)
    assert (first.field_count, first.logical_field_count,
            first.expected_field_count) == (9, 8, 8)
    assert first.ragged is False
    assert first.trailing_empty_separator is True
    assert first.raw_cells == tuple(rows[0].split(";"))
    assert first.raw_fields["IstatComune"] == "\t01001001"
    assert first.raw_fields["Regione"] == " 01 "
    assert first.raw_fields["Comune"] == "Aosta"
    assert first.istat_comune_trimmed == "01001001"
    assert first.scope == "direct"
    assert first.candidate_region_prefix == "01"
    assert first.candidate_municipality_code == "001001"
    assert first.candidate_code_status == "derived"
    assert first.popolazione.value == Decimal("125000")
    assert first.totale_ru_t.status == "value"
    assert first.totale_ru_t.value == Decimal("0.00")
    assert first.totale_ru_t.value.as_tuple().exponent == -2
    assert first.percentuale_rd.value == Decimal("0")

    second = parsed.records[1]
    assert (second.row_ordinal, second.data_ordinal) == (4, 2)
    assert second.trailing_empty_separator is False
    assert second.ragged is False
    assert second.totale_ru_t.value == Decimal("12.50")
    assert second.percentuale_rd.value == Decimal("13.25")

    footer = parsed.records[2]
    assert footer.row_ordinal == 5
    assert footer.scope == "footer"
    assert footer.scope_reason == "footer_record_without_code_or_scope"
    assert footer.footer_note_raw == footer_note
    assert footer.ragged is True
    assert footer.raw_cells == (footer_note,)
    assert footer.raw_fields["IstatComune"] == footer_note
    assert footer.raw_fields["Dato riferito a"] is None
    assert footer.candidate_region_prefix is None
    assert footer.candidate_municipality_code is None


def test_text_with_bom_is_accepted_without_archive_io():
    text = "\ufeff" + make_csv(
        ["01001001;Comune;01;001;Aosta;0;0;0"])
    parsed = parse_municipal_waste(text)
    assert parsed.header.had_bom is True
    assert parsed.record_count == 1
    assert parsed.records[0].raw_fields["Comune"] == "Aosta"


def test_scope_classification_direct_referral_aggregate_footer_unknown():
    footer_note = "Note: (1) incluso il quantitativo ..."
    rows = [
        "01001001;Comune;01;001;Aosta;100;10,00;5,00",
        "02002002;Vedi aggregazione: Comune di Torino;02;002;Torino;200;20,00;15,00",
        "03003003;Aggregazione: ATO Città Metropolitana: area 1;03;003;Milano;300;30,00;25,00",
        "04004004;Comune speciale;04;004;Bergamo;0;0;0",
        footer_note,
    ]
    parsed = parse_municipal_waste(make_csv(rows))

    assert dict(parsed.scope_counts) == {
        "direct": 1,
        "referral": 1,
        "aggregate": 1,
        "footer": 1,
        "unknown": 1,
    }
    direct, referral, aggregate, unknown, footer = parsed.records
    assert direct.scope == "direct"
    assert direct.scope_label == "Comune"
    assert direct.scope_prefix == "Comune"
    assert direct.scope_target_raw is None
    assert direct.scope_target is None
    assert (direct.candidate_region_prefix,
            direct.candidate_municipality_code) == ("01", "001001")
    assert referral.scope == "referral"
    assert referral.scope_label_raw == "Vedi aggregazione: Comune di Torino"
    assert referral.scope_prefix == "Vedi aggregazione"
    assert referral.scope_target_raw == " Comune di Torino"
    assert referral.scope_target == "Comune di Torino"
    assert (referral.candidate_region_prefix,
            referral.candidate_municipality_code) == ("02", "002002")
    # Referral values remain source-scope values on their own record; they are
    # never attached to or presented as a direct municipal value.
    assert referral.totale_ru_t.value == Decimal("20.00")
    assert aggregate.scope == "aggregate"
    assert aggregate.scope_prefix == "Aggregazione"
    assert aggregate.scope_target_raw == (
        " ATO Città Metropolitana: area 1")
    assert aggregate.scope_target == "ATO Città Metropolitana: area 1"
    assert aggregate.candidate_region_prefix is None
    assert aggregate.candidate_municipality_code is None
    assert aggregate.candidate_code_status == "not_applicable_scope"
    assert aggregate.totale_ru_t.value == Decimal("30.00")
    assert unknown.scope == "unknown"
    assert unknown.scope_reason == "unrecognized_scope_label"
    assert unknown.scope_label_raw == "Comune speciale"
    assert unknown.scope_prefix == "Comune speciale"
    assert unknown.candidate_municipality_code is None
    assert footer.scope == "footer"
    assert footer.footer_note_raw == footer_note
    assert footer.raw_cells == (footer_note,)


@pytest.mark.parametrize(
    ("raw", "status", "reason", "value"),
    [
        (None, "absent", "cell_absent", None),
        ("", "absent", "blank_cell", None),
        (" \t ", "absent", "blank_cell", None),
        ("-", "unparseable", "dash_token", None),
        (" - ", "unparseable", "dash_token", None),
        ("0", "value", None, Decimal("0")),
        ("0,00", "value", None, Decimal("0")),
        ("1234,5", "value", None, Decimal("1234.5")),
        ("1.234,56", "value", None, Decimal("1234.56")),
        ("+1.000", "value", None, Decimal("1000")),
        ("-2,50", "value", None, Decimal("-2.50")),
        ("1e3", "unparseable", "invalid_italian_decimal", None),
        ("12.5", "unparseable", "invalid_italian_decimal", None),
        ("1,2,3", "unparseable", "invalid_italian_decimal", None),
        ("NaN", "unparseable", "invalid_italian_decimal", None),
        ("Infinity", "unparseable", "invalid_italian_decimal", None),
        (".5", "unparseable", "invalid_italian_decimal", None),
        ("1,", "unparseable", "invalid_italian_decimal", None),
        ("1 234", "unparseable", "invalid_italian_decimal", None),
        ("1.23", "unparseable", "invalid_italian_decimal", None),
    ],
)
def test_strict_italian_decimal_parse(raw, status, reason, value):
    result = parse_italian_decimal(raw)
    assert result.raw == raw
    assert result.status == status
    assert result.reason == reason
    assert result.value == value


def test_strict_italian_decimal_is_exact_and_preserves_zero_scale():
    exact = parse_italian_decimal("12345678901234567890,123456789")
    assert exact.status == "value"
    assert exact.value == Decimal("12345678901234567890.123456789")
    assert str(exact.value) == "12345678901234567890.123456789"

    zero = parse_italian_decimal("0,00")
    assert zero.status == "value"
    assert zero.value is not None
    assert zero.value == 0
    assert zero.value.as_tuple().exponent == -2
    assert zero.reason is None

    dash = parse_italian_decimal("-")
    blank = parse_italian_decimal("")
    missing = parse_italian_decimal(None)
    assert dash.value is None and dash.status == "unparseable"
    assert blank.value is None and blank.status == "absent"
    assert missing.value is None and missing.status == "absent"
    assert len({dash.reason, blank.reason, missing.reason}) == 3
    assert zero.status != dash.status != blank.status


def test_record_missing_dash_zero_and_missing_cell_distinctions():
    rows = [
        "01001001;Comune;01;001;Aosta;;-;0",
        "01001001;Comune;01;001;Aosta",
    ]
    direct, short = parse_municipal_waste(make_csv(rows)).records
    assert direct.raw_fields["Popolazione"] == ""
    assert direct.popolazione.status == "absent"
    assert direct.popolazione.reason == "blank_cell"
    assert direct.totale_ru_t.raw == "-"
    assert direct.totale_ru_t.value is None
    assert direct.totale_ru_t.status == "unparseable"
    assert direct.totale_ru_t.reason == "dash_token"
    assert direct.percentuale_rd.value == Decimal("0")
    assert direct.percentuale_rd.status == "value"

    assert short.ragged is True
    assert short.raw_fields["Popolazione"] is None
    assert short.raw_fields["Totale RU (t)"] is None
    assert short.raw_fields["Percentuale RD (%)"] is None
    assert short.popolazione.status == "absent"
    assert short.popolazione.reason == "cell_absent"
    assert short.totale_ru_t.reason == "cell_absent"
    assert short.percentuale_rd.reason == "cell_absent"


def test_whitespace_raw_prefix_unrecognized_code_and_unknown_scope():
    rows = [
        "\t 01001001 ;  Comune  ; 01 ;001;Aosta;10;1,50;0",
        "01001;Comune;01;001;Aosta;10;1,50;0",
        "ABCDEFGH;Comune;01;001;Aosta;10;1,50;0",
        ";Comune;01;001;Aosta;10;1,50;0",
        "01001001;  Vedi  aggregazione ;01;001;Aosta;10;1,50;0",
        "01001001;;01;001;Aosta;10;1,50;0",
        "Solo testo",
        "01001001;Comune;01;001;Aosta;10;1,50;0",
    ]
    parsed = parse_municipal_waste(make_csv(rows))

    first, bad_short, bad_letters, missing, unknown_label, no_scope, text_row, _ = (
        parsed.records)
    assert first.raw_fields["IstatComune"] == "\t 01001001 "
    assert first.raw_fields["Dato riferito a"] == "  Comune  "
    assert first.raw_fields["Regione"] == " 01 "
    assert first.scope == "direct"
    assert first.scope_label == "Comune"
    assert (first.candidate_region_prefix,
            first.candidate_municipality_code) == ("01", "001001")

    assert bad_short.scope == "direct"
    assert bad_short.istat_comune_trimmed == "01001"
    assert bad_short.candidate_region_prefix is None
    assert bad_short.candidate_municipality_code is None
    assert bad_short.candidate_code_status == "unrecognized_code_format"
    assert bad_short.raw_fields["IstatComune"] == "01001"

    assert bad_letters.candidate_region_prefix is None
    assert bad_letters.candidate_municipality_code is None
    assert bad_letters.candidate_code_status == "unrecognized_code_format"

    assert missing.scope == "direct"
    assert missing.candidate_region_prefix is None
    assert missing.candidate_municipality_code is None
    assert missing.candidate_code_status == "missing_code"

    assert unknown_label.scope == "unknown"
    assert unknown_label.scope_reason == "unrecognized_scope_label"
    assert unknown_label.scope_label_raw == "  Vedi  aggregazione "
    assert unknown_label.candidate_region_prefix is None
    assert unknown_label.candidate_municipality_code is None

    assert no_scope.scope == "unknown"
    assert no_scope.scope_reason == "missing_scope_label"
    assert no_scope.candidate_code_status == "not_applicable_scope"

    assert text_row.scope == "unknown"
    assert text_row.scope_reason == "single_field_note_without_footer_prefix"
    assert text_row.footer_note_raw is None
    assert parsed.scope_counts["unknown"] == 3


def test_ragged_rows_and_empty_rows_are_not_silent_footer():
    rows = [
        "01001001;Comune",
        "",
        "01001001;Comune;01;001;Aosta;0;0;0;extra;extra2",
        "",
    ]
    parsed = parse_municipal_waste(make_csv(rows))

    assert parsed.record_count == 4
    assert parsed.ragged_record_count == 4
    assert parsed.scope_counts["footer"] == 0
    assert parsed.records[0].ragged is True
    assert parsed.records[0].field_count == 2
    assert parsed.records[1].raw_cells == ()
    assert parsed.records[1].scope == "unknown"
    assert parsed.records[1].scope_reason == "empty_record"
    assert parsed.records[2].ragged is True
    assert parsed.records[2].field_count == 10
    assert parsed.records[2].raw_cells[-1] == "extra2"
    last = parsed.records[3]
    assert last.row_ordinal == 6
    assert last.data_ordinal == 4
    assert last.scope == "unknown"
    assert last.scope_reason == "empty_record"
    assert last.scope != "footer"


def test_whitespace_only_last_record_is_not_footer():
    parsed = parse_municipal_waste(make_csv(["   "]))
    record = parsed.records[0]
    assert record.scope == "unknown"
    assert record.scope_reason == "empty_record"
    assert record.raw_cells == ("   ",)


def test_only_final_single_field_note_prefix_is_footer():
    note = "Note: (1) incluso il quantitativo ..."
    rows = [
        "01001001;Comune;01;001;Aosta;100;10,00;5,00",
        "Nota finale provvisoria",
    ]
    parsed = parse_municipal_waste(make_csv(rows))
    assert parsed.scope_counts["footer"] == 0
    note_row = parsed.records[1]
    assert note_row.scope == "unknown"
    assert note_row.scope_reason == "single_field_note_without_footer_prefix"
    assert note_row.footer_note_raw is None
    assert note_row.raw_cells == ("Nota finale provvisoria",)

    parsed_note = parse_municipal_waste(make_csv([
        note,
        "01001001;Comune;01;001;Aosta;100;10,00;5,00",
    ]))
    assert parsed_note.scope_counts["footer"] == 0
    assert parsed_note.records[0].scope == "unknown"
    assert parsed_note.records[0].scope_reason == (
        "single_field_note_without_footer_prefix")
    assert parsed_note.records[0].footer_note_raw is None

    parsed_multi_field = parse_municipal_waste(make_csv([
        "01001001;Comune;01;001;Aosta;100;10,00;5,00",
        "Note: (1) incluso il quantitativo ...;extra",
    ]))
    assert parsed_multi_field.scope_counts["footer"] == 0
    assert parsed_multi_field.records[1].scope == "unknown"
    assert parsed_multi_field.records[1].footer_note_raw is None

    parsed_trailing = parse_municipal_waste(make_csv([note + ";"]))
    assert parsed_trailing.scope_counts["footer"] == 1
    footer = parsed_trailing.records[0]
    assert footer.scope == "footer"
    assert footer.logical_field_count == 1
    assert footer.ragged is True
    assert footer.trailing_empty_separator is True
    assert footer.footer_note_raw == note


def test_duplicate_records_are_preserved_with_original_ordinals():
    duplicate = "01001001;Comune;01;001;Aosta;100;10,00;5,00"
    parsed = parse_municipal_waste(make_csv([duplicate, duplicate]))

    assert parsed.record_count == 2
    assert parsed.scope_counts["direct"] == 2
    assert [record.row_ordinal for record in parsed.records] == [3, 4]
    assert [record.data_ordinal for record in parsed.records] == [1, 2]
    assert parsed.records[0].raw_cells == parsed.records[1].raw_cells
    assert (parsed.records[0].candidate_municipality_code
            == parsed.records[1].candidate_municipality_code == "001001")


def test_iterator_and_row_bounds():
    rows = [
        "01001001;Comune;01;001;Aosta;0;0;0",
        "02002002;Vedi aggregazione: Comune di Torino;02;002;Torino;0;0;0",
    ]
    text = make_csv(rows)
    assert [record.data_ordinal
            for record in iter_municipal_waste(text)] == [1, 2]
    assert len(list(iter_municipal_waste(text, max_rows=2))) == 2

    with pytest.raises(MunicipalWasteLimitError) as exc:
        parse_municipal_waste(text, max_rows=1)
    assert exc.value.code == "row_limit_exceeded"

    with pytest.raises(MunicipalWasteLimitError):
        list(iter_municipal_waste(text, max_rows=1))

    with pytest.raises(ValueError):
        parse_municipal_waste(text, max_rows=-1)
    with pytest.raises(ValueError):
        parse_municipal_waste(text, max_rows=True)


def test_header_validation_and_invalid_encoding():
    missing_column = "\n".join([
        PREAMBLE,
        ";".join(column for column in WHITELISTED_COLUMNS
                 if column != "Totale RU (t)"),
        "01001001;Comune;01;001;Aosta;0;0",
    ]) + "\n"
    with pytest.raises(MunicipalWasteFormatError) as exc:
        parse_municipal_waste(missing_column)
    assert exc.value.code == "missing_header_column"

    duplicate_column = "\n".join([
        PREAMBLE,
        ";".join(WHITELISTED_COLUMNS + ("IstatComune",)),
        "01001001;Comune;01;001;Aosta;0;0;0;01001001",
    ]) + "\n"
    with pytest.raises(MunicipalWasteFormatError) as exc:
        parse_municipal_waste(duplicate_column)
    assert exc.value.code == "duplicate_header_column"

    with pytest.raises(MunicipalWasteFormatError) as exc:
        parse_municipal_waste(b"\xff\xfe")
    assert exc.value.code == "invalid_encoding"

    with pytest.raises(TypeError):
        parse_municipal_waste(object())
