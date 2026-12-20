import pytest
from fastapi.testclient import TestClient
from fixtures.pdfs import make_pdf

from treat_pdf.services.merge_service import MergeService


def test_api_unexpected_error_returns_generic_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario 18."""

    def boom(*_: object, **__: object) -> None:
        raise RuntimeError("secret detail /Users/someone/file.py")

    monkeypatch.setattr(MergeService, "merge", boom)
    response = client.post(
        "/api/merge", files=[("files", ("a.pdf", make_pdf(1), "application/pdf"))]
    )
    assert response.status_code == 500
    body = response.json()
    assert body["error"] == "internal_error"
    assert "secret" not in response.text
    assert "Traceback" not in response.text
