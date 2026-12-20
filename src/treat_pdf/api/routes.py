"""HTTP endpoints: translate requests to service calls and results to downloads.

Routes are plain `def`, so FastAPI runs the CPU-bound PDF work in its thread pool.
"""

from enum import StrEnum
from typing import Annotated, cast

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import Response

from treat_pdf.adapters.zip_packager import ZipPackager
from treat_pdf.api.downloads import PDF, ZIP, download
from treat_pdf.api.limits import check_file_count, read_upload
from treat_pdf.domain import InvalidSplitModeError, SplitEveryN, SplitMode, SplitSinglePages
from treat_pdf.services.merge_service import MergeService
from treat_pdf.services.models import RangeText
from treat_pdf.services.split_service import SplitService

ZIP_FILENAME = "split.zip"

router = APIRouter(prefix="/api")


class SplitModeName(StrEnum):
    RANGES = "ranges"
    SINGLE_PAGES = "single_pages"
    EVERY_N = "every_n"


@router.post("/merge")
def merge(request: Request, files: Annotated[list[UploadFile], File()]) -> Response:
    check_file_count(len(files))
    inputs = [read_upload(upload) for upload in files]
    result = cast(MergeService, request.app.state.merge_service).merge(inputs)
    return download(result.data, result.filename, PDF)


@router.post("/split")
def split(
    request: Request,
    file: Annotated[UploadFile, File()],
    mode: Annotated[SplitModeName, Form()],
    ranges: Annotated[str | None, Form()] = None,
    n: Annotated[int | None, Form()] = None,
) -> Response:
    service = cast(SplitService, request.app.state.split_service)
    outputs = service.split(read_upload(file), _split_mode(mode, ranges, n))
    if len(outputs) == 1:
        return download(outputs[0].data, outputs[0].filename, PDF)
    packager = cast(ZipPackager, request.app.state.zip_packager)
    return download(packager.pack(outputs), ZIP_FILENAME, ZIP)


def _split_mode(mode: SplitModeName, ranges: str | None, n: int | None) -> SplitMode | RangeText:
    match mode:
        case SplitModeName.RANGES:
            return RangeText(ranges or "")
        case SplitModeName.SINGLE_PAGES:
            return SplitSinglePages()
        case SplitModeName.EVERY_N:
            if n is None:
                raise InvalidSplitModeError("n is required when mode is every_n.")
            return SplitEveryN(n)
