import pytest

from treat_pdf.domain.errors import InvalidRangeError, InvalidSplitModeError
from treat_pdf.domain.models import (
    PageRange,
    SplitByRanges,
    SplitEveryN,
    SplitMode,
    SplitSinglePages,
)


def test_split_by_ranges_keeps_given_order() -> None:
    """Scenario 9."""
    mode = SplitByRanges([PageRange(5, 5), PageRange(1, 3)])
    assert mode.ranges == (PageRange(5, 5), PageRange(1, 3))


def test_split_by_ranges_overlapping_ranges_are_kept() -> None:
    """Scenario 10."""
    mode = SplitByRanges([PageRange(1, 3), PageRange(2, 4)])
    assert mode.ranges == (PageRange(1, 3), PageRange(2, 4))


def test_split_by_ranges_empty_raises_invalid_range() -> None:
    """Scenario 11."""
    with pytest.raises(InvalidRangeError):
        SplitByRanges([])


def test_split_by_ranges_caller_list_mutation_has_no_effect() -> None:
    """Scenario 12."""
    ranges = [PageRange(1, 2)]
    mode = SplitByRanges(ranges)
    ranges.append(PageRange(3, 4))
    assert mode.ranges == (PageRange(1, 2),)


def test_split_single_pages_identifies_as_single_pages_mode() -> None:
    """Scenario 13."""
    mode: SplitMode = SplitSinglePages()
    assert isinstance(mode, SplitSinglePages)
    assert mode == SplitSinglePages()


@pytest.mark.parametrize("n", [2, 1])
def test_split_every_n_positive_n_is_kept(n: int) -> None:
    """Scenarios 14 and 15."""
    assert SplitEveryN(n).n == n


@pytest.mark.parametrize("n", [0, -3])
def test_split_every_n_below_one_raises_invalid_split_mode(n: int) -> None:
    """Scenario 16."""
    with pytest.raises(InvalidSplitModeError):
        SplitEveryN(n)
