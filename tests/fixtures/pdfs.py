"""Build test PDFs in memory, so no binary files are checked in."""

import io

from pypdf import PdfReader, PdfWriter


def make_pdf(
    pages: int = 1,
    *,
    user_password: str | None = None,
    owner_password: str = "owner",
    algorithm: str = "RC4-128",
    title: str | None = None,
    bookmark: str | None = None,
) -> bytes:
    """A PDF with `pages` blank pages; page i (1-based) is `100 + i` points wide.

    Encrypted when user_password is given; user_password="" gives an owner-only
    protected PDF (opens without a password). `bookmark` points at page 1.
    """
    writer = PdfWriter()
    for i in range(1, pages + 1):
        writer.add_blank_page(width=page_width(i), height=200)
    if title is not None:
        writer.add_metadata({"/Title": title})
    if bookmark is not None:
        writer.add_outline_item(title=bookmark, page_number=0)
    if user_password is not None:
        writer.encrypt(
            user_password=user_password, owner_password=owner_password, algorithm=algorithm
        )
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def page_width(page: int) -> int:
    """Width of 1-based page `page` in a make_pdf document."""
    return 100 + page


def page_widths(data: bytes) -> list[int]:
    """Widths of every page of a PDF, in order: identifies which pages it holds."""
    return [round(float(p.mediabox.width)) for p in PdfReader(io.BytesIO(data)).pages]
