# Spec: range_parser

**Status:** Implemented

## 1. Why and scope

When splitting by ranges, the user types the pages they want as text, such as `1-3,5`. Something has to turn that text into page ranges and reject anything that is malformed or goes past the end of the document, with a message that says exactly what is wrong.

**Responsibility (one):** turn range text plus a page count into a validated list of `PageRange`s. Pure function, no I/O.

**In scope**
- Parsing comma-separated items, each a single page (`5`) or a span (`1-3`).
- Checking every page against the document's page count.
- Clear, typed errors that name the bad item.

**Out of scope**
- Reading the PDF or finding its page count (the `pdf_reader` adapter; the service passes the count in).
- Wrapping the result in `SplitByRanges` or doing the split (`split_service`).
- Open-ended spans (`5-` = "5 to the end"), negative or "last page" shortcuts, page labels such as `iv`. These can be added later in their own spec.

## 2. Technical Spec

**Inputs**
- `text: str`: what the user typed, e.g. `"1-3, 5"`.
- `page_count: int`: the number of pages in the document (from `pdf_reader`).

**Outputs**
- `list[PageRange]`, one per item, in the order typed.
- Public function: `treat_pdf.parsing.range_parser.parse_ranges(text, page_count) -> list[PageRange]`.

**Grammar**
```
text  = item ("," item)*
item  = page | page "-" page
page  = one or more ASCII digits 0-9
```
Spaces and tabs are allowed around items and around the `-`.

**Logic flow**
1. If `text` is empty or only whitespace → `InvalidRangeError`.
2. Split on `,`. For each item (1-based position), strip whitespace.
3. If the item is empty or doesn't match the grammar → `InvalidRangeError` naming the item and its position.
4. Convert to ints and build `PageRange(start, end)`, where a single page `5` becomes `PageRange(5, 5)`. The domain rejects start < 1 and end < start with `InvalidRangeError`.
5. If `end > page_count` → `PageOutOfRangeError(page=end, page_count=page_count)`.
6. Return the ranges in the order they were typed.

Parsing stops at the first bad item, and that item's error is raised.

**Error handling**
- Empty text → `InvalidRangeError("No page ranges given.")`.
- Malformed item (letters, `1.5`, `-3`, `+2`, `1-2-3`, `1--3`, empty item from `1,,3` or a trailing comma) → `InvalidRangeError` quoting the item and its position.
- Page 0 (`0`, `0-3`) or reversed span (`4-2`) → `InvalidRangeError`, raised by `PageRange` and carrying its message.
- Page beyond the document → `PageOutOfRangeError` with that page and the page count.

**Edge cases**
- `" 1 - 3 , 5 "` → same as `1-3,5`.
- `5-5` → one range, 5–5 (same as `5`).
- Leading zeros: `01-03` → 1–3.
- Repeats and overlaps (`1-3,2-4,1-3`) → kept as given, since each range becomes its own output file.
- Unordered (`5,1-3`) → kept in typed order.
- Non-ASCII digits (e.g. Arabic-Indic `١`) → malformed, not page 1.
- Very large number (`99999999999999999999`) → `PageOutOfRangeError`, no crash.
- Range ending exactly at `page_count` → accepted.

**Data flow**
```
api / cli ──text──┐
pdf_reader ──page_count──┴─▶ parse_ranges ──list[PageRange]──▶ split_service (wraps in SplitByRanges)
                                  └──InvalidRangeError / PageOutOfRangeError──▶ api (4xx) / cli (exit code)
```

## 3. Scenarios (each becomes at least one test)

**Happy path** (document has 10 pages unless stated)
1. Given `1-3,5` → [1–3, 5–5].
2. Given `7` → [7–7].
3. Given ` 1 - 3 , 5 ` → [1–3, 5–5] (spaces ignored).
4. Given `5,1-3` → [5–5, 1–3] (order kept).
5. Given `1-3,2-4,1-3` → all three kept.
6. Given `01-03` → [1–3].
7. Given `10` or `1-10` → accepted (last page included).

**Malformed text** → `InvalidRangeError`
8. Given `""` or `"   "` → error saying no ranges were given.
9. Given `a`, `1.5`, `-3`, `+2`, `1-2-3` or `1--3` → error quoting the item.
10. Given `1,,3` or `1-3,` → error reporting an empty item at its position.
11. Given `١` (Arabic-Indic one) → error; it is not read as page 1.

**Invalid ranges** → `InvalidRangeError`
12. Given `0` or `0-3` → error (pages start at 1).
13. Given `4-2` → error (end before start).

**Out of the document** → `PageOutOfRangeError`
14. Given `11` → error with page 11, page count 10.
15. Given `8-12` → error with page 12, page count 10.
16. Given `99999999999999999999` → `PageOutOfRangeError`, no crash.

**Error priority**
17. Given `1-3,x,99` → the error is about `x` (first bad item wins).

## 4. Decisions

- **Hand-written split + regex per item** over a parsing library: the grammar is tiny, and no extra dependency is needed.
- **Only ASCII digits** (`[0-9]`, not `str.isdigit()`): `isdigit()` accepts other scripts' digits, which would silently turn unexpected input into page numbers.
- **Strict: no open-ended or "last" shortcuts yet**, so the first version stays small and predictable. Adding them later doesn't change existing valid inputs.
- **Repeats and overlaps allowed**, matching the domain spec: the user may want the same pages in two output files.
- **Stop at the first error** instead of collecting all errors, so error handling stays simple and the message is clear. The user fixes one item at a time.
- **Returns `list[PageRange]`, not `SplitByRanges`**, so the parser only parses. Choosing the split mode is the service's job.

## 5. Tasks (test-first)

- [x] 5.1 Create `src/treat_pdf/parsing/__init__.py` and `tests/unit/parsing/`.
- [x] 5.2 Write `tests/unit/parsing/test_range_parser.py` covering scenarios 1–17; confirm they fail.
- [x] 5.3 Implement `src/treat_pdf/parsing/range_parser.py`; confirm the tests pass.
- [x] 5.4 Run `uv run pytest --cov=treat_pdf` (100% of `parsing`), `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
