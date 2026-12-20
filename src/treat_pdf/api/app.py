"""FastAPI app: wires the real adapters into the services. Run with:

uv run uvicorn treat_pdf.api.app:app --reload
"""

from fastapi import FastAPI

from treat_pdf.adapters.pdf_reader import PypdfReader
from treat_pdf.adapters.pdf_writer import PypdfWriter
from treat_pdf.adapters.zip_packager import ZipPackager
from treat_pdf.api.errors import register_error_handlers
from treat_pdf.api.routes import router
from treat_pdf.services.merge_service import MergeService
from treat_pdf.services.split_service import SplitService


def create_app() -> FastAPI:
    app = FastAPI(title="treat_pdf", summary="Merge and split PDF files locally.")
    reader, writer = PypdfReader(), PypdfWriter()
    app.state.merge_service = MergeService(reader, writer)
    app.state.split_service = SplitService(reader, writer)
    app.state.zip_packager = ZipPackager()
    app.include_router(router)
    register_error_handlers(app)
    return app


app = create_app()
