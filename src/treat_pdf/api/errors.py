"""Map exceptions to HTTP status codes and one JSON shape: {"error", "message"}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from treat_pdf.api.limits import FileTooLargeError, TooManyFilesError
from treat_pdf.domain import (
    EncryptedPdfError,
    InvalidPdfError,
    InvalidRangeError,
    InvalidSplitModeError,
    NoInputFilesError,
    PageOutOfRangeError,
    TreatPdfError,
)

logger = logging.getLogger(__name__)

# Every domain error is the user's to fix: 400, told apart by its code.
DOMAIN_ERROR_CODES: dict[type[TreatPdfError], str] = {
    InvalidRangeError: "invalid_range",
    InvalidSplitModeError: "invalid_split_mode",
    PageOutOfRangeError: "page_out_of_range",
    InvalidPdfError: "invalid_pdf",
    EncryptedPdfError: "encrypted_pdf",
    NoInputFilesError: "no_input_files",
}


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": code, "message": message})


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(TreatPdfError)
    def domain_error(_: Request, exc: TreatPdfError) -> JSONResponse:
        return error_response(400, DOMAIN_ERROR_CODES.get(type(exc), "invalid_input"), str(exc))

    @app.exception_handler(TooManyFilesError)
    def too_many_files(_: Request, exc: TooManyFilesError) -> JSONResponse:
        return error_response(400, "too_many_files", str(exc))

    @app.exception_handler(FileTooLargeError)
    def file_too_large(_: Request, exc: FileTooLargeError) -> JSONResponse:
        return error_response(413, "file_too_large", str(exc))

    @app.exception_handler(RequestValidationError)
    def invalid_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        )
        return error_response(422, "invalid_request", f"Invalid request: {problems}")

    @app.exception_handler(Exception)
    def internal_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unexpected error while handling a request", exc_info=exc)
        return error_response(500, "internal_error", "Something went wrong on the server.")
