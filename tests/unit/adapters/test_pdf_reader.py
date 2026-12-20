import pytest
from fixtures.pdfs import make_pdf
from pypdf.errors import PyPdfError

from treat_pdf.adapters.pdf_reader import PdfDocument, PypdfReader
from treat_pdf.domain import EncryptedPdfError, InvalidPdfError, TreatPdfError

reader = PypdfReader()


# Happy path


def test_pdf_reader_valid_pdf_returns_page_count_and_filename() -> None:
    """Scenario 1."""
    document = reader.read(make_pdf(3), filename="a.pdf")
    assert isinstance(document, PdfDocument)
    assert document.page_count == 3
    assert document.filename == "a.pdf"


def test_pdf_reader_without_filename_returns_none_filename() -> None:
    """Scenario 2."""
    document = reader.read(make_pdf(1))
    assert document.page_count == 1
    assert document.filename is None


@pytest.mark.parametrize("algorithm", ["RC4-128", "AES-256"])
def test_pdf_reader_owner_password_only_is_read_normally(algorithm: str) -> None:
    """Scenarios 3 (RC4) and 4 (AES-256)."""
    data = make_pdf(2, user_password="", algorithm=algorithm)
    assert reader.read(data, filename="protected.pdf").page_count == 2


# Not a readable PDF


def test_pdf_reader_empty_bytes_raises_invalid_pdf() -> None:
    """Scenario 5."""
    with pytest.raises(InvalidPdfError):
        reader.read(b"")


def test_pdf_reader_text_named_pdf_raises_invalid_pdf_mentioning_name() -> None:
    """Scenario 6."""
    with pytest.raises(InvalidPdfError, match="notes.pdf"):
        reader.read(b"hello world", filename="notes.pdf")


def test_pdf_reader_truncated_pdf_raises_invalid_pdf() -> None:
    """Scenario 7."""
    with pytest.raises(InvalidPdfError):
        reader.read(make_pdf(2)[:200])


def test_pdf_reader_zero_pages_raises_invalid_pdf() -> None:
    """Scenario 8."""
    with pytest.raises(InvalidPdfError):
        reader.read(make_pdf(0), filename="empty.pdf")


def test_pdf_reader_pypdf_error_is_kept_as_cause() -> None:
    """Scenario 9."""
    with pytest.raises(InvalidPdfError) as excinfo:
        reader.read(b"hello world")
    assert isinstance(excinfo.value.__cause__, PyPdfError)


# Encrypted


def test_pdf_reader_open_password_required_raises_encrypted_mentioning_name() -> None:
    """Scenario 10."""
    data = make_pdf(1, user_password="secret")
    with pytest.raises(EncryptedPdfError, match="locked.pdf"):
        reader.read(data, filename="locked.pdf")


# Boundaries


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"hello world",
        make_pdf(2)[:200],
        make_pdf(0),
        make_pdf(1, user_password="secret"),
    ],
    ids=["empty", "not-pdf", "truncated", "zero-pages", "encrypted"],
)
def test_pdf_reader_failures_raise_only_domain_errors(data: bytes) -> None:
    """Scenario 11."""
    with pytest.raises(Exception) as excinfo:
        reader.read(data)
    assert isinstance(excinfo.value, TreatPdfError)
    assert not isinstance(excinfo.value, PyPdfError)
