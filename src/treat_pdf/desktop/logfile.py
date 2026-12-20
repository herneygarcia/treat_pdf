"""Where the desktop app writes its errors: a windowed app has no terminal to print to."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAX_BYTES = 1_000_000
BACKUPS = 1
FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def log_path() -> Path:
    """The log file's place, following each system's custom."""
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "treat_pdf" / "treat_pdf.log"
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "treat_pdf" / "Logs" / "treat_pdf.log"
    return Path.home() / ".local" / "state" / "treat_pdf" / "treat_pdf.log"


def setup_logging(path: Path) -> None:
    """Send warnings and errors from every logger (uvicorn's included) to `path`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(path, maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8")
    handler.setFormatter(logging.Formatter(FORMAT))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.WARNING)
