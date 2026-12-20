# Spec: frontend_shell

**Status:** Implemented

## 1. Why and scope

Users need a friendly web page instead of the `/docs` form. Before building the merge and split screens, the page needs its frame: where it is served from, its look, its layout, and its Spanish/English switch. The two screens (next specs) then only fill in their windows.

**Responsibility (one):** provide the page skeleton (served at `/`), the shared visual style, and the language system. It contains no merge or split behavior.

**In scope**
- Serving `frontend/` at `/` from the FastAPI app.
- Stack: plain HTML + CSS + vanilla JavaScript, no framework, no build step, no CDN.
- Visual system: colors, fonts, grid background, window frames, buttons, sticker, focus styles.
- Layout: header (wordmark, section links, ES|EN toggle), hero, two empty windows ("Merge PDFs", "Split a PDF") with ids for the next specs, and a footer.
- Language system: text files, toggle, remembering the choice, the browser's language on first visit.
- Accessibility basics and the phone layout.

**Out of scope**
- Merge and split behavior, uploads, downloads, error display (`merge_screen`, `split_screen`).
- A light theme (decided: dark only).
- Changes to `/api/*` or `/docs`, which keep working as today.

## 2. Technical Spec

### Files
```
frontend/
  index.html               page structure; every visible text has data-i18n="key"
  css/styles.css           design tokens (CSS variables) + components
  js/i18n.js               language loading, toggle, remembering the choice
  i18n/en.json, es.json    {"key": "text"}; same keys in both
  fonts/Poppins-*.woff2    weights 400, 600, 800 (open font license, OFL.txt included)
```
No inline `<script>` or `style=""` attributes, so a strict Content-Security-Policy can be added later.

### Serving
- `api/app.py` mounts `StaticFiles(directory=<repo>/frontend, html=True)` at `/`, **after** the API routes. `/api/*` and `/docs` win, and `/` serves `index.html`.
- The folder is found relative to the source tree. If it doesn't exist (e.g. a packaged install), the API still starts without the page.

### Visual system (the look of the reference, nothing copied)
- **Colors:** background `#1A1A1A`; text `#F7F7F7`; primary green `#00AA47`; accent blue `#3EB0F9`; secondary orange `#FFA61E`; error red `#FF5C5C`.
- **Background:** a faint 48px grid of 1px lines (`rgba(247,247,247,.06)`), plus a few decorative ✱ "sparkles" hidden from screen readers.
- **Type:** Poppins, loaded locally. Headings 800; body 400. The hero heading is large (clamp 2.5–4rem), with one key word in blue.
- **Buttons:** square corners, 2px border, hard offset shadow `4px 4px 0` that moves on press. Primary is green on dark text, secondary is orange.
- **Window frame:** a light title bar with the window title and decorative _ □ × icons, a dark body, and a 2px light border. An optional tilted orange "sticker" label sits on the corner.
- **Focus:** a visible 3px blue outline on every focusable element.

### Layout
- **Header:** the `treat_pdf` wordmark; links "Merge" and "Split" that scroll to the windows; the ES|EN toggle (two buttons, the active one marked `aria-pressed="true"`).
- **Hero:** the heading "Merge and split your PDFs on your computer" (Spanish: "Une y divide tus PDF en tu computador"), with "on your computer" in blue, plus 3 short points: private (files never leave your computer), no installs in the browser, free.
- **Main:** two windows side by side (≥ 900px wide) or stacked (narrower). They have the ids `merge` and `split`, and their bodies say "Coming soon" until the next specs.
- **Footer:** "Runs only on this computer. Your files are never uploaded to the internet."

### Language system
1. On load, the language is: the saved choice (`localStorage["treat_pdf.lang"]`). If there is none, the browser's language: `es…` → Spanish, anything else → English.
2. Load `i18n/<lang>.json` and set the text of every `[data-i18n]` element. `data-i18n-attr="aria-label:key"` sets attributes the same way.
3. Set `<html lang="…">` and the toggle's `aria-pressed`.
4. Clicking the other language repeats steps 2–3 and saves the choice. There is no page reload.
5. A key missing from a file falls back to the English text. A test makes sure no key is missing in either file.

