# Spec: desktop_build

**Status:** Implemented

## 1. Why and scope

`desktop_launcher` runs treat_pdf in a window, but only for people who have the code, uv and a terminal. Everyone else needs a file they download and double-click.

**Responsibility (one):** turn the launcher into downloadable apps (a macOS `.app` and a Windows `.exe`), built and checked automatically, and attached to a GitHub Release.

**In scope**
- A PyInstaller build for macOS (Apple Silicon) and Windows (x64).
- What the frozen app needs to run without a terminal: a log file, uvicorn without a console, the API app found by PyInstaller.
- A `--smoke-test` mode, so the build machine can prove each built app really works.
- A GitHub Actions workflow: build both apps on every `v*` tag, smoke-test them, and attach them to a **draft** release.
- The app icon, made from the existing `favicon.svg`.

**Out of scope:** code signing and notarization (paid Apple and Windows certificates); Intel Macs and Linux (they keep running from source); an installer, auto-update and a `.dmg`; README and user guides (`readme_download`); any change to the API, the services or the page.

## 2. Technical Spec

### Downloads (what a release contains)
| File | Platform | Contents |
|---|---|---|
| `treat_pdf-<version>-macos-arm64.zip` | macOS 12+ on Apple Silicon | `treat_pdf.app` (onedir bundle, zipped with `ditto` to keep its links) |
| `treat_pdf-<version>-windows-x64.exe` | Windows 10/11 x64 | one file, no console window |

`<version>` comes from `pyproject.toml`. The tag must be `v<version>`, e.g. `v0.1.0`.

### Build tool and files
- `pyinstaller>=6` and `pillow` in a new dependency group `build` (Pillow turns the PNG icon into `.icns`/`.ico`).
- `packaging/treat_pdf.spec` (PyInstaller spec, one file for both systems):
  - Entry: `packaging/entry.py`, which only calls `sys.exit(treat_pdf.desktop.launcher.main())`.
  - Data: everything under `treat_pdf/frontend` (`collect_data_files("treat_pdf")`).
  - Windowed (no console). macOS: onedir + `BUNDLE` → `treat_pdf.app`, bundle id `io.github.herneygarcia.treat_pdf`, version from `pyproject.toml`, `NSHighResolutionCapable`. Windows: onefile `treat_pdf.exe`.
  - Icon: `packaging/icon.png` (1024×1024).
- `packaging/icon.png`: rendered once on this Mac from `favicon.svg` (page with folded corner and blue band, with some padding) and committed. `packaging/README.md` says how to render it again.
- Local build on this Mac: `uv sync --extra desktop --group build` then `uv run pyinstaller packaging/treat_pdf.spec` → `dist/treat_pdf.app`. `build/` is added to `.gitignore` (`dist/` already is).

