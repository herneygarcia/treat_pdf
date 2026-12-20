"""Turn user-typed page ranges such as "1-3,5" into validated PageRanges."""

import re

from treat_pdf.domain import InvalidRangeError, PageOutOfRangeError, PageRange

# One item: a page ("5") or a span ("1-3"). [0-9] on purpose: str.isdigit() and \d
# also accept other scripts' digits, which would silently become page numbers.
_ITEM = re.compile(r"[ \t]*([0-9]+)(?:[ \t]*-[ \t]*([0-9]+))?[ \t]*")


def parse_ranges(text: str, page_count: int) -> list[PageRange]:
    """Parse comma-separated pages/spans, in typed order, checked against page_count.

    Raises InvalidRangeError for empty or malformed text and invalid spans, and
    PageOutOfRangeError for a page past the end. The first bad item wins.
    """
    if not text.strip():
        raise InvalidRangeError("No page ranges given.")
    return [
        _parse_item(item, position, page_count)
        for position, item in enumerate(text.split(","), start=1)
    ]


def _parse_item(item: str, position: int, page_count: int) -> PageRange:
    if not item.strip(" \t"):
        raise InvalidRangeError(f"Empty item at position {position}.")
    match = _ITEM.fullmatch(item)
    if match is None:
        raise InvalidRangeError(
            f"Invalid item '{item.strip()}' at position {position}: "
            "use a page like 5 or a span like 1-3."
        )
    start = int(match.group(1))
    end = int(match.group(2)) if match.group(2) is not None else start
    page_range = PageRange(start, end)
    if page_range.end > page_count:
        raise PageOutOfRangeError(page=page_range.end, page_count=page_count)
    return page_range
