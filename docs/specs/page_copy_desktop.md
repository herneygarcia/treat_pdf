# Spec: page_copy_desktop

**Status:** Implemented

## 1. Why and scope

The page's middle selling point says **"Nothing to install — It works right here in your browser."** That was true when the only way to use treat_pdf was the page in a browser. Now most people install a desktop app (`desktop_build`, `homebrew_tap`, `windows_install`), where the page shows in its own window: there is something to install, and there is no browser.

**Responsibility (one):** replace that point with one that is true in the desktop app and in the browser.

**In scope:** the point's two texts in `i18n/en.json`, `i18n/es.json` and the English default in `index.html`; a test that keeps the new claim true.

**Out of scope:** the other two points (Private, Free), the icons, the layout; README and guides (`readme_download`).

## 2. Technical Spec

### New point
| | Title | Line under it |
|---|---|---|
| English | **Works offline** | No internet needed: everything happens on this computer. |
| Español | **Funciona sin internet** | No necesita conexión: todo pasa en este computador. |

- True everywhere: the page loads nothing from the internet (fonts, scripts and styles are all served by the app itself; checked: no `http(s)://` address in `frontend/` except `127.0.0.1` and the SVG namespace).
- Distinct from **Private** ("Your files never leave this computer"): that one is about your files, this one about needing a connection.
- Keys renamed `point_install` → `point_offline`, `point_install_sub` → `point_offline_sub`, in both JSON files and in `index.html`'s `data-i18n`.
- The ⚡ icon stays.

### Edge cases
- **The `/docs` form needs internet** for its look (user guides, section 9). It isn't part of the page, and it only exists when running from source, so the claim holds for the page.
- **A future change adds an internet resource** (a CDN font or script) → the new test fails, so the claim can't silently become false.
- **Spanish uses "computador"**, as the rest of the page and the Spanish guide do.

## 3. Scenarios (`tests/unit/frontend/test_offline_point.py`)
1. `en.json` has `point_offline` = "Works offline" and `point_offline_sub` = "No internet needed: everything happens on this computer."; `es.json` has the Spanish pair; neither has `point_install*`.
2. `index.html` uses `data-i18n="point_offline"` / `"point_offline_sub"` with the English texts as defaults, and no longer contains "your browser" or "Nothing to install".
3. No file in `frontend/` (HTML, CSS, JS, JSON) contains an `http://` or `https://` address other than `127.0.0.1` and `http://www.w3.org/2000/svg`.
4. The existing frontend tests (every text used, both languages complete) still pass.

**Manual check**
5. In the desktop app (`uv run treat-pdf-app`), ES and EN show the new point.

## 4. Decisions
- **"Works offline"** over "Nothing to sign up for" (already covered by **Free: No accounts**) or "Runs on your computer" (close to **Private**): it adds a fact people care about, and a test keeps it true.
- **Rename the keys**, so `point_install` doesn't mislead the next reader.

## 5. Tasks (test-first)
- [x] 10.1 Write the scenario 1–3 tests; confirm they fail.
- [x] 10.2 Change the texts and keys; all tests pass.
- [x] 10.3 Manual check 5 with a screenshot; run pytest, ruff and mypy; report.
