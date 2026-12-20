from fixtures.pdfs import make_pdf, page_widths

from treat_pdf.adapters.pdf_reader import PypdfReader
from treat_pdf.adapters.pdf_writer import PypdfWriter
from treat_pdf.services.merge_service import MergeService
from treat_pdf.services.models import InputFile


def test_merge_real_pdfs_gives_readable_pdf_in_order() -> None:
    """merge_service scenario 9."""
    service = MergeService(PypdfReader(), PypdfWriter())
    result = service.merge([InputFile(make_pdf(2), "a.pdf"), InputFile(make_pdf(3), "b.pdf")])
    assert result.filename == "merged.pdf"
    assert PypdfReader().read(result.data).page_count == 5
    assert page_widths(result.data) == [101, 102, 101, 102, 103]
