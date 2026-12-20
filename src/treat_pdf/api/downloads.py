"""Build file-download responses with a Content-Disposition that keeps non-ASCII names."""

from urllib.parse import quote

from fastapi.responses import Response

PDF = "application/pdf"
ZIP = "application/zip"


def download(data: bytes, filename: str, media_type: str) -> Response:
    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": content_disposition(filename)},
    )


def content_disposition(filename: str) -> str:
    """`filename=` ASCII fallback for old clients, `filename*=` UTF-8 for everyone else."""
    fallback = "".join(c if c.isascii() and c not in '"\\' else "_" for c in filename)
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"
