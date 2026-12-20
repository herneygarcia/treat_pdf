import io
from typing import Any

import pytest
from fixtures.pdfs import make_pdf, page_widths
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError

from treat_pdf.adapters.pdf_reader import PdfDocument, PypdfReader
from treat_pdf.adapters.pdf_writer import PageSelection, PypdfWriter
from treat_pdf.domain import (
    InvalidPdfError,
    NoInputFilesError,
    PageOutOfRangeError,
    PageRange,
)

reader = PypdfReader()
writer = PypdfWriter()


def open_pdf(pages: int, filename: str | None = None, **kwargs: Any) -> PdfDocument:
    return reader.read(make_pdf(pages, **kwargs), filename=filename)


def whole(document: PdfDocument) -> PageSelection:
    return PageSelection(document, PageRange(1, document.page_count))


# Happy path


def test_pdf_writer_full_selection_keeps_all_pages_in_order() -> None:
    """Scenario 1."""
    output = writer.write([PageSelection(open_pdf(3), PageRange(1, 3))])
    assert page_widths(output) == [101, 102, 103]


def test_pdf_writer_single_page_selection_gives_one_page_pdf() -> None:
    """Scenario 2."""
    output = writer.write([PageSelection(open_pdf(3), PageRange(2, 2))])
    assert page_widths(output) == [102]


def test_pdf_writer_two_documents_are_concatenated_in_order() -> None:
    """Scenario 3."""
    a, b = open_pdf(2, "a.pdf"), open_pdf(3, "b.pdf")
    output = writer.write([whole(a), whole(b)])
    assert page_widths(output) == [101, 102, 101, 102, 103]


def test_pdf_writer_reversed_document_order_puts_second_first() -> None:
    """Scenario 4."""
    a, b = open_pdf(2, "a.pdf"), open_pdf(3, "b.pdf")
    output = writer.write([whole(b), whole(a)])
    assert page_widths(output) == [101, 102, 103, 101, 102]


def test_pdf_writer_overlapping_selections_copy_every_occurrence() -> None:
    """Scenario 5."""
    document = open_pdf(4)
    output = writer.write(
        [PageSelection(document, PageRange(1, 3)), PageSelection(document, PageRange(2, 4))]
    )
    assert page_widths(output) == [101, 102, 103, 102, 103, 104]


def test_pdf_writer_owner_protected_source_gives_unencrypted_output() -> None:
    """Scenario 6."""
    document = open_pdf(2, user_password="", algorithm="AES-256")
    output = writer.write([whole(document)])
    assert not PdfReader(io.BytesIO(output)).is_encrypted
    assert page_widths(output) == [101, 102]


def test_pdf_writer_drops_bookmarks_and_title() -> None:
    """Scenario 7."""
    document = open_pdf(2, title="Source title", bookmark="Chapter 1")
    output = PdfReader(io.BytesIO(writer.write([whole(document)])))
    assert output.outline == []
    assert output.metadata is None or "/Title" not in output.metadata


def test_pdf_writer_output_round_trips_through_reader() -> None:
    """Scenario 8."""
    output = writer.write([whole(open_pdf(3))])
    assert reader.read(output).page_count == 3


# Errors


def test_pdf_writer_no_selections_raises_no_input_files() -> None:
    """Scenario 9."""
    with pytest.raises(NoInputFilesError):
        writer.write([])


def test_pdf_writer_range_past_end_raises_before_copying(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scenario 10."""
    document = open_pdf(3)
    copied: list[object] = []
    monkeypatch.setattr(PdfWriter, "add_page", lambda self, page, *a, **k: copied.append(page))
    selections = [whole(document), PageSelection(document, PageRange(2, 5))]
    with pytest.raises(PageOutOfRangeError) as excinfo:
        writer.write(selections)
    assert (excinfo.value.page, excinfo.value.page_count) == (5, 3)
    assert copied == []


def test_pdf_writer_pypdf_error_while_copying_names_source_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scenario 11."""
    document = open_pdf(2, "broken.pdf")

    def fail(*_: object, **__: object) -> None:
        raise PdfReadError("damaged page")

    monkeypatch.setattr(PdfWriter, "add_page", fail)
    with pytest.raises(InvalidPdfError, match="broken.pdf") as excinfo:
        writer.write([whole(document)])
    assert isinstance(excinfo.value.__cause__, PdfReadError)


def test_pdf_writer_pypdf_error_while_saving_raises_invalid_pdf(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scenario 12."""
    document = open_pdf(2, "a.pdf")

    def fail(*_: object, **__: object) -> None:
        raise PdfReadError("cannot save")

    monkeypatch.setattr(PdfWriter, "write", fail)
    with pytest.raises(InvalidPdfError) as excinfo:
        writer.write([whole(document)])
    assert excinfo.value.filename is None
    assert isinstance(excinfo.value.__cause__, PdfReadError)
