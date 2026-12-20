# Spec: desktop_launcher

**Status:** Implemented

## 1. Why and scope

People should be able to double-click an app and use treat_pdf with no terminal. That needs two things the code can't do today:
- An installed or bundled copy can't find the page: `frontend/` sits outside the Python package, found as `<repo>/frontend`.
- Nothing starts the server and shows the page in a window.

**Responsibility (one):** start treat_pdf as a desktop app: server on a free local port, the page in a native window, everything stopped when the window closes.

**In scope**
- Move `frontend/` to `src/treat_pdf/frontend/` (shipped inside the package).
- New module `src/treat_pdf/desktop/launcher.py` and a `treat-pdf-app` command.
- `pywebview` as an optional dependency group `desktop`.

**Out of scope:** building the `.app`/`.exe` and releases (`desktop_build`); README and guides (`readme_download`); any change to the API, the services or the page's behavior.

## 2. Technical Spec

### Moving the page
- `frontend/` → `src/treat_pdf/frontend/` with `git mv` (history kept). hatchling ships it inside the package automatically.
- `api/app.py`: `FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"`. Behavior unchanged: mounted at `/` after the API; skipped if missing.
- Tests that find the folder (`tests/unit/frontend/*`, `tests/integration/test_frontend_static.py`) point to the new place.
- `uv run uvicorn treat_pdf.api.app:app` works exactly as today.

### Launcher (`treat_pdf/desktop/launcher.py`)
Small functions, each testable without a window:
- `free_port() -> int`: asks the OS for an unused port on `127.0.0.1` (bind to port 0).
- `start_server(port) -> ServerHandle`: runs uvicorn with `treat_pdf.api.app:app` on `127.0.0.1:<port>` in a background thread; waits until it answers (`GET /` = 200), at most 10 s, else raises `DesktopStartError`.
- `ServerHandle.stop()`: asks uvicorn to exit and waits for the thread (at most 5 s).
- `main(open_window=pywebview_window)`: `free_port` → `start_server` → `open_window(url)`, which blocks until the user closes the window → `stop()`. The window function is injected so tests use a fake.
- `pywebview_window(url)`: a window titled "treat_pdf", 1200×850, resizable, minimum 400×600, with downloads allowed (`webview.settings["ALLOW_DOWNLOADS"] = True`), showing `url`.

### Command and dependency
- `pyproject.toml`: `[project.scripts] treat-pdf-app = "treat_pdf.desktop.launcher:main"`; optional group `desktop = ["pywebview>=5"]`.
- Run it from source: `uv sync --extra desktop` then `uv run treat-pdf-app`.

### Errors and edge cases
- The server doesn't answer within 10 s → a short message on stderr and exit code 1. In the window build this shows as the app closing; `desktop_build` adds a log file.
- Two copies opened at once → each picks its own free port; both work.
- The window is closed while a merge is running → the server stops; the unfinished request is dropped (nothing was saved yet).
- `pywebview` not installed (plain `uv sync`) → `treat-pdf-app` prints "Install the desktop extra: uv sync --extra desktop" and exits 1. The rest of the app is unaffected.

### Risk checked first (task 5.0)
The page downloads results through browser `blob:` links and takes files by drag-and-drop. Inside a pywebview window these depend on the system web view (WebKit on Mac, WebView2 on Windows). Before writing the launcher I try both on this Mac in a throwaway script. If downloads or drops don't work in the window, I stop and come back to you with the fallback: open the page in the default browser plus a small "treat_pdf is running — Quit" window.

## 3. Scenarios

**Python tests** (`tests/unit/desktop/test_launcher.py`, no real window)
1. `free_port()` returns a port that can be bound on `127.0.0.1`.
2. `start_server(port)` → `GET http://127.0.0.1:<port>/` is 200 and serves the page; after `stop()`, the port no longer answers.
3. `main(open_window=fake)` calls the fake with `http://127.0.0.1:<port>/`, and the server is stopped once the fake returns.
4. A server that never becomes ready → `DesktopStartError` after the timeout (timeout shortened in the test).
5. Without pywebview → the install message and exit 1.
6. The page is found inside the package: `create_app()` serves `/` from `src/treat_pdf/frontend/` (existing static tests, new path).

**Manual check on this Mac**
7. `uv run treat-pdf-app`: a window opens with the page; merge two PDFs and download; drop a file onto Split; split with ranges and download the ZIP; ES/EN switch; close the window → the process ends and the port is free.

## 4. Decisions
- **A native window (pywebview), not a browser tab**: it feels like an app, like midulive, and closing it clearly ends the app.
- **Free port each time**: no clash with another program on 8000 (as happened during the README checks).
- **pywebview as an optional extra**: the server and CLI stay light for people who don't need the window.

## 5. Tasks (test-first)
- [x] 5.0 Throwaway check: blob download and file drop in a pywebview window on this Mac; report. Stop if they fail.
- [x] 5.1 Write the scenario 1–5 tests; confirm they fail.
- [x] 5.2 Move `frontend/` into the package, update `app.py` and test paths; all existing tests pass.
- [x] 5.3 Implement the launcher, the command and the extra; tests pass.
- [x] 5.4 Manual check 7; report with a screenshot of the window.
- [x] 5.5 Run pytest, ruff and mypy; report.
