# Spec: merge_screen

**Status:** Implemented

## 1. Why and scope

The "Merge PDFs" window on the page says "Coming soon". Users need to pick PDFs, put them in order, merge them, and download the result, without the `/docs` form.

**Responsibility (one):** the merge window. It collects files and their order, calls `POST /api/merge`, and offers the result for download or shows the error in the user's language.

**In scope**
- Adding files: a file picker and drag-and-drop onto the drop zone.
- The ordered file list: reorder by dragging rows **and** with up/down buttons, remove.
- Quick checks in the browser before sending (only PDFs, size, count), mirroring the API's limits.
- The merge request, busy state, download, and error display.
- A small shared script, `js/api.js` (send a request, turn an error into translated text, offer a download), which `split_screen` reuses.

**Out of scope**
- Previews or thumbnails of the pages.
- Any change to the API. Its errors and limits stay as they are.
- The split window (`split_screen`).

## 2. Technical Spec

### Files
- `frontend/js/api.js` (ES module):
  - `postForm(url, formData)` returns `{ ok: true, blob, filename }` or `{ ok: false, code, message }`. The filename comes from `Content-Disposition`, preferring `filename*`. A network failure gives the code `network_error`.
  - `errorTexts(code, message)` returns the translated title and hint (keys `err_<code>_title`, `err_<code>_hint`; unknown codes use `err_unknown_*`) plus the server's message.
  - `offerDownload(container, blob, filename)` creates the download button with an object URL. The previous URL is released (`URL.revokeObjectURL`) when replaced.
- `frontend/js/merge.js` (ES module): the merge window's state and rendering.
- `index.html`: the merge window body markup (drop zone, hidden file input, list, Merge button, status area) and `<script type="module" src="js/merge.js">`.
- `i18n/en.json`, `es.json`: the new texts, including every error code.
- `css/styles.css`: drop zone, file rows, small square icon buttons, result and error boxes.

### State and logic flow
State: an ordered list of `File`s, plus `busy` (true while waiting for the server).

