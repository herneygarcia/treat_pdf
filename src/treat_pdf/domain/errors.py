"""Typed errors for treat_pdf. Every expected failure derives from TreatPdfError."""


class TreatPdfError(Exception):
    """Base class for every expected treat_pdf failure."""


class InvalidRangeError(TreatPdfError):
    """A page range, or a set of ranges, is not valid."""


class InvalidSplitModeError(TreatPdfError):
    """A split mode was given invalid parameters."""


class PageOutOfRangeError(TreatPdfError):
    """A requested page is beyond the end of the document."""

    def __init__(self, page: int, page_count: int) -> None:
        self.page = page
        self.page_count = page_count
        super().__init__(f"Page {page} is out of range: the document has {page_count} page(s).")


class InvalidPdfError(TreatPdfError):
    """A file is not a readable PDF."""

    def __init__(self, filename: str | None = None) -> None:
        self.filename = filename
        subject = f"'{filename}'" if filename else "The file"
        super().__init__(f"{subject} is not a valid or readable PDF.")


class EncryptedPdfError(TreatPdfError):
    """A PDF is encrypted and cannot be processed."""

    def __init__(self, filename: str | None = None) -> None:
        self.filename = filename
        subject = f"'{filename}'" if filename else "The PDF"
        super().__init__(f"{subject} is encrypted and cannot be processed.")


class NoInputFilesError(TreatPdfError):
    """An operation received no input files."""

    def __init__(self) -> None:
        super().__init__("No input files were provided.")
