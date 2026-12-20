import io
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient
from fixtures.pdfs import make_pdf, page_widths


def split(client: TestClient, pages: int, name: str = "report.pdf", **form: str) -> httpx.Response:
    files = {"file": (name, make_pdf(pages), "application/pdf")}
    return client.post("/api/split", files=files, data=form)


def zip_names(response: httpx.Response) -> list[str]:
    return zipfile.ZipFile(io.BytesIO(response.content)).namelist()


def test_api_split_one_range_returns_single_pdf(client: TestClient) -> None:
    """Scenario 8."""
    response = split(client, 10, mode="ranges", ranges="1-3")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert 'filename="report_p01-03.pdf"' in response.headers["content-disposition"]
    assert page_widths(response.content) == [101, 102, 103]


def test_api_split_two_ranges_returns_zip(client: TestClient) -> None:
    """Scenario 9."""
    response = split(client, 10, mode="ranges", ranges="1-3,5")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert 'filename="split.zip"' in response.headers["content-disposition"]
    assert zip_names(response) == ["report_p01-03.pdf", "report_p05.pdf"]


def test_api_split_single_pages_returns_zip_with_page_per_entry(client: TestClient) -> None:
    """Scenario 10."""
    response = split(client, 3, mode="single_pages")
    assert response.status_code == 200
    assert zip_names(response) == ["report_p1.pdf", "report_p2.pdf", "report_p3.pdf"]


def test_api_split_every_n_returns_zip_with_chunks(client: TestClient) -> None:
    """Scenario 11."""
    response = split(client, 10, mode="every_n", n="4")
    assert zip_names(response) == ["report_p01-04.pdf", "report_p05-08.pdf", "report_p09-10.pdf"]


def test_api_split_every_n_covering_document_returns_single_pdf(client: TestClient) -> None:
    """Scenario 12."""
    response = split(client, 10, mode="every_n", n="10")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert len(page_widths(response.content)) == 10


def test_api_split_ranges_missing_returns_400_no_ranges(client: TestClient) -> None:
    """Scenario 13."""
    response = split(client, 10, mode="ranges")
    assert response.status_code == 400
    assert response.json() == {"error": "invalid_range", "message": "No page ranges given."}


def test_api_split_range_past_end_returns_400_page_out_of_range(client: TestClient) -> None:
    """Scenario 14."""
    response = split(client, 10, mode="ranges", ranges="8-12")
    assert response.status_code == 400
    assert response.json()["error"] == "page_out_of_range"
    assert "12" in response.json()["message"]
    assert "10" in response.json()["message"]


@pytest.mark.parametrize("form", [{"mode": "every_n"}, {"mode": "every_n", "n": "0"}])
def test_api_split_every_n_missing_or_zero_returns_400(
    client: TestClient, form: dict[str, str]
) -> None:
    """Scenario 15."""
    response = split(client, 10, **form)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_split_mode"


def test_api_split_unknown_mode_returns_422_invalid_request(client: TestClient) -> None:
    """Scenario 16."""
    response = split(client, 10, mode="reverse")
    assert response.status_code == 422
    assert response.json()["error"] == "invalid_request"


def test_api_split_non_ascii_name_sent_with_utf8_filename(client: TestClient) -> None:
    """Scenario 17."""
    response = split(client, 2, name="informe año.pdf", mode="ranges", ranges="1")
    disposition = response.headers["content-disposition"]
    assert "filename*=UTF-8''informe%20a%C3%B1o_p1.pdf" in disposition
    ascii_part = disposition.split("filename=", 1)[1].split(";", 1)[0]
    assert ascii_part.isascii()
