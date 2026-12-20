import dataclasses
from typing import Any

import pytest

from treat_pdf.domain.errors import InvalidRangeError
from treat_pdf.domain.models import PageRange


def test_page_range_multi_page_lists_each_page() -> None:
    """Scenario 1."""
    page_range = PageRange(1, 3)
    assert list(page_range.pages()) == [1, 2, 3]
    assert len(page_range) == 3


def test_page_range_start_equals_end_is_single_page() -> None:
    """Scenario 2."""
    page_range = PageRange(5, 5)
    assert list(page_range.pages()) == [5]
    assert len(page_range) == 1


def test_page_range_start_below_one_raises_invalid_range_naming_start() -> None:
    """Scenario 3."""
    with pytest.raises(InvalidRangeError, match="0"):
        PageRange(0, 3)


def test_page_range_end_before_start_raises_invalid_range() -> None:
    """Scenario 4."""
    with pytest.raises(InvalidRangeError):
        PageRange(4, 2)


@pytest.mark.parametrize(("start", "end"), [(True, 2), (1, True), (1.0, 2), (1, "3")])
def test_page_range_non_int_bound_raises_invalid_range(start: Any, end: Any) -> None:
    """Scenario 5 (bool), plus other non-int values."""
    with pytest.raises(InvalidRangeError):
        PageRange(start, end)


def test_page_range_assigning_start_is_refused_and_bounds_unchanged() -> None:
    """Scenario 6."""
    page_range = PageRange(2, 4)
    with pytest.raises(dataclasses.FrozenInstanceError):
        page_range.start = 1  # type: ignore[misc]
    assert (page_range.start, page_range.end) == (2, 4)


def test_page_range_same_bounds_are_equal_and_hashable() -> None:
    """Scenario 7."""
    assert PageRange(2, 4) == PageRange(2, 4)
    assert len({PageRange(2, 4), PageRange(2, 4)}) == 1


def test_page_range_large_end_is_accepted_without_document() -> None:
    """Scenario 8."""
    assert len(PageRange(1, 10000)) == 10000
