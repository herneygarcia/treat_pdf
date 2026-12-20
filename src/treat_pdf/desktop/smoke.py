"""Self-check for a built app: start it without a window, use the page and the API, stop."""

import io
import logging
import urllib.request
import uuid
from typing import Any

from pypdf import PdfReader, PdfWriter

from treat_pdf.desktop.launcher import DesktopStartError, free_port, start_server

logger = logging.getLogger(__name__)


class SmokeTestError(Exception):
    """A smoke-test step gave the wrong answer."""


def smoke_test(app: Any = None) -> int:
    """0 when the page is served and a merge works; 1 (reason logged) otherwise."""
    try:
        handle = start_server(free_port(), app=app)
    except DesktopStartError as error:
        logger.error("Smoke test: %s", error)
        return 1
    try:
        _check_page(handle.url)
        _check_merge(handle.url)
    except Exception as error:  # any failure, expected or not, means the build is broken
        logger.error("Smoke test failed: %s", error)
        return 1
    finally:
        handle.stop()
    return 0


def _check_page(url: str) -> None:
    with urllib.request.urlopen(url, timeout=5) as response:
        if response.status != 200 or 'id="merge"' not in response.read().decode("utf-8"):
            raise SmokeTestError(f"{url} does not serve the treat_pdf page")


def _check_merge(url: str) -> None:
    files = [("a.pdf", _one_page_pdf()), ("b.pdf", _one_page_pdf())]
    body, content_type = _multipart("files", files)
    request = urllib.request.Request(
        f"{url}api/merge", data=body, headers={"Content-Type": content_type}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        pages = len(PdfReader(io.BytesIO(response.read())).pages)
    if pages != 2:
        raise SmokeTestError(f"merge returned {pages} page(s), expected 2")


def _one_page_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _multipart(field: str, files: list[tuple[str, bytes]]) -> tuple[bytes, str]:
    """A multipart/form-data body with one part per file, all under `field`."""
    boundary = uuid.uuid4().hex
    parts = []
    for name, data in files:
        head = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field}"; filename="{name}"\r\n'
            "Content-Type: application/pdf\r\n\r\n"
        )
        parts.append(head.encode() + data + b"\r\n")
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"
