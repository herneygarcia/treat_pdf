# Spec: readme_download

**Status:** Implemented

## 1. Why and scope

treat_pdf can now be installed as an app: a download from GitHub Releases, Homebrew on Mac, Scoop on Windows. But the README and both user guides still only explain running it from the source code with uv and a browser. Someone who opens the repo can't tell an app exists.

**Responsibility (one):** the README and the two user guides tell people how to get, open, update and remove the app, before the from-source steps.

**In scope:** `README.md`; section 1 of `docs/USER_GUIDE.md` and `docs/GUIA_DE_USUARIO.md` (and the guides' `/docs` note); tests that keep the commands in step with `packaging/`.

**Out of scope:** the page's "Nothing to install / It works right here in your browser" line (a change to the page: its own small spec, `page_copy_desktop`); `packaging/README.md` (already describes releases); the tap and bucket READMEs (already written); any code change.

## 2. Technical Spec

### `README.md`, new order
1. **Title and description:** "Merge and split PDF files on your own computer, with a desktop app for Mac and Windows. Your files are never uploaded to the internet."
2. **Features:** as today, plus "A **desktop app** for macOS (Apple Silicon) and Windows; or run it from the source code in your browser."
3. **Install** (new, the main path):
   - **macOS** (Apple Silicon, macOS 12 or later):
     - With Homebrew: `brew install --cask herneygarcia/tap/treat-pdf`
     - Or download `treat_pdf-<version>-macos-arm64.zip` from **[Releases](https://github.com/herneygarcia/treat_pdf/releases/latest)**, unzip it, and drag **treat_pdf** to Applications.
     - **First open:** macOS says Apple could not verify it. Click **Done**, then **System Settings → Privacy & Security → Open Anyway**. Only once.
   - **Windows** (10/11, 64-bit):
     - With [Scoop](https://scoop.sh): `scoop bucket add herneygarcia https://github.com/herneygarcia/scoop-bucket` then `scoop install herneygarcia/treat-pdf`. It appears in the Start menu.
     - Or download `treat_pdf-<version>-windows-x64.exe` from **Releases** and double-click it. It's one file; nothing to install.
     - **First open:** "Windows protected your PC" → **More info → Run anyway**. Some antivirus programs also distrust unsigned apps.
   - **Update / remove:**
     - Homebrew: `brew upgrade --cask treat-pdf` / `brew uninstall --zap --cask treat-pdf`
     - Scoop: `scoop update treat-pdf` / `scoop uninstall treat-pdf`
     - Downloads: download the new version again; delete the app or the `.exe` to remove it.
   - **Doesn't open?** The reason is in the log file: `~/Library/Logs/treat_pdf/treat_pdf.log` (Mac) or `%LOCALAPPDATA%\treat_pdf\Logs\treat_pdf.log` (Windows). On Windows without WebView2 (rare, older Windows 10), install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/).
   - **Intel Mac or Linux?** Run it from the source code (next section).
4. **Run it from the source code:** today's "Run it on your computer" section, renamed, with its steps unchanged. Plus one line: to get the same app window instead of a browser tab, run `uv sync --extra desktop` then `uv run treat-pdf-app`.
5. **Use it from the terminal**, **User guides**, **For developers:** unchanged, plus one developers' line: making a release → `packaging/README.md`.

### User guides (section 1, both languages, same structure)
- Title becomes "1. Install and open the app" / "1. Instalar y abrir la aplicación".
- First, short: the app for Mac and Windows: Homebrew, Scoop or download, and the one-time Open Anyway / Run anyway step, linking to the README's **Install** section for details. Opening it shows the page in its own window; closing the window quits it.
- Then "Or run it from the source code" / "O ejecútala desde el código fuente": today's steps, unchanged.
- Section 7 (`/docs` form): adds "(only when you run it from the source code)" / "(solo si la ejecutas desde el código fuente)". The app uses a different port each time, so `127.0.0.1:8000/docs` doesn't exist there.
- Everything else in the guides is unchanged.

### Edge cases
- **Version numbers** never appear in links or commands: links go to `releases/latest`; file names are written `treat_pdf-<version>-…`. The docs stay right after each release.
- **Commands must match `packaging/`:** the tap repo, bucket URL and package name come from `update_tap.py`, `update_bucket.py` and `make_cask.py`. A test fails if they drift (scenario 2).
- **readme_local's checks** (clone, `uv sync`, uvicorn, `http://127.0.0.1:8000/`, Ctrl + C) keep passing: the from-source steps stay.

## 3. Scenarios

**Tests** (`tests/unit/test_readme.py`, `tests/unit/test_guides_install.py`)
1. README has an **Install** heading before **Run it from the source code**, containing: the brew command, both Scoop commands, the `releases/latest` link, "Open Anyway", "More info", "Run anyway", and both log paths.
2. The README's commands use the names from `packaging/`: `TAP_REPO` (as `herneygarcia/tap`) and the cask token `treat-pdf`; `BUCKET_REPO` as the Scoop bucket URL.
3. readme_local scenario 1 still passes (from-source steps present, no outdated phrases).
4. Each guide's section 1 contains the brew command, the Scoop install command, "Open Anyway" / "Run anyway" (as the page and macOS/Windows show them, in English in both guides), a link to the README's install section, and the from-source steps.
5. Each guide's `/docs` section says it only exists when running from source.
6. The existing guide checks (`test_guides_match_page.py`) still pass.

**Manual check**
7. On GitHub after the pull request: the README renders, the install section is near the top, and the Releases, Scoop and WebView2 links open the right pages.

## 4. Decisions
- **Install first, source second:** most readers want the app; developers still find the source steps right below.
- **`releases/latest`, no version numbers:** nothing to edit after each release.
- **Guides link to the README for install details**, so the warnings and commands are written in one place per language (README in English; guides summarize in their own language).
- **Page wording in its own spec** (`page_copy_desktop`): it changes the page and its translations, not the docs.

## 5. Tasks (test-first)
- [x] 9.1 Write the scenario 1–5 tests; confirm they fail.
- [x] 9.2 Rewrite the README and section 1 (and the `/docs` note) of both guides; all tests pass.
- [x] 9.3 Run pytest, ruff and mypy; I ask before committing, pushing and opening the pull request.
- [x] 9.4 Manual check 7 on GitHub; report.
