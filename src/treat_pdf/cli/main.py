"""`treat-pdf` command line: translate paths/options to service calls and results to files."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer

from treat_pdf.adapters.pdf_reader import PypdfReader
from treat_pdf.adapters.pdf_writer import PypdfWriter
from treat_pdf.cli.output import OutputExistsError, OutputWriteError, write_all
from treat_pdf.domain import SplitEveryN, SplitMode, SplitSinglePages, TreatPdfError
from treat_pdf.services.merge_service import MergeService
from treat_pdf.services.models import InputFile, RangeText
from treat_pdf.services.split_service import SplitService

app = typer.Typer(help="Merge and split PDF files.", no_args_is_help=True)

ExistingFile = typer.Argument(exists=True, dir_okay=False, readable=True)
Force = Annotated[bool, typer.Option("--force", help="Overwrite existing output files.")]


@contextmanager
def _user_errors() -> Iterator[None]:
    """Problems the user can fix: 'Error: …' on stderr, exit 1. Bugs are not caught."""
    try:
        yield
    except (TreatPdfError, OutputExistsError, OutputWriteError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(1) from exc


def _input(path: Path) -> InputFile:
    return InputFile(path.read_bytes(), path.name)


def _write(files: list[tuple[Path, bytes]], force: bool) -> None:
    write_all(files, force=force)
    for path, _ in files:
        typer.echo(f"Wrote {path}")


@app.command()
def merge(
    files: Annotated[list[Path], ExistingFile],
    output: Annotated[
        Path | None, typer.Option("-o", "--output", help="Output file [default: merged.pdf].")
    ] = None,
    force: Force = False,
) -> None:
    """Merge FILES, in the order given, into one PDF."""
    with _user_errors():
        service = MergeService(PypdfReader(), PypdfWriter())
        result = service.merge([_input(path) for path in files])
        _write([(output or Path(result.filename), result.data)], force)


@app.command()
def split(
    file: Annotated[Path, ExistingFile],
    ranges: Annotated[
        str | None, typer.Option("--ranges", help='Page ranges, e.g. "1-3,5".')
    ] = None,
    single_pages: Annotated[
        bool, typer.Option("--single-pages", help="One file per page.")
    ] = False,
    every: Annotated[int | None, typer.Option("--every", help="One file per N pages.")] = None,
    output_dir: Annotated[
        Path,
        typer.Option("-d", "--output-dir", help="Folder for the outputs (created if missing)."),
    ] = Path("."),
    force: Force = False,
) -> None:
    """Split FILE into several PDFs. Choose exactly one of --ranges, --single-pages, --every."""
    mode = _split_mode(ranges, single_pages, every)
    with _user_errors():
        service = SplitService(PypdfReader(), PypdfWriter())
        outputs = service.split(_input(file), mode)
        _write([(output_dir / o.filename, o.data) for o in outputs], force)


def _split_mode(ranges: str | None, single_pages: bool, every: int | None) -> SplitMode | RangeText:
    chosen = [ranges is not None, single_pages, every is not None]
    if chosen.count(True) != 1:
        raise typer.BadParameter("Choose exactly one of --ranges, --single-pages or --every.")
    if ranges is not None:
        return RangeText(ranges)
    if every is not None:
        with _user_errors():
            return SplitEveryN(every)
    return SplitSinglePages()
