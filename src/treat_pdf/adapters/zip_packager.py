"""Pack named files into one in-memory ZIP. The only code that touches zipfile."""

import io
import time
import zipfile
from collections.abc import Sequence
from typing import Protocol

from treat_pdf.domain import NoInputFilesError


class NamedFile(Protocol):
    """Anything with a file name and bytes (services' NamedPdf fits)."""

    @property
    def filename(self) -> str: ...

    @property
    def data(self) -> bytes: ...


class ZipPackager:
    """Builds a flat ZIP of the given files, in order. Injected into the api."""

    def pack(self, files: Sequence[NamedFile]) -> bytes:
        """Return the ZIP's bytes.

        Raises NoInputFilesError for no files, and ValueError (a bug upstream) for
        an unsafe or duplicate name; names are all checked before writing.
        """
        if not files:
            raise NoInputFilesError()
        _check_names([file.filename for file in files])

        buffer = io.BytesIO()
        now = time.localtime()[:6]
        with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for file in files:
                info = zipfile.ZipInfo(file.filename, date_time=now)
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, file.data)  # non-ASCII names get the UTF-8 flag
        return buffer.getvalue()


def _check_names(names: list[str]) -> None:
    seen: set[str] = set()
    for name in names:
        if not name or "/" in name or "\\" in name or name.startswith("."):
            raise ValueError(f"Unsafe file name for a ZIP entry: {name!r}.")
        if name in seen:
            raise ValueError(f"Duplicate file name for a ZIP entry: {name!r}.")
        seen.add(name)
