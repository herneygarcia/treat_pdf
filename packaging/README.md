# packaging

Builds the downloadable desktop apps. Spec: [docs/specs/desktop_build.md](../docs/specs/desktop_build.md).

| File | What it is |
|---|---|
| `treat_pdf.spec` | PyInstaller build: `treat_pdf.app` on macOS, one-file `treat_pdf.exe` on Windows |
| `entry.py` | What the app runs: `treat_pdf.desktop.launcher.main()` |
| `icon.svg` → `icon.png` | App icon (the tab icon on an orange rounded square) |
| `make_icon.py` | Renders `icon.svg` to `icon.png` (macOS only) |
| `check_version.py` | Fails a release whose tag isn't `v` + the `pyproject.toml` version |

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
