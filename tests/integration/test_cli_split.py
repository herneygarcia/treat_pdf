import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from fixtures.pdfs import make_pdf, page_widths
from typer.testing import CliRunner

from treat_pdf.cli.main import app

runner = CliRunner()


@pytest.fixture
def report(tmp_path: Path) -> Path:
    path = tmp_path / "report.pdf"
    path.write_bytes(make_pdf(10))
    return path


def split(source: Path, *args: str) -> tuple[int, str, str]:
    result = runner.invoke(app, ["split", str(source), *args])
    return result.exit_code, result.stdout, result.stderr


def test_cli_split_ranges_writes_named_files(report: Path, tmp_path: Path) -> None:
    """Scenario 8."""
    out = tmp_path / "out"
    code, stdout, _ = split(report, "--ranges", "1-3,5", "-d", str(out))
    assert code == 0
    assert sorted(p.name for p in out.iterdir()) == ["report_p01-03.pdf", "report_p05.pdf"]
    assert page_widths((out / "report_p01-03.pdf").read_bytes()) == [101, 102, 103]
    assert stdout.splitlines() == [
        f"Wrote {out / 'report_p01-03.pdf'}",
        f"Wrote {out / 'report_p05.pdf'}",
    ]


def test_cli_split_single_pages_writes_one_file_per_page(tmp_path: Path) -> None:
    """Scenario 9."""
    source = tmp_path / "small.pdf"
    source.write_bytes(make_pdf(3))
    out = tmp_path / "out"
    code, _, _ = split(source, "--single-pages", "-d", str(out))
    assert code == 0
    assert sorted(p.name for p in out.iterdir()) == ["small_p1.pdf", "small_p2.pdf", "small_p3.pdf"]


def test_cli_split_every_n_writes_chunks(report: Path, tmp_path: Path) -> None:
    """Scenario 10."""
    out = tmp_path / "out"
    code, _, _ = split(report, "--every", "4", "-d", str(out))
    assert code == 0
    assert len(list(out.iterdir())) == 3


def test_cli_split_creates_missing_nested_output_dir(report: Path, tmp_path: Path) -> None:
    """Scenario 11."""
    out = tmp_path / "out" / "deeper" / "still"
    code, _, _ = split(report, "--ranges", "1", "-d", str(out))
    assert code == 0
    assert (out / "report_p01.pdf").exists()


@pytest.mark.parametrize("args", [[], ["--ranges", "1", "--single-pages"]])
def test_cli_split_zero_or_two_modes_exits_2(report: Path, args: list[str]) -> None:
    """Scenario 12."""
    code, _, _ = split(report, *args)
    assert code == 2


def test_cli_split_range_past_end_exits_1_without_writing(report: Path, tmp_path: Path) -> None:
    """Scenario 13."""
    out = tmp_path / "out"
    code, _, stderr = split(report, "--ranges", "8-12", "-d", str(out))
    assert code == 1
    assert stderr.startswith("Error: Page 12 is out of range")
    assert not out.exists() or list(out.iterdir()) == []


def test_cli_split_every_zero_exits_1(report: Path) -> None:
    """Scenario 14."""
    code, _, stderr = split(report, "--every", "0")
    assert code == 1
    assert stderr.startswith("Error:")
    assert "Chunk size" in stderr


def test_cli_split_one_existing_output_writes_nothing(report: Path, tmp_path: Path) -> None:
    """Scenario 15."""
    out = tmp_path / "out"
    out.mkdir()
    (out / "report_p05.pdf").write_bytes(b"keep me")
    code, _, stderr = split(report, "--ranges", "1-3,5", "-d", str(out))
    assert code == 1
    assert "--force" in stderr
    assert not (out / "report_p01-03.pdf").exists()
    assert (out / "report_p05.pdf").read_bytes() == b"keep me"


@pytest.fixture
def read_only_dir(tmp_path: Path) -> Iterator[Path]:
    path = tmp_path / "locked"
    path.mkdir()
    path.chmod(0o500)
    yield path
    path.chmod(0o700)


@pytest.mark.skipif(sys.platform == "win32", reason="chmod cannot lock a folder on Windows")
@pytest.mark.skipif(getattr(os, "geteuid", lambda: -1)() == 0, reason="root can write anywhere")
def test_cli_split_unwritable_dir_exits_1(report: Path, read_only_dir: Path) -> None:
    """Scenario 16."""
    code, _, stderr = split(report, "--ranges", "1", "-d", str(read_only_dir))
    assert code == 1
    assert stderr.startswith("Error: cannot write")
