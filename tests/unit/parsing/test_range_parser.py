import pytest

from treat_pdf.domain import InvalidRangeError, PageOutOfRangeError, PageRange
from treat_pdf.parsing.range_parser import parse_ranges

PAGES = 10


# Happy path


def test_parse_ranges_span_and_single_returns_both_in_order() -> None:
    """Scenario 1."""
    assert parse_ranges("1-3,5", PAGES) == [PageRange(1, 3), PageRange(5, 5)]


def test_parse_ranges_single_page_returns_one_page_range() -> None:
    """Scenario 2."""
    assert parse_ranges("7", PAGES) == [PageRange(7, 7)]


@pytest.mark.parametrize("text", [" 1 - 3 , 5 ", "1-3,5", "\t1\t-\t3\t,\t5\t"])
def test_parse_ranges_surrounding_whitespace_is_ignored(text: str) -> None:
    """Scenario 3."""
    assert parse_ranges(text, PAGES) == [PageRange(1, 3), PageRange(5, 5)]


def test_parse_ranges_unordered_items_keep_typed_order() -> None:
    """Scenario 4."""
    assert parse_ranges("5,1-3", PAGES) == [PageRange(5, 5), PageRange(1, 3)]


def test_parse_ranges_repeats_and_overlaps_are_kept() -> None:
    """Scenario 5."""
    assert parse_ranges("1-3,2-4,1-3", PAGES) == [
        PageRange(1, 3),
        PageRange(2, 4),
        PageRange(1, 3),
    ]


def test_parse_ranges_leading_zeros_are_read_as_numbers() -> None:
    """Scenario 6."""
    assert parse_ranges("01-03", PAGES) == [PageRange(1, 3)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [("10", [PageRange(10, 10)]), ("1-10", [PageRange(1, 10)])],
)
def test_parse_ranges_last_page_is_accepted(text: str, expected: list[PageRange]) -> None:
    """Scenario 7."""
    assert parse_ranges(text, PAGES) == expected


def test_parse_ranges_same_start_and_end_equals_single_page() -> None:
    assert parse_ranges("5-5", PAGES) == parse_ranges("5", PAGES)


# Malformed text


@pytest.mark.parametrize("text", ["", "   ", "\t"])
def test_parse_ranges_empty_text_raises_no_ranges_given(text: str) -> None:
    """Scenario 8."""
    with pytest.raises(InvalidRangeError, match="No page ranges given"):
        parse_ranges(text, PAGES)


@pytest.mark.parametrize("item", ["a", "1.5", "-3", "+2", "1-2-3", "1--3"])
def test_parse_ranges_malformed_item_raises_quoting_item(item: str) -> None:
    """Scenario 9."""
    with pytest.raises(InvalidRangeError) as excinfo:
        parse_ranges(item, PAGES)
    assert f"'{item}'" in str(excinfo.value)


@pytest.mark.parametrize(("text", "position"), [("1,,3", 2), ("1-3,", 2), (",1", 1)])
def test_parse_ranges_empty_item_raises_with_position(text: str, position: int) -> None:
    """Scenario 10."""
    with pytest.raises(InvalidRangeError, match=rf"[Ee]mpty item at position {position}"):
        parse_ranges(text, PAGES)


def test_parse_ranges_non_ascii_digit_is_malformed() -> None:
    """Scenario 11."""
    with pytest.raises(InvalidRangeError):
        parse_ranges("\u0661", PAGES)


# Invalid ranges


@pytest.mark.parametrize("text", ["0", "0-3"])
def test_parse_ranges_page_zero_raises_invalid_range(text: str) -> None:
    """Scenario 12."""
    with pytest.raises(InvalidRangeError):
        parse_ranges(text, PAGES)


def test_parse_ranges_reversed_span_raises_invalid_range() -> None:
    """Scenario 13."""
    with pytest.raises(InvalidRangeError):
        parse_ranges("4-2", PAGES)


# Out of the document


def test_parse_ranges_single_page_past_end_raises_out_of_range() -> None:
    """Scenario 14."""
    with pytest.raises(PageOutOfRangeError) as excinfo:
        parse_ranges("11", PAGES)
    assert (excinfo.value.page, excinfo.value.page_count) == (11, 10)


def test_parse_ranges_span_past_end_raises_out_of_range_with_end_page() -> None:
    """Scenario 15."""
    with pytest.raises(PageOutOfRangeError) as excinfo:
        parse_ranges("8-12", PAGES)
    assert (excinfo.value.page, excinfo.value.page_count) == (12, 10)


def test_parse_ranges_huge_number_raises_out_of_range_without_crash() -> None:
    """Scenario 16."""
    with pytest.raises(PageOutOfRangeError):
        parse_ranges("99999999999999999999", PAGES)


# Error priority


def test_parse_ranges_several_bad_items_reports_first() -> None:
    """Scenario 17."""
    with pytest.raises(InvalidRangeError) as excinfo:
        parse_ranges("1-3,x,99", PAGES)
    assert "'x'" in str(excinfo.value)
