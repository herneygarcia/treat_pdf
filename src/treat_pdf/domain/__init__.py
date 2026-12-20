"""Domain value types and typed errors (no I/O)."""

from treat_pdf.domain.errors import (
    EncryptedPdfError,
    InvalidPdfError,
    InvalidRangeError,
    InvalidSplitModeError,
    NoInputFilesError,
    PageOutOfRangeError,
    TreatPdfError,
)
from treat_pdf.domain.models import (
    PageRange,
    SplitByRanges,
    SplitEveryN,
    SplitMode,
    SplitSinglePages,
)

__all__ = [
    "EncryptedPdfError",
    "InvalidPdfError",
    "InvalidRangeError",
    "InvalidSplitModeError",
    "NoInputFilesError",
    "PageOutOfRangeError",
    "PageRange",
    "SplitByRanges",
    "SplitEveryN",
    "SplitMode",
    "SplitSinglePages",
    "TreatPdfError",
]
