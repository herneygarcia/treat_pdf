import json
from html.parser import HTMLParser
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parents[3] / "src" / "treat_pdf" / "frontend"
LANGUAGES = ["en", "es"]


def load(lang: str) -> dict[str, str]:
    data: dict[str, str] = json.loads((FRONTEND / "i18n" / f"{lang}.json").read_text("utf-8"))
    return data


class I18nKeys(HTMLParser):
    """Collects keys from data-i18n="key" and data-i18n-attr="attr:key;attr:key"."""

    def __init__(self) -> None:
        super().__init__()
        self.keys: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name == "data-i18n" and value:
                self.keys.add(value)
            if name == "data-i18n-attr" and value:
                self.keys.update(pair.split(":", 1)[1] for pair in value.split(";") if pair)


def test_i18n_files_have_the_same_keys() -> None:
    """Scenario 5."""
    assert load("en").keys() == load("es").keys()


def test_i18n_every_key_used_in_html_exists_in_both_files() -> None:
    """Scenario 6."""
    parser = I18nKeys()
    parser.feed((FRONTEND / "index.html").read_text("utf-8"))
    assert parser.keys, "index.html uses no data-i18n keys"
    for lang in LANGUAGES:
        assert parser.keys <= load(lang).keys(), f"missing in {lang}.json"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_i18n_no_empty_values(lang: str) -> None:
    """Scenario 7."""
    empty = [key for key, value in load(lang).items() if not value.strip()]
    assert empty == []
