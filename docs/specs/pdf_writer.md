# Spec: pdf_writer

**Status:** Implemented

## 1. Why and scope

Merge and split both end the same way: take some pages from one or more opened PDFs, in a given order, and produce a new PDF file. One adapter should do that copying, so the services never touch pypdf.

**Responsibility (one):** build one new PDF (as bytes) from an ordered list of page selections taken from opened documents.

**In scope**
- Copying pages, with their content and on-page annotations/links, from one or many `PdfDocument`s into a new PDF, in the given order.
- Turning pypdf failures during copying or saving into typed errors.

**Out of scope**
- Deciding *which* pages go in each output (services).
- Packing several outputs into a ZIP (`zip_packager`).
- Writing to disk or HTTP responses (cli/api).
- Bookmarks (outline), document metadata (title, author), form fields and encryption of the output. These can be added later in their own spec.

## 2. Technical Spec

**Inputs**
- `selections: Sequence[PageSelection]`, where `PageSelection` is a frozen dataclass in `adapters/pdf_writer.py`:
  - `document: PdfDocument` (from `pdf_reader`)
  - `pages: PageRange` (1-based, inclusive, from `domain`)

**Outputs**
- `bytes`: a complete PDF file.
- Public API: `PypdfWriter().write(selections) -> bytes`. It is a class, for constructor injection into services.

**How services use it**
- Merge: one selection per input file covering all its pages, e.g. `[PageSelection(a, PageRange(1, a.page_count)), PageSelection(b, PageRange(1, b.page_count))]` → one call → one PDF.
- Split: one call per output file, e.g. range `1-3` → `[PageSelection(doc, PageRange(1, 3))]`.

**Logic flow**
1. If `selections` is empty → `NoInputFilesError`.
2. For each selection, in order: if `pages.end > document.page_count` → `PageOutOfRangeError(page=pages.end, page_count=document.page_count)`. This check runs before anything is copied.
3. Create a new pypdf `PdfWriter`. For each selection, copy pages `start..end` (converted to 0-based) from the document's reader, in order.
4. Save the writer to an in-memory buffer and return its bytes.

**Error handling**
- Empty selections → `NoInputFilesError`.
- A range past the end of its document → `PageOutOfRangeError`. The services should already have prevented this; the check guards against bugs.
- pypdf error while copying a document's pages (damage that `pdf_reader` couldn't see, because pypdf reads lazily) → `InvalidPdfError(document.filename)`, chained with `from`.
- pypdf error while saving the new file → `InvalidPdfError(None)`, chained with `from`. At that point no single source file can be blamed.
- Non-pypdf errors (bugs) are not caught.

**Edge cases**
- Same document in several selections, or the same page repeated (`1-3,2-4`) → each occurrence is copied; the output has every page as asked.
- Single-page selection → a 1-page PDF.
- Many documents → pages appear in selection order; page sizes are kept per page.
- Source protected only by an owner password (opened by `pdf_reader`) → the output is **not** protected.
- Source bookmarks and title/author are not carried over. The output's only metadata is the producer, `pypdf`.

**Data flow**
```
pdf_reader ──PdfDocument──┐
range_parser/services ──PageRange──┴─▶ PageSelection[] ──▶ PypdfWriter.write ──bytes──▶ services
                                                                 │                    ├─▶ api/cli (merge result)
                                                                 │                    └─▶ split results (api zips them if 2+)
                                      NoInputFiles / PageOutOfRange / InvalidPdf ──▶ api (4xx) / cli
```

## 3. Scenarios (each becomes at least one test)

Test pages are told apart by width: page *i* of a test PDF is `100 + i` points wide.

**Happy path**
1. Given one 3-page document and selection 1–3 → a 3-page PDF with the pages in order.
2. Given selection 2–2 → a 1-page PDF containing page 2.
3. Given a 2-page document A and a 3-page document B, selected in full in the order A, B → a 5-page PDF: A1, A2, B1, B2, B3.
4. Given the same documents in the order B, A → B's pages come first.
5. Given one document with selections 1–3 and 2–4 → a 6-page PDF: 1, 2, 3, 2, 3, 4.
6. Given a source PDF protected only by an owner password (AES) → output is readable and not encrypted.
7. Given a source with bookmarks and a title → output has no bookmarks and no title.
8. When the output bytes are read back by `PypdfReader` → it opens without error (round trip).

**Errors**
9. Given no selections → `NoInputFilesError`.
10. Given selection 2–5 on a 3-page document → `PageOutOfRangeError` (page 5, count 3), and nothing is copied.
11. When pypdf fails while copying pages of `broken.pdf` → `InvalidPdfError` mentioning `broken.pdf`, with the pypdf error as `__cause__`.
12. When pypdf fails while saving → `InvalidPdfError` with the pypdf error as `__cause__`.

Scenarios 11 and 12 simulate the pypdf failure in the test (`monkeypatch`), because a PDF whose damage only shows up at copy time is hard to build reliably.

## 4. Decisions

- **One writer for merge and split**: both reduce to "pages in order → one PDF", so a list of `PageSelection`s serves both. Alternative: separate `merge()` / `split()` methods, which would duplicate the copying code and put merge/split decisions in the adapter.
- **Copy page by page (`add_page`)**, not `append`: `append` brings in some bookmarks and named destinations, which would be partly broken when only some pages are taken. Verified with pypdf 7.4.2: `add_page` keeps page content and size, and gives no bookmarks and only the producer metadata.
- **Output is never encrypted**: owner-only protection exists to limit editing in viewers. These are the user's own files on their own machine, and re-encrypting would need choosing a password, which is out of scope.
- **Check page bounds before copying**, so a bug upstream fails quickly with a clear error instead of producing a partial file.
- **Return bytes, in memory**: simple for both API responses and ZIP packing. Very large files use memory in proportion to their size; a size limit belongs to the api spec.

## 5. Tasks (test-first)

- [x] 5.1 Change `make_pdf` in `tests/fixtures/pdfs.py` so page *i* is `100 + i` points wide, and add an optional bookmark/title; verify the existing tests still pass.
- [x] 5.2 Write `tests/unit/adapters/test_pdf_writer.py` covering scenarios 1–12; confirm they fail.
- [x] 5.3 Implement `src/treat_pdf/adapters/pdf_writer.py` (`PageSelection`, `PypdfWriter`); confirm the tests pass.
- [x] 5.4 Run `uv run pytest --cov=treat_pdf` (100% of `adapters/pdf_writer.py`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
