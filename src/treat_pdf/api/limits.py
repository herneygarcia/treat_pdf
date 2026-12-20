"""Upload limits, and reading uploads without going past them."""

from fastapi import UploadFile

from treat_pdf.services.models import InputFile

MAX_FILE_BYTES = 100 * 1024 * 1024  # per uploaded file
MAX_MERGE_FILES = 50
# The web page repeats both limits in treat_pdf/frontend/js/merge.js; change them together.


class FileTooLargeError(Exception):
    def __init__(self, filename: str | None) -> None:
        self.filename = filename
        subject = f"'{filename}'" if filename else "A file"
        mb = MAX_FILE_BYTES // (1024 * 1024)
        super().__init__(f"{subject} is larger than the {mb} MB limit.")


class TooManyFilesError(Exception):
    def __init__(self, count: int) -> None:
        super().__init__(f"{count} files were sent; the limit is {MAX_MERGE_FILES}.")


def check_file_count(count: int) -> None:
    if count > MAX_MERGE_FILES:
        raise TooManyFilesError(count)


def read_upload(upload: UploadFile) -> InputFile:
    """Read at most MAX_FILE_BYTES + 1 bytes, so oversized files are never fully read."""
    data = upload.file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise FileTooLargeError(upload.filename)
    return InputFile(data, upload.filename)
