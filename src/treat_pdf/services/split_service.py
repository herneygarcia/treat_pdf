"""Split one input file into named PDFs, following a split mode. Orchestration only."""

import re
from typing import assert_never

from treat_pdf.adapters.pdf_reader import PdfDocument
from treat_pdf.adapters.pdf_writer import PageSelection
from treat_pdf.domain import (
    PageOutOfRangeError,
    PageRange,
    SplitByRanges,
    SplitEveryN,
    SplitMode,
    SplitSinglePages,
)
from treat_pdf.parsing.range_parser import parse_ranges
from treat_pdf.services.models import InputFile, NamedPdf, RangeText
from treat_pdf.services.ports import PdfReaderPort, PdfWriterPort

DEFAULT_BASE = "document"
MAX_BASE_LENGTH = 100
_PDF_SUFFIX = re.compile(r"\.pdf$", re.IGNORECASE)
_UNSAFE = re.compile(r"[^\w .\-]")  # \w keeps letters and digits of any language, and _


class SplitService:
    def __init__(self, reader: PdfReaderPort, writer: PdfWriterPort) -> None:
        self._reader = reader
        self._writer = writer

    def split(self, file: InputFile, mode: SplitMode | RangeText) -> list[NamedPdf]:
        """One named PDF per range/page/chunk, in order. Never empty.

        Every range is validated before anything is written. Reader, parser and
        writer errors pass through; on any error no list is returned.
        """
        document = self._reader.read(file.data, file.filename)
        ranges = _ranges_for(mode, document)
        base = _base_name(file.filename)
        width = len(str(document.page_count))
        used: dict[str, int] = {}
        outputs = []
        for page_range in ranges:
            data = self._writer.write([PageSelection(document, page_range)])
            outputs.append(NamedPdf(_unique(_output_name(base, page_range, width), used), data))
        return outputs


def _ranges_for(mode: SplitMode | RangeText, document: PdfDocument) -> list[PageRange]:
    count = document.page_count
    match mode:
        case RangeText(text=text):
            return parse_ranges(text, count)
        case SplitByRanges(ranges=ranges):
            for page_range in ranges:
                if page_range.end > count:
                    raise PageOutOfRangeError(page=page_range.end, page_count=count)
            return list(ranges)
        case SplitSinglePages():
            return [PageRange(page, page) for page in range(1, count + 1)]
        case SplitEveryN(n=n):
            return [PageRange(start, min(start + n - 1, count)) for start in range(1, count + 1, n)]
        case _:  # pragma: no cover - unreachable; mypy checks every mode is handled
            assert_never(mode)


def _base_name(filename: str | None) -> str:
    """File name without folders or .pdf, with unsafe characters replaced."""
    if not filename:
        return DEFAULT_BASE
    name = re.split(r"[/\\]", filename)[-1]
    name = _UNSAFE.sub("_", _PDF_SUFFIX.sub("", name)).lstrip(". ")
    return name[:MAX_BASE_LENGTH] or DEFAULT_BASE


def _output_name(base: str, page_range: PageRange, width: int) -> str:
    if page_range.start == page_range.end:
        return f"{base}_p{page_range.start:0{width}d}.pdf"
    return f"{base}_p{page_range.start:0{width}d}-{page_range.end:0{width}d}.pdf"


def _unique(name: str, used: dict[str, int]) -> str:
    """`name`, or `name` with _2, _3, ... before .pdf if already used in this result."""
    used[name] = used.get(name, 0) + 1
    if used[name] == 1:
        return name
    return f"{name.removesuffix('.pdf')}_{used[name]}.pdf"
