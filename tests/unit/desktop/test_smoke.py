from typing import Any

import pytest

from treat_pdf.desktop import smoke
from treat_pdf.desktop.launcher import DesktopStartError, ServerHandle
from treat_pdf.desktop.smoke import smoke_test


def test_smoke_test_real_app_returns_0() -> None:
    """desktop_build scenario 5."""
    assert smoke_test() == 0


def test_smoke_test_server_not_starting_returns_1(monkeypatch: pytest.MonkeyPatch) -> None:
    """desktop_build scenario 6."""

    def failing_start(port: int, app: Any = None) -> ServerHandle:
        raise DesktopStartError("did not start")

    monkeypatch.setattr(smoke, "start_server", failing_start)
    assert smoke_test() == 1


async def page_less_app(scope: dict[str, Any], receive: Any, send: Any) -> None:
    """ASGI app that answers 200 with a page that is not treat_pdf's."""
    if scope["type"] != "http":
        return
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"<html>hello</html>"})


def test_smoke_test_page_missing_returns_1() -> None:
    """desktop_build scenario 6."""
    assert smoke_test(app=page_less_app) == 1
