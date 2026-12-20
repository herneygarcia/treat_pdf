# treat_pdf

Local tool to merge and split PDF files, with a web UI that runs on your machine.

**Using the app?** Read the [User Guide](docs/USER_GUIDE.md) · [Guía de usuario (español)](docs/GUIA_DE_USUARIO.md).

> Status: specification phase. Features are added one at a time, each after its spec is approved.

## Planned features
- **Merge** several PDFs into one, in the order you choose.
- **Split** a PDF by page ranges (`1-3,5`), into single pages, or every N pages. A split that gives one file returns a PDF; several files come as a ZIP in the web UI, or as separate PDFs in a folder from the CLI.

## Setup
Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                    # or: pip install -r requirements.txt
uv run pytest              # run tests
```

## Use from the terminal

```bash
uv run treat-pdf merge a.pdf b.pdf -o out.pdf          # default output: merged.pdf
uv run treat-pdf split report.pdf --ranges "1-3,5" -d parts
uv run treat-pdf split report.pdf --single-pages -d parts
uv run treat-pdf split report.pdf --every 4 -d parts   # -d defaults to the current folder
```

Existing files are never overwritten unless you add `--force`. Exit codes: `0` success, `1` a problem with your files or ranges (message on stderr), `2` a mistake in the command itself.

## Run the local web API

```bash
uv run uvicorn treat_pdf.api.app:app --reload   # web page: http://127.0.0.1:8000/  ·  API form: /docs
```

## How this project is built
Spec-Driven Development: each module has one spec file in `docs/specs/`, approved before any code is written. See `AGENTS.md` for the rules and `docs/specs/README.md` for the index.
