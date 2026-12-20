"""Service inputs and outputs: raw file bytes in, named PDFs out."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class InputFile:
    """One file given by the user: its bytes and, when known, its name."""

    data: bytes = field(repr=False)
    filename: str | None = None


@dataclass(frozen=True, slots=True)
class RangeText:
    """Page ranges as the user typed them (e.g. "1-3,5"); parsed once the page count is known."""

    text: str


@dataclass(frozen=True, slots=True)
class NamedPdf:
    """One output PDF and the file name it should get."""

    filename: str
    data: bytes = field(repr=False)
