import json
import re
from pathlib import Path

from test_i18n_files import I18nKeys

FRONTEND = Path(__file__).resolve().parents[3] / "src" / "treat_pdf" / "frontend"

# Error keys are built from the server's error code (err_<code>_title/hint);
# test_error_texts.py checks those separately.
DYNAMIC_PREFIX = "err_"


def html_keys() -> set[str]:
    parser = I18nKeys()
    parser.feed((FRONTEND / "index.html").read_text("utf-8"))
    return parser.keys


def script_sources() -> str:
    return "\n".join(path.read_text("utf-8") for path in sorted((FRONTEND / "js").glob("*.js")))


def string_literals(source: str) -> set[str]:
    return set(re.findall(r'"([a-z][a-z0-9_]*)"', source))


def text_keys() -> set[str]:
    data: dict[str, str] = json.loads((FRONTEND / "i18n" / "en.json").read_text("utf-8"))
    return set(data)


def test_every_text_is_used_by_the_page() -> None:
    """split_screen scenario 2: no leftover texts such as coming_soon."""
    used = html_keys() | string_literals(script_sources())
    unused = sorted(
        key for key in text_keys() if key not in used and not key.startswith(DYNAMIC_PREFIX)
    )
    assert unused == []


def test_every_text_a_script_asks_for_exists() -> None:
    """split_screen scenario 2: every t("key") in the scripts has a text."""
    asked = set(re.findall(r'\bt\(\s*"([a-z][a-z0-9_]*)"', script_sources()))
    assert asked, 'no t("key") calls found'
    assert sorted(asked - text_keys()) == []
