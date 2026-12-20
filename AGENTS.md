# AGENTS.md — treat_pdf

Local tool to **merge** and **split** PDF files. Python backend, local web UI served by the same app.

## Non-negotiable rules
1. No implementation code until the user explicitly approves the feature's spec by replying **APROBADO**.
2. Backend-first: all business logic and data handling are finished before any frontend work.
3. One feature or module at a time; each has exactly one responsibility (SRP).
4. Before coding, deliver a Technical Spec: inputs, outputs, logic flow, error handling, edge cases.
5. The user reviews and approves (**APROBADO**) every spec before implementation, and reviews test results before a spec is marked Implemented.
6. Never commit or push without asking the user first.

## Workflow (one spec file per module)
- Specs live in `docs/specs/<module>.md`, one flat file each; `docs/specs/README.md` holds the index, status values and the template.
- Per module: write the spec (Status: Draft) → user replies APROBADO (set Status: APROBADO) → write tests first and confirm they fail → implement → run pytest, ruff, mypy and show results → user reviews → set Status: Implemented and update the index.
- Every numbered scenario in a spec has at least one test; reference the scenario number in the test's docstring.
- If implementation shows the spec is wrong, stop, update the spec, and ask for APROBADO again.

## Stack
- Python 3.12+, dependencies and lockfile managed with **uv** (`pyproject.toml` + `uv.lock`).
- **pypdf** for PDF reading/writing; **FastAPI** + **Pydantic** for the HTTP API; **Typer** for the CLI.
- **pytest** (+ pytest-cov, httpx TestClient) for tests; **ruff** for lint/format; **mypy** for types.
- Frontend: HTML + HTMX / vanilla JS served by FastAPI (specified in a later change).

## Layout and responsibilities
```
src/treat_pdf/
  domain/      data types (PageRange, SplitMode) and typed errors — no I/O
  parsing/     range_parser: "1-3,5" -> list[PageRange], validated against page count
  adapters/    pdf_reader, pdf_writer, zip_packager — the only code that touches pypdf / zipfile
               (zip_packager is used only by the api, to return a split with 2+ outputs)
  services/    merge_service, split_service — orchestration only, depend on adapter interfaces
  api/         FastAPI app, routes, request/response schemas — translate HTTP <-> services
  cli/         Typer commands — translate CLI <-> services
  desktop/     launcher: server on a free port + the page in a pywebview window (extra `desktop`)
  frontend/    static web page (HTML/CSS/JS), shipped inside the package and served by the api
tests/         unit/ (per module), integration/ (API + CLI), fixtures/ (generated PDFs)
```
- Dependencies point inward: api/cli → services → (parsing, adapters) → domain.
- Split output rule: split_service returns named PDFs and never packs them. The api returns 1 output as a PDF and 2+ as a ZIP (via zip_packager); the cli writes each output as its own PDF in a folder.
- Services receive adapters by constructor injection, so unit tests use fakes.

## Commands
- Install: `uv sync`
- Test: `uv run pytest --cov=treat_pdf`
- Lint/format: `uv run ruff check . && uv run ruff format --check .`
- Types: `uv run mypy src`
- Run API: `uv run uvicorn treat_pdf.api.app:app --reload` (listens on 127.0.0.1:8000)
- Run desktop app: `uv sync --extra desktop && uv run treat-pdf-app`
- Refresh pip file after dependency changes: `uv export --no-hashes --format requirements-txt > requirements.txt`

## Conventions
- Type hints everywhere; small functions; no business logic in routes or CLI commands.
- Raise typed errors from `domain/errors.py`; the api layer maps them to HTTP status codes.
- Test names describe behavior: `test_<unit>_<condition>_<expected>`.
