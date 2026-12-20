# treat_pdf

Merge and split PDF files on your own computer, with a desktop app for Mac and Windows.
Your files are never uploaded to the internet.

## Features

- **Merge** several PDFs into one, in the order you choose (drag to reorder).
- **Split** a PDF by page ranges (`1-3,5`), into single pages, or every N pages. One result downloads as a PDF; several come as a ZIP on the web page, or as separate PDFs from the terminal.
- Web page in **Spanish and English**, usable with a keyboard and on small screens.
- **Terminal commands** for the same work, without size limits.
- A **desktop app** for macOS (Apple Silicon) and Windows; or run it from the source code in your browser.

## Install

### macOS (Apple Silicon, macOS 12 or later)

With [Homebrew](https://brew.sh):

```bash
brew install --cask herneygarcia/tap/treat-pdf
```

Or download `treat_pdf-<version>-macos-arm64.zip` from **[Releases](https://github.com/herneygarcia/treat_pdf/releases/latest)**, unzip it, and drag **treat_pdf** to Applications.

**First open:** treat_pdf isn't signed by Apple yet, so macOS says it could not verify it. Click **Done**, then open **System Settings → Privacy & Security** and click **Open Anyway** next to treat_pdf. You only do this once.

### Windows (10 or 11, 64-bit)

With [Scoop](https://scoop.sh):

```powershell
scoop bucket add herneygarcia https://github.com/herneygarcia/scoop-bucket
scoop install herneygarcia/treat-pdf
```

treat_pdf then appears in the Start menu. Or download `treat_pdf-<version>-windows-x64.exe` from **[Releases](https://github.com/herneygarcia/treat_pdf/releases/latest)** and double-click it: it's one file, with nothing to install.

**First open:** Windows may show "Windows protected your PC". Click **More info**, then **Run anyway**. Some antivirus programs also distrust apps that aren't signed yet.

### Update or remove it

- Homebrew: `brew upgrade --cask treat-pdf` · `brew uninstall --zap --cask treat-pdf`
- Scoop: `scoop update treat-pdf` · `scoop uninstall treat-pdf`
- Downloaded by hand: download the new version from Releases; delete the app (Mac) or the `.exe` (Windows) to remove it.

### It doesn't open?

The reason is written to a log file:

- Mac: `~/Library/Logs/treat_pdf/treat_pdf.log`
- Windows: `%LOCALAPPDATA%\treat_pdf\Logs\treat_pdf.log`

On Windows the window needs Microsoft's WebView2, which Windows 11 always has. On an older Windows 10 that lacks it, install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/).

**Intel Mac or Linux?** Run it from the source code, below.

## Run it from the source code

You need **Python 3.12 or newer** and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**, a small tool that installs everything else. If Python is missing, uv installs it for you.

1. Download the code and enter its folder:
   ```bash
   git clone https://github.com/herneygarcia/treat_pdf.git
   cd treat_pdf
   ```
2. Install what the app needs (first time only):
   ```bash
   uv sync
   ```
3. Start the app:
   ```bash
   uv run uvicorn treat_pdf.api.app:app
   ```
   Wait until you see `Uvicorn running on http://127.0.0.1:8000`.
4. Open **<http://127.0.0.1:8000/>** in your browser, and merge or split your PDFs.
5. When you're done, press **Ctrl + C** in the terminal to stop the app.

Next time, open a terminal in the `treat_pdf` folder and repeat only steps 3–5.

**Prefer the app window to a browser tab?** Run `uv sync --extra desktop` once, then `uv run treat-pdf-app` instead of steps 3–5. Closing the window stops the app.

> **Port 8000 already in use?** Start it with `uv run uvicorn treat_pdf.api.app:app --port 8001` and open <http://127.0.0.1:8001/> instead.

### Without uv

With Python 3.12+ already installed, inside the `treat_pdf` folder:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn treat_pdf.api.app:app
```

Then open <http://127.0.0.1:8000/>. Next time, activate the environment again (second line) and run the last line.

## Use it from the terminal (optional)

```bash
uv run treat-pdf merge a.pdf b.pdf -o out.pdf          # default output: merged.pdf
uv run treat-pdf split report.pdf --ranges "1-3,5" -d parts
uv run treat-pdf split report.pdf --single-pages -d parts
uv run treat-pdf split report.pdf --every 4 -d parts   # -d defaults to the current folder
```

Existing files are never overwritten unless you add `--force`. Exit codes: `0` success, `1` a problem with your files or ranges (message on stderr), `2` a mistake in the command itself.

## User guides

Step-by-step help for the web page, page ranges, recipes and error messages:
[User Guide (English)](docs/USER_GUIDE.md) · [Guía de usuario (español)](docs/GUIA_DE_USUARIO.md)

## For developers

```bash
uv run pytest --cov=treat_pdf                           # tests
uv run ruff check . && uv run ruff format --check .     # lint and format
uv run mypy src                                         # types
uv run uvicorn treat_pdf.api.app:app --reload           # restart on code changes
```

- The HTTP API has a built-in form at <http://127.0.0.1:8000/docs> (needs internet for its look).
- Making a release (desktop apps, Homebrew, Scoop): see [`packaging/README.md`](packaging/README.md).
- Spec-Driven Development: each module has one spec in `docs/specs/`, approved before any code is written. See `AGENTS.md` for the rules and `docs/specs/README.md` for the index.
