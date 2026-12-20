"""Merge input files, in order, into one PDF. Orchestration only."""

from collections.abc import Sequence

from treat_pdf.adapters.pdf_writer import PageSelection
from treat_pdf.domain import NoInputFilesError, PageRange
from treat_pdf.services.models import InputFile, NamedPdf
from treat_pdf.services.ports import PdfReaderPort, PdfWriterPort

MERGED_FILENAME = "merged.pdf"


class MergeService:
    def __init__(self, reader: PdfReaderPort, writer: PdfWriterPort) -> None:
        self._reader = reader
        self._writer = writer

    def merge(self, files: Sequence[InputFile]) -> NamedPdf:
        """All pages of every file, in the given order, as one PDF.

        Every file is read before anything is written; the first bad file's error
        (from the reader) stops the merge. Raises NoInputFilesError for no files.
        """
        if not files:
            raise NoInputFilesError()
        documents = [self._reader.read(file.data, file.filename) for file in files]
        selections = [PageSelection(doc, PageRange(1, doc.page_count)) for doc in documents]
        return NamedPdf(MERGED_FILENAME, self._writer.write(selections))
