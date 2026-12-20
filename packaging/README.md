# packaging

Builds the downloadable desktop apps. Spec: [docs/specs/desktop_build.md](../docs/specs/desktop_build.md).

| File | What it is |
|---|---|
| `treat_pdf.spec` | PyInstaller build: `treat_pdf.app` on macOS, one-file `treat_pdf.exe` on Windows |
| `entry.py` | What the app runs: `treat_pdf.desktop.launcher.main()` |
| `icon.svg` → `icon.png` | App icon (the tab icon on an orange rounded square) |
| `make_icon.py` | Renders `icon.svg` to `icon.png` (macOS only) |
| `check_version.py` | Fails a release whose tag isn't `v` + the `pyproject.toml` version |
| `make_cask.py` | Writes the Homebrew cask for a version and checksum |
| `update_tap.py` | Points [herneygarcia/homebrew-tap](https://github.com/herneygarcia/homebrew-tap) at a published release |
| `make_scoop_manifest.py` | Writes the Scoop manifest for a version and checksum |
| `update_bucket.py` | Points [herneygarcia/scoop-bucket](https://github.com/herneygarcia/scoop-bucket) at a published release |
| `releases.py` | Shared by both update scripts: reads the release, checks the download, commits and pushes |

## Build on this computer

```bash
uv sync --extra desktop --group build
uv run pyinstaller --noconfirm packaging/treat_pdf.spec
```

The result is in `dist/`. Check it works without opening a window:

- macOS: `dist/treat_pdf.app/Contents/MacOS/treat_pdf --smoke-test`
- Windows: `start /wait dist\treat_pdf.exe --smoke-test` then `echo %ERRORLEVEL%`

Exit code 0 means the page and a merge work. Errors go to the log file:
`~/Library/Logs/treat_pdf/treat_pdf.log` (macOS) or `%LOCALAPPDATA%\treat_pdf\Logs\treat_pdf.log` (Windows).

## Change the icon

Edit `icon.svg` (keep the rounded square at 100 px margin, radius 185), then:

```bash
uv run --group build python packaging/make_icon.py
```

## After publishing a release: update Homebrew and Scoop

Press **Publish** on the draft release first, then, on a Mac with `gh` logged in:

```bash
uv run python packaging/update_tap.py 0.2.0      # Homebrew (macOS)
uv run python packaging/update_bucket.py 0.2.0   # Scoop (Windows)
```

Each checks the new file before pushing it (the download's checksum; for Homebrew also
`brew style`). The bucket then runs its Windows install test: watch it at
<https://github.com/herneygarcia/scoop-bucket/actions>.
Specs: [homebrew_tap](../docs/specs/homebrew_tap.md), [windows_install](../docs/specs/windows_install.md).
