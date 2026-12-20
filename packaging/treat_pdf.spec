# PyInstaller build of the treat_pdf desktop app (docs/specs/desktop_build.md).
# macOS: dist/treat_pdf.app (onedir bundle). Windows: dist/treat_pdf.exe (one file).
# Build: uv sync --extra desktop --group build && uv run pyinstaller packaging/treat_pdf.spec
import sys
import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

HERE = Path(SPECPATH)
ROOT = HERE.parent
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
ICON = str(HERE / "icon.png")  # Pillow turns it into .icns / .ico

a = Analysis(
    [str(HERE / "entry.py")],
    pathex=[str(ROOT / "src")],
    datas=collect_data_files("treat_pdf"),  # the web page (treat_pdf/frontend)
    hiddenimports=collect_submodules("uvicorn"),  # uvicorn picks its parts by name
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="treat_pdf",
        console=False,
        icon=ICON,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name="treat_pdf")
    app = BUNDLE(
        coll,
        name="treat_pdf.app",
        icon=ICON,
        bundle_identifier="io.github.herneygarcia.treat_pdf",
        version=VERSION,
        info_plist={
            "CFBundleName": "treat_pdf",
            "CFBundleDisplayName": "treat_pdf",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
            # The window loads the page from the app's own server on 127.0.0.1.
            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
        },
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="treat_pdf",
        console=False,
        icon=ICON,
    )
