# Spec: split_screen

**Status:** Implemented

## 1. Why and scope

The "Split a PDF" window on the page says "Coming soon". Users need to pick one PDF, choose how to split it, and download the result without the `/docs` form. In `/docs` all three split fields are always visible, and fields that don't belong to the chosen mode are silently ignored (e.g. `single_pages` with `ranges=3-4` returns every page). The page fixes this by showing only the field the chosen mode uses.

**Responsibility (one):** the split window. It collects one file and a split option, calls `POST /api/split`, and offers the result for download or shows the error in the user's language.

**In scope**
- Choosing one PDF: the file picker and drag-and-drop onto the drop zone (the same style as the merge window).
- Choosing the mode, with only that mode's field shown:
  - **Page ranges**, with a text box (`1-3,5`) and an example under it.
  - **Every page on its own**, with no field.
  - **Every N pages**, with a number box (N ≥ 1).
- A sentence that says what the download will be (one PDF or a ZIP, as far as the page can tell).
- The split request, busy state, download (PDF or `split.zip`), and error display, reusing `js/api.js`.
- Removing the now-unused `coming_soon` text from both language files.

**Out of scope**
- Showing the PDF's page count or previews. The page would need its own PDF reader or a new API endpoint. Range mistakes are reported by the server with page numbers (`page_out_of_range`).
- Any change to the API.
- Splitting several PDFs at once.

## 2. Technical Spec

### Files
- `frontend/js/split.js` (ES module): the split window's state and rendering. It uses `postForm`, `renderError`, `offerDownload`, `releaseDownload`, `formatSize`, `element`, `t` from `js/api.js`.
- `index.html`: the split window body (drop zone, hidden file input, chosen-file row, mode radio group, the ranges and N fields, outcome sentence, Split button, status area) and `<script type="module" src="js/split.js">`.
- `i18n/en.json`, `es.json`: the new texts. `coming_soon` is removed.
- `css/styles.css`: the radio group (round, the usual sign of "choose one"; changed from square during implementation because square ones looked like checkboxes) and text/number inputs. The drop zone, file row, buttons and result boxes reuse the merge window's classes.

### State and logic flow
State: `file` (one `File` or none), `mode` (`ranges` | `single_pages` | `every_n`, default `ranges`), `ranges` (text), `n` (text from the number box, default `2`), `busy`, `result`.

1. **Choose a file** with the picker (`accept=".pdf,application/pdf"`, not `multiple`) or by dropping it on the drop zone. The same checks as merge apply:
   - Name not ending in `.pdf` → skipped, with a message that names it.
   - Over 100 MB → skipped, with a message that names it.
   - Dropping several files → only the first PDF is used, and a message says only one file can be split at a time.
   - A new valid file replaces the current one.
2. **Chosen file row**: name, size, and × to remove it. With a file chosen, the drop zone text changes to "Drop another PDF to replace it".
3. **Mode**: a radio group (`fieldset` + `legend`). Only the chosen mode's field is in the page (the others are `hidden`), so only that field is sent.
4. **Browser checks before sending** (instant feedback; the server still checks everything):
   - Ranges: the box is empty or only spaces → the Split button stays disabled, and a hint under the box says "Write the pages to keep, for example 1-3,5". The syntax is **not** checked in the browser: the server's parser is the judge, and its message is shown translated.
   - Every N: N must be a whole number ≥ 1. Otherwise the button stays disabled and the hint says "Write a whole number, 1 or more". The number box has `min="1" step="1"`.
5. **Outcome sentence**, under the options, updated as the user types:
   - Single pages → "You'll get a ZIP with one PDF per page."
   - Every N → "You'll get a ZIP with one PDF per N pages, or one PDF if the document has N pages or fewer."
   - Ranges with no comma → "You'll get one PDF."; with commas → "You'll get a ZIP with one PDF per range."
