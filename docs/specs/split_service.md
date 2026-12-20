# Spec: split_service

**Status:** Implemented

## 1. Why and scope

The API and the CLI both need "split this file this way". Deciding which pages go into each output, checking them against the document, and naming the outputs is business logic, so it lives in one shared service.

**Responsibility (one):** split one input file into an ordered list of named PDFs, following a split mode, by orchestrating the reader, the range parser and the writer.

**In scope**
- The three modes: by ranges (typed text or ready-made ranges), single pages, every N pages.
- Validating every output before writing any.
- Output file names.

**Out of scope**
- Packing outputs into a ZIP, or choosing PDF vs ZIP (api, per the split output rule in AGENTS.md).
- Writing files to disk (cli), limits on page count or output count (api spec).
- Splitting several files in one call.

## 2. Technical Spec

**Inputs**
- `file: InputFile` (from `services/models.py`).
- `mode: SplitMode | RangeText`:
  - `RangeText(text: str)`: a new frozen dataclass in `services/models.py` holding what the user typed (e.g. `"1-3,5"`). It exists because ranges can only be parsed once the page count is known, and only the service knows it.
  - `SplitByRanges`, `SplitSinglePages`, `SplitEveryN` from `domain`.

**Outputs**
- `list[NamedPdf]`, never empty, in output order.
- Public API: `SplitService(reader, writer).split(file, mode) -> list[NamedPdf]`. It reuses `PdfReaderPort` / `PdfWriterPort`, and `parse_ranges` from `parsing`.

**Logic flow**
1. `document = reader.read(file.data, file.filename)`.
2. Turn the mode into a list of `PageRange`s, one per output:
   - `RangeText` → `parse_ranges(text, document.page_count)`.
   - `SplitByRanges` → its ranges. If any `end > page_count` → `PageOutOfRangeError`.
   - `SplitSinglePages` → `1–1, 2–2, …, n–n`.
   - `SplitEveryN(n)` → `1–n, n+1–2n, …`; the last chunk may be shorter.
3. All ranges are now valid. For each range, in order: `writer.write([PageSelection(document, range)])`, then name the result (below).
4. Return the list.

**Output names**: `<base>_p<start>-<end>.pdf`, or `<base>_p<page>.pdf` for a one-page output.
- `<base>` = the input file name with any folder path and a final `.pdf` (any case) removed. Characters other than letters (any language), digits, space, `.`, `-` and `_` become `_`. Leading dots and spaces are stripped, and it is cut to 100 characters. If empty or no file name → `document`.
- Page numbers are zero-padded to the number of digits in the page count, so files sort correctly: a 120-page file gives `report_p001.pdf … report_p120.pdf`, and a 9-page file gives `report_p1.pdf`.
- A name already used in this result gets `_2`, `_3`, … before `.pdf` (`report_p1-3.pdf`, `report_p1-3_2.pdf`).

**Error handling**
- Reader errors (`InvalidPdfError`, `EncryptedPdfError`), parser errors (`InvalidRangeError`, `PageOutOfRangeError`) and writer errors pass through unchanged.
- `SplitByRanges` past the end → `PageOutOfRangeError`, raised before anything is written.
- Any error means no result: outputs already written in this call are discarded.

