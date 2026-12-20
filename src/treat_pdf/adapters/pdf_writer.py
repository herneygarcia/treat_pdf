"""Build one new PDF from ordered page selections; pypdf failures become typed errors."""

import io
from collections.abc import Sequence
from dataclasses import dataclass

from pypdf import PdfWriter
from pypdf.errors import PyPdfError

from treat_pdf.adapters.pdf_reader import PdfDocument
from treat_pdf.domain import InvalidPdfError, NoInputFilesError, PageOutOfRangeError, PageRange


@dataclass(frozen=True, slots=True)
class PageSelection:
    """Pages `pages` (1-based, inclusive) of `document`."""

    document: PdfDocument
    pages: PageRange


class PypdfWriter:
    """Writes page selections, in order, into one new PDF. Injected into services."""

    def write(self, selections: Sequence[PageSelection]) -> bytes:
        """Return the new PDF's bytes.

        Raises NoInputFilesError, PageOutOfRangeError or InvalidPdfError; never pypdf errors.
        Bookmarks, metadata and encryption are not carried over.
        """
        if not selections:
            raise NoInputFilesError()
        for selection in selections:  # check everything before copying anything
            if selection.pages.end > selection.document.page_count:
                raise PageOutOfRangeError(
                    page=selection.pages.end, page_count=selection.document.page_count
                )

        writer = PdfWriter()
        for selection in selections:
            _copy_pages(writer, selection)
        buffer = io.BytesIO()
        try:
            writer.write(buffer)
        except PyPdfError as exc:
            raise InvalidPdfError(None) from exc
        return buffer.getvalue()


def _copy_pages(writer: PdfWriter, selection: PageSelection) -> None:
    source = selection.document._reader
    try:
        for page in selection.pages.pages():
            writer.add_page(source.pages[page - 1])  # domain is 1-based, pypdf 0-based
    except PyPdfError as exc:
        raise InvalidPdfError(selection.document.filename) from exc
