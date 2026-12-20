from pathlib import Path

import pytest
from fixtures.pdfs import make_pdf, page_widths
from typer.testing import CliRunner

from treat_pdf.cli.main import app

runner = CliRunner()


def write_pdf(path: Path, pages: int) -> Path:
    path.write_bytes(make_pdf(pages))
    return path


def test_cli_merge_two_files_writes_output_in_order(tmp_path: Path) -> None:
    """Scenario 1."""
    a, b = write_pdf(tmp_path / "a.pdf", 2), write_pdf(tmp_path / "b.pdf", 3)
    out = tmp_path / "out.pdf"
    result = runner.invoke(app, ["merge", str(a), str(b), "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert page_widths(out.read_bytes()) == [101, 102, 101, 102, 103]
    assert result.stdout.strip() == f"Wrote {out}"


def test_cli_merge_without_output_writes_merged_pdf_in_current_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario 2."""
    a = write_pdf(tmp_path / "a.pdf", 2)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    result = runner.invoke(app, ["merge", str(a)])
    assert result.exit_code == 0, result.output
    assert page_widths((work / "merged.pdf").read_bytes()) == [101, 102]


def test_cli_merge_existing_output_without_force_exits_1_unchanged(tmp_path: Path) -> None:
    """Scenario 3."""
    a = write_pdf(tmp_path / "a.pdf", 2)
    out = tmp_path / "out.pdf"
    out.write_bytes(b"keep me")
    result = runner.invoke(app, ["merge", str(a), "-o", str(out)])
    assert result.exit_code == 1
    assert "--force" in result.stderr
    assert out.read_bytes() == b"keep me"


def test_cli_merge_existing_output_with_force_replaces_it(tmp_path: Path) -> None:
    """Scenario 4."""
    a = write_pdf(tmp_path / "a.pdf", 2)
    out = tmp_path / "out.pdf"
    out.write_bytes(b"old")
    result = runner.invoke(app, ["merge", str(a), "-o", str(out), "--force"])
    assert result.exit_code == 0, result.output
    assert page_widths(out.read_bytes()) == [101, 102]


def test_cli_merge_missing_input_exits_2(tmp_path: Path) -> None:
    """Scenario 5."""
    result = runner.invoke(app, ["merge", str(tmp_path / "missing.pdf")])
    assert result.exit_code == 2


def test_cli_merge_non_pdf_exits_1_naming_it_without_output(tmp_path: Path) -> None:
    """Scenario 6."""
    a = write_pdf(tmp_path / "a.pdf", 2)
    notes = tmp_path / "notes.pdf"
    notes.write_text("hello")
    out = tmp_path / "out.pdf"
    result = runner.invoke(app, ["merge", str(a), str(notes), "-o", str(out)])
    assert result.exit_code == 1
    assert result.stderr.startswith("Error:")
    assert "notes.pdf" in result.stderr
    assert not out.exists()


def test_cli_merge_overwriting_an_input_with_force_is_safe(tmp_path: Path) -> None:
    """Scenario 7."""
    a, b = write_pdf(tmp_path / "a.pdf", 2), write_pdf(tmp_path / "b.pdf", 3)
    result = runner.invoke(app, ["merge", str(a), str(b), "-o", str(a), "--force"])
    assert result.exit_code == 0, result.output
    assert page_widths(a.read_bytes()) == [101, 102, 101, 102, 103]
