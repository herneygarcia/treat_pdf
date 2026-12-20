import pytest

from treat_pdf.domain.errors import (
    EncryptedPdfError,
    InvalidPdfError,
    InvalidRangeError,
    InvalidSplitModeError,
    NoInputFilesError,
    PageOutOfRangeError,
    TreatPdfError,
)

ALL_DOMAIN_ERRORS: list[TreatPdfError] = [
    InvalidRangeError("bad range"),
    InvalidSplitModeError("bad mode"),
    PageOutOfRangeError(page=12, page_count=10),
    InvalidPdfError(),
    EncryptedPdfError(),
    NoInputFilesError(),
]


@pytest.mark.parametrize("error", ALL_DOMAIN_ERRORS, ids=lambda e: type(e).__name__)
def test_domain_error_raised_is_caught_by_base_handler(error: TreatPdfError) -> None:
    """Scenario 17."""
    with pytest.raises(TreatPdfError):
        raise error


@pytest.mark.parametrize("error", ALL_DOMAIN_ERRORS, ids=lambda e: type(e).__name__)
def test_domain_error_any_has_readable_message(error: TreatPdfError) -> None:
    assert str(error).strip()


def test_base_error_non_domain_error_is_not_caught() -> None:
    """Scenario 18."""
    with pytest.raises(ValueError):
        try:
            raise ValueError("programming error")
        except TreatPdfError:  # pragma: no cover - must not be reached
            pytest.fail("ValueError was caught as a TreatPdfError")


def test_page_out_of_range_error_exposes_page_and_count_in_fields_and_message() -> None:
    """Scenario 19."""
    error = PageOutOfRangeError(page=12, page_count=10)
    assert error.page == 12
    assert error.page_count == 10
    assert "12" in str(error)
    assert "10" in str(error)


def test_invalid_pdf_error_without_filename_still_describes_problem() -> None:
    """Scenario 20."""
    error = InvalidPdfError()
    assert error.filename is None
    assert "pdf" in str(error).lower()


def test_invalid_pdf_error_with_filename_mentions_filename() -> None:
    error = InvalidPdfError(filename="report.pdf")
    assert error.filename == "report.pdf"
    assert "report.pdf" in str(error)


def test_encrypted_pdf_error_with_filename_mentions_filename() -> None:
    error = EncryptedPdfError(filename="secret.pdf")
    assert error.filename == "secret.pdf"
    assert "secret.pdf" in str(error)
    assert "encrypt" in str(error).lower()
