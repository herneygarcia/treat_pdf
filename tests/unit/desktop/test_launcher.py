import logging
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

import treat_pdf
from treat_pdf.api.app import FRONTEND_DIR
from treat_pdf.desktop import launcher
from treat_pdf.desktop.launcher import DesktopStartError, free_port, main, start_server


def answers(url: str) -> int | None:
    """HTTP status of GET url, or None when nothing answers."""
    try:
        with urllib.request.urlopen(url, timeout=1) as response:
            return int(response.status)
    except urllib.error.HTTPError as error:
        return error.code
    except OSError:
        return None


def test_free_port_returns_bindable_port() -> None:
    """Scenario 1."""
    port = free_port()
    assert 1024 <= port <= 65535
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))


def test_start_server_serves_page_then_stops() -> None:
    """Scenario 2."""
    port = free_port()
    handle = start_server(port)
    try:
        assert handle.url == f"http://127.0.0.1:{port}/"
        with urllib.request.urlopen(handle.url, timeout=2) as response:
            assert response.status == 200
            assert 'id="merge"' in response.read().decode("utf-8")
    finally:
        handle.stop()
    assert answers(handle.url) is None


def test_main_opens_window_on_server_url_and_stops_after() -> None:
    """Scenario 3."""
    seen: list[tuple[str, int | None]] = []

    def fake_window(url: str) -> None:
        seen.append((url, answers(url)))

    assert main([], open_window=fake_window) == 0
    [(url, status)] = seen
    assert url.startswith("http://127.0.0.1:") and url.endswith("/")
    assert status == 200
    assert answers(url) is None


def failing_start(port: int, app: Any = None) -> launcher.ServerHandle:
    raise DesktopStartError("did not start")


async def never_ready_app(scope: dict[str, Any], receive: Any, send: Any) -> None:
    """ASGI app that answers every request with 503."""
    if scope["type"] != "http":
        return
    await send({"type": "http.response.start", "status": 503, "headers": []})
    await send({"type": "http.response.body", "body": b""})


def test_start_server_not_ready_raises_after_timeout() -> None:
    """Scenario 4."""
    port = free_port()
    with pytest.raises(DesktopStartError):
        start_server(port, app=never_ready_app, timeout=0.5)
    assert answers(f"http://127.0.0.1:{port}/") is None


def test_main_server_not_ready_prints_message_exit_1(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Scenario 4: main turns the start error into a message and exit code 1."""

    monkeypatch.setattr(launcher, "start_server", failing_start)
    assert main([], open_window=lambda url: None) == 1
    assert "did not start" in capsys.readouterr().err


def test_main_without_pywebview_prints_install_message_exit_1(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Scenario 5."""
    monkeypatch.setitem(sys.modules, "webview", None)  # import webview -> ImportError
    assert main([]) == 1
    assert "Install the desktop extra: uv sync --extra desktop" in capsys.readouterr().err


def test_frontend_dir_is_inside_package() -> None:
    """Scenario 6."""
    assert Path(treat_pdf.__file__).resolve().parent / "frontend" == FRONTEND_DIR
    assert (FRONTEND_DIR / "index.html").is_file()


def test_main_frozen_start_error_goes_to_log_file_exit_1(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """desktop_build scenario 3."""
    log_file = tmp_path / "logs" / "treat_pdf.log"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(launcher, "log_path", lambda: log_file)
    monkeypatch.setattr(launcher, "start_server", failing_start)
    root = logging.getLogger()
    handlers = list(root.handlers)
    try:
        assert main([], open_window=lambda url: None) == 1
    finally:
        for handler in root.handlers:
            if handler not in handlers:
                handler.close()
        root.handlers = handlers
    assert "did not start" in log_file.read_text("utf-8")


def test_start_server_without_console_streams_serves_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """desktop_build scenario 4: a windowed build has no stdout/stderr."""
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    handle = start_server(free_port())
    try:
        status = answers(handle.url)
    finally:
        handle.stop()
    assert status == 200


def test_main_smoke_test_flag_runs_check_without_window() -> None:
    """desktop_build scenario 7."""
    opened: list[str] = []
    assert main(["--smoke-test"], open_window=opened.append) == 0
    assert opened == []


def test_main_unknown_argument_returns_2(capsys: pytest.CaptureFixture[str]) -> None:
    """desktop_build scenario 7."""
    assert main(["--bad"], open_window=lambda url: None) == 2
    assert "--smoke-test" in capsys.readouterr().err