6. **Split button**: enabled when a file is chosen, the mode's field is valid, and nothing is running. On click:
   - `busy = true`. Inputs and buttons are disabled, and the status says "Splitting…".
   - A `FormData` holds `file`, `mode`, and `ranges` (trimmed) or `n`, only the one the mode uses. It is sent with `postForm("/api/split", …)`.
   - Success → `✓ <filename>` (e.g. `report_p01-03.pdf` or `split.zip`) and the orange **Download** button.
   - Failure → the red error box (translated title and hint plus the server's exact message).
   - `busy = false`.
7. Any change (file, mode, ranges, N) clears the previous result or error.
8. **Language change**: re-renders labels, hints, the outcome sentence and any result or error.

### Accessibility
- The radio group is a real `fieldset`/`legend`, so arrow keys move between modes.
- Each text/number box has a `<label>`. Its hint is linked with `aria-describedby`; when the value is invalid the box gets `aria-invalid="true"`.
- The status area is `aria-live="polite"`. Focus moves to Download after a split, to the error box after an error, and to the drop zone after the file is removed.

**Edge cases**
- `x.PDF` → accepted.
- Ranges with spaces (`" 1 - 3 , 5 "`) → sent trimmed. The server parser accepts or reports it.
- N = 0, negative, decimal (`2.5`) or empty → button disabled with the hint; nothing is sent.
- Ranges past the end (`8-12` on 10 pages) → the server's `page_out_of_range`, translated, with the exact message showing 12 and 10.
- A one-page PDF in single-pages mode → the server returns one PDF, not a ZIP. The download name comes from the response, so the page needs no special case.
- Split clicked twice quickly → the second click does nothing (`busy`).
- The server stopped → `network_error`.

**Data flow**
```
picker / drop ──File──▶ split.js (checks, one file) ─┐
mode radios + ranges│n ──────────────────────────────┴──▶ FormData {file, mode, ranges|n}
   ──▶ api.js postForm ──▶ POST /api/split ──PDF | ZIP | {"error","message"}──▶ api.js
   ──▶ split.js: Download (name from Content-Disposition) │ error box
i18n.js ──languagechange──▶ split.js re-renders
```

## 3. Scenarios (each becomes a test or a browser check)

**Python tests**
1. `GET /js/split.js` → 200, and `index.html` loads `split.js` as a module.
2. No text key is unused or missing: every key in the language files is used by `index.html` (`data-i18n`, `data-i18n-attr`) or by a script in `frontend/js/` (a `t("key"` call, or an `err_` key built from an error code). This catches leftovers such as `coming_soon`.

**Browser checks** (real server and real PDFs; screenshots shared with you)
3. Choose a 10-page `report.pdf` → its row shows the name and size; Ranges is selected by default, and Split is disabled until a range is written.
4. Ranges `1-3,5` → the sentence says a ZIP. Split → `✓ split.zip`. The ZIP holds `report_p01-03.pdf` (3 pages) and `report_p05.pdf` (1 page).
5. Ranges `3-4` → the sentence says one PDF. Split → `✓ report_p03-04.pdf` with pages 3 and 4.
6. Every page on its own → the ranges box is gone. Split → `split.zip` with 10 PDFs.
7. Every N = 4 → `split.zip` with 3 PDFs (4, 4, 2 pages). N = 10 → one PDF.
8. N empty, 0 or 2.5 → Split disabled, the hint shows, `aria-invalid="true"`.
9. Choose Single pages after typing `3-4` in Ranges → the request has no `ranges` field (checked in the network log).
10. Ranges `8-12` → the translated "That page doesn't exist" error with the server message mentioning 12 and 10.
11. Ranges `abc` → the translated "pages aren't written correctly" error.
12. `notes.txt` → not chosen, with a message. Dropping two PDFs → the first is chosen, with the "one file at a time" message. A new PDF replaces the current one.
13. Splitting, then changing the mode → the old result disappears.
14. A broken PDF and a password-protected PDF → their translated errors.
15. Server stopped → "Can't reach the app".
16. Switching ES↔EN with a result or error showing → every text in the window changes language.
17. Keyboard only: drop zone → picker → arrow keys between modes → type a range → Split → Download.
18. Lighthouse accessibility stays 100. Phone width (390px) has no sideways scrolling.

## 4. Decisions

- **Show only the chosen mode's field**: this is what makes the `single_pages` + `3-4` mix-up impossible on the page, without changing the API (you asked to leave the API as it is).
- **Ranges is the default mode**: taking some pages out is the most common reason to split.
- **No range syntax check in the browser**: the server's range parser already gives precise messages (with page numbers), and checking twice could disagree. The browser only blocks an empty box.
- **The outcome sentence**: it explains in advance why some splits download a ZIP and others a single PDF.
- **No page count shown**: it would need a PDF reader in the page or a new endpoint. Can be a later spec if you want it.
- **One shared drop-zone/file-row look** with the merge window, so both windows feel the same.

## 5. Tasks (test-first)

- [x] 5.1 Extend `tests/integration/test_frontend_static.py` (scenario 1) and add `tests/unit/frontend/test_unused_texts.py` (scenario 2); confirm they fail.
- [x] 5.2 Implement `js/split.js`, the split markup in `index.html`, the texts (removing `coming_soon`), and the CSS; confirm the Python tests pass.
- [x] 5.3 Run the server and do browser checks 3–18 with real PDFs; share screenshots in both languages (options, a ZIP result, an error, phone width).
- [x] 5.4 Run `uv run pytest --cov=treat_pdf`, `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
- [ ] 5.5 (Follow-up, after the screen was committed) Update `docs/USER_GUIDE.md` and `docs/GUIA_DE_USUARIO.md` with a section on using the web page (both windows).
