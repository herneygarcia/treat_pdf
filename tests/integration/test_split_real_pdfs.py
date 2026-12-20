from fixtures.pdfs import make_pdf, page_widths

from treat_pdf.adapters.pdf_reader import PypdfReader
from treat_pdf.adapters.pdf_writer import PypdfWriter
from treat_pdf.services.models import InputFile, RangeText
from treat_pdf.services.split_service import SplitService


def test_split_real_pdf_by_range_text_gives_readable_outputs() -> None:
    """split_service scenario 20."""
    service = SplitService(PypdfReader(), PypdfWriter())
    outputs = service.split(InputFile(make_pdf(5), "report.pdf"), RangeText("1-2,5"))
    assert [o.filename for o in outputs] == ["report_p1-2.pdf", "report_p5.pdf"]
    for output in outputs:
        PypdfReader().read(output.data)
    assert [page_widths(o.data) for o in outputs] == [[101, 102], [105]]
