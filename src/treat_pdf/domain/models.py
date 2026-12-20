"""Domain value types: page ranges and split modes. Validated on creation, immutable."""

from collections.abc import Sequence
from dataclasses import dataclass

from treat_pdf.domain.errors import InvalidRangeError, InvalidSplitModeError


def _is_int(value: object) -> bool:
    """True for real ints; bool is rejected because True would silently mean 1."""
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class PageRange:
    """A 1-based, inclusive page interval: PageRange(1, 3) means pages 1, 2 and 3."""

    start: int
    end: int

    def __post_init__(self) -> None:
        if not _is_int(self.start) or not _is_int(self.end):
            raise InvalidRangeError(
                f"Page range bounds must be integers, got start={self.start!r}, end={self.end!r}."
            )
        if self.start < 1:
            raise InvalidRangeError(f"Page range start must be 1 or more, got {self.start}.")
        if self.end < self.start:
            raise InvalidRangeError(
                f"Page range end ({self.end}) must not be before its start ({self.start})."
            )

    def pages(self) -> range:
        """The 1-based page numbers in this range."""
        return range(self.start, self.end + 1)

    def __len__(self) -> int:
        return self.end - self.start + 1


@dataclass(frozen=True, slots=True)
class SplitByRanges:
    """One output file per range, in the given order. Overlaps and repeats are kept."""

    ranges: tuple[PageRange, ...]

    def __init__(self, ranges: Sequence[PageRange]) -> None:
        copied = tuple(ranges)
        if not copied:
            raise InvalidRangeError("At least one page range is required.")
        object.__setattr__(self, "ranges", copied)


@dataclass(frozen=True, slots=True)
class SplitSinglePages:
    """One output file per page."""


@dataclass(frozen=True, slots=True)
class SplitEveryN:
    """One output file per chunk of n pages (the last chunk may be shorter)."""

    n: int

    def __post_init__(self) -> None:
        if self.n < 1:
            raise InvalidSplitModeError(f"Chunk size must be 1 or more, got {self.n}.")


SplitMode = SplitByRanges | SplitSinglePages | SplitEveryN
