from collections.abc import Sequence
from typing import Any, cast

import pytest

from treat_pdf.adapters.pdf_reader import PdfDocument
from treat_pdf.adapters.pdf_writer import PageSelection
from treat_pdf.domain import (
    EncryptedPdfError,
    InvalidPdfError,
    InvalidRangeError,
    PageOutOfRangeError,
    PageRange,
    SplitByRanges,
    SplitEveryN,
    SplitMode,
    SplitSinglePages,
)
from treat_pdf.services.models import InputFile, NamedPdf, RangeText
from treat_pdf.services.split_service import SplitService


class FakeReader:
    """Page count = len(data), or raises `error` when given."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    def read(self, data: bytes, filename: str | None = None) -> PdfDocument:
        if self.error is not None:
            raise self.error
        return PdfDocument(filename=filename, page_count=len(data), _reader=cast(Any, None))


class FakeWriter:
    """Returns b"out<n>" for the n-th call (1-based); raises on call `fail_on`."""

    def __init__(self, fail_on: int | None = None) -> None:
        self.calls: list[list[PageSelection]] = []
        self.fail_on = fail_on

    def write(self, selections: Sequence[PageSelection]) -> bytes:
        self.calls.append(list(selections))
        if len(self.calls) == self.fail_on:
            raise InvalidPdfError(None)
        return f"out{len(self.calls)}".encode()

    def ranges(self) -> list[PageRange]:
        return [call[0].pages for call in self.calls]


def pdf(pages: int, filename: str | None = "report.pdf") -> InputFile:
    return InputFile(b"x" * pages, filename)


def split(
    file: InputFile, mode: SplitMode | RangeText, writer: FakeWriter | None = None
) -> list[NamedPdf]:
    return SplitService(FakeReader(), writer or FakeWriter()).split(file, mode)


def names(outputs: list[NamedPdf]) -> list[str]:
    return [o.filename for o in outputs]


# Modes


def test_split_range_text_gives_one_named_output_per_range() -> None:
    """Scenario 1."""
    writer = FakeWriter()
    outputs = split(pdf(10), RangeText("1-3,5"), writer)
    assert writer.ranges() == [PageRange(1, 3), PageRange(5, 5)]
    assert outputs == [NamedPdf("report_p01-03.pdf", b"out1"), NamedPdf("report_p05.pdf", b"out2")]


def test_split_by_ranges_keeps_given_order() -> None:
    """Scenario 2."""
    writer = FakeWriter()
    split(pdf(10), SplitByRanges([PageRange(5, 5), PageRange(1, 3)]), writer)
    assert writer.ranges() == [PageRange(5, 5), PageRange(1, 3)]


def test_split_single_pages_gives_one_output_per_page() -> None:
    """Scenario 3."""
    writer = FakeWriter()
    outputs = split(pdf(3), SplitSinglePages(), writer)
    assert writer.ranges() == [PageRange(1, 1), PageRange(2, 2), PageRange(3, 3)]
    assert names(outputs) == ["report_p1.pdf", "report_p2.pdf", "report_p3.pdf"]


def test_split_every_n_last_chunk_is_shorter() -> None:
    """Scenario 4."""
    writer = FakeWriter()
    split(pdf(10), SplitEveryN(4), writer)
    assert writer.ranges() == [PageRange(1, 4), PageRange(5, 8), PageRange(9, 10)]


@pytest.mark.parametrize("n", [10, 50])
def test_split_every_n_at_least_page_count_gives_whole_document(n: int) -> None:
    """Scenario 5."""
    writer = FakeWriter()
    outputs = split(pdf(10), SplitEveryN(n), writer)
    assert writer.ranges() == [PageRange(1, 10)]
    assert names(outputs) == ["report_p01-10.pdf"]


def test_split_single_pages_on_one_page_file_gives_one_output() -> None:
    """Scenario 6."""
    assert names(split(pdf(1), SplitSinglePages())) == ["report_p1.pdf"]


def test_split_writer_called_once_per_output_with_same_document() -> None:
    """Scenario 7."""
    writer = FakeWriter()
    split(pdf(10), RangeText("1-2,4,6-9"), writer)
    assert [len(call) for call in writer.calls] == [1, 1, 1]
    documents = {id(call[0].document) for call in writer.calls}
    assert len(documents) == 1


# Names


def test_split_names_zero_padded_to_page_count_digits() -> None:
    """Scenario 8."""
    outputs = names(split(pdf(120), SplitSinglePages()))
    assert outputs[0] == "report_p001.pdf"
    assert outputs[-1] == "report_p120.pdf"


def test_split_repeated_ranges_get_unique_names() -> None:
    """Scenario 9."""
    assert names(split(pdf(10), RangeText("1-3,1-3,1-3"))) == [
        "report_p01-03.pdf",
        "report_p01-03_2.pdf",
        "report_p01-03_3.pdf",
    ]


def test_split_without_filename_uses_document_base() -> None:
    """Scenario 10."""
    assert names(split(pdf(2, None), RangeText("1"))) == ["document_p1.pdf"]


@pytest.mark.parametrize(
    ("filename", "base"),
    [
        ("../../etc/passwd.pdf", "passwd"),
        ("C:\\x\\y.pdf", "y"),  # scenario 11
        ("informe año 2024.PDF", "informe año 2024"),  # scenario 12
        ("a/b:c*?.pdf", "b_c__"),  # scenario 13
        (".pdf", "document"),
        ("...", "document"),  # scenario 14
        (" .hidden.pdf", "hidden"),
        ("notes.txt", "notes.txt"),
    ],
)
def test_split_base_name_is_sanitized(filename: str, base: str) -> None:
    """Scenarios 11-14."""
    assert names(split(pdf(2, filename), RangeText("1"))) == [f"{base}_p1.pdf"]


def test_split_long_base_name_is_cut_to_100_characters() -> None:
    """Scenario 15."""
    (name,) = names(split(pdf(2, "a" * 300 + ".pdf"), RangeText("1")))
    assert name == "a" * 100 + "_p1.pdf"


# Errors


def test_split_malformed_range_text_raises_before_writing() -> None:
    """Scenario 16."""
    writer = FakeWriter()
    with pytest.raises(InvalidRangeError):
        split(pdf(10), RangeText("1-3,x"), writer)
    assert writer.calls == []


@pytest.mark.parametrize(
    "mode", [RangeText("8-12"), SplitByRanges([PageRange(1, 2), PageRange(8, 12)])]
)
def test_split_range_past_end_raises_before_writing(mode: SplitMode | RangeText) -> None:
    """Scenario 17."""
    writer = FakeWriter()
    with pytest.raises(PageOutOfRangeError) as excinfo:
        split(pdf(10), mode, writer)
    assert (excinfo.value.page, excinfo.value.page_count) == (12, 10)
    assert writer.calls == []


def test_split_reader_error_passes_through_without_writing() -> None:
    """Scenario 18."""
    error = EncryptedPdfError("locked.pdf")
    writer = FakeWriter()
    with pytest.raises(EncryptedPdfError) as excinfo:
        SplitService(FakeReader(error), writer).split(pdf(3), SplitSinglePages())
    assert excinfo.value is error
    assert writer.calls == []


def test_split_writer_error_midway_raises_and_returns_nothing() -> None:
    """Scenario 19."""
    writer = FakeWriter(fail_on=2)
    with pytest.raises(InvalidPdfError):
        split(pdf(3), SplitSinglePages(), writer)
    assert len(writer.calls) == 2
