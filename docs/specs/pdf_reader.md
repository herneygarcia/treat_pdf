# Spec: pdf_reader

**Status:** Implemented

## 1. Why and scope

Merge and split both start by opening PDFs the user gave us. Those files can be empty, not PDFs at all, truncated, or password-protected. One place should open them and turn every failure into a clear, typed error, so the services never see pypdf's own exceptions.

**Responsibility (one):** turn the bytes of one file into an opened, readable PDF document, or raise a typed error saying why it can't be read.

**In scope**
- Opening PDF bytes with pypdf and reporting the page count.
- Detecting empty, non-PDF, corrupt, page-less and password-protected files.
- Opening "protected" PDFs that have no open password (empty user password), since every PDF viewer opens these without asking.

**Out of scope**
- Reading files from disk or HTTP uploads. The CLI/API pass bytes in (`Path.read_bytes()`, `UploadFile.read()`).
- Writing PDFs or choosing pages (`pdf_writer`, services).
- Asking the user for a password or decrypting with one. This can be added later in its own spec.
- File size limits (an API concern, specified with the api module).

## 2. Technical Spec

**Inputs**
- `data: bytes`: the whole file.
- `filename: str | None = None`: shown in error messages; not used to open anything.

**Outputs**
- `PdfDocument` (frozen dataclass, defined in `adapters/pdf_reader.py`):
  - `filename: str | None`
  - `page_count: int` (always ≥ 1)
  - the underlying pypdf reader, kept private and used only by `pdf_writer`.
- Public API: `PypdfReader().read(data, filename=None) -> PdfDocument`. It is a class, so services can receive it by constructor injection and tests can swap in a fake.

**Logic flow**
1. If `data` is empty → `InvalidPdfError(filename)`.
2. Open with `pypdf.PdfReader(io.BytesIO(data))`. Any pypdf read error → `InvalidPdfError(filename)`.
3. If the file is encrypted, try the empty password. If that fails → `EncryptedPdfError(filename)`.
4. Read the page count. A pypdf error here (corrupt page tree) → `InvalidPdfError(filename)`.
5. If the page count is 0 → `InvalidPdfError(filename)`.
6. Return `PdfDocument(filename, page_count, reader)`.

**Error handling**
- Every pypdf exception (`PdfReadError`, `PdfStreamError`, `EmptyFileError`, …) becomes `InvalidPdfError`, chained with `raise … from` so the original cause is kept for debugging.
- An encrypted file that can't be opened without a password → `EncryptedPdfError`.
- Unexpected non-pypdf errors (bugs) are **not** caught; they surface as-is.
- pypdf's warnings (e.g. "invalid pdf header") are logged by pypdf and don't stop reading.

**Edge cases**
- Valid PDF with no `filename` → works; error messages say "The file".
- Text file renamed to `.pdf` → `InvalidPdfError`; the name is never trusted, only the content.
- Truncated download (first bytes of a real PDF) → `InvalidPdfError`.
- PDF with 0 pages → `InvalidPdfError` (nothing to merge or split).
- Owner-password-only PDF (opens without a password, RC4 or AES) → read normally.
- PDF that needs an open password → `EncryptedPdfError`.
- pypdf reads lazily, so damage deep inside a page may only show up when `pdf_writer` copies it. That is handled in the `pdf_writer` spec.

**Data flow**
```
api (UploadFile.read()) / cli (Path.read_bytes()) ──bytes, filename──▶ services
services ──bytes, filename──▶ PypdfReader.read ──PdfDocument──▶ services
  page_count ──▶ range_parser / split_service
  PdfDocument ──▶ pdf_writer
PypdfReader ──InvalidPdfError / EncryptedPdfError──▶ api (4xx) / cli (exit code)
```

## 3. Scenarios (each becomes at least one test)

Test PDFs are generated in `tests/fixtures/` with pypdf, so no binary files are checked in.

**Happy path**
1. Given a valid 3-page PDF named `a.pdf` → `page_count` 3, `filename` `a.pdf`.
2. Given a valid 1-page PDF with no filename → `page_count` 1, `filename` None.
3. Given a PDF protected only by an owner password (RC4) → read normally.
4. Given a PDF protected only by an owner password (AES-256) → read normally.

**Not a readable PDF** → `InvalidPdfError`
5. Given empty bytes → error.
6. Given `b"hello world"` named `notes.pdf` → error whose message mentions `notes.pdf`.
7. Given the first 200 bytes of a valid PDF → error.
8. Given a valid PDF with 0 pages → error.
9. When pypdf raises its own error → the `InvalidPdfError` keeps it as `__cause__`.

**Encrypted**
10. Given a PDF that needs the open password `secret`, named `locked.pdf` → `EncryptedPdfError` mentioning `locked.pdf`.

**Boundaries**
11. When the reader is used → no pypdf exception type ever leaves it (scenarios 5–10 raise only `TreatPdfError` subclasses).

## 4. Decisions

- **Add the `cryptography` package** (installed as `pypdf[crypto]`): without it, pypdf can't open AES-protected PDFs even when they need no password (verified: pypdf 7.4.2 raises `DependencyError`). Most modern protected PDFs use AES. Alternative: no new dependency, and treat these as `EncryptedPdfError`. That is smaller, but it rejects files every viewer opens.
- **Input is bytes, not a path**, so the same reader serves both the API (uploads arrive as bytes) and the CLI, and tests need no temporary files.
- **A class (`PypdfReader`) instead of a bare function**, so services take it by constructor injection, as AGENTS.md requires, and unit tests pass fakes.
- **`PdfDocument` keeps the pypdf reader private**: only adapters touch pypdf, and services only see `filename` and `page_count`.
- **Reject 0-page PDFs here**, so no later module has to handle an empty document.

## 5. Tasks (test-first)

- [x] 5.1 Add `pypdf[crypto]` (`uv add "pypdf[crypto]"`), refresh `requirements.txt` with `uv export`; verify `uv sync` succeeds.
- [x] 5.2 Create `src/treat_pdf/adapters/__init__.py`, `tests/unit/adapters/`, and `tests/fixtures/pdfs.py`, a small helper that builds test PDFs in memory (N pages, owner/user password, RC4/AES).
- [x] 5.3 Write `tests/unit/adapters/test_pdf_reader.py` covering scenarios 1–11; confirm they fail.
- [x] 5.4 Implement `src/treat_pdf/adapters/pdf_reader.py`; confirm the tests pass.
- [x] 5.5 Run `uv run pytest --cov=treat_pdf` (100% of `adapters/pdf_reader.py`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
