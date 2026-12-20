from collections.abc import Sequence
from typing import Any, cast

import pytest

from treat_pdf.adapters.pdf_reader import PdfDocument
from treat_pdf.adapters.pdf_writer import PageSelection
from treat_pdf.domain import InvalidPdfError, NoInputFilesError, PageRange
from treat_pdf.services.merge_service import MergeService
from treat_pdf.services.models import InputFile, NamedPdf

BROKEN = b"broken"


class FakeReader:
    """Page count = len(data); data == BROKEN raises InvalidPdfError."""

    def __init__(self) -> None:
        self.calls: list[tuple[bytes, str | None]] = []

    def read(self, data: bytes, filename: str | None = None) -> PdfDocument:
        self.calls.append((data, filename))
        if data == BROKEN:
            raise InvalidPdfError(filename)
        return PdfDocument(filename=filename, page_count=len(data), _reader=cast(Any, None))


class FakeWriter:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[list[PageSelection]] = []
        self.error = error

    def write(self, selections: Sequence[PageSelection]) -> bytes:
        self.calls.append(list(selections))
        if self.error is not None:
            raise self.error
        return b"MERGED"


def summary(selections: list[PageSelection]) -> list[tuple[str | None, PageRange]]:
    return [(s.document.filename, s.pages) for s in selections]


A = InputFile(b"aa", "a.pdf")  # 2 pages
B = InputFile(b"bbb", "b.pdf")  # 3 pages


@pytest.fixture
def reader() -> FakeReader:
    return FakeReader()


@pytest.fixture
def writer() -> FakeWriter:
    return FakeWriter()


# Happy path


def test_merge_two_files_writes_whole_documents_once(
    reader: FakeReader, writer: FakeWriter
) -> None:
    """Scenario 1."""
    result = MergeService(reader, writer).merge([A, B])
    assert result == NamedPdf("merged.pdf", b"MERGED")
    assert len(writer.calls) == 1
    assert summary(writer.calls[0]) == [("a.pdf", PageRange(1, 2)), ("b.pdf", PageRange(1, 3))]


def test_merge_reversed_order_keeps_given_order(reader: FakeReader, writer: FakeWriter) -> None:
    """Scenario 2."""
    MergeService(reader, writer).merge([B, A])
    assert summary(writer.calls[0]) == [("b.pdf", PageRange(1, 3)), ("a.pdf", PageRange(1, 2))]


def test_merge_single_file_is_allowed(reader: FakeReader, writer: FakeWriter) -> None:
    """Scenario 3."""
    result = MergeService(reader, writer).merge([A])
    assert result.data == b"MERGED"
    assert summary(writer.calls[0]) == [("a.pdf", PageRange(1, 2))]


def test_merge_same_file_twice_selects_it_twice(reader: FakeReader, writer: FakeWriter) -> None:
    """Scenario 4."""
    MergeService(reader, writer).merge([A, A])
    assert summary(writer.calls[0]) == [("a.pdf", PageRange(1, 2)), ("a.pdf", PageRange(1, 2))]


def test_merge_reads_each_file_with_its_name_in_order(
    reader: FakeReader, writer: FakeWriter
) -> None:
    """Scenario 5."""
    unnamed = InputFile(b"c")
    MergeService(reader, writer).merge([B, unnamed, A])
    assert reader.calls == [(b"bbb", "b.pdf"), (b"c", None), (b"aa", "a.pdf")]


# Errors


def test_merge_no_files_raises_without_calling_adapters(
    reader: FakeReader, writer: FakeWriter
) -> None:
    """Scenario 6."""
    with pytest.raises(NoInputFilesError):
        MergeService(reader, writer).merge([])
    assert reader.calls == []
    assert writer.calls == []


def test_merge_broken_file_stops_before_reading_rest_or_writing(
    reader: FakeReader, writer: FakeWriter
) -> None:
    """Scenario 7."""
    broken = InputFile(BROKEN, "broken.pdf")
    c = InputFile(b"c", "c.pdf")
    with pytest.raises(InvalidPdfError, match="broken.pdf"):
        MergeService(reader, writer).merge([A, broken, c])
    assert [name for _, name in reader.calls] == ["a.pdf", "broken.pdf"]
    assert writer.calls == []


def test_merge_writer_error_reaches_caller_unchanged(reader: FakeReader) -> None:
    """Scenario 8."""
    error = InvalidPdfError("a.pdf")
    with pytest.raises(InvalidPdfError) as excinfo:
        MergeService(reader, FakeWriter(error)).merge([A])
    assert excinfo.value is error
