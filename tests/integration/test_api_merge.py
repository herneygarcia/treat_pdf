import pytest
from fastapi.testclient import TestClient
from fixtures.pdfs import make_pdf, page_widths

from treat_pdf.api import limits

PDF = "application/pdf"


def upload(name: str, data: bytes) -> tuple[str, tuple[str, bytes, str]]:
    return ("files", (name, data, PDF))


def test_api_merge_two_pdfs_returns_merged_pdf_in_order(client: TestClient) -> None:
    """Scenario 1."""
    response = client.post(
        "/api/merge", files=[upload("a.pdf", make_pdf(2)), upload("b.pdf", make_pdf(3))]
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == PDF
    assert 'filename="merged.pdf"' in response.headers["content-disposition"]
    assert response.headers["content-disposition"].startswith("attachment;")
    assert page_widths(response.content) == [101, 102, 101, 102, 103]


def test_api_merge_single_pdf_returns_its_pages(client: TestClient) -> None:
    """Scenario 2."""
    response = client.post("/api/merge", files=[upload("a.pdf", make_pdf(2))])
    assert response.status_code == 200
    assert page_widths(response.content) == [101, 102]


def test_api_merge_without_files_returns_422_invalid_request(client: TestClient) -> None:
    """Scenario 3."""
    response = client.post("/api/merge")
    assert response.status_code == 422
    assert response.json()["error"] == "invalid_request"
    assert response.json()["message"]


def test_api_merge_too_many_files_returns_400(client: TestClient) -> None:
    """Scenario 4."""
    pdf = make_pdf(1)
    files = [upload(f"f{i}.pdf", pdf) for i in range(limits.MAX_MERGE_FILES + 1)]
    response = client.post("/api/merge", files=files)
    assert response.status_code == 400
    assert response.json()["error"] == "too_many_files"


def test_api_merge_file_over_limit_returns_413(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario 5."""
    small, big = make_pdf(1), make_pdf(3)
    monkeypatch.setattr(limits, "MAX_FILE_BYTES", len(small))
    response = client.post("/api/merge", files=[upload("a.pdf", small), upload("big.pdf", big)])
    assert response.status_code == 413
    assert response.json()["error"] == "file_too_large"
    assert "big.pdf" in response.json()["message"]


def test_api_merge_non_pdf_returns_400_invalid_pdf_naming_file(client: TestClient) -> None:
    """Scenario 6."""
    response = client.post(
        "/api/merge", files=[upload("a.pdf", make_pdf(1)), upload("notes.pdf", b"hello")]
    )
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_pdf"
    assert "notes.pdf" in response.json()["message"]


def test_api_merge_password_protected_returns_400_encrypted_pdf(client: TestClient) -> None:
    """Scenario 7."""
    locked = make_pdf(1, user_password="secret")
    response = client.post("/api/merge", files=[upload("locked.pdf", locked)])
    assert response.status_code == 400
    assert response.json()["error"] == "encrypted_pdf"
