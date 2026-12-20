import io
import zipfile
from dataclasses import dataclass

import pytest

from treat_pdf.adapters.zip_packager import ZipPackager
from treat_pdf.domain import NoInputFilesError
from treat_pdf.services.models import NamedPdf

UTF8_FLAG = 0x800
packager = ZipPackager()


@dataclass(frozen=True)
class Entry:
    filename: str
    data: bytes


def open_zip(data: bytes) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BytesIO(data))


# Happy path


def test_zip_packager_two_files_listed_in_order_with_same_bytes() -> None:
    """Scenario 1."""
    archive = open_zip(packager.pack([Entry("a.pdf", b"AAA"), Entry("b.pdf", b"BBBB")]))
    assert archive.testzip() is None
    assert archive.namelist() == ["a.pdf", "b.pdf"]
    assert archive.read("a.pdf") == b"AAA"
    assert archive.read("b.pdf") == b"BBBB"


def test_zip_packager_single_file_gives_one_entry() -> None:
    """Scenario 2."""
    assert open_zip(packager.pack([Entry("a.pdf", b"A")])).namelist() == ["a.pdf"]


def test_zip_packager_non_ascii_name_is_stored_as_utf8() -> None:
    """Scenario 3."""
    name = "informe año 2024_p1.pdf"
    (info,) = open_zip(packager.pack([Entry(name, b"A")])).infolist()
    assert info.filename == name
    assert info.flag_bits & UTF8_FLAG


def test_zip_packager_empty_data_is_kept_as_zero_bytes() -> None:
    """Scenario 4."""
    assert open_zip(packager.pack([Entry("a.pdf", b"")])).read("a.pdf") == b""


def test_zip_packager_entries_use_deflate() -> None:
    """Scenario 5."""
    archive = open_zip(packager.pack([Entry("a.pdf", b"A" * 1000), Entry("b.pdf", b"B")]))
    assert {info.compress_type for info in archive.infolist()} == {zipfile.ZIP_DEFLATED}


def test_zip_packager_accepts_named_pdfs_from_services() -> None:
    """Scenario 6."""
    archive = open_zip(packager.pack([NamedPdf("a_p1.pdf", b"A"), NamedPdf("a_p2.pdf", b"B")]))
    assert archive.namelist() == ["a_p1.pdf", "a_p2.pdf"]


# Errors


def test_zip_packager_no_files_raises_no_input_files() -> None:
    """Scenario 7."""
    with pytest.raises(NoInputFilesError):
        packager.pack([])


@pytest.mark.parametrize("name", ["", "x/y.pdf", "x\\y.pdf", "..", ".", ".hidden.pdf"])
def test_zip_packager_unsafe_name_raises_value_error_naming_it(name: str) -> None:
    """Scenario 8."""
    with pytest.raises(ValueError) as excinfo:
        packager.pack([Entry(name, b"A")])
    assert repr(name) in str(excinfo.value)


def test_zip_packager_duplicate_name_raises_value_error() -> None:
    """Scenario 9."""
    with pytest.raises(ValueError, match="a.pdf"):
        packager.pack([Entry("a.pdf", b"A"), Entry("a.pdf", b"B")])


def test_zip_packager_bad_second_name_raises_before_writing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scenario 10."""
    written: list[str] = []
    monkeypatch.setattr(
        zipfile.ZipFile, "writestr", lambda self, info, data, *a, **k: written.append(str(info))
    )
    with pytest.raises(ValueError):
        packager.pack([Entry("a.pdf", b"A"), Entry("../b.pdf", b"B")])
    assert written == []
