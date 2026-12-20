# Spec: user_guides_web

**Status:** Implemented

## 1. Why and scope

`docs/USER_GUIDE.md` and `docs/GUIA_DE_USUARIO.md` still send users to `http://127.0.0.1:8000/docs`, explain its form field by field, and say "a friendlier web page is coming". The page exists now (`frontend_shell`, `merge_screen`, `split_screen`), so the guides are out of date. This is task 5.5 of `split_screen`.

**Responsibility (one):** make both user guides describe the web page as the main way to use the app, keeping them true and identical in content.

**In scope:** the two guide files and the README line that links to them, if its wording mentions `/docs`.
**Out of scope:** any code change; the specs; the terminal (cli) instructions, which stay as they are.

## 2. Technical Spec

### Inputs
The current guides, the page as committed (`2770e5d`), and the real error and notice texts in `frontend/i18n/en.json` / `es.json` and the API.

### Outputs: the new structure (same in both languages)
1. **Start the app**: setup unchanged. "Every time" step 2 opens **http://127.0.0.1:8000/**. The "coming soon" note is removed. One line about the ES/EN button at the top right.
2. **Merge PDFs** (about 5 steps): drop the PDFs on the Merge window or click it to choose them; order them by dragging rows or with ↑ ↓; × removes one; **Merge PDFs**; **Download** (`merged.pdf`).
3. **Split a PDF**: choose one PDF; pick one of the 3 options by the names on the page (Page ranges, Every page on its own, Every N pages); type the pages or N; the blue sentence says whether you'll get one PDF or a ZIP; **Split PDF**; **Download**. The table maps "I want to…" to the option. The "⚠️ the mode decides" warning is removed (the page shows only the box the option uses).
   - "How to write ranges": unchanged.
4. **Quick recipes**: same goals, with the option names of the page instead of `mode=`/`ranges=`/`n=`. The "try 999 to learn the page count" tip stays.
5. **What you get back**: unchanged (it is the same on the page).
6. **Use the terminal instead (optional)**: unchanged.
7. **Other ways: the `/docs` form (optional)**, new and short: what it is, that `/docs` shows all fields and only the ones for the chosen mode are used, and that it needs internet for its look.
8. **When something goes wrong**: the page shows a translated title and tip, with the app's exact message in small text underneath. The table keeps the exact messages (they are what users see underneath) and adds the page's own messages:
   - "… was skipped: only PDF files can be added."
   - "… was skipped: it is larger than 100 MB."
   - "… was skipped: you can merge up to 50 files at once."
   - "… was skipped: you can split one PDF at a time."
   - "Can't reach the app" (the terminal was closed or the app stopped).
   - Rows that can no longer happen on the page (`No page ranges given.`, `n is required…`, `Chunk size must be 1 or more…`) are marked "(/docs form or terminal)".
9. **Good to know**: limits say "on the web page and `/docs`"; a new line says the web page works **without internet** (fonts and scripts are local), while `/docs` needs it.

### Logic and rules
- Both files keep the same sections in the same order, so they stay easy to compare.
- Spanish uses the same words as the page (`es.json`): "Unir PDF", "Dividir PDF", "Rangos de páginas", "Cada página por separado", "Cada N páginas", "Descargar", "computador".
- Every button or option name written in a guide is exactly the text on the page.

### Edge cases
- The page's names change later → the guides must change too. The check below makes this visible.
- A reader who uses `/docs` from an old bookmark → section 7 still explains it.

## 3. Scenarios (checks)

1. Each step of sections 1–3 in each language, done on the real page (EN for the English guide, ES for the Spanish), gives the result the guide says. Screenshots are not needed; I report the result.
2. Each recipe in section 4 run on the page with a 10-page PDF gives the file(s) the guide says.
3. Each message in section 8 is copied from what the page or the app actually shows (I trigger each one).
4. Every button and option name in the guides appears in the matching language file (`en.json` / `es.json`). Checked by a small Python test, `tests/unit/frontend/test_guides_match_page.py`, that looks for each **bold** UI name in a fixed list per guide.
5. Both guides have the same section headings count and order.

## 4. Decisions

- **Keep exact app messages in the error table**: users see them under the translated text, and they are what someone would search for.
- **Keep `/docs` documented, briefly**: it still works, and some users may have it bookmarked.
- **A small test for UI names** (scenario 4): cheap, and it catches the guides drifting from the page.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/unit/frontend/test_guides_match_page.py` (scenarios 4–5) and confirm it fails on the current guides.
- [x] 5.2 Rewrite both guides; confirm the test passes.
- [x] 5.3 Run the server and do checks 1–3 in both languages; report the results.
- [x] 5.4 Run pytest, ruff and mypy; report. Then tick task 5.5 in `split_screen.md`.
