"""FastAPI app: wires the real adapters into the services and serves the web page. Run with:

uv run uvicorn treat_pdf.api.app:app --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from treat_pdf.adapters.pdf_reader import PypdfReader
from treat_pdf.adapters.pdf_writer import PypdfWriter
from treat_pdf.adapters.zip_packager import ZipPackager
from treat_pdf.api.errors import register_error_handlers
from treat_pdf.api.routes import router
from treat_pdf.services.merge_service import MergeService
from treat_pdf.services.split_service import SplitService

# src/treat_pdf/frontend: shipped inside the package, so installed and bundled copies find it
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


def create_app(frontend_dir: Path | None = FRONTEND_DIR) -> FastAPI:
    app = FastAPI(title="treat_pdf", summary="Merge and split PDF files locally.")
    reader, writer = PypdfReader(), PypdfWriter()
    app.state.merge_service = MergeService(reader, writer)
    app.state.split_service = SplitService(reader, writer)
    app.state.zip_packager = ZipPackager()
    app.include_router(router)
    register_error_handlers(app)
    # Mounted last, so /api/* and /docs keep priority. Skipped when the folder is
    # missing (e.g. a packaged install): the API still works without the page.
    if frontend_dir is not None and frontend_dir.is_dir():
        app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
    return app


app = create_app()
