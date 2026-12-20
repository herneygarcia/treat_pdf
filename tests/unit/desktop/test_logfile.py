import logging
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from treat_pdf.desktop.logfile import log_path, setup_logging


def test_log_path_macos_is_in_library_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    """desktop_build scenario 1."""
    monkeypatch.setattr(sys, "platform", "darwin")
    assert log_path() == Path.home() / "Library" / "Logs" / "treat_pdf" / "treat_pdf.log"


def test_log_path_windows_is_in_localappdata(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """desktop_build scenario 1."""
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert log_path() == tmp_path / "treat_pdf" / "Logs" / "treat_pdf.log"


def test_log_path_other_system_is_in_local_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """desktop_build scenario 1."""
    monkeypatch.setattr(sys, "platform", "linux")
    assert log_path() == Path.home() / ".local" / "state" / "treat_pdf" / "treat_pdf.log"


@pytest.fixture
def restore_root_logger() -> Iterator[None]:
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    yield
    for handler in root.handlers:
        if handler not in handlers:
            handler.close()
    root.handlers, root.level = handlers, level


@pytest.mark.usefixtures("restore_root_logger")
def test_setup_logging_writes_treat_pdf_and_uvicorn_errors_to_file(tmp_path: Path) -> None:
    """desktop_build scenario 2."""
    path = tmp_path / "logs" / "treat_pdf.log"
    setup_logging(path)
    logging.getLogger("treat_pdf").error("treat_pdf broke")
    logging.getLogger("uvicorn.error").error("uvicorn broke")
    logging.getLogger("treat_pdf").info("just info")
    text = path.read_text("utf-8")
    assert "treat_pdf broke" in text
    assert "uvicorn broke" in text
    assert "just info" not in text