### Changes to the launcher (`treat_pdf/desktop/`)
- **API app found by PyInstaller.** `start_server` imports `treat_pdf.api.app.app` and passes the object to uvicorn instead of the string `"treat_pdf.api.app:app"`. PyInstaller only bundles modules imported in code, so a string would leave the API out.
- **No console.** In a windowed build `sys.stdout`/`sys.stderr` are `None`, and uvicorn's default logging crashes on them. `start_server` passes its own `log_config` that writes through Python `logging` only (no colors, no console checks).
- **Log file** (`desktop/logfile.py`, new):
  - `log_path() -> Path`: macOS `~/Library/Logs/treat_pdf/treat_pdf.log`; Windows `%LOCALAPPDATA%\treat_pdf\Logs\treat_pdf.log`; anything else `~/.local/state/treat_pdf/treat_pdf.log`.
  - `setup_logging(path)`: creates the folder and sends warnings and errors (uvicorn's included) to the file, which rotates at 1 MB with one backup.
  - `main()` calls it only when frozen (`sys.frozen`). Start errors and any unexpected exception are written there before exit 1. From source nothing changes: messages still go to stderr.
- **Smoke test** (`desktop/smoke.py`, new). `smoke_test() -> int`:
  1. free port → `start_server`
  2. `GET /` is 200 and contains `id="merge"` (the page was bundled)
  3. `POST /api/merge` with two one-page PDFs made in memory is 200, and the result is a 2-page PDF (pypdf and multipart were bundled)
  4. stop; return 0, or 1 with the reason logged
- `main(argv=None, open_window=pywebview_window)`: with `--smoke-test` it runs `smoke_test()` and opens no window. Any other argument → usage line, exit 2.

### Release workflow (`.github/workflows/release.yml`)
- Triggers:
  - a pushed tag `v*`: build, then release;
  - a pull request that touches `src/`, `packaging/`, `pyproject.toml`, `uv.lock` or the workflow: build and smoke-test only, files uploaded to the run page;
  - manual runs (`workflow_dispatch`): same as a pull request. GitHub only offers this once the workflow is on `main`.
- **build** job, matrix `macos-latest` (arm64) and `windows-latest`. Steps:
  1. checkout
  2. `astral-sh/setup-uv`
  3. `uv sync --locked --extra desktop --group build`
  4. `uv run pytest`
  5. `uv run pyinstaller packaging/treat_pdf.spec`
  6. run the built app with `--smoke-test`; the job fails if the exit code isn't 0
  7. zip or rename to the file names above, and upload as a run artifact
- **release** job (tags only, after both builds):
  - `packaging/check_version.py <tag>` fails the run if the tag isn't `v` + the `pyproject.toml` version
  - downloads both files
  - `gh release create <tag> --draft --generate-notes <files>`

  The release stays a **draft**: you check it and press Publish yourself.

### Errors and edge cases
- **Tag ≠ version** (e.g. tag `v0.2.0`, pyproject `0.1.0`) → the release job fails with both values; nothing is published.
- **Something left out of the bundle** (page, API module, uvicorn part) → the smoke test fails in CI, so no broken file reaches a release.
- **The app can't start** (port problem, missing piece) → the window never opens; the reason is in the log file. `readme_download` tells people where it is.
- **macOS, unsigned:** the first open is blocked ("Apple could not verify…"). The user allows it once in System Settings → Privacy & Security → **Open Anyway**. PyInstaller ad-hoc signs the app, which Apple Silicon requires.
- **Windows, unsigned:** SmartScreen warns once; the user clicks **More info → Run anyway**. Some antivirus programs distrust unsigned one-file apps; the log and README mention it.
- **Windows without WebView2** (rare on old Windows 10; Windows 11 always has it) → pywebview can't open the window; the log says so, and `readme_download` links Microsoft's WebView2 installer.
- **The one-file .exe starts slower** (it unpacks itself to a temp folder on every start, a few seconds). Accepted for one-click simplicity.
- **Two copies open** → each gets its own port and window, as in `desktop_launcher`.

## 3. Scenarios

**Python tests** (`tests/unit/desktop/`, no real window)
1. `log_path()` gives the macOS, Windows and other-system paths (system and `LOCALAPPDATA` faked).
2. `setup_logging(tmp)` writes an error logged by `treat_pdf` and one logged by `uvicorn` into the file.
3. Frozen build (`sys.frozen` faked) where the server doesn't start → `main()` returns 1, and the reason is in the log file.
4. `start_server` works while `sys.stdout` and `sys.stderr` are `None` (the windowed build).
5. `smoke_test()` against the real app returns 0.
6. `smoke_test()` returns 1 when the server doesn't start, or when `GET /` doesn't contain the page.
7. `main(["--smoke-test"], open_window=fake)` runs the smoke test and never calls the fake; `main(["--bad"])` returns 2.
8. `check_version.py v0.1.0` with version `0.1.0` → exit 0; `v0.2.0` → exit 1 naming both values; `0.1.0` without `v` → exit 1.

**Build checks**
9. Local build on this Mac: `dist/treat_pdf.app/Contents/MacOS/treat_pdf --smoke-test` exits 0.
10. CI (pull request from `feat/desktop-app`): both builds pass the smoke test and upload both files.

**Manual checks**
11. Double-click the locally built `treat_pdf.app` in Finder. It shows the icon in the Dock and opens the window. Merge, split, drop and download all work. ⌘Q ends the process.
12. From the draft release, download the macOS zip on this Mac, unzip it, and open it with **Open Anyway**. Check 11 passes.
13. Windows `.exe` from the draft release: check 11 on a Windows PC, if you have one. Without one, Windows is covered only by the CI smoke test (no window), and I'll say so in the report.

## 4. Decisions
- **PyInstaller**, not Briefcase or Nuitka: the most used for pywebview apps, one spec file for both systems, and hooks for uvicorn and pywebview already exist.
- **Apple Silicon only** (your choice): GitHub's Intel Mac runners are being retired; Intel Macs can still run from source.
- **Windows one-file `.exe`** (your choice): no unzipping, at the cost of a slower start.
- **Unsigned for now**: signing costs a yearly fee. The one-time warnings are documented instead, and signing can be added later without changing the build.
- **Draft release, published by you**: CI never makes anything public on its own.
- **Build on pull requests too** (added after APROBADO): GitHub can't run a manual workflow from a branch before it is on `main`, and checking every change to the app before merge catches broken builds early. Public repositories don't pay for these minutes.
- **Smoke test inside the app**, not a separate script: it tests the exact files people download, on both systems, without a screen.

## 5. Tasks (test-first)
- [x] 6.1 Write the scenario 1–8 tests; confirm they fail.
- [x] 6.2 Logging, the uvicorn changes and `--smoke-test` in the launcher; `check_version.py`. Tests pass.
- [x] 6.3 Icon, `packaging/` files and the `build` group; local build and smoke test on this Mac (scenario 9).
- [x] 6.4 Manual check 11; report with a screenshot.
- [x] 6.5 Release workflow. I ask you before pushing the branch and opening the pull request that runs it (scenario 10).
- [x] 6.6 I ask you before pushing tag `v0.1.0`; then checks 12–13 on the draft release. Results: release v0.1.0 created and published; check 12 passed on this Mac; check 13 not done (no Windows PC): Windows is covered only by the CI build and `--smoke-test`, which opens no window.
- [x] 6.7 Run pytest, ruff and mypy; report.
