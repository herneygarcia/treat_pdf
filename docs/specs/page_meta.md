# Spec: page_meta

**Status:** Implemented

## 1. Why and scope

Two small gaps found by the browser checks:
- Browsers ask for `/favicon.ico`, get 404, and log an error in the console. The tab shows a blank icon.
- Lighthouse's only failing check: the page has no `<meta name="description">`.

**Responsibility (one):** the page's identity in the browser: tab icon and description.

**Out of scope:** app icons for phones' home screens, social preview images, any change to the API or the windows.

## 2. Technical Spec

### Files
- `frontend/favicon.svg` (new): a hand-written SVG, about 1 KB. It shows a page with a folded corner, white with the page's dark outline and a small blue band (`#3eb0f9`), so it is visible on light and dark tabs. No fonts or text inside (renders the same everywhere).
- `frontend/index.html` (two lines in `<head>`):
  - `<link rel="icon" href="favicon.svg" type="image/svg+xml">`
  - `<meta name="description" content="Merge and split PDF files on your own computer. Nothing is uploaded.">`
- No `favicon.ico` file: with the `<link>`, browsers ask for the SVG instead and the 404 goes away. All current browsers support SVG icons.

### Language
- The description is written once in English, like `<title>`. It is not translated with the ES/EN button: browsers and search engines read it from the HTML before any script runs. (`<html lang>` already changes with the button.)

### Edge cases
- An old browser without SVG icon support → it shows its default icon. Nothing breaks.
- The frontend folder missing → unchanged behavior (API only), as in `frontend_shell`.

## 3. Scenarios

**Python tests** (in `tests/integration/test_frontend_static.py`)
1. `GET /favicon.svg` → 200 and `image/svg+xml`.
2. `index.html` has the icon `<link>` and a non-empty `<meta name="description">`.

**Browser checks**
3. Loading `/` logs no console errors and makes no 404 request.
4. The tab shows the icon (screenshot of the icon itself, enlarged).
5. Lighthouse: Accessibility 100, Best Practices 100, SEO 100.

## 4. Decisions

- **SVG, not .ico/.png**: one tiny text file, sharp at any size, easy to edit, no image tools needed.
- **Description not translated**: explained above; translating it would need a server change for no real gain in a local app.

## 5. Tasks (test-first)

- [x] 5.1 Add scenarios 1–2 to `tests/integration/test_frontend_static.py`; confirm they fail.
- [x] 5.2 Add `favicon.svg` and the two lines; confirm the tests pass.
- [x] 5.3 Browser checks 3–5; share the icon screenshot.
- [x] 5.4 Run pytest, ruff and mypy; report.
