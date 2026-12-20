# Spec: merge_service

**Status:** Implemented

## 1. Why and scope

The API and the CLI both need "merge these files, in this order, into one PDF". That sequence (open every file, check them all, copy every page in order) is business logic, so it belongs in one service that both share, not in routes or commands.

**Responsibility (one):** merge an ordered list of input files into one named PDF, by orchestrating the reader and writer. It contains no pypdf code of its own.

**In scope**
- The order of operations and fail-fast rules for a merge.
- Shared service-level types: `InputFile` (what callers pass in) and `NamedPdf` (what services return), plus the reader/writer interfaces (ports) services depend on. `split_service` reuses them.

**Out of scope**
- Opening or writing PDFs (adapters already do this).
- Reading files from disk/uploads, choosing the download name, HTTP/exit codes (api/cli).
- Limits on file count or size (api spec).
- Merging only some pages of each file. A later spec can add this if you want it.

## 2. Technical Spec

**Inputs**
- `files: Sequence[InputFile]`. `InputFile` is a frozen dataclass: `data: bytes`, `filename: str | None = None`. The order of the list is the order of the output.

**Outputs**
- `NamedPdf`, a frozen dataclass: `filename: str` (always `"merged.pdf"`) and `data: bytes`.
- Public API: `MergeService(reader, writer).merge(files) -> NamedPdf`.

**Interfaces (ports)**, in `services/ports.py`, as `typing.Protocol`s:
- `PdfReaderPort.read(data: bytes, filename: str | None = None) -> PdfDocument`. `PypdfReader` already fits.
- `PdfWriterPort.write(selections: Sequence[PageSelection]) -> bytes`. `PypdfWriter` already fits.

The service gets both through its constructor. Unit tests pass fakes.

**Logic flow**
1. If `files` is empty → `NoInputFilesError`.
2. Read **every** file, in order, with `reader.read(data, filename)`. The first file that fails stops the merge with its error (`InvalidPdfError` / `EncryptedPdfError`, naming that file). Nothing is written.
3. Build one `PageSelection(document, PageRange(1, document.page_count))` per document, in input order.
4. Call `writer.write(selections)` once.
5. Return `NamedPdf("merged.pdf", bytes)`.

**Error handling**
- No files → `NoInputFilesError`.
- Reader and writer errors are passed through unchanged. They are already typed domain errors that name the file.
- The service catches nothing and adds no new errors.

**Edge cases**
- A single file → allowed; the output is that file's pages, re-written. Also an easy way to drop owner-only protection.
- The same file passed twice → its pages appear twice, in place.
- Files without names → allowed; errors then say "The file" (as in `pdf_reader`).
- The 3rd of 5 files is broken → the error names file 3; files 4–5 are not read, and nothing is written.

**Data flow**
```
api (uploads) / cli (paths → bytes) ──InputFile[]──▶ MergeService.merge
   ──bytes, filename──▶ PdfReaderPort ──PdfDocument──┐
   PageSelection[] (whole documents, in order) ◀─────┘
   ──▶ PdfWriterPort ──bytes──▶ NamedPdf("merged.pdf") ──▶ api (PDF download) / cli (write file)
errors (NoInputFiles / InvalidPdf / EncryptedPdf / …) ──▶ api (4xx) / cli (exit code)
```

## 3. Scenarios (each becomes at least one test)

Scenarios 1–8 use fake reader/writer (unit tests). Scenario 9 uses the real adapters.

**Happy path**
1. Given files A (2 pages) and B (3 pages) → the writer is called once with [A 1–2, B 1–3], and the result is `NamedPdf("merged.pdf", <writer's bytes>)`.
2. Given B then A → the selections are in the order B, A.
3. Given a single file → one selection, and the result is returned.
4. Given A, A → two selections of A.
5. Each file is passed to the reader with its own filename, in input order.

**Errors**
6. Given no files → `NoInputFilesError`; the reader and writer are not called.
7. Given A, broken B, C → B's `InvalidPdfError` is raised; C is not read; the writer is not called.
8. When the writer raises `InvalidPdfError` → the same error reaches the caller.

**Real adapters**
9. Given two real PDFs (2 and 3 pages) → the output opens with `PypdfReader`, has 5 pages, and is in order (page widths 101, 102, 101, 102, 103).

## 4. Decisions

- **Read every file before writing anything**, so a bad 5th file fails quickly and no partial output is produced.
- **Ports as `typing.Protocol`** in `services/ports.py`: the adapters already match them without importing them, and fakes are plain classes.
- **`InputFile` / `NamedPdf` live in `services/`**, not `domain/`: they are service inputs and outputs (raw bytes) rather than domain rules, and `domain` stays unchanged.
- **Fixed name `merged.pdf`**: api and cli can override it (e.g. the CLI `--output` path). Alternative: derive it from the first file's name, which is surprising when the order changes.
- **A single file is allowed**, because rejecting it adds a rule with no benefit. The UI can still require two if wanted.

## 5. Tasks (test-first)

- [x] 5.1 Create `src/treat_pdf/services/__init__.py`, `services/models.py` (`InputFile`, `NamedPdf`) and `services/ports.py` (`PdfReaderPort`, `PdfWriterPort`); verify `uv run mypy src` passes. (mypy confirms that `PypdfReader`/`PypdfWriter` fit the ports once api/cli wire them into the service.)
- [x] 5.2 Write `tests/unit/services/test_merge_service.py` (scenarios 1–8, with fakes) and `tests/integration/test_merge_real_pdfs.py` (scenario 9); confirm they fail.
- [x] 5.3 Implement `src/treat_pdf/services/merge_service.py`; confirm the tests pass.
- [x] 5.4 Run `uv run pytest --cov=treat_pdf` (100% of `services`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
