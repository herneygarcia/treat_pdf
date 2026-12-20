# treat_pdf

Local tool to merge and split PDF files, with a web UI that runs on your machine.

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

## How this project is built
Spec-Driven Development: each module has one spec file in `docs/specs/`, approved before any code is written. See `AGENTS.md` for the rules and `docs/specs/README.md` for the index.
