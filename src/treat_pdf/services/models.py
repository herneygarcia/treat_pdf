"""Service inputs and outputs: raw file bytes in, named PDFs out."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class InputFile:
    """One file given by the user: its bytes and, when known, its name."""

    data: bytes = field(repr=False)
    filename: str | None = None


@dataclass(frozen=True, slots=True)
class NamedPdf:
    """One output PDF and the file name it should get."""

    filename: str
    data: bytes = field(repr=False)
