"""Desktop launcher: the server on a free local port, the page in a native window.

Run with: uv sync --extra desktop && uv run treat-pdf-app
"""

import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import uvicorn

HOST = "127.0.0.1"
APP_PATH = "treat_pdf.api.app:app"
START_TIMEOUT = 10.0  # seconds to wait for GET / = 200
STOP_TIMEOUT = 5.0  # seconds to wait for the server thread to end
INSTALL_MESSAGE = "Install the desktop extra: uv sync --extra desktop"

OpenWindow = Callable[[str], None]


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


def start_server(port: int, app: Any = APP_PATH, timeout: float = START_TIMEOUT) -> ServerHandle:
    """Run `app` on 127.0.0.1:<port> in a thread; return once GET / answers 200."""
    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, log_level="warning"))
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


def main(open_window: OpenWindow = pywebview_window) -> int:
    """Start the server, show the window, stop the server once the window closes."""
    if open_window is pywebview_window and not _pywebview_installed():
        print(INSTALL_MESSAGE, file=sys.stderr)
        return 1
    try:
        handle = start_server(free_port())
    except DesktopStartError as error:
        print(error, file=sys.stderr)
        return 1
    try:
        open_window(handle.url)
    finally:
        handle.stop()
    return 0
