import json
import re
from pathlib import Path

import pytest

from treat_pdf.api import errors

FRONTEND = Path(__file__).resolve().parents[3] / "src" / "treat_pdf" / "frontend"
BROWSER_CODES = {"network_error", "unknown"}


def api_error_codes() -> set[str]:
    """Every `error` code the API can send, read from api/errors.py."""
    source = Path(errors.__file__).read_text("utf-8")
    literal_codes = re.findall(r'error_response\(\s*\d+,\s*"([a-z_]+)"', source)
    fallback_codes = re.findall(r'\.get\(type\(exc\),\s*"([a-z_]+)"\)', source)
    return set(errors.DOMAIN_ERROR_CODES.values()) | set(literal_codes) | set(fallback_codes)


def test_error_codes_are_found_in_api() -> None:
    codes = api_error_codes()
    assert {"invalid_pdf", "file_too_large", "internal_error", "invalid_input"} <= codes


@pytest.mark.parametrize("lang", ["en", "es"])
def test_error_texts_exist_for_every_code(lang: str) -> None:
    """Scenario 1."""
    texts = json.loads((FRONTEND / "i18n" / f"{lang}.json").read_text("utf-8"))
    missing = [
        f"err_{code}_{part}"
        for code in sorted(api_error_codes() | BROWSER_CODES)
        for part in ("title", "hint")
        if f"err_{code}_{part}" not in texts
    ]
    assert missing == []
