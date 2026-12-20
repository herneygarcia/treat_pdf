"""Desktop launcher: the server on a free local port, the page in a native window.

Run with: uv sync --extra desktop && uv run treat-pdf-app
Built apps also accept --smoke-test: check the app works, without a window.
"""

import logging
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import uvicorn

from treat_pdf.desktop.logfile import log_path, setup_logging

HOST = "127.0.0.1"
START_TIMEOUT = 10.0  # seconds to wait for GET / = 200
STOP_TIMEOUT = 5.0  # seconds to wait for the server thread to end
INSTALL_MESSAGE = "Install the desktop extra: uv sync --extra desktop"
USAGE = "usage: treat-pdf-app [--smoke-test]"

# uvicorn's own logging config writes to the console and checks it for colors, which
# crashes a windowed build (no stdout/stderr). This one only goes through `logging`.
LOG_CONFIG: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "loggers": {name: {"level": "WARNING"} for name in ("uvicorn", "uvicorn.access")},
}

OpenWindow = Callable[[str], None]
logger = logging.getLogger(__name__)


class DesktopStartError(Exception):
    """The local server did not become ready in time."""


@dataclass
class ServerHandle:
    """A uvicorn server running in a background thread."""

    url: str
    server: uvicorn.Server
    thread: threading.Thread

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(STOP_TIMEOUT)


def free_port() -> int:
    """An unused port on 127.0.0.1, chosen by the OS."""
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port: int = sock.getsockname()[1]
        return port


def start_server(port: int, app: Any = None, timeout: float = START_TIMEOUT) -> ServerHandle:
    """Run `app` (default: treat_pdf's) on 127.0.0.1:<port> in a thread; return once
    GET / answers 200."""
    if app is None:
        # Imported, not named by string, so PyInstaller bundles the API.
        from treat_pdf.api.app import app
    config = uvicorn.Config(app, host=HOST, port=port, log_config=LOG_CONFIG)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="treat_pdf-server", daemon=True)
    handle = ServerHandle(f"http://{HOST}:{port}/", server, thread)
    thread.start()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _answers_ok(handle.url):
            return handle
        time.sleep(0.05)
    handle.stop()
    raise DesktopStartError(f"treat_pdf did not start: {handle.url} gave no answer in {timeout}s.")


def _answers_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=1) as response:
            return bool(response.status == 200)
    except (urllib.error.URLError, OSError):
        return False


def pywebview_window(url: str) -> None:
    """Show `url` in a native window; return when the user closes it."""
    import webview

    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.create_window(
        "treat_pdf", url, width=1200, height=850, resizable=True, min_size=(400, 600)
    )
    webview.start()


def _pywebview_installed() -> bool:
    try:
        import webview  # noqa: F401
    except ImportError:
        return False
    return True


def _frozen() -> bool:
    """True inside an app built by PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def _report(message: str) -> None:
    """Tell the user: the log file in a built app, stderr when run from source."""
    if _frozen():
        logger.error(message)
    elif sys.stderr is not None:
        print(message, file=sys.stderr)


def main(argv: Sequence[str] | None = None, open_window: OpenWindow = pywebview_window) -> int:
    """Start the server, show the window, stop the server once the window closes."""
    args = [a for a in (sys.argv[1:] if argv is None else argv) if not a.startswith("-psn_")]
    if _frozen():
        setup_logging(log_path())
    if args == ["--smoke-test"]:
        from treat_pdf.desktop.smoke import smoke_test

        return smoke_test()
    if args:
        _report(USAGE)
        return 2
    if open_window is pywebview_window and not _pywebview_installed():
        _report(INSTALL_MESSAGE)
        return 1
    try:
        handle = start_server(free_port())
    except DesktopStartError as error:
        _report(str(error))
        return 1
    try:
        open_window(handle.url)
    except Exception:
        if not _frozen():
            raise
        logger.exception("The window failed")
        return 1
    finally:
        handle.stop()
    return 0
