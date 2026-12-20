import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fixtures.pdfs import make_pdf

from treat_pdf.api.app import create_app


def test_frontend_root_serves_page_with_both_windows(client: TestClient) -> None:
    """Scenario 1."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'id="merge"' in response.text
    assert 'id="split"' in response.text


@pytest.mark.parametrize(
    "path",
    [
        "/css/styles.css",
        "/js/i18n.js",
        "/i18n/en.json",
        "/i18n/es.json",
        "/fonts/Poppins-Regular.woff2",
        "/fonts/Poppins-SemiBold.woff2",
        "/fonts/Poppins-ExtraBold.woff2",
    ],
)
def test_frontend_static_files_are_served(client: TestClient, path: str) -> None:
    """Scenario 2."""
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/js/api.js", "/js/merge.js", "/js/split.js"])
def test_merge_screen_scripts_are_served(client: TestClient, path: str) -> None:
    """merge_screen scenario 2."""
    assert client.get(path).status_code == 200


def test_merge_screen_script_loaded_as_module(client: TestClient) -> None:
    """merge_screen scenario 2."""
    assert '<script type="module" src="js/merge.js"></script>' in client.get("/").text


def test_split_screen_script_loaded_as_module(client: TestClient) -> None:
    """split_screen scenario 1."""
    assert '<script type="module" src="js/split.js"></script>' in client.get("/").text


def test_page_meta_favicon_is_served_as_svg(client: TestClient) -> None:
    """page_meta scenario 1."""
    response = client.get("/favicon.svg")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")


def test_page_meta_head_links_icon_and_has_description(client: TestClient) -> None:
    """page_meta scenario 2."""
    html = client.get("/").text
    assert '<link rel="icon" href="favicon.svg" type="image/svg+xml">' in html
    match = re.search(r'<meta name="description" content="([^"]*)">', html)
    assert match is not None
    assert match.group(1).strip()


def test_frontend_mount_keeps_api_and_docs_working(client: TestClient) -> None:
    """Scenario 3."""
    files = [("files", ("a.pdf", make_pdf(1), "application/pdf"))]
    assert client.post("/api/merge", files=files).status_code == 200
    assert client.get("/docs").status_code == 200


def test_frontend_missing_folder_api_still_works(tmp_path: Path) -> None:
    """Scenario 4."""
    client = TestClient(create_app(frontend_dir=tmp_path / "missing"))
    files = [("files", ("a.pdf", make_pdf(1), "application/pdf"))]
    assert client.post("/api/merge", files=files).status_code == 200
    assert client.get("/").status_code == 404
