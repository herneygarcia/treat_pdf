"""Open PDF bytes with pypdf; every failure becomes a typed domain error."""

import io
from dataclasses import dataclass, field

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from treat_pdf.domain import EncryptedPdfError, InvalidPdfError


@dataclass(frozen=True, slots=True)
class PdfDocument:
    """An opened, readable PDF with at least one page.

    `_reader` is the pypdf reader; only adapters (pdf_writer) may use it.
    """

    filename: str | None
    page_count: int
    _reader: PdfReader = field(repr=False, compare=False)


class PypdfReader:
    """Reads PDF bytes into a PdfDocument. Injected into services."""

    def read(self, data: bytes, filename: str | None = None) -> PdfDocument:
        """Open `data`. Raises InvalidPdfError or EncryptedPdfError; never pypdf errors."""
        if not data:
            raise InvalidPdfError(filename)
        try:
            reader = PdfReader(io.BytesIO(data))
            # Owner-only protection opens with the empty password, as in any viewer.
            if reader.is_encrypted and not reader.decrypt(""):
                raise EncryptedPdfError(filename)
            page_count = len(reader.pages)
        except PyPdfError as exc:
            raise InvalidPdfError(filename) from exc
        if page_count == 0:
            raise InvalidPdfError(filename)
        return PdfDocument(filename=filename, page_count=page_count, _reader=reader)
