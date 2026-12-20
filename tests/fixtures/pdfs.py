"""Build test PDFs in memory, so no binary files are checked in."""

import io

from pypdf import PdfWriter


def make_pdf(
    pages: int = 1,
    *,
    user_password: str | None = None,
    owner_password: str = "owner",
    algorithm: str = "RC4-128",
) -> bytes:
    """A PDF with `pages` blank pages; encrypted when user_password is given.

    user_password="" gives an owner-only protected PDF (opens without a password).
    """
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    if user_password is not None:
        writer.encrypt(
            user_password=user_password, owner_password=owner_password, algorithm=algorithm
        )
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()
