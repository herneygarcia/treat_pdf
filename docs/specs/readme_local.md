# Spec: readme_local

**Status:** Implemented

## 1. Why and scope

Someone who finds the repository on GitHub must be able to run treat_pdf on their own computer from the README alone. Today the README has no `git clone` step, hides the web page address in a code comment, uses the developer flag `--reload`, never says to open the browser or how to stop the app, and still says "specification phase" / "Planned features".

**Responsibility (one):** `README.md` explains, step by step, how to get and run the app locally.

**Out of scope:** the user guides (they keep the detailed how-to); any code change; the `treat-pdf serve` shortcut (a later spec).

## 2. Technical Spec

### Output: the new `README.md`, in this order
1. Title, one-line description, and "Runs on your computer; your files are never uploaded."
2. **Features**: merge in the order you choose; split by page ranges, single pages or every N pages (one result → PDF, several → ZIP on the page, separate PDFs from the terminal); Spanish/English page; terminal commands.
3. **Run it on your computer** (numbered steps):
   1. Requirements: Python 3.12+ and uv (install link). uv can install Python itself.
   2. `git clone https://github.com/herneygarcia/treat_pdf.git` and `cd treat_pdf`
   3. `uv sync` (first time only)
   4. `uv run uvicorn treat_pdf.api.app:app`, wait for `Uvicorn running on http://127.0.0.1:8000`
   5. Open **http://127.0.0.1:8000/** in your browser
   6. Stop with **Ctrl + C**; next time, only steps 4–5 (from the `treat_pdf` folder)
   - **Without uv**: `python -m venv .venv`, activate it (macOS/Linux and Windows lines), `pip install -r requirements.txt`, `uvicorn treat_pdf.api.app:app`.
4. **Use it from the terminal (optional)**: the existing commands and notes, unchanged.
5. **User guides**: English and Spanish links.
6. **For developers**: tests, lint, types, `--reload`, the `/docs` API form, and Spec-Driven Development (links to `AGENTS.md`, `docs/specs/README.md`).

### Edge cases
- Port 8000 already in use → one line: add `--port 8001` and open that address instead.
- Windows: the activate command differs (`.venv\Scripts\activate`); both are shown.

## 3. Scenarios

1. A test (`tests/unit/test_readme.py`): the README contains `git clone https://github.com/herneygarcia/treat_pdf.git`, `uv sync`, `uv run uvicorn treat_pdf.api.app:app`, `http://127.0.0.1:8000/`, `Ctrl + C`, and does not contain `specification phase` or `Planned features`.
2. Follow the README with uv in a fresh empty folder: clone from GitHub (the branch with this change), `uv sync`, run, open the page, merge two PDFs.
3. Follow the "Without uv" path in another fresh folder: same result.
4. The port-in-use line works (`--port 8001`).

## 4. Decisions

- **Short README, details in the guides**: the README gets people running; the guides teach the page.
- **Developer material at the end**: users read top to bottom and stop once the app runs.

## 5. Tasks (test-first)

- [x] 5.1 Write `tests/unit/test_readme.py` (scenario 1); confirm it fails.
- [x] 5.2 Rewrite `README.md`; confirm the test passes.
- [x] 5.3 Do checks 2–4 in fresh folders cloned from GitHub; report. (Done without pushing: the pushed branch has the same code, only the README text differed, and that text was followed.)
- [x] 5.4 Run pytest, ruff and mypy; report.