**Error handling**
- The language file fails to load → keep the English text already written in the HTML, so the page is still usable.
- `localStorage` unavailable (private mode) → the toggle still works for the current visit.

**Edge cases**
- The browser language is `es-CO`, `es-ES`, etc. → Spanish.
- JavaScript is disabled → the English page structure is shown, and a note says JavaScript is needed to merge and split.
- Very narrow phone (360px) → no horizontal scroll; windows stack; buttons fill the width.
- `prefers-reduced-motion` → no button movement or transitions.

**Data flow**
```
browser ──GET /──▶ FastAPI StaticFiles ──index.html, css, js, fonts, i18n/*.json──▶ browser
i18n.js: localStorage / navigator.language ──▶ lang ──fetch i18n/<lang>.json──▶ [data-i18n] texts
(next specs) merge/split windows ──fetch──▶ /api/merge, /api/split
```

## 3. Scenarios (each becomes at least one test or browser check)

**Serving** (API tests with `TestClient`)
1. `GET /` → 200, HTML, contains the `merge` and `split` windows.
2. `GET /css/styles.css`, `/js/i18n.js`, `/i18n/en.json`, `/i18n/es.json` and a Poppins font → 200.
3. With the page mounted, `POST /api/merge` and `GET /docs` still work.
4. If the `frontend/` folder is missing, `create_app()` still works and `/api/*` responds.

**Text files** (unit tests in Python)
5. `en.json` and `es.json` have exactly the same keys.
6. Every `data-i18n` key used in `index.html` exists in both files.
7. No value is empty in either file.

**In the browser** (Chrome tools, with screenshots shared with you)
8. Desktop (1440px): the dark grid background, header, hero with the blue key word, and two windows side by side.
9. Phone (390px): windows stacked, no horizontal scroll.
10. Browser language `es-CO`, first visit → Spanish texts, `<html lang="es">`, and ES marked active.
11. Clicking EN → English texts with no reload. After a reload it is still English.
12. Tab from the top → focus visibly moves through: links, ES, EN, then the windows. Every focus has the blue outline.
13. Text contrast: body text and button labels meet WCAG AA (≥ 4.5:1), checked with Lighthouse's accessibility audit.

## 4. Decisions

- **No framework** (decided with you): one page, nothing to install or build, works offline.
- **Fonts bundled, no CDN**: the page works offline, and the browser never contacts outside servers. That keeps the privacy promise, unlike `/docs`.
- **Mount the page at `/` after the API routes**: one server and one address for everything, and `/api/*` and `/docs` keep priority.
- **Texts in JSON files with `data-i18n` keys**: translators edit two files; the HTML holds no words. A test keeps both languages in step.
- **English text written in the HTML too**: the page is readable even if JavaScript or the language file fails.
- **No JavaScript test framework**: adding one needs npm, which we decided against. The JS here is small, and it is covered by browser checks (scenarios 8–13) instead. This is a known gap; if the JS grows, we can revisit.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/integration/test_frontend_static.py` (scenarios 1–4) and `tests/unit/frontend/test_i18n_files.py` (5–7); confirm they fail.
- [x] 5.2 Add the Poppins font files (400/600/800 `.woff2`) and `OFL.txt` from the official Google Fonts repository to `frontend/fonts/`.
- [x] 5.3 Create `index.html`, `css/styles.css`, `js/i18n.js`, `i18n/en.json`, `i18n/es.json`; mount the folder in `api/app.py`; confirm the tests pass.
- [x] 5.4 Run the server and do the browser checks 8–13 (Chrome tools: screenshots at 1440px and 390px, ES/EN, reload, keyboard, Lighthouse accessibility); share the screenshots with the user.
- [x] 5.5 Run `uv run pytest --cov=treat_pdf`, `uv run ruff check . && uv run ruff format --check .`, `uv run mypy src`; report results to the user.