**Edge cases**
- Every-N with N ≥ page count → one output with the whole document.
- Single pages on a 1-page PDF → one output.
- Repeated or overlapping ranges → one output each, with names made unique.
- Ranges in any order → outputs in typed order.
- File name `../../etc/passwd.pdf` or `C:\x\y.pdf` → base is `passwd` or `y`. Paths never reach output names (protects the ZIP and the CLI's output folder).
- File name `informe año 2024.PDF` → base `informe año 2024`.

**Data flow**
```
api / cli ──InputFile, SplitMode | RangeText──▶ SplitService.split
   ──▶ PdfReaderPort ──PdfDocument (page_count)──▶ parse_ranges / mode → PageRange[]
   ──▶ PdfWriterPort (once per range) ──bytes──▶ NamedPdf[] (named)
   ──▶ api: 1 → PDF, 2+ → zip_packager → ZIP │ cli: one .pdf per item in a folder
errors ──▶ api (4xx) / cli (exit code)
```

## 3. Scenarios (each becomes at least one test)

Scenarios 1–19 use fake reader/writer. Scenario 20 uses real adapters.

**Modes** (10-page file `report.pdf` unless stated)
1. `RangeText("1-3,5")` → 2 outputs: pages 1–3 and 5–5, named `report_p01-03.pdf`, `report_p05.pdf`.
2. `SplitByRanges([5–5, 1–3])` → outputs in that order.
3. `SplitSinglePages()` on a 3-page file → 3 outputs: `report_p1.pdf`, `report_p2.pdf`, `report_p3.pdf`.
4. `SplitEveryN(4)` → 3 outputs: 1–4, 5–8, 9–10.
5. `SplitEveryN(10)` or `SplitEveryN(50)` → 1 output, 1–10.
6. `SplitSinglePages()` on a 1-page file → 1 output.
7. The writer is called once per output, each time with one selection of the same document.

**Names**
8. 120-page file, single pages → first `report_p001.pdf`, last `report_p120.pdf`.
9. `RangeText("1-3,1-3,1-3")` → `report_p01-03.pdf`, `report_p01-03_2.pdf`, `report_p01-03_3.pdf`.
10. No file name → base `document`.
11. File name `../../etc/passwd.pdf` → base `passwd`; `C:\x\y.pdf` → `y`.
12. File name `informe año 2024.PDF` → base `informe año 2024`.
13. File name `a/b:c*?.pdf` → base `b_c__`.
14. File name `.pdf` or `...` → base `document`.
15. A 300-character file name → base cut to 100 characters.

**Errors**
16. `RangeText("1-3,x")` → `InvalidRangeError`; the writer is not called.
17. `RangeText("8-12")` or `SplitByRanges([8–12])` on 10 pages → `PageOutOfRangeError`; the writer is not called.
18. Reader raises `EncryptedPdfError` → passed through; the writer is not called.
19. Writer raises on the 2nd of 3 outputs → that error is raised; no list is returned.

**Real adapters**
20. Real 5-page PDF, `RangeText("1-2,5")` → 2 outputs that open with `PypdfReader`, with page widths [101, 102] and [105].

## 4. Decisions

- **`RangeText` input**: api/cli can't parse ranges because they don't know the page count, so the service reads the document first and then calls `parse_ranges`. `SplitByRanges` is still accepted for callers that already have ranges, and is checked against the page count.
- **Validate everything, then write**: a bad 9th range fails before 8 files are built for nothing.
- **Zero-padded page numbers**: file lists in ZIPs and folders sort in page order (`p002` before `p010`).
- **Unique names in the result**: repeated ranges would otherwise overwrite each other in a ZIP or folder.
- **Sanitize the base name here**: the name comes from the user's upload or path. Stripping folders and odd characters once, at the source, keeps paths out of ZIP entries and the CLI's output folder.
- **Keep non-English letters** (`año`, `informe`): users write names in their own language; only characters that are unsafe in file names are replaced.
- **All outputs in memory**: splitting a 500-page file into single pages holds 500 small PDFs at once. That is acceptable for a local tool; the api spec sets limits.

## 5. Tasks (test-first)

- [x] 5.1 Add `RangeText` to `src/treat_pdf/services/models.py`; verify `uv run mypy src` passes.
- [x] 5.2 Write `tests/unit/services/test_split_service.py` (scenarios 1–19, with fakes) and `tests/integration/test_split_real_pdfs.py` (scenario 20); confirm they fail.
- [x] 5.3 Implement `src/treat_pdf/services/split_service.py`; confirm the tests pass.
- [x] 5.4 Run `uv run pytest --cov=treat_pdf` (100% of `services`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
