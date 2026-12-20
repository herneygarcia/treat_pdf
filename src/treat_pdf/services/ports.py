"""Interfaces services depend on. The pypdf adapters match them; tests pass fakes."""

from collections.abc import Sequence
from typing import Protocol

from treat_pdf.adapters.pdf_reader import PdfDocument
from treat_pdf.adapters.pdf_writer import PageSelection


class PdfReaderPort(Protocol):
    def read(self, data: bytes, filename: str | None = None) -> PdfDocument: ...


class PdfWriterPort(Protocol):
    def write(self, selections: Sequence[PageSelection]) -> bytes: ...
