# Spec: domain

**Status:** Implemented

## 1. Why and scope

Every other module (range parser, PDF adapters, merge/split services, API, CLI) needs a shared vocabulary for "which pages" and "how to split", and a shared set of errors the API can map to HTTP codes. Defining these first gives later modules a stable, tested contract.

**Responsibility (one):** define the project's value types and typed errors. No I/O, no third-party dependencies.

**In scope**
- `PageRange`: an immutable, 1-based, inclusive page interval, validated on creation.
- Split modes: by explicit ranges, into single pages, or every N pages, each validated on creation.
- A typed error hierarchy with one base error.
- Package skeleton (`src/treat_pdf/__init__.py`) and `tests/unit/domain/`.

**Out of scope**
- Parsing range text such as `"1-3,5"` (next module: `range_parser`).
- Checking ranges against a real document's page count (range_parser / services).
- Reading or writing PDFs/ZIPs, orchestration, HTTP status mapping, CLI.

## 2. Technical Spec

**Inputs** (constructor arguments, plain Python values)
- `PageRange(start: int, end: int)`
- `SplitByRanges(ranges: Sequence[PageRange])`, `SplitSinglePages()`, `SplitEveryN(n: int)`
- Errors: a message plus optional structured fields (below).

**Outputs** (importable from `treat_pdf.domain`)
- `models.py`: `PageRange` (frozen dataclass; `.pages() -> range` of 1-based page numbers; `len()` = page count). `SplitMode = SplitByRanges | SplitSinglePages | SplitEveryN` (frozen dataclasses). `SplitByRanges.ranges` is stored as `tuple[PageRange, ...]`.
- `errors.py`:
  ```
  TreatPdfError(Exception)
  ├── InvalidRangeError
  ├── InvalidSplitModeError
  ├── PageOutOfRangeError(page: int, page_count: int)
  ├── InvalidPdfError(filename: str | None = None)
  ├── EncryptedPdfError(filename: str | None = None)
  └── NoInputFilesError
  ```

**Logic flow**
1. Caller constructs a value → `__post_init__` checks its rules.
2. Valid → immutable value returned. Invalid → typed error raised, nothing created.

**Error handling**
- `PageRange`: start < 1, end < start, or a non-int (including `bool`) → `InvalidRangeError` naming the bad values.
- `SplitByRanges`: empty → `InvalidRangeError`.
- `SplitEveryN`: n < 1 → `InvalidSplitModeError`.
- `PageOutOfRangeError`, `InvalidPdfError`, `EncryptedPdfError`, `NoInputFilesError` are defined here but raised by later modules.

**Edge cases**
- start == end → one-page range.
- Very large bounds → accepted; document length is checked later.
- `bool` passed as int (`PageRange(True, 2)`) → rejected, since `True` would silently mean page 1.
- Overlapping, repeated or unordered ranges in `SplitByRanges` → kept as given.
- `SplitEveryN(1)` → valid; same output as single pages.
- A list passed to `SplitByRanges` is copied into a tuple, so later changes to the caller's list have no effect.

**Data flow**
```
range_parser ──creates──▶ PageRange, SplitByRanges ──▶ split_service
api / cli    ──creates──▶ SplitSinglePages, SplitEveryN ──▶ split_service
adapters / parser / services ──raise──▶ TreatPdfError subclasses ──▶ api (HTTP code) / cli (exit code)
```

## 3. Scenarios (each becomes at least one test)

**Page range**
1. Given start 1, end 3 → created; pages are 1, 2, 3.
2. Given start 5, end 5 → created; one page: 5.
3. Given start 0, end 3 → `InvalidRangeError` naming the bad start.
4. Given start 4, end 2 → `InvalidRangeError`.
5. Given start `True`, end 2 → `InvalidRangeError`.
6. When code tries to change `start` on an existing range → refused; bounds unchanged.
7. Given two ranges both 2–4 → they compare equal and work as set members.
8. Given start 1, end 10000 → created (no document check).

**Split by ranges**
9. Given ranges 5–5 then 1–3 → kept in that order.
10. Given ranges 1–3 and 2–4 → both kept.
11. Given no ranges → `InvalidRangeError`.
12. When the caller's list is changed after creation → the mode's ranges are unchanged.

**Single pages**
13. When single-pages mode is created → created; identifies as single-pages.

**Every N pages**
14. Given N = 2 → created, holds 2.
15. Given N = 1 → created.
16. Given N = 0 or N = -3 → `InvalidSplitModeError`.

**Errors**
17. When any domain error is raised → caught by a handler for `TreatPdfError`.
18. When a non-domain error (e.g. `ValueError`) is raised → not caught by a `TreatPdfError` handler.
19. Given page-out-of-range for page 12 in a 10-page document → exposes 12 and 10; message mentions both.
20. Given invalid-PDF with no file name → created; message still describes the problem.

## 4. Decisions

- **Frozen dataclasses** over Pydantic models: the domain stays dependency-free; Pydantic stays at the API edge. (`NamedTuple` rejected: no validation hook.)
- **Split mode as three dataclasses** over an `Enum` with optional fields: each mode carries only its own data, and mypy checks `match` statements for missing branches (`assert_never`).
- **1-based inclusive pages**: matches what users type ("1-3"); adapters convert to pypdf's 0-based indices.
- **One base error** so the API can register a single fallback handler. Later modules may add errors; adding is non-breaking.

## 5. Tasks (test-first)

- [x] 5.1 Create `src/treat_pdf/__init__.py`, `src/treat_pdf/domain/__init__.py`, `tests/unit/domain/`; verify `uv run python -c "import treat_pdf.domain"`.
- [x] 5.2 Write `tests/unit/domain/test_errors.py` (scenarios 17–20); confirm they fail.
- [x] 5.3 Implement `domain/errors.py`; confirm `test_errors.py` passes.
- [x] 5.4 Write `tests/unit/domain/test_page_range.py` (scenarios 1–8); confirm they fail.
- [x] 5.5 Implement `PageRange` in `domain/models.py`; confirm it passes.
- [x] 5.6 Write `tests/unit/domain/test_split_mode.py` (scenarios 9–16); confirm they fail.
- [x] 5.7 Implement the split modes and `SplitMode` alias; confirm it passes.
- [x] 5.8 Re-export public names from `treat_pdf/domain/__init__.py`.
- [x] 5.9 Run `uv run pytest --cov=treat_pdf` (100% of `domain`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