1. **Add files**, via the picker (`multiple`, `accept=".pdf,application/pdf"`) or by dropping them on the drop zone. Each file is checked in order:
   - Not a PDF (name doesn't end in `.pdf`, any case) → skipped. A message names it.
   - Larger than 100 MB → skipped. A message names it.
   - The list already has 50 files → skipped. A message says the limit.
   - Otherwise it's appended to the end.
2. **List**: each row shows a drag handle (⠿), the position (1, 2, …), the name and the size (e.g. `1.2 MB`), and three buttons: ↑ (disabled on the first row), ↓ (disabled on the last row), × remove. Each has a translated `aria-label` such as "Move contrato.pdf up".
   - **Drag to reorder** (mouse/trackpad): rows are `draggable`. While dragging, a blue line shows where the row will land; dropping moves it there. A row dropped outside the list returns to its place.
   - Row drags and file drops are told apart by the drag's data types (`Files`), so dragging a row onto the drop zone never adds a copy, and dropping files onto the list adds them to the end.
   - Phones and tablets: the browser's drag-and-drop doesn't work with touch, so ↑/↓ is the way to reorder there.
3. **Merge button**: enabled when the list has ≥ 1 file and nothing is running. On click:
   - `busy = true`. All buttons are disabled, and the status says "Merging…".
   - A `FormData` gets each file under `files`, in list order, and is sent with `postForm("/api/merge", …)`.
   - Success → a green result box shows `✓ merged.pdf` and an orange **Download** button.
   - Failure → a red error box shows the translated title and hint, with the server's exact message underneath in small monospace text.
   - `busy = false`.
4. Any change to the list (add, move, remove) clears the previous result or error, so a download always matches the current list.
5. **Language change**: listening for the shell's `languagechange` event, the window re-renders its labels, messages and any result or error with the new texts.

### Error texts (both languages)
The same wording as the user guides. Codes covered:
- From the API: `invalid_pdf`, `encrypted_pdf`, `no_input_files`, `too_many_files`, `file_too_large`, `invalid_request`, `internal_error`.
- Used by the split screen: `invalid_range`, `invalid_split_mode`, `page_out_of_range`.
- Browser-side: `network_error` ("Can't reach the app. Is it still running in the terminal?") and `unknown`.

### Accessibility
- The drop zone is a real `<button>`: Enter/Space opens the file picker, and it also accepts dropped files.
- The status area is `aria-live="polite"`, so "Merging…", success and errors are announced.
- After a merge, focus moves to the Download button. After an error, it moves to the error box (`tabindex="-1"`).
- After a remove, focus goes to the next row's remove button, or to the drop zone when the list is empty.
- After ↑/↓, focus stays on the same arrow in the moved row, so pressing it again keeps moving the file. At the top or bottom, where that arrow is disabled, focus goes to the other arrow. (Added during implementation: without it focus was lost after each move.)

**Edge cases**
- The same file added twice → it appears twice (the API allows this).
- A file named `x.PDF` → accepted.
- A file that is really text but named `.pdf` → accepted by the browser check. The server answers `invalid_pdf`, shown translated with the file name.
- Merge clicked twice quickly → the second click does nothing (`busy`).
- The server stopped → `network_error`.
- Something dropped that isn't a file (e.g. dragged text) → ignored.

**Data flow**
```
picker / drop ──File[]──▶ merge.js (checks, ordered list) ──FormData files[]──▶ api.js postForm
   ──▶ POST /api/merge ──PDF blob / {"error","message"}──▶ api.js
   ──▶ merge.js: Download button (object URL, merged.pdf) │ error box (t(err_<code>_*), server message)
i18n.js ──languagechange──▶ merge.js re-renders
```

## 3. Scenarios (each becomes a test or a browser check)

**Python tests**
1. Both language files have `err_<code>_title` and `err_<code>_hint` for every code the API can return (read from `api/errors.py` and `api/limits.py` usage), plus `network_error` and `unknown`.
2. `GET /js/api.js` and `GET /js/merge.js` → 200, and `index.html` loads `merge.js` as a module.

**Browser checks** (real server and real PDFs; screenshots shared with you)
3. Choose `a.pdf` (2 pages) and `b.pdf` (3 pages) → rows "1 a.pdf", "2 b.pdf" with sizes; Merge enabled.
4. Drop a third PDF on the drop zone → it's added as row 3.
5. Add `notes.txt` → not added; message names it.
6. Add a file over 100 MB → not added; message names it.
7. With 50 files listed, add one more → not added; limit message.
8. ↓ on row 1 → order b, a. ↑ disabled on the first row and ↓ disabled on the last.
8b. Drag row 3 above row 1 → order 3, 1, 2; the numbers update. Dragging a row onto the drop zone adds nothing. Dropping a new PDF onto the list adds it at the end.
9. × on a row → removed, numbers update. Removing all → Merge disabled.
10. Merge a + b → "Merging…" with buttons disabled, then `✓ merged.pdf` and Download. The downloaded file has 5 pages in list order.
11. Merge, then add a file → the old result disappears.
12. A text file renamed `broken.pdf` → red box: translated "not a valid PDF" title and hint, and the server message mentioning `broken.pdf`.
13. A password-protected PDF → the translated "encrypted" error.
14. Stop the server, then click Merge → the translated "can't reach the app" error.
15. With a result or error showing, switch ES↔EN → every text in the window changes language, including the error.
16. Keyboard only: reach the drop zone, open the picker with Enter, reorder with ↑/↓, remove with × (focus lands as specified), merge, reach Download.
17. Lighthouse accessibility stays 100 with files listed and with an error showing.

## 4. Decisions

- **Both drag-reordering and up/down buttons** (decided with you): dragging is natural with a mouse; the buttons work with keyboard, screen readers and touch screens, where the browser's drag-and-drop doesn't.
- **Browser checks mirror the API limits (PDF name, 100 MB, 50 files)**: users get instant feedback instead of waiting for an upload to fail. The server still enforces everything; if the limits change in `api/limits.py`, `merge.js` must change too (noted in both files).
- **Check the name, not the content, in the browser**: the server's reader is the real judge of "is this a PDF". The browser only catches obvious mistakes.
- **Translated message plus the server's exact message**: users read their language, and the exact message keeps details such as file names and page numbers.
- **`api.js` shared module**: the split screen needs the same request, error and download handling. Writing it once avoids two versions drifting apart.
- **ES modules (`type="module"`)**: native in all current browsers, with no build step. `i18n.js` stays a classic script and exposes `t()`.
- **No JavaScript test framework** (decided earlier): behavior is verified with browser checks 3–17. The Python tests guard the translations and the files.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/unit/frontend/test_error_texts.py` (scenario 1) and extend `tests/integration/test_frontend_static.py` (scenario 2); confirm they fail.
- [x] 5.2 Implement `js/api.js`, `js/merge.js`, the merge markup in `index.html`, the new texts in both language files, and the CSS; confirm the Python tests pass.
- [x] 5.3 Run the server and do browser checks 3–17 with real PDFs from `tests/fixtures/pdfs.py`; share screenshots of the list, a result and an error, in both languages.
- [x] 5.4 Run `uv run pytest --cov=treat_pdf`, `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
